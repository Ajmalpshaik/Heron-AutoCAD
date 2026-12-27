using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Threading;
using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Addin
{
    /// <summary>
    /// Puts a Heron window whole on one screen, and Settings back where the
    /// modeller left it (D-170). The rules are Bridge/WindowPlace.cs; this reads
    /// the screens and moves the window. Everything is in Windows' own pixels,
    /// so screens with different scaling need no sums. Whatever fails, the
    /// window stays in the middle of its owner, where WPF put it.
    /// </summary>
    internal static class HeronWindowPlacer
    {
        /// <param name="owner">The window it belongs to: AutoCAD's, or Settings'.</param>
        /// <param name="file">Where its corner is remembered, or null for a window that always opens over its owner.</param>
        internal static void Attach(HeronWindowStyle.Shell shell, IntPtr owner, string? file = null)
        {
            var window = shell.Window;
            var saved = file == null ? null : WindowPlaceFile.Load(file);
            var opened = false;

            void Open() => Try("open", () =>
            {
                if (shell.Dragged) return;
                Fit(window, box => WindowPlace.Open(saved, Box(owner), box.Width, box.Height, Screens()));
                opened = true;
            });
            void Keep() => Try("keep on the screen", () =>
            {
                // Never while the modeller is moving it: the window would fight the mouse.
                if (!opened || shell.Dragging) return;
                Fit(window, box => WindowPlace.Best(box, Screens()) is PixelBox screen ? WindowPlace.Within(box, screen) : (PixelBox?)null);
            });

            // Loaded: laid out, nothing drawn yet. ContentRendered: once more, in
            // case AutoCAD placed the window itself while showing it.
            window.Loaded += (s, e) => Open();
            window.ContentRendered += (s, e) => Open();
            window.SizeChanged += (s, e) => Keep();
            window.DpiChanged += (s, e) => window.Dispatcher.BeginInvoke(DispatcherPriority.Loaded, new Action(Keep));
            void Remember() => Try("remember", () =>
            {
                // Only a place the modeller chose: never dragged, it follows AutoCAD.
                if (file == null || !shell.Dragged || !(Box(Handle(window)) is PixelBox box)) return;
                HeronLog.Write(WindowPlaceFile.Save(file, box.Left, box.Top)
                    ? "settings window place saved"
                    : "The Settings window's place could not be saved.");
            });
            // At once, so a crash with the window open does not lose it (D-191); and at the end, for Keep can move it.
            shell.Moved += Remember;
            window.Closing += (s, e) => Remember();
        }

        /// <summary>Moves the window, then again if it changed size on the way: another screen's scaling, or a height it had to give up.</summary>
        private static void Fit(Window window, Func<PixelBox, PixelBox?> place)
        {
            var handle = Handle(window);
            for (var turn = 0; turn < 3; turn++)
            {
                if (!(Box(handle) is PixelBox now) || !(place(now) is PixelBox wanted)) return;
                if (wanted.Left != now.Left || wanted.Top != now.Top)
                    SetWindowPos(handle, IntPtr.Zero, wanted.Left, wanted.Top, 0, 0, NoSize | NoZOrder | NoActivate);

                // No taller than the screen it is on; what does not fit scrolls.
                if (!(WindowPlace.Best(wanted, Screens()) is PixelBox screen)) return;
                var limit = Math.Floor(screen.Height / VisualTreeHelper.GetDpi(window).DpiScaleY);
                if (window.MaxHeight != limit)
                {
                    window.MaxHeight = limit;
                    window.UpdateLayout();
                }
                if (Box(handle) is PixelBox after && after.Width == now.Width && after.Height == now.Height) return;
            }
        }

        private static void Try(string what, Action action)
        {
            try { action(); }
            catch (Exception ex) { HeronLog.Error("Window place, " + what, ex); }
        }

        private static IntPtr Handle(Window window) => new WindowInteropHelper(window).Handle;

        private static PixelBox? Box(IntPtr window) =>
            window != IntPtr.Zero && GetWindowRect(window, out var r) ? r.Box : (PixelBox?)null;

        /// <summary>Every screen without its taskbar, the main one first.</summary>
        private static List<PixelBox> Screens()
        {
            var screens = new List<PixelBox>();
            bool Add(IntPtr monitor, IntPtr dc, ref Rect clip, IntPtr data)
            {
                var info = new MonitorInfo { Size = Marshal.SizeOf(typeof(MonitorInfo)) };
                if (!GetMonitorInfo(monitor, ref info)) return true;
                if ((info.Flags & PrimaryMonitor) != 0) screens.Insert(0, info.Work.Box);
                else screens.Add(info.Work.Box);
                return true;
            }
            EnumDisplayMonitors(IntPtr.Zero, IntPtr.Zero, Add, IntPtr.Zero);
            return screens;
        }

        private const uint NoSize = 0x0001, NoZOrder = 0x0004, NoActivate = 0x0010;
        private const uint PrimaryMonitor = 1;

        [StructLayout(LayoutKind.Sequential)]
        private struct Rect
        {
            public int Left, Top, Right, Bottom;
            public PixelBox Box => new PixelBox(Left, Top, Right - Left, Bottom - Top);
        }

        [StructLayout(LayoutKind.Sequential)]
        private struct MonitorInfo
        {
            public int Size;
            public Rect Monitor;
            public Rect Work;
            public uint Flags;
        }

        private delegate bool MonitorProc(IntPtr monitor, IntPtr dc, ref Rect clip, IntPtr data);

        [DllImport("user32.dll")]
        private static extern bool EnumDisplayMonitors(IntPtr dc, IntPtr clip, MonitorProc proc, IntPtr data);

        [DllImport("user32.dll", CharSet = CharSet.Unicode, EntryPoint = "GetMonitorInfoW")]
        private static extern bool GetMonitorInfo(IntPtr monitor, ref MonitorInfo info);

        [DllImport("user32.dll")]
        private static extern bool GetWindowRect(IntPtr window, out Rect rect);

        [DllImport("user32.dll")]
        private static extern bool SetWindowPos(IntPtr window, IntPtr after, int x, int y, int width, int height, uint flags);
    }
}
