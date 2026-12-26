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

        // What "undo Heron's last change" must know (D-54, D-184): did anything happen in the drawing that is
        // not that chat's own work? Every happening gets the next number. Kept per drawing, "" for one that
        // could not be told: the newest change that is no job's, the newest look (a zoom, a save), and the
        // newest watched job of each chat. A chat's place is where the number stood when its last job that
        // did something began: whatever is newer is not its own.
        private long _happened;
        private long _changedLast; // a change or a job, in whichever drawing
        private readonly Dictionary<string, long> _changedIn = new Dictionary<string, long>();
        private readonly Dictionary<string, long> _lookedIn = new Dictionary<string, long>();
        private readonly Dictionary<Place, long> _jobs = new Dictionary<Place, long>();
        private readonly Dictionary<Place, long> _seen = new Dictionary<Place, long>();

        // The watched job now running, or the last one.
        private Place _place;
        private long _began;
        private bool _before;
        private bool _lookedBefore;
        private bool _inDoubt; // it began over somebody's work or a look: its chat's place has not moved yet
        private bool _undoes;
        private bool _touched; // a layer, a style, a setting or a command: nothing the count names
        private long _countedAtBegin;
        private string? _looking; // the read or view job now running
        private bool _reading; // it is a read job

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

        /// <summary>
        /// Is a command that starts now taken for Heron's own? Any while a job that changes runs, and any of a
        /// view job. No read job types one (tests/test_writes_are_told.py): the most it makes AutoCAD run is a
        /// regen or a plot for a preview. So a freeze or a UCS that starts during a long read is the modeller's.
        /// </summary>
        /// <param name="command">As AutoCAD names it.</param>
        public bool IsHerons(string? command)
        {
            lock (_gate) return _job != null || _looking != null && (!_reading || DrawingWork.OnlyLooks(command));
        }

        /// <param name="job">The job's name.</param>
        /// <param name="risk">Its level: a read or view job counts nothing.</param>
        /// <param name="conversation">The chat it is of.</param>
        /// <param name="drawing">The drawing in front, by its number; "" when it cannot be told.</param>
        /// <param name="tool">The tool: one that undoes is told apart.</param>
        public void Begin(string job, Risk risk, string conversation = "", string drawing = "", string tool = "")
        {
            lock (_gate)
            {
                Settle(null); // an earlier job that lost its end
                if (!Watches(risk))
                {
                    // A read or view job counts nothing and leaves the last count readable.
                    _job = null;
                    _looking = job;
                    _reading = risk == Risk.Read;
                    return;
                }
                _looking = null;
                _added.Clear();
                _madeRecords.Clear();
                _modified.Clear();
                _changedThenErased.Clear();
                _erased.Clear();
                _erasedNotes.Clear();
                _job = job;
                _last = _job;
                _undoes = tool == ActivityLog.UndoTool;
                _touched = false;
                _countedAtBegin = _counted;
                _place = new Place(conversation, drawing);
                // A chat with no place here: its last work, if any, was in another drawing, or in this one
                // before it was closed and opened again. Then all that ever happened counts.
                _before = _seen.TryGetValue(_place, out var seen)
                    ? Newest(_changedIn, drawing) > seen || AnothersJob(_place) > seen
                    : _changedLast != 0;
                _lookedBefore = Newest(_lookedIn, drawing) > seen;
                _began = _changedLast = _jobs[_place] = ++_happened;
                // Over somebody's work, the place moves only once the job did something (Settle): a refused
                // "undo that" moved it, and the next one took the modeller's work (#416).
                _inDoubt = _before || _lookedBefore;
                if (!_inDoubt) _seen[_place] = _began;
            }
        }

        /// <summary>Stops counting; what was counted stays readable until the next job begins.</summary>
        /// <param name="job">The job's name.</param>
        /// <param name="end">What the server said of it; null when its end was lost.</param>
        public void End(string job, JobEnd? end = null)
        {
            lock (_gate)
            {
                if (_looking == job) _looking = null;
                if (_job != job) return;
                Settle(end);
                _job = null;
            }
        }

        /// <summary>The running job is over: whose was what happened meanwhile, and does its chat's place move?</summary>
        private void Settle(JobEnd? end)
        {
            if (_job == null) return;
            var counted = _counted != _countedAtBegin;
            // It wrote nothing, so what was counted in its time is somebody else's work.
            if (end?.Wrote == false && counted) Changed(_place.Drawing);
            if (!_inDoubt) return;
            _inDoubt = false;
            var takenBack = end != null && (end.Outcome == ActivityLog.DryRun || end.Outcome == "discarded");
            // An older server does not say whether it wrote. Its undo refuses when the place is in doubt.
            var did = end?.Wrote ?? (!_undoes && (counted || _touched || end?.Marked == true));
            if (did && !takenBack) _seen[_place] = _began;
        }

        /// <summary>Something changed while no watched job ran. Cheap: called for every such event.</summary>
        public void Outside(string drawing = "")
        {
            lock (_gate) Changed(drawing);
        }

        private void Changed(string drawing) => _changedIn[drawing] = _changedLast = ++_happened;

        /// <summary>
        /// A layer, a style, a layout or a setting changed. In a counted job it says that the job did
        /// something. During a view job it is that job's own: a tool that sets a view types commands. At any
        /// other time it is the modeller's work (#397), also during a read: no read job changes one of these.
        /// </summary>
        public void RecordChanged(string drawing = "")
        {
            lock (_gate)
            {
                if (_job != null) _touched = true;
                else if (_looking == null || _reading) Changed(drawing);
            }
        }

        /// <summary>
        /// A command or an AutoLISP call came to its end, however it ended. One of the modeller's may have
        /// changed what gives no other sign (a UCS, a page setup, a draw order), so it counts as his work, or as a look
        /// (<see cref="DrawingWork.OnlyLooks"/>); also when it ends during a Heron job.
        /// </summary>
        /// <param name="command">As AutoCAD names it.</param>
        /// <param name="herons">It started while a Heron job ran.</param>
        /// <param name="drawing">The drawing it ran in.</param>
        public void CommandOver(string command, bool herons, string drawing = "")
        {
            lock (_gate)
            {
                var looks = DrawingWork.OnlyLooks(command);
                if (herons) _touched |= _job != null && !looks && !DrawingWork.IsUndo(command);
                else if (looks) _lookedIn[drawing] = ++_happened;
                else Changed(drawing);
            }
        }

        /// <summary>The newest number in this drawing, or in one that could not be told.</summary>
        private static long Newest(Dictionary<string, long> numbers, string drawing)
        {
            long newest = 0;
            foreach (var pair in numbers)
                if (pair.Value > newest && (drawing.Length == 0 || pair.Key.Length == 0 || pair.Key == drawing)) newest = pair.Value;
            return newest;
        }

        private long AnothersJob(Place place)
        {
            long newest = 0;
            foreach (var pair in _jobs)
                if (pair.Value > newest && pair.Key.Chat != place.Chat
                    && (place.Drawing.Length == 0 || pair.Key.Drawing.Length == 0 || pair.Key.Drawing == place.Drawing)) newest = pair.Value;
            return newest;
        }

        /// <summary>
        /// For the job now running: did anything change between its chat's last job
        /// before it that did something and its own begin, by the modeller or by a job
        /// of another chat? Null when it is not the job being counted.
        /// </summary>
        public bool? ChangedBefore(string job)
        {
            lock (_gate) return _last != null && _last == job ? _before : (bool?)null;
        }

        /// <summary>The same for a zoom, a save or another command that changes nothing: a step in AutoCAD's undo list all the same.</summary>
        public bool? LookedBefore(string job)
        {
            lock (_gate) return _last != null && _last == job ? _lookedBefore : (bool?)null;
        }

        /// <summary>
        /// For the palette's Undo (D-68): did anything change outside Heron's
        /// jobs since this job, the last one counted, began? Null when another
        /// job was counted since, or this one is still running.
        /// </summary>
        public bool? ChangedSince(string job)
        {
            lock (_gate) return _last != null && _last == job && _job == null ? Newest(_changedIn, _place.Drawing) > _began : (bool?)null;
        }

        /// <summary>The same for a zoom, a save or another command that changes nothing.</summary>
        public bool? LookedSince(string job)
        {
            lock (_gate) return _last != null && _last == job && _job == null ? Newest(_lookedIn, _place.Drawing) > _began : (bool?)null;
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

        /// <summary>A chat in a drawing.</summary>
        private readonly struct Place : IEquatable<Place>
        {
            public Place(string chat, string drawing)
            {
                Chat = chat ?? "";
                Drawing = drawing ?? "";
            }

            public string Chat { get; }
            public string Drawing { get; }

            public bool Equals(Place other) => Chat == other.Chat && Drawing == other.Drawing;
            public override bool Equals(object? obj) => obj is Place other && Equals(other);
            public override int GetHashCode() => (Chat + "\n" + Drawing).GetHashCode();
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
