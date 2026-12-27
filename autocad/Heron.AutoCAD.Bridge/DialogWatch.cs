using System;
using System.Collections.Generic;
using System.Linq;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>A button on a box AutoCAD showed, as the add-in read it.</summary>
    public sealed class DialogButton
    {
        /// <summary>Its control id; 0 on every button of a Windows task dialog.</summary>
        public int Id { get; set; }
        /// <summary>The button's own window: what a button without an id is pressed by (D-206).</summary>
        public long Handle { get; set; }
        public string Text { get; set; } = "";
        public bool Enabled { get; set; } = true;
    }

    /// <summary>The window in front of AutoCAD at one look, as the add-in read it (no Win32 here).</summary>
    public sealed class DialogSeen
    {
        public long Handle { get; set; }
        public string Title { get; set; } = "";
        public string ClassName { get; set; } = "";
        /// <summary>Is AutoCAD's own main window disabled? That is what makes a box modal.</summary>
        public bool OwnerDisabled { get; set; }
        /// <summary>Can the box itself take input? A box with another box on top of it cannot.</summary>
        public bool Enabled { get; set; } = true;
        /// <summary>A window that never takes focus (Heron's own banner, a tooltip).</summary>
        public bool NoActivate { get; set; }
        /// <summary>Has it a title bar? A tooltip or a drop-down list has none.</summary>
        public bool TitleBar { get; set; }
        public DialogButton[] Buttons { get; set; } = new DialogButton[0];
    }

    /// <summary>How a box is closed. Never Yes, and OK only where it is the one way out (<see cref="Only"/>), unless the job named that button for that box (#101).</summary>
    public enum DialogPress
    {
        /// <summary>Its Cancel button.</summary>
        Cancel,
        /// <summary>Its No button (a Yes / No box has no Cancel).</summary>
        No,
        /// <summary>No Cancel or No: what Esc does (for a standard box) or its ✕ (for any other).</summary>
        Escape,
        /// <summary>The OK or Close of a message that has no other button and that Esc left open: nothing is asked there (D-206).</summary>
        Only,
        /// <summary>The one button an Admin job named for a box with exactly this title (#101).</summary>
        Named,
    }

    /// <summary>What the add-in is to press, on which box.</summary>
    public sealed class DialogPlan
    {
        public long Handle { get; set; }
        public string Title { get; set; } = "";
        public DialogPress Press { get; set; }
        /// <summary>The button's control id; 0 for Escape, and for a button that has none.</summary>
        public int ButtonId { get; set; }
        /// <summary>The button's own window, 0 for Escape: the press goes there when it has no control id.</summary>
        public long ButtonHandle { get; set; }
        /// <summary>A standard Windows box (#32770): Esc is sent as its Cancel command, not as ✕.</summary>
        public bool StandardBox { get; set; }
        /// <summary>For <see cref="DialogPress.Named"/> and <see cref="DialogPress.Only"/>: the button's text, as the box shows it.</summary>
        public string ButtonText { get; set; } = "";
    }

    /// <summary>One box Heron answered during a job, for the chat.</summary>
    public sealed class DialogNote
    {
        public string Title { get; set; } = "";
        /// <summary>Cancel | No | Esc | OK or Close (a message with only that) | none (too many boxes: left alone).</summary>
        public string Pressed { get; set; } = "";
        /// <summary>True: gone after the press. False: still open. Null: not known yet.</summary>
        public bool? Closed { get; set; }
        /// <summary>The job named this button for this box (#101); every other press is Heron's default.</summary>
        public bool Asked { get; set; }
    }

    /// <summary>
    /// The dialog watch (D-66). While a Heron job runs, a box AutoCAD opens
    /// (a file dialog, "Save changes?", an error message) would stall every
    /// later call until the modeller pressed Esc. The add-in looks four times
    /// a second at the window in front of AutoCAD; this class decides whether
    /// it is a box Heron may close and what to press. Pure, so it is tested
    /// offline; the add-in only reads windows and posts the press.
    ///
    /// Rules: only while a job runs; never a window that was open when the
    /// job began (the modeller's own); never a Heron window; only a modal box
    /// (AutoCAD's main window disabled) that can take input, and only after
    /// it has stood for <see cref="Settle"/> so its buttons exist. Cancel,
    /// else No, else Esc - never Yes. One press per box; after
    /// <see cref="MostPresses"/> boxes in one job Heron stops answering them.
    ///
    /// A message whose only button is OK or Close asks nothing, and a Windows task
    /// dialog of that kind takes neither Esc nor its cross. When Esc left such a box
    /// open for <see cref="GiveUp"/>, that one button is pressed, once (D-206).
    ///
    /// One exception (#101): an Admin job may name one button for one box it
    /// expects (<see cref="Expect"/>). That button is pressed only on a box
    /// whose title is exactly the one named, only once, only while that job
    /// runs; every other box is still cancelled.
    /// </summary>
    public sealed class DialogWatch
    {
        public static readonly TimeSpan Settle = TimeSpan.FromMilliseconds(400);
        public static readonly TimeSpan GiveUp = TimeSpan.FromSeconds(2);
        public const int MostPresses = 5;
        /// <summary>A job nothing was heard of for this long stops counting: its end never came, as in the Activity log.</summary>
        public static readonly TimeSpan MostJob = TimeSpan.FromMinutes(20);
        public const int IdCancel = 2;
        public const int IdNo = 7;

        private readonly object _gate = new object();
        private readonly Dictionary<string, List<DialogNote>> _notes = new Dictionary<string, List<DialogNote>>();
        private readonly HashSet<long> _before = new HashSet<long>();
        private readonly Dictionary<long, Pressed> _pressed = new Dictionary<long, Pressed>();
        private readonly Dictionary<string, Expected> _expected = new Dictionary<string, Expected>();
        private readonly Dictionary<string, DateTime> _heard = new Dictionary<string, DateTime>(); // the begin included
        private long _seen;
        private DateTime _seenSince;
        private int _paused;
        private int _presses;
        private bool _stoppedAnswering;

        /// <summary>True while a job runs: the add-in looks only then.</summary>
        public bool Watching
        {
            get { lock (_gate) return _notes.Count > 0; }
        }

        /// <summary>
        /// A job began. <paramref name="openNow"/> is every window AutoCAD had
        /// open at that moment: none of them is ever touched.
        /// </summary>
        public void Begin(string job, IEnumerable<long> openNow, DateTime? at = null)
        {
            lock (_gate)
            {
                // One job runs at a time in an AutoCAD (one chat holds it, its calls run one after
                // another), so a job still listed here is one whose end never came: a server
                // stopped mid-job. Its box answer must not outlive it into this job.
                foreach (var earlier in _notes.Keys.Where(k => k != (job ?? "")).ToList()) Forget(earlier);
                if (_notes.Count == 0)
                {
                    _before.Clear();
                    _pressed.Clear();
                    _seen = 0;
                    _presses = 0;
                    _stoppedAnswering = false;
                }
                foreach (var handle in openNow ?? Enumerable.Empty<long>()) _before.Add(handle);
                _notes[job ?? ""] = new List<DialogNote>();
                _heard[job ?? ""] = at ?? DateTime.UtcNow;
            }
        }

        /// <summary>The job goes on: a long one keeps its watch, and its notes, to its real end (S21b, D-184).</summary>
        public void GoesOn(string job, DateTime? at = null)
        {
            lock (_gate)
                if (_heard.ContainsKey(job ?? "")) _heard[job ?? ""] = at ?? DateTime.UtcNow;
        }

        public void End(string job)
        {
            lock (_gate) Forget(job ?? "");
        }

        /// <summary>A job is over: its notes, its named answer and its start go. Under the lock.</summary>
        private void Forget(string job)
        {
            _notes.Remove(job);
            _expected.Remove(job);
            _heard.Remove(job);
            if (_notes.Count == 0)
            {
                _before.Clear();
                _pressed.Clear();
                _seen = 0;
            }
        }

        /// <summary>
        /// The running job expects one box (#101): press <paramref name="button"/>
        /// on a box whose title is exactly <paramref name="title"/>, once. False
        /// for a job that is not running, a blank title or button, or a second
        /// expectation in the same job (one answer per job). Whether the job may
        /// ask at all (Admin only) is decided by the protocol, not here.
        /// </summary>
        public bool Expect(string job, string title, string button)
        {
            var wanted = (title ?? "").Trim();
            var word = Word(button);
            lock (_gate)
            {
                if (!_notes.ContainsKey(job ?? "") || wanted.Length == 0 || word.Length == 0) return false;
                if (_expected.ContainsKey(job ?? "")) return false;
                _expected[job ?? ""] = new Expected(wanted, word);
                return true;
            }
        }

        /// <summary>Heron's own question is up (Keep or Discard, the erase question): hands off.</summary>
        public void Pause()
        {
            lock (_gate) _paused++;
        }

        public void Resume()
        {
            lock (_gate)
            {
                if (_paused > 0) _paused--;
                _seen = 0;
            }
        }

        /// <summary>The boxes answered during this job so far. Empty for an unknown job.</summary>
        public IReadOnlyList<DialogNote> Notes(string job)
        {
            lock (_gate)
            {
                return _notes.TryGetValue(job ?? "", out var list)
                    ? list.Select(n => new DialogNote { Title = n.Title, Pressed = n.Pressed, Closed = n.Closed, Asked = n.Asked }).ToList()
                    : new List<DialogNote>();
            }
        }

        /// <summary>
        /// The titles of the boxes closed without a yes in the job running now (#334): a
        /// job that writes a file must not call it whole then. Empty when there were none.
        /// </summary>
        public IReadOnlyList<string> Refused()
        {
            lock (_gate) return _notes.Values.SelectMany(list => list).Where(n => !n.Asked).Select(n => n.Title).Distinct().ToList();
        }

        /// <summary>
        /// One look. <paramref name="front"/> is the window in front of AutoCAD
        /// (null when there is none); <paramref name="isOpen"/> says whether a
        /// window still exists. Returns what to press now, or null. The caller
        /// must press it: the note is already written.
        /// </summary>
        public DialogPlan? Look(DialogSeen? front, Func<long, bool> isOpen, DateTime now)
        {
            lock (_gate)
            {
                Resolve(isOpen, now);
                foreach (var lost in _heard.Where(b => now - b.Value > MostJob).Select(b => b.Key).ToList()) Forget(lost);
                if (_notes.Count == 0 || _paused > 0 || front == null || !Counts(front))
                {
                    _seen = 0;
                    return null;
                }
                if (_pressed.TryGetValue(front.Handle, out var before)) return Again(front, before, now); // one press per box
                if (_seen != front.Handle)
                {
                    _seen = front.Handle;
                    _seenSince = now;
                    return null;
                }
                if (now - _seenSince < Settle) return null;
                _seen = 0;

                if (_presses >= MostPresses)
                {
                    if (!_stoppedAnswering)
                    {
                        _stoppedAnswering = true;
                        Note(new DialogNote { Title = Clean(front.Title), Pressed = "none", Closed = false });
                    }
                    _pressed[front.Handle] = new Pressed(now, null);
                    return null;
                }

                var plan = Answer(front) ?? Choose(front);
                var asked = plan.Press == DialogPress.Named;
                var note = new DialogNote { Title = Clean(front.Title), Pressed = asked ? plan.ButtonText : Name(plan.Press), Asked = asked };
                Note(note);
                _pressed[front.Handle] = new Pressed(now, note, plan.Press == DialogPress.Escape);
                _presses++;
                return plan;
            }
        }

        /// <summary>A box that was pressed and still stands: only a message that Esc did not close gets one more press.</summary>
        private DialogPlan? Again(DialogSeen front, Pressed before, DateTime now)
        {
            if (!before.MayPressOnly || before.Note == null || before.Note.Closed != false) return null;
            var only = OnlyButton(front);
            if (only == null) return null;
            var text = (only.Text ?? "").Replace("&", "").Trim();
            before.Note.Pressed = text;
            before.Note.Closed = null;
            _pressed[front.Handle] = new Pressed(now, before.Note, false);
            return new DialogPlan
            {
                Handle = front.Handle, Title = Clean(front.Title), Press = DialogPress.Only, ButtonId = only.Id, ButtonHandle = only.Handle,
                StandardBox = Standard(front), ButtonText = text,
            };
        }

        /// <summary>The OK or Close of a box that has no other button of any kind, not even a tick box; else null.</summary>
        private static DialogButton? OnlyButton(DialogSeen box)
        {
            var buttons = (box.Buttons ?? new DialogButton[0]).Where(b => b != null).ToList();
            if (buttons.Count != 1 || !buttons[0].Enabled) return null;
            var word = Word(buttons[0].Text);
            return word == "ok" || word == "close" ? buttons[0] : null;
        }

        /// <summary>
        /// Which window is the box to look at: the one Windows calls the last active, when that is
        /// a box Heron may close, else the first such box among AutoCAD's other windows, front one
        /// first (D-203). Windows can name AutoCAD's own window while a box still stands and holds
        /// everything up. A box found this way must be a standard one or have a title bar.
        /// </summary>
        public DialogSeen? Pick(DialogSeen? active, IEnumerable<DialogSeen> others)
        {
            if (active != null && Counts(active)) return active;
            return (others ?? Enumerable.Empty<DialogSeen>()).FirstOrDefault(w => w != null && (Standard(w) || w.TitleBar) && Counts(w));
        }

        private static bool Standard(DialogSeen box) => string.Equals(box.ClassName, "#32770", StringComparison.Ordinal);

        /// <summary>Is this window a box Heron may close? (Not yet: has it stood long enough.)</summary>
        public bool Counts(DialogSeen front)
        {
            lock (_gate)
            {
                if (front.Handle == 0 || !front.OwnerDisabled || !front.Enabled || front.NoActivate) return false;
                if (_before.Contains(front.Handle)) return false;
                return !IsHeronWindow(front.Title);
            }
        }

        /// <summary>Heron's own windows: "Heron - Keep this change?", the banner "Heron AI".</summary>
        public static bool IsHeronWindow(string? title)
        {
            var text = (title ?? "").Trim();
            return text.StartsWith("Heron - ", StringComparison.Ordinal) || text.StartsWith("Heron AI", StringComparison.Ordinal);
        }

        /// <summary>Cancel, else No, else Esc. A Yes or OK button is never chosen here.</summary>
        public static DialogPlan Choose(DialogSeen box)
        {
            var standard = Standard(box);
            var buttons = (box.Buttons ?? new DialogButton[0]).Where(b => b != null && b.Enabled).ToList();
            var cancel = buttons.FirstOrDefault(b => b.Id == IdCancel || Word(b.Text) == "cancel");
            if (cancel != null)
                return new DialogPlan { Handle = box.Handle, Title = Clean(box.Title), Press = DialogPress.Cancel, ButtonId = cancel.Id, ButtonHandle = cancel.Handle, StandardBox = standard };
            var no = buttons.FirstOrDefault(b => b.Id == IdNo || Word(b.Text) == "no");
            if (no != null)
                return new DialogPlan { Handle = box.Handle, Title = Clean(box.Title), Press = DialogPress.No, ButtonId = no.Id, ButtonHandle = no.Handle, StandardBox = standard };
            return new DialogPlan { Handle = box.Handle, Title = Clean(box.Title), Press = DialogPress.Escape, ButtonId = 0, StandardBox = standard };
        }

        public static string Name(DialogPress press) =>
            press == DialogPress.Only ? "its only button" : press == DialogPress.Cancel ? "Cancel" : press == DialogPress.No ? "No" : press == DialogPress.Named ? "the named button" : "Esc";

        /// <summary>What the log and the chat call this press: the button's own text for a named or an only one.</summary>
        public static string Label(DialogPlan plan) => plan.Press == DialogPress.Named || plan.Press == DialogPress.Only ? plan.ButtonText : Name(plan.Press);

        /// <summary>
        /// A job's named answer for this box, or null: the title must be exactly
        /// the one named, the button must be on the box and enabled, and each
        /// expectation is used once.
        /// </summary>
        private DialogPlan? Answer(DialogSeen box)
        {
            var title = (box.Title ?? "").Trim();
            foreach (var expected in _expected.Values)
            {
                if (expected.Used || !string.Equals(expected.Title, title, StringComparison.Ordinal)) continue;
                var button = (box.Buttons ?? new DialogButton[0]).FirstOrDefault(b => b != null && b.Enabled && Word(b.Text) == expected.Button);
                if (button == null) return null; // not the box it expected after all: Heron's default
                expected.Used = true;
                return new DialogPlan
                {
                    Handle = box.Handle, Title = Clean(box.Title), Press = DialogPress.Named, ButtonId = button.Id, ButtonHandle = button.Handle,
                    StandardBox = Standard(box),
                    ButtonText = (button.Text ?? "").Replace("&", "").Trim(),
                };
            }
            return null;
        }

        private void Resolve(Func<long, bool> isOpen, DateTime now)
        {
            foreach (var pair in _pressed)
            {
                var note = pair.Value.Note;
                if (note == null || note.Closed.HasValue) continue;
                bool open;
                try
                {
                    open = isOpen(pair.Key);
                }
                catch (Exception)
                {
                    open = true;
                }
                if (!open) note.Closed = true;
                else if (now - pair.Value.At >= GiveUp) note.Closed = false;
            }
        }

        private void Note(DialogNote note)
        {
            // A box stalls everything, so every running job hears of it.
            foreach (var list in _notes.Values) list.Add(note);
        }

        private static string Word(string? text) =>
            (text ?? "").Replace("&", "").Trim().TrimEnd('.').Trim().ToLowerInvariant();

        private static string Clean(string? title)
        {
            var text = (title ?? "").Trim();
            if (text.Length == 0) return "a box with no title";
            return text.Length > 120 ? text.Substring(0, 120) : text;
        }

        private sealed class Expected
        {
            public Expected(string title, string button)
            {
                Title = title;
                Button = button;
            }

            public string Title { get; }
            public string Button { get; }
            public bool Used { get; set; }
        }

        private sealed class Pressed
        {
            public Pressed(DateTime at, DialogNote? note, bool mayPressOnly = false)
            {
                At = at;
                Note = note;
                MayPressOnly = mayPressOnly;
            }

            public DateTime At { get; }
            public DialogNote? Note { get; }
            /// <summary>It was Esc, so a message's only button may still be pressed, once.</summary>
            public bool MayPressOnly { get; }
        }
    }
}
