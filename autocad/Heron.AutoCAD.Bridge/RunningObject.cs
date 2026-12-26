using System;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// This AutoCAD's line in Windows' list of running objects, under a name that
    /// holds its process number (D-164), as Visual Studio does for its own.
    ///
    /// Windows answers "give me the running AutoCAD" with the first one started
    /// and no other, and lists the rest only by their saved drawings. So a second
    /// AutoCAD with nothing but Drawing1.dwg open could not be reached at all.
    /// With this line the server asks for exactly the AutoCAD it means.
    ///
    /// Made on connect and taken off on disconnect, on AutoCAD's main thread.
    /// Windows drops the line itself when the process ends. No AutoCAD type
    /// here: the add-in hands its Automation object over.
    /// </summary>
    public sealed class RunningObject : IDisposable
    {
        // The list keeps its own hold on the object. Without it the line would go
        // dead as soon as the first chat to use it lets go.
        private const int KeepsAlive = 1;

        private readonly IRunningObjectTable _table;
        private int _line;

        private RunningObject(string name, IRunningObjectTable table, int line)
        {
            Name = name;
            _table = table;
            _line = line;
        }

        public string Name { get; }

        /// <summary>The name the server looks for. It writes the same words itself: core/connection.py.</summary>
        public static string NameFor(int processId) => "Heron.AutoCAD." + processId;

        /// <summary>Throws when Windows refuses: the caller logs it and connects all the same.</summary>
        public static RunningObject List(string name, object automation)
        {
            Marshal.ThrowExceptionForHR(GetRunningObjectTable(0, out var table));
            Marshal.ThrowExceptionForHR(CreateItemMoniker("!", name, out var moniker));
            return new RunningObject(name, table, table.Register(KeepsAlive, automation, moniker));
        }

        public void Dispose()
        {
            var line = _line;
            _line = 0;
            if (line != 0) _table.Revoke(line);
        }

        [DllImport("ole32.dll")]
        private static extern int GetRunningObjectTable(uint reserved, out IRunningObjectTable table);

        [DllImport("ole32.dll", CharSet = CharSet.Unicode)]
        private static extern int CreateItemMoniker(string delimiter, string item, out IMoniker moniker);
    }
}
