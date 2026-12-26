using System;
using System.Runtime.CompilerServices;
using Autodesk.AutoCAD.ApplicationServices;
using Heron.AutoCAD.Bridge;
using AcApp = Autodesk.AutoCAD.ApplicationServices.Application;

namespace Heron.AutoCAD.Addin
{
    /// <summary>
    /// Follows AutoCAD's command and LISP events in every open drawing, so the
    /// pipe thread can say which command the active drawing is in when a
    /// request has to wait (CommandTracker). It also tells the change count when a
    /// command of the modeller is over: some of what a command changes gives no other
    /// sign (#397). Hooked on the main thread.
    /// </summary>
    internal static class CommandWatch
    {
        private const string Lisp = "AutoLISP";
        private static readonly ConditionalWeakTable<Document, CommandTracker> Trackers = new ConditionalWeakTable<Document, CommandTracker>();
        private static volatile CommandTracker? _active;
        private static bool _hooked;

        /// <summary>The command the active drawing is in, or null. Safe from any thread.</summary>
        public static string? Current => _active?.Current;

        /// <summary>Every command the active drawing is in, outermost first (CommandTracker.Path); "" for none.</summary>
        public static string Path => _active?.Path ?? "";

        /// <summary>
        /// The active drawing is in a command that changes nothing in it (DrawingWork). CMDACTIVE is asked too:
        /// after an end that was missed, the modeller's own work would pass for that command's.
        /// </summary>
        public static bool OnlyLooks =>
            _active?.OnlyLooks == true && Convert.ToInt32(AcApp.GetSystemVariable("CMDACTIVE"), System.Globalization.CultureInfo.InvariantCulture) != 0;

        public static void Hook()
        {
            if (_hooked) return;
            var manager = AcApp.DocumentManager;
            foreach (Document doc in manager) Attach(doc);
            manager.DocumentCreated += OnCreated;
            manager.DocumentBecameCurrent += OnBecameCurrent;
            var active = manager.MdiActiveDocument;
            _active = active == null ? null : Trackers.GetValue(active, _ => new CommandTracker());
            _hooked = true;
        }

        public static void Unhook()
        {
            if (!_hooked) return;
            var manager = AcApp.DocumentManager;
            manager.DocumentCreated -= OnCreated;
            manager.DocumentBecameCurrent -= OnBecameCurrent;
            foreach (Document doc in manager) Detach(doc);
            _active = null;
            _hooked = false;
        }

        private static void OnCreated(object? sender, DocumentCollectionEventArgs e)
        {
            if (e.Document != null) Attach(e.Document);
        }

        private static void OnBecameCurrent(object? sender, DocumentCollectionEventArgs e)
        {
            _active = e.Document == null ? null : Trackers.GetValue(e.Document, _ => new CommandTracker());
        }

        private static void Attach(Document doc)
        {
            Trackers.GetValue(doc, _ => new CommandTracker());
            doc.CommandWillStart += OnStarted;
            doc.CommandEnded += OnEnded;
            doc.CommandCancelled += OnEnded;
            doc.CommandFailed += OnEnded;
            doc.LispWillStart += OnLispStarted;
            doc.LispEnded += OnLispEnded;
            doc.LispCancelled += OnLispEnded;
        }

        private static void Detach(Document doc)
        {
            try
            {
                doc.CommandWillStart -= OnStarted;
                doc.CommandEnded -= OnEnded;
                doc.CommandCancelled -= OnEnded;
                doc.CommandFailed -= OnEnded;
                doc.LispWillStart -= OnLispStarted;
                doc.LispEnded -= OnLispEnded;
                doc.LispCancelled -= OnLispEnded;
            }
            catch (System.Exception ex)
            {
                HeronLog.Error("Stop following commands", ex);
            }
        }

        private static CommandTracker? Of(object? sender) =>
            sender is Document doc ? Trackers.GetValue(doc, _ => new CommandTracker()) : null;

        private static void OnStarted(object? sender, CommandEventArgs e) => Of(sender)?.Started(e.GlobalCommandName, AcadJobHost.Counter.HeronAtWork);

        private static void OnEnded(object? sender, CommandEventArgs e) => Over(sender, e.GlobalCommandName);

        private static void OnLispStarted(object? sender, LispWillStartEventArgs e) => Of(sender)?.Started(Lisp, AcadJobHost.Counter.HeronAtWork);

        private static void OnLispEnded(object? sender, EventArgs e) => Over(sender, Lisp);

        /// <summary>Ended, cancelled or failed: Esc in the middle of a command leaves what it had done.</summary>
        private static void Over(object? sender, string command)
        {
            var herons = Of(sender)?.Ended(command) ?? false;
            try
            {
                AcadJobHost.Counter.CommandOver(command, herons, sender is Document doc ? ChangeWatch.IdOf(doc) : "");
            }
            catch (System.Exception)
            {
                AcadJobHost.Counter.CommandOver(command, herons); // a drawing that is closing cannot say which it is
            }
        }
    }
}
