using System;
using System.Diagnostics;
using System.IO;
using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Addin
{
    /// <summary>
    /// The add-in's own log, one file per day under
    /// %LOCALAPPDATA%\Heron\autocad\logs, for every AutoCAD on this PC: each line
    /// says whose it is (<see cref="LogFile"/>, D-177). Logging never throws.
    /// </summary>
    internal static class HeronLog
    {
        private static readonly LogFile Log = new LogFile(() => TodayPath, ThisProcess());

        public static string Folder => Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Heron", "autocad", "logs");

        public static string TodayPath => Path.Combine(Folder, "addin-" + DateTime.UtcNow.ToString("yyyyMMdd") + ".log");

        public static void Write(string message) => Log.Write(message);

        public static void Error(string what, Exception ex) => Write(what + ": " + ex);

        private static int ThisProcess()
        {
            using (var me = Process.GetCurrentProcess()) return me.Id;
        }
    }
}
