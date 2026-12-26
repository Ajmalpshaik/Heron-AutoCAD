using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Text;
using System.Threading;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// The add-in's log: one file a day, which every AutoCAD on this PC writes in (D-177).
    ///
    /// Windows lets one of them at a time open it for writing. A line that met another
    /// AutoCAD's used to be dropped without a word. Now it waits a moment, and if the file
    /// is still in use (open in a program that locks it) the line is kept and written with
    /// the next one. Logging never throws, and never keeps AutoCAD waiting for long.
    /// </summary>
    public sealed class LogFile
    {
        /// <summary>The longest one line waits for the file. Another AutoCAD has it for far less than that.</summary>
        public static readonly TimeSpan Patience = TimeSpan.FromMilliseconds(100);

        /// <summary>Most lines kept while the file is in use; then the oldest go, and the log says how many.</summary>
        public const int MostKept = 1000;

        private readonly object _gate = new object();
        private readonly Func<string> _path;
        private readonly int _process;
        private readonly Queue<string> _kept = new Queue<string>();
        private int _dropped;

        /// <param name="path">The file for a line written now: it changes at midnight UTC.</param>
        /// <param name="process">This AutoCAD's process number, as Bridge Status shows it.</param>
        public LogFile(Func<string> path, int process)
        {
            _path = path;
            _process = process;
        }

        /// <summary>
        /// "09:15:01.123 [12345:1] begin ...": the time, the AutoCAD's process number and its thread,
        /// the message to the end. A line of 1.10.0 or older has the thread alone in the brackets.
        /// </summary>
        public static string Line(DateTime utc, int process, int thread, string message) =>
            utc.ToString("HH:mm:ss.fff", CultureInfo.InvariantCulture) + " [" + process.ToString(CultureInfo.InvariantCulture) + ":"
            + thread.ToString(CultureInfo.InvariantCulture) + "] " + message;

        public void Write(string message)
        {
            try
            {
                var line = Line(DateTime.UtcNow, _process, Thread.CurrentThread.ManagedThreadId, message);
                lock (_gate)
                {
                    // Still in use from the last time: one try only, or every line would wait.
                    var wait = _kept.Count > 0 ? TimeSpan.Zero : Patience;
                    _kept.Enqueue(line);
                    if (_kept.Count > MostKept)
                    {
                        _kept.Dequeue();
                        _dropped++;
                    }
                    if (!Append(wait)) return;
                    _kept.Clear();
                    _dropped = 0;
                }
            }
            catch (Exception)
            {
            }
        }

        private bool Append(TimeSpan wait)
        {
            var text = new StringBuilder();
            if (_dropped > 0) text.AppendLine(Line(DateTime.UtcNow, _process, 0, _dropped + " older line(s) lost: this file was in use"));
            foreach (var line in _kept) text.AppendLine(line);
            var bytes = new UTF8Encoding(false).GetBytes(text.ToString());
            var path = _path();
            var clock = Stopwatch.StartNew();
            while (true)
            {
                try
                {
                    var folder = Path.GetDirectoryName(path);
                    if (!string.IsNullOrEmpty(folder)) Directory.CreateDirectory(folder);
                    // Readers may read on; no second writer, an older plug-in's included, gets in between.
                    using (var file = new FileStream(path, FileMode.Append, FileAccess.Write, FileShare.Read))
                        file.Write(bytes, 0, bytes.Length);
                    return true;
                }
                catch (IOException)
                {
                    if (clock.Elapsed >= wait) return false;
                }
                catch (UnauthorizedAccessException)
                {
                    return false;
                }
                Thread.Sleep(2);
            }
        }
    }
}
