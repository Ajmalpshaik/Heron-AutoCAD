using System.Runtime.CompilerServices;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.DatabaseServices;
using Heron.AutoCAD.Bridge;
using AcApp = Autodesk.AutoCAD.ApplicationServices.Application;

namespace Heron.AutoCAD.Addin
{
    /// <summary>
    /// Feeds AutoCAD's own database events to the job's change count
    /// (JobChanges, D-50): what was really appended, modified and erased,
    /// whoever did it inside the job. Hooked once per drawing on the main
    /// thread; each handler returns at once when no job is counted.
    ///
    /// The changed and erased ones are named too (D-162): their type, and the
    /// command AutoCAD was in. AutoCAD does not say who asked for a change, and an
    /// ERASE a job sent looks like one the modeller typed, so the name is only
    /// ever words in the answer. It never leaves an object out of the count.
    /// </summary>
    internal static class ChangeWatch
    {
        private static readonly ConditionalWeakTable<Database, object> Hooked = new ConditionalWeakTable<Database, object>();
        private static bool _hooked;

        /// <summary>Which open drawing is which, for the count and for bringing objects back (#358, D-177).</summary>
        public static OpenDrawings Drawings { get; } = new OpenDrawings();

        // AutoCAD's own work while it puts another tab on screen (D-125): the sheets'
        // viewports turned off and on, the paper-space viewport erased and made again.
        // Only viewports are left out then: any other object is still counted, so a lost
        // "CTAB changed" can never hide a real erase of the modeller's work.
        private static readonly TabSwitchWindow TabSwitch = new TabSwitchWindow();

        public static void Hook()
        {
            if (_hooked) return;
            var manager = AcApp.DocumentManager;
            foreach (Document doc in manager) Attach(doc.Database);
            manager.DocumentCreated += OnCreated;
            manager.DocumentToBeDestroyed += OnToBeDestroyed;
            AcApp.SystemVariableChanging += OnVariableWillChange;
            AcApp.SystemVariableChanged += OnVariableChanged;
            _hooked = true;
        }

        public static void Unhook()
        {
            if (!_hooked) return;
            var manager = AcApp.DocumentManager;
            manager.DocumentCreated -= OnCreated;
            manager.DocumentToBeDestroyed -= OnToBeDestroyed;
            AcApp.SystemVariableChanging -= OnVariableWillChange;
            AcApp.SystemVariableChanged -= OnVariableChanged;
            foreach (Document doc in manager) Detach(doc.Database);
            _hooked = false;
        }

        private static void OnCreated(object? sender, DocumentCollectionEventArgs e)
        {
            if (e.Document == null) return;
            // First: the address may be that of a drawing closed before.
            Drawings.Opened(Address(e.Document.Database));
            Attach(e.Document.Database);
        }

        private static void OnToBeDestroyed(object? sender, DocumentCollectionEventArgs e)
        {
            try
            {
                if (e.Document != null) Drawings.Closed(Address(e.Document.Database), e.Document.Name);
            }
            catch (System.Exception ex)
            {
                HeronLog.Error("Drawing closed", ex);
            }
        }

        private static long Address(Database db) => db.UnmanagedObject.ToInt64();

        /// <summary>This drawing's number, the one its erased objects were counted under.</summary>
        public static string IdOf(Document doc) => Drawings.At(Address(doc.Database));

        private static void OnVariableWillChange(object? sender, Autodesk.AutoCAD.ApplicationServices.SystemVariableChangingEventArgs e)
        {
            try
            {
                TabSwitch.WillChange(e.Name);
            }
            catch (System.Exception)
            {
            }
        }

        private static void OnVariableChanged(object? sender, Autodesk.AutoCAD.ApplicationServices.SystemVariableChangedEventArgs e)
        {
            try
            {
                TabSwitch.Changed(e.Name);
            }
            catch (System.Exception)
            {
            }
        }

        private static void Attach(Database db)
        {
            if (Hooked.TryGetValue(db, out _)) return;
            Hooked.Add(db, new object());
            db.ObjectAppended += OnAppended;
            db.ObjectModified += OnModified;
            db.ObjectErased += OnErased;
        }

        private static void Detach(Database db)
        {
            try
            {
                db.ObjectAppended -= OnAppended;
                db.ObjectModified -= OnModified;
                db.ObjectErased -= OnErased;
                Hooked.Remove(db);
            }
            catch (System.Exception ex)
            {
                HeronLog.Error("Stop counting changes", ex);
            }
        }

        // Entities are the work; a layer, block or style erased (a purge) is
        // work too. Dictionaries, sort tables and the like change on their own.
        private static bool Counts(DBObject obj) => obj is Entity;

        private static bool CountsErased(DBObject obj) => obj is Entity || obj is SymbolTableRecord;

        /// <summary>
        /// Which open drawing the object is in. Two drawings use the same handles, and
        /// without this an object made in one hid the erase of its namesake in another.
        /// </summary>
        private static string DrawingOf(object? sender, DBObject obj)
        {
            try
            {
                var db = sender as Database ?? obj.Database;
                return db == null ? "" : Drawings.At(Address(db));
            }
            catch (System.Exception)
            {
                return ""; // counted all the same, but never brought back into a guessed drawing
            }
        }

        /// <summary>What it is, in a modeller's words, and the command AutoCAD is in now.</summary>
        private static CountedNote NoteOf(DBObject obj)
        {
            var kind = obj.GetRXClass();
            return new CountedNote(ObjectKinds.Word(kind.DxfName, kind.Name), CommandWatch.Path);
        }

        /// <summary>An entity changed with no Heron change job running: the modeller's own work.</summary>
        private static void Outside(DBObject obj)
        {
            try
            {
                if (obj is Entity) AcadJobHost.Counter.Outside();
            }
            catch (System.Exception)
            {
            }
        }

        private static void OnAppended(object? sender, ObjectEventArgs e)
        {
            if (TabSwitch.Open && e.DBObject is Viewport) return; // AutoCAD's own, switching tabs (D-125)
            if (!AcadJobHost.Counter.Counting)
            {
                Outside(e.DBObject);
                return;
            }
            try
            {
                if (Counts(e.DBObject)) AcadJobHost.Counter.Appended(e.DBObject.Handle.ToString(), DrawingOf(sender, e.DBObject));
                // A table record made in the job (an xref attached, its layers) is not
                // "added", but its erase in the same job must not be an erase either (#218).
                else if (e.DBObject is SymbolTableRecord) AcadJobHost.Counter.RecordMade(e.DBObject.Handle.ToString(), DrawingOf(sender, e.DBObject));
            }
            catch (System.Exception)
            {
                // An object that cannot say its handle is not counted; the job goes on.
            }
        }

        private static void OnModified(object? sender, ObjectEventArgs e)
        {
            if (TabSwitch.Open && e.DBObject is Viewport) return; // AutoCAD's own, switching tabs (D-125)
            if (!AcadJobHost.Counter.Counting)
            {
                Outside(e.DBObject);
                return;
            }
            try
            {
                if (Counts(e.DBObject)) AcadJobHost.Counter.Modified(e.DBObject.Handle.ToString(), DrawingOf(sender, e.DBObject), () => NoteOf(e.DBObject));
            }
            catch (System.Exception)
            {
            }
        }

        private static void OnErased(object? sender, ObjectErasedEventArgs e)
        {
            if (TabSwitch.Open && e.DBObject is Viewport) return; // AutoCAD's own, switching tabs (D-125)
            if (!AcadJobHost.Counter.Counting)
            {
                Outside(e.DBObject);
                return;
            }
            try
            {
                if (CountsErased(e.DBObject)) AcadJobHost.Counter.Erased(e.DBObject.Handle.ToString(), e.Erased, DrawingOf(sender, e.DBObject), () => NoteOf(e.DBObject));
            }
            catch (System.Exception)
            {
            }
        }
    }
}
