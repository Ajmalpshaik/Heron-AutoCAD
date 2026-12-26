using System;
using System.IO.Pipes;
using System.Runtime.InteropServices;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// A Windows process, by its number and the moment it was created. Windows
    /// gives a number out again once its process is gone, so the number alone
    /// never says which process it is (D-164, D-165).
    /// </summary>
    public sealed class ChatProcess
    {
        private const uint QueryLimitedInformation = 0x1000;
        private const uint StillActive = 259;
        private const int InvalidParameter = 87; // OpenProcess: no process has this number

        public ChatProcess(int id, long created)
        {
            Id = id;
            Created = created;
        }

        public int Id { get; }

        /// <summary>When it was created: Windows' own number (a FILETIME), the same for as long as it lives.</summary>
        public long Created { get; }

        public bool Same(ChatProcess other) => Id == other.Id && Created == other.Created;

        /// <summary>
        /// The process at the other end of a connected pipe, as Windows says it:
        /// a chat cannot claim to be another, and no server has to send it, so it
        /// works with every version. Null when Windows does not say.
        /// </summary>
        public static ChatProcess? AtOtherEnd(NamedPipeServerStream pipe)
        {
            try
            {
                return GetNamedPipeClientProcessId(pipe.SafePipeHandle, out var id) ? Of((int)id) : null;
            }
            catch (Exception)
            {
                return null;
            }
        }

        /// <summary>The process that has this number now, or null when it cannot be looked at.</summary>
        public static ChatProcess? Of(int id)
        {
            try
            {
                var handle = OpenProcess(QueryLimitedInformation, false, (uint)id);
                if (handle == IntPtr.Zero) return null;
                try
                {
                    return GetProcessTimes(handle, out var created, out _, out _, out _) ? new ChatProcess(id, created) : null;
                }
                finally
                {
                    CloseHandle(handle);
                }
            }
            catch (Exception)
            {
                return null;
            }
        }

        /// <summary>
        /// Is it gone? True when no process has its number, it has ended, or the
        /// number now belongs to a process created at another moment. Null when
        /// Windows will not say: never taken as gone.
        /// </summary>
        public static bool? Gone(ChatProcess process)
        {
            try
            {
                var handle = OpenProcess(QueryLimitedInformation, false, (uint)process.Id);
                if (handle == IntPtr.Zero) return Marshal.GetLastWin32Error() == InvalidParameter ? true : (bool?)null;
                try
                {
                    if (GetExitCodeProcess(handle, out var code) && code != StillActive) return true;
                    if (!GetProcessTimes(handle, out var created, out _, out _, out _)) return null;
                    return created != process.Created;
                }
                finally
                {
                    CloseHandle(handle);
                }
            }
            catch (Exception)
            {
                return null;
            }
        }

        [DllImport("kernel32.dll", SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool GetNamedPipeClientProcessId(SafeHandle pipe, out uint clientProcessId);

        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern IntPtr OpenProcess(uint access, [MarshalAs(UnmanagedType.Bool)] bool inherit, uint processId);

        [DllImport("kernel32.dll", SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool GetExitCodeProcess(IntPtr process, out uint exitCode);

        [DllImport("kernel32.dll", SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool GetProcessTimes(IntPtr process, out long created, out long exited, out long kernel, out long user);

        [DllImport("kernel32.dll")]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool CloseHandle(IntPtr handle);
    }
}
