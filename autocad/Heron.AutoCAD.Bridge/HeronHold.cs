using System;
using System.Collections.Generic;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>What pressing "Free this AutoCAD" did.</summary>
    public enum HoldFree { Freed, NothingHeld, Busy }

    /// <summary>The hold as one chat sees it: what the refusal and the ping say (D-165).</summary>
    public sealed class HoldLook
    {
        public const string Free = "free";
        public const string Yours = "yours";
        public const string Other = "other";

        /// <summary><see cref="Free"/>, <see cref="Yours"/> or <see cref="Other"/>: never which other chat.</summary>
        public string State { get; set; } = Free;

        /// <summary>How long ago the holder last asked this AutoCAD for something.</summary>
        public TimeSpan Quiet { get; set; }

        /// <summary>A job of the holder is running now.</summary>
        public bool Working { get; set; }

        /// <summary>The plug-in itself is in the middle of something for the holder: not even the modeller's Free lets go.</summary>
        public bool Pinned { get; set; }
    }

    /// <summary>
    /// One chat at a time per AutoCAD. The hold frees itself after three quiet
    /// minutes, on release, on disconnect (each connect gets a new hold), and
    /// at once when every process that spoke for the holder is gone: a chat
    /// that was closed or crashed keeps nobody waiting (#316, D-165).
    ///
    /// While the holder's operation runs in the plug-in, or the modeller is
    /// being asked about its job, the hold is pinned: that is not "quiet",
    /// however long it takes. A job that works over COM is not quiet either,
    /// for as long as its chat is there, up to <see cref="MostJob"/>.
    /// </summary>
    public sealed class HeronHold
    {
        public static readonly TimeSpan Idle = TimeSpan.FromMinutes(3);
        /// <summary>A job nothing was heard of for this long stops counting: its end never came.</summary>
        public static readonly TimeSpan MostJob = TimeSpan.FromMinutes(20);

        private readonly object _gate = new object();
        private readonly Func<ChatProcess, bool?> _gone;
        private string? _holder;
        private DateTime _last;
        private int _pinned;
        // The processes that spoke for the holder: a chat reopened after a restart is the
        // same chat in a new process (D-61), so there can be more than one.
        private readonly List<ChatProcess> _from = new List<ChatProcess>();
        // One of its requests came from a process Windows did not name: never "gone" then.
        private bool _unnamed;
        private string? _job;
        private DateTime _jobSeen;

        public HeronHold() : this(ChatProcess.Gone)
        {
        }

        /// <param name="gone">Is that process gone? Null for "cannot tell".</param>
        public HeronHold(Func<ChatProcess, bool?> gone)
        {
            _gone = gone;
        }

        /// <param name="from">The process asking, as the pipe says it; null when it does not.</param>
        public bool TryTake(string conversation, DateTime now, ChatProcess? from = null)
        {
            lock (_gate)
            {
                if (_holder != null && _holder != conversation && !Lapsed(now)) return false;
                if (_holder != conversation) Clear();
                _holder = conversation;
                _last = now;
                Heard(from);
                return true;
            }
        }

        /// <summary>Take the hold for an operation and keep it until <see cref="Unpin"/>.</summary>
        public bool TryPin(string conversation, DateTime now, ChatProcess? from = null)
        {
            lock (_gate)
            {
                if (!TryTake(conversation, now, from)) return false;
                _pinned++;
                return true;
            }
        }

        /// <summary>The operation finished: quiet time counts from now.</summary>
        public void Unpin(DateTime now)
        {
            lock (_gate)
            {
                if (_pinned > 0) _pinned--;
                _last = now;
            }
        }

        /// <summary>The holder's job began. A chat runs one job at a time, so an earlier one lost its end.</summary>
        public void JobBegan(string conversation, string job, DateTime now)
        {
            lock (_gate)
            {
                if (_holder != conversation) return;
                _job = job;
                _jobSeen = now;
            }
        }

        /// <summary>The holder named its running job: it goes on, however long it takes (D-184).</summary>
        public void JobSeen(string conversation, string job, DateTime now)
        {
            lock (_gate)
                if (_holder == conversation && _job == job) _jobSeen = now;
        }

        /// <summary>
        /// A job ended: quiet time counts from now. It never takes the hold: one
        /// the modeller freed while the job ran stays free.
        /// </summary>
        public void JobEnded(string conversation, string job, DateTime now)
        {
            lock (_gate)
            {
                if (_holder != conversation) return;
                _last = now;
                if (_job == job) _job = null;
            }
        }

        /// <summary>
        /// A job was ended because nothing was heard of it. That is no word of its chat, so the quiet time
        /// goes on from where it was.
        /// </summary>
        public void JobLost(string conversation, string job)
        {
            lock (_gate)
                if (_holder == conversation && _job == job) _job = null;
        }

        /// <summary>
        /// The holder lets go itself. False when it was not the holder (another
        /// chat's hold is never touched), or while its own job is still running.
        /// </summary>
        public bool Release(string conversation, DateTime? now = null)
        {
            lock (_gate)
            {
                if (_holder != conversation || _pinned > 0) return false;
                if (now.HasValue && JobRunning(now.Value)) return false;
                Clear();
                return true;
            }
        }

        /// <summary>
        /// "Free this AutoCAD" (as Heron for Revit's "Free this model", D-45):
        /// lets another chat in at once, whichever chat holds it, without
        /// closing that chat. Not while an operation of the holder is running -
        /// that one finishes first.
        /// </summary>
        public HoldFree Free()
        {
            lock (_gate)
            {
                if (_holder == null) return HoldFree.NothingHeld;
                if (_pinned > 0) return HoldFree.Busy;
                Clear();
                return HoldFree.Freed;
            }
        }

        public string? Holder
        {
            get { lock (_gate) return _holder; }
        }

        /// <summary>True while the plug-in itself is in the middle of something for the holder.</summary>
        public bool Pinned
        {
            get { lock (_gate) return _pinned > 0; }
        }

        /// <summary>The hold as this chat sees it now. Changes nothing.</summary>
        public HoldLook Look(string conversation, DateTime now)
        {
            lock (_gate)
            {
                var mine = _holder == conversation;
                if (_holder == null || (!mine && Lapsed(now))) return new HoldLook();
                return new HoldLook
                {
                    State = mine ? HoldLook.Yours : HoldLook.Other,
                    Quiet = now > _last ? now - _last : TimeSpan.Zero,
                    Pinned = _pinned > 0,
                    Working = _pinned > 0 || JobRunning(now),
                };
            }
        }

        /// <summary>Is this process gone, as far as the hold can tell?</summary>
        public bool IsGone(ChatProcess process) => _gone(process) == true;

        private bool Lapsed(DateTime now)
        {
            if (_pinned > 0) return false;
            if (HolderGone()) return true;
            return now - _last >= Idle && !JobRunning(now);
        }

        /// <summary>
        /// Only while its chat is known to be there: a job of a chat that cannot
        /// be looked at counts as quiet after three minutes, as before.
        /// </summary>
        private bool JobRunning(DateTime now) =>
            _job != null && now - _jobSeen < MostJob && _from.Exists(process => _gone(process) == false);

        private bool HolderGone() => !_unnamed && _from.Count > 0 && _from.TrueForAll(IsGone);

        private void Heard(ChatProcess? from)
        {
            if (from == null)
            {
                _unnamed = true;
                return;
            }
            if (_from.Exists(from.Same)) return;
            _from.RemoveAll(IsGone);
            _from.Add(from);
        }

        private void Clear()
        {
            _holder = null;
            _from.Clear();
            _unnamed = false;
            _job = null;
        }
    }
}
