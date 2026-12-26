using System;
using System.Collections.Generic;
using System.Linq;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>One erased object: a handle means nothing without its drawing, every drawing uses the same ones.</summary>
    public sealed class ErasedObject
    {
        public ErasedObject(string drawing, string handle)
        {
            Drawing = drawing;
            Handle = handle;
        }

        /// <summary>The open drawing it was in, from <see cref="OpenDrawings"/>; "" when AutoCAD did not say.</summary>
        public string Drawing { get; }
        public string Handle { get; }
    }

    /// <summary>
    /// A number for every drawing AutoCAD opens, never given twice (#358, D-177).
    /// A name does not tell two drawings apart (two unsaved ones, one file name in
    /// two folders, a Save As in between), and AutoCAD can give the address of a
    /// closed drawing to the next one opened. The add-in says when one opens and closes.
    /// </summary>
    public sealed class OpenDrawings
    {
        /// <summary>Names of closed drawings kept, for the sentence that says one is closed.</summary>
        public const int MostClosed = 50;

        private readonly object _gate = new object();
        private readonly Dictionary<long, string> _open = new Dictionary<long, string>();
        private readonly Dictionary<string, string> _closed = new Dictionary<string, string>();
        private readonly Queue<string> _oldest = new Queue<string>();
        private int _last;
        private long? _front;

        /// <summary>In place of a number, for a drawing that is closing and cannot say which it is. No open one ever has it.</summary>
        public const string Closing = "closing";

        /// <summary>
        /// The number of the drawing in front; "" when there is none. Kept by its address: whether AutoCAD says
        /// first that a drawing came to the front or that it was opened, the number is the one it has now.
        /// </summary>
        public string Front
        {
            get { lock (_gate) return _front == null ? "" : Number(_front.Value); }
        }

        /// <param name="address">Null when there is no drawing in front, or which one cannot be told.</param>
        public void ComesToFront(long? address)
        {
            lock (_gate) _front = address;
        }

        /// <summary>A drawing opened at this address: whatever was there before is another drawing.</summary>
        public string Opened(long address)
        {
            lock (_gate) return _open[address] = Next();
        }

        /// <summary>The drawing at this address now. One nobody said had opened gets its number here.</summary>
        public string At(long address)
        {
            lock (_gate) return Number(address);
        }

        public void Closed(long address, string name)
        {
            lock (_gate)
            {
                if (_front == address) _front = null;
                if (!_open.TryGetValue(address, out var id)) return;
                _open.Remove(address);
                _closed[id] = name;
                _oldest.Enqueue(id);
                if (_oldest.Count > MostClosed) _closed.Remove(_oldest.Dequeue());
            }
        }

        /// <summary>The name a closed drawing had, or "" when it is not known.</summary>
        public string ClosedName(string id)
        {
            lock (_gate) return _closed.TryGetValue(id, out var name) ? name : "";
        }

        private string Number(long address) => _open.TryGetValue(address, out var id) ? id : _open[address] = Next();

        private string Next() => "d" + ++_last;
    }

    /// <summary>What became of one drawing's erased objects.</summary>
    public sealed class DrawingBack
    {
        /// <summary>The drawing's name now.</summary>
        public string Name { get; set; } = "";
        public int Back { get; set; }
        /// <summary>How many did not come back, by reason.</summary>
        public Dictionary<string, int> Left { get; } = new Dictionary<string, int>();

        public void Leave(string reason, int count = 1) =>
            Left[reason] = (Left.TryGetValue(reason, out var before) ? before : 0) + count;
    }

    /// <summary>
    /// "Bring them back" (D-50): each object in the drawing it was erased from, and
    /// nothing else (#358, D-177). The add-in un-erases; which handles go to which
    /// drawing, the count and the words are here, tested offline.
    /// </summary>
    public sealed class BringBack
    {
        public const string DrawingClosed = "that drawing is closed now";
        public const string DrawingUnknown = "AutoCAD did not say which drawing they were in";
        public const string Gone = "they are no longer in that drawing";
        public const string OwnerErased = "the block or layout they were in is still erased";

        public static string Refused(string why) => "AutoCAD refused it: " + why;

        private readonly List<DrawingBack> _drawings = new List<DrawingBack>();

        public int Asked { get; private set; }
        public int Back => _drawings.Sum(d => d.Back);
        public IReadOnlyList<DrawingBack> Drawings => _drawings;

        /// <param name="erased">What the job erased, whole.</param>
        /// <param name="restore">
        /// Bring these handles back in this drawing (its number from <see cref="OpenDrawings"/>).
        /// Null: that drawing is not open any more. It may throw: the other drawings still get theirs.
        /// </param>
        /// <param name="nameOf">The name of a drawing that is closed or could not be changed, or "".</param>
        /// <param name="problem">Told what a drawing threw, for the log.</param>
        public static BringBack Run(IReadOnlyList<ErasedObject> erased, Func<string, string[], DrawingBack?> restore,
            Func<string, string>? nameOf = null, Action<string, Exception>? problem = null)
        {
            var all = new BringBack { Asked = erased.Count };
            foreach (var group in erased.GroupBy(o => o.Drawing))
            {
                var handles = group.Select(o => o.Handle).ToArray();
                all._drawings.Add(One(group.Key, handles, restore, nameOf, problem));
            }
            return all;
        }

        private static DrawingBack One(string drawing, string[] handles, Func<string, string[], DrawingBack?> restore,
            Func<string, string>? nameOf, Action<string, Exception>? problem)
        {
            var none = new DrawingBack();
            if (drawing.Length == 0)
            {
                // Never guess the one in front: its own object with that handle would come back instead.
                none.Leave(DrawingUnknown, handles.Length);
                return none;
            }
            none.Name = nameOf?.Invoke(drawing) ?? "";
            try
            {
                var done = restore(drawing, handles);
                if (done != null) return done;
                none.Leave(DrawingClosed, handles.Length);
            }
            catch (Exception ex)
            {
                // One transaction per drawing: it threw, so nothing of this drawing came back.
                problem?.Invoke("Bring back " + handles.Length + " object(s)", ex);
                none.Leave(Refused(ex.Message), handles.Length);
            }
            return none;
        }

        /// <summary>What did not come back, where and why, for the chat and the command line; "" when all did.</summary>
        public string Message
        {
            get
            {
                var parts = new List<string>();
                foreach (var drawing in _drawings)
                    foreach (var left in drawing.Left)
                        parts.Add(left.Value + (drawing.Name.Length == 0 ? "" : " in " + Say(drawing.Name)) + " (" + left.Key + ")");
                if (parts.Count == 0) return "";
                return Back + " of " + Asked + " erased object(s) came back. Still erased: " + string.Join("; ", parts) + ".";
            }
        }

        /// <summary>The file name; the whole path when another drawing in this answer has the same file name.</summary>
        private string Say(string name)
        {
            var file = DrawingNames.Short(name);
            return _drawings.Count(d => string.Equals(DrawingNames.Short(d.Name), file, StringComparison.OrdinalIgnoreCase)) > 1 ? name : file;
        }
    }
}
