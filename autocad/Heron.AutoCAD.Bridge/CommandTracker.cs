using System;
using System.Collections.Generic;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// Which command a drawing is in, from AutoCAD's own command events, so a
    /// request AutoCAD never got to can say why ("it is still in the HATCH
    /// command") instead of guessing. A transparent command ('ZOOM inside
    /// LINE) stacks on top of the one it interrupts. Written on AutoCAD's main
    /// thread, read from the pipe thread; pure, so it is tested offline.
    /// Idea: docs/11-adn-repos-study.md, item 9.
    /// </summary>
    public sealed class CommandTracker
    {
        // More than this open at once means an end was missed; start again.
        private const int Deepest = 16;
        private const string Lisp = "AUTOLISP"; // as the add-in names an AutoLISP call
        private readonly object _gate = new object();
        private readonly List<string> _open = new List<string>();
        private readonly List<bool> _herons = new List<bool>(); // beside _open: it started while a Heron job ran

        /// <param name="command">As AutoCAD names it.</param>
        /// <param name="herons">A Heron job runs now, so the command is taken for the job's own.</param>
        public void Started(string? command, bool herons = false)
        {
            var name = Clean(command);
            if (name.Length == 0) return;
            lock (_gate)
            {
                if (_open.Count >= Deepest) Forget(0);
                _open.Add(name);
                _herons.Add(herons);
            }
        }

        /// <summary>
        /// Ended, cancelled or failed: the latest one of that name is closed, and any opened after it.
        /// True when it started while a Heron job ran; false too when nobody saw it start.
        /// </summary>
        public bool Ended(string? command)
        {
            var name = Clean(command);
            lock (_gate)
            {
                var at = _open.FindLastIndex(open => string.Equals(open, name, StringComparison.OrdinalIgnoreCase));
                if (at < 0 && name.Length == 0) at = _open.Count - 1;
                if (at < 0) return false;
                var herons = _herons[at];
                Forget(at);
                return herons;
            }
        }

        /// <summary>
        /// AutoCAD waits for the user in no command, so whatever is open here is over and nobody said so: it kept
        /// a lost job and its save guard for ever. What was forgotten, innermost first, each with whether it was
        /// a Heron job's. Nothing while AutoLISP runs: a routine that waits for a point need not show in CMDACTIVE.
        /// </summary>
        public IReadOnlyList<KeyValuePair<string, bool>> NoneRuns()
        {
            var over = new List<KeyValuePair<string, bool>>();
            lock (_gate)
            {
                if (_open.Contains(Lisp)) return over;
                for (var i = _open.Count - 1; i >= 0; i--) over.Add(new KeyValuePair<string, bool>(_open[i], _herons[i]));
                Forget(0);
            }
            return over;
        }

        private void Forget(int from)
        {
            _open.RemoveRange(from, _open.Count - from);
            _herons.RemoveRange(from, _herons.Count - from);
        }

        public void Clear()
        {
            lock (_gate) Forget(0);
        }

        /// <summary>The command running now (the innermost), or null when the drawing is waiting for the user.</summary>
        public string? Current
        {
            get
            {
                lock (_gate) return _open.Count == 0 ? null : _open[_open.Count - 1];
            }
        }

        /// <summary>
        /// Something runs, and all of it changes nothing in the drawing (<see cref="DrawingWork.OnlyLooks"/>).
        /// AutoCAD touches objects then all the same: a zoom inside a viewport, a hidden object.
        /// </summary>
        public bool OnlyLooks
        {
            get
            {
                lock (_gate) return _open.Count > 0 && _open.TrueForAll(DrawingWork.OnlyLooks);
            }
        }

        /// <summary>Everything running now, outermost first: "ERASE", "AUTOLISP > ERASE". Empty when in no command (D-162).</summary>
        public string Path
        {
            get
            {
                lock (_gate) return string.Join(" > ", _open);
            }
        }

        private static string Clean(string? command) => (command ?? "").Trim().TrimStart('_', '.', '\'', '-').ToUpperInvariant();
    }
}
