using System;
using System.Collections.Generic;
using System.Linq;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// What a job really did to the drawing, counted from AutoCAD's own
    /// database events, not from what a tool said it did (D-50).
    ///
    /// A raw command, AutoLISP, a purge or a trim can erase work without the
    /// tool knowing. So the add-in reports every object appended, modified and
    /// erased while a Change, Admin or Publish job runs, and this class keeps
    /// the count. An object made and erased inside the same job (a scratch
    /// object) is neither added nor erased. An object an UNDO brings back is
    /// no longer erased. The rules live here so they are tested offline.
    ///
    /// Whoever did it: the modeller's own work in that time is in the count too,
    /// because AutoCAD does not say whose an event is. So the changed and erased
    /// ones are named by type and by the command AutoCAD was in (D-162), and no
    /// text built on the count may say "the job erased". Naming never leaves an
    /// object out: one that cannot be named is counted as "object".
    ///
    /// Two open drawings use the same handles, so every object is kept by its
    /// drawing and its handle: made in one drawing can never hide an erase in
    /// another.
    /// </summary>
    public sealed class JobChanges
    {
        /// <summary>Most erased handles reported back by name; the count is always whole.</summary>
        public const int MostHandles = 200;

        /// <summary>Most handles kept per job for the palette's Select and Zoom (D-68): what Heron shows at once.</summary>
        public const int MostShown = 500;

        private readonly object _gate = new object();
        private string? _job;
        private string? _last;
        // Something changed in a drawing while no watched job ran (the modeller,
        // or another program), and whether that happened before the job now
        // running began: what "undo Heron's last change" must know (D-54).
        private bool _outside;
        private bool _before;
        // The same per chat (D-184): a number that goes up with every change outside the jobs and with every
        // watched job, and where it stood when each chat's last watched job began. One flag for all let
        // another chat's job hide the modeller's change, and never told of that chat's own.
        private long _happened;
        private readonly Dictionary<string, long> _seen = new Dictionary<string, long>();
        private long _counted;
        private readonly HashSet<string> _added = new HashSet<string>();
        // Table records (a block, a layer, a style) made in this job: not counted as added,
        // and so not as erased either when the same job takes them away again (#218).
        private readonly HashSet<string> _madeRecords = new HashSet<string>();
        private readonly Dictionary<string, CountedNote> _modified = new Dictionary<string, CountedNote>();
        // Changed first, erased after: counted as erased only. Un-erased, the change is still there.
        private readonly Dictionary<string, CountedNote> _changedThenErased = new Dictionary<string, CountedNote>();
        private readonly List<string> _erased = new List<string>();
        private readonly Dictionary<string, CountedNote> _erasedNotes = new Dictionary<string, CountedNote>();

        public static bool Watches(Risk risk) => risk == Risk.Change || risk == Risk.Admin || risk == Risk.Publish;

        /// <summary>True while a watched job runs: the add-in's event handlers return at once otherwise.</summary>
        public bool Counting
        {
            get { lock (_gate) return _job != null; }
        }

        /// <summary>Goes up with every object counted: that it moved says that somebody is drawing (D-184).</summary>
        public long Counted
        {
            get { lock (_gate) return _counted; }
        }

        /// <param name="job">The job's name.</param>
        /// <param name="risk">Its level: a read or view job counts nothing.</param>
        /// <param name="conversation">The chat it is of.</param>
        public void Begin(string job, Risk risk, string conversation = "")
        {
            lock (_gate)
            {
                if (!Watches(risk))
                {
                    // A read or view job counts nothing and leaves the last count readable.
                    _job = null;
                    return;
                }
                _added.Clear();
                _madeRecords.Clear();
                _modified.Clear();
                _changedThenErased.Clear();
                _erased.Clear();
                _erasedNotes.Clear();
                _job = job;
                _last = _job;
                _before = _seen.TryGetValue(conversation, out var seen) ? seen != _happened : _happened != 0;
                _seen[conversation] = ++_happened;
                _outside = false;
            }
        }

        /// <summary>Stops counting; what was counted stays readable until the next job begins.</summary>
        public void End(string job)
        {
            lock (_gate)
                if (_job == job) _job = null;
        }

        /// <summary>Something changed while no watched job ran. Cheap: called for every such event.</summary>
        public void Outside()
        {
            lock (_gate)
            {
                _outside = true;
                _happened++;
            }
        }

        /// <summary>
        /// For the job now running: did anything change between its chat's watched
        /// job before it and its own begin, by the modeller or by a job of another
        /// chat? Null when it is not the job being counted.
        /// </summary>
        public bool? ChangedBefore(string job)
        {
            lock (_gate) return _last != null && _last == job ? _before : (bool?)null;
        }

        /// <summary>
        /// For the palette's Undo (D-68): did anything change outside Heron's
        /// jobs since this job, the last one counted, ended? Null when another
        /// job was counted since, or this one is still running.
        /// </summary>
        public bool? ChangedSince(string job)
        {
            lock (_gate) return _last != null && _last == job && _job == null ? _outside : (bool?)null;
        }

        /// <param name="handle">The object's handle.</param>
        /// <param name="drawing">Which open drawing it is in: any text that tells two of them apart.</param>
        public void Appended(string handle, string drawing = "")
        {
            lock (_gate)
            {
                if (_job == null) return;
                _counted++;
                _added.Add(Key(handle, drawing));
            }
        }

        /// <summary>
        /// A table record (a block definition, a layer, a style) was made in this job.
        /// It is not counted as added (only drawn objects are), but an erase of it in
        /// the same job is "never made", as for a scratch object: an xref the super
        /// hatch attached and detached again on a refusal is no erase to ask about.
        /// </summary>
        public void RecordMade(string handle, string drawing = "")
        {
            lock (_gate)
            {
                if (_job == null) return;
                _counted++;
                _madeRecords.Add(Key(handle, drawing));
            }
        }

        /// <param name="handle">The object's handle.</param>
        /// <param name="drawing">Which open drawing it is in.</param>
        /// <param name="note">What it is; asked only the first time the object is counted.</param>
        public void Modified(string handle, string drawing = "", Func<CountedNote>? note = null)
        {
            var key = Key(handle, drawing);
            lock (_gate)
            {
                if (_job == null) return;
                _counted++;
                if (!_added.Contains(key) && !_erasedNotes.ContainsKey(key) && !_modified.ContainsKey(key)) _modified.Add(key, Noted(note));
            }
        }

        /// <param name="handle">The object's handle.</param>
        /// <param name="erased">True when it was erased, false when an UNDO or un-erase brought it back.</param>
        /// <param name="drawing">Which open drawing it is in.</param>
        /// <param name="note">What it is; asked only when the object is newly counted as erased.</param>
        public void Erased(string handle, bool erased, string drawing = "", Func<CountedNote>? note = null)
        {
            var key = Key(handle, drawing);
            lock (_gate)
            {
                if (_job == null) return;
                _counted++;
                if (_added.Contains(key))
                {
                    // Made in this job: erased is "never made", brought back is "made".
                    if (erased) _added.Remove(key);
                    return;
                }
                // A table record made in this job: its erase and un-erase are both its own.
                if (_madeRecords.Contains(key)) return;
                if (erased)
                {
                    if (_modified.TryGetValue(key, out var changed))
                    {
                        _changedThenErased[key] = changed;
                        _modified.Remove(key);
                    }
                    if (_erasedNotes.ContainsKey(key)) return;
                    _erasedNotes.Add(key, Noted(note));
                    _erased.Add(key);
                }
                else if (_erasedNotes.Remove(key))
                {
                    _erased.Remove(key);
                    if (_changedThenErased.TryGetValue(key, out var changed))
                    {
                        _changedThenErased.Remove(key);
                        _modified[key] = changed;
                    }
                }
            }
        }

        private const char DrawingEnds = ':'; // never in a handle, which is hexadecimal

        private static string Key(string handle, string drawing) => drawing.Length == 0 ? handle : drawing + DrawingEnds + handle;

        private static string Handle(string key) => key.Substring(key.LastIndexOf(DrawingEnds) + 1);

        private static string Drawing(string key) => key.Substring(0, Math.Max(0, key.LastIndexOf(DrawingEnds)));

        /// <summary>What the object is. An object that cannot say is still counted.</summary>
        private static CountedNote Noted(Func<CountedNote>? note)
        {
            try
            {
                return note?.Invoke() ?? CountedNote.Unknown;
            }
            catch (Exception)
            {
                return CountedNote.Unknown;
            }
        }

        /// <summary>The counts so far for this job, or null when it is not the job last counted.</summary>
        public ChangeReport? Read(string job)
        {
            lock (_gate)
            {
                if (_last == null || _last != job) return null;
                return new ChangeReport
                {
                    Added = _added.Count,
                    Modified = _modified.Count,
                    Erased = _erased.Count,
                    ErasedHandles = _erased.Take(MostHandles).Select(Handle).ToArray(),
                    AllErasedHandles = _erased.Select(Handle).ToArray(),
                    AllErased = _erased.Select(key => new ErasedObject(Drawing(key), Handle(key))).ToArray(),
                    AddedHandles = _added.Take(MostShown).Select(Handle).ToArray(),
                    ModifiedHandles = _modified.Keys.Take(MostShown).Select(Handle).ToArray(),
                    Objects = CountedRows.Of("modified", _modified.Select(o => new KeyValuePair<string, CountedNote>(Handle(o.Key), o.Value)))
                        .Concat(CountedRows.Of("erased", _erased.Select(key => new KeyValuePair<string, CountedNote>(Handle(key), _erasedNotes[key]))))
                        .ToArray(),
                };
            }
        }
    }

    public sealed class ChangeReport
    {
        public int Added { get; set; }
        public int Modified { get; set; }
        public int Erased { get; set; }
        /// <summary>At most <see cref="JobChanges.MostHandles"/>, for the chat.</summary>
        public string[] ErasedHandles { get; set; } = new string[0];
        /// <summary>Every erased handle, whichever drawing it was in: how many there are to ask about.</summary>
        public string[] AllErasedHandles { get; set; } = new string[0];
        /// <summary>Every erased object with the drawing it was in, for putting them back (#358).</summary>
        public ErasedObject[] AllErased { get; set; } = new ErasedObject[0];
        /// <summary>At most <see cref="JobChanges.MostShown"/>, for the palette (D-68).</summary>
        public string[] AddedHandles { get; set; } = new string[0];
        /// <summary>At most <see cref="JobChanges.MostShown"/>, for the palette (D-68).</summary>
        public string[] ModifiedHandles { get; set; } = new string[0];
        /// <summary>The changed and the erased ones by type and command (D-162); each kind adds up to its count.</summary>
        public CountedRow[] Objects { get; set; } = new CountedRow[0];
    }

    public sealed class EraseRequest
    {
        public string Job { get; set; } = "";
        public string Summary { get; set; } = "";
        public string[] Handles { get; set; } = new string[0];
        /// <summary>The same objects with their drawings: only this may bring them back (#358).</summary>
        public ErasedObject[] Erased { get; set; } = new ErasedObject[0];
        /// <summary>
        /// The job replaced objects (join, explode, a circle trimmed or broken into
        /// an arc) and the server holds its UNDO mark (D-136): ask "Keep the change
        /// or undo the whole change", and bring nothing back here. The server undoes
        /// the whole job on any answer but a clear keep.
        /// </summary>
        public bool Whole { get; set; }
    }

    public sealed class EraseAnswer
    {
        /// <summary>keep_erased | restored | undo_whole (only for a <see cref="EraseRequest.Whole"/> question)</summary>
        public string Answer { get; set; } = "restored";
        public int Restored { get; set; }
        public string Message { get; set; } = "";
    }
}
