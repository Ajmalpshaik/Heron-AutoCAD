using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Text.Json;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>A rectangle in Windows' own screen pixels. A screen left of the main one has negative numbers.</summary>
    public readonly struct PixelBox
    {
        public PixelBox(int left, int top, int width, int height)
        {
            Left = left;
            Top = top;
            Width = width;
            Height = height;
        }

        public int Left { get; }
        public int Top { get; }
        public int Width { get; }
        public int Height { get; }

        internal long Overlap(PixelBox other)
        {
            var wide = Math.Min((long)Left + Width, (long)other.Left + other.Width) - Math.Max(Left, other.Left);
            var high = Math.Min((long)Top + Height, (long)other.Top + other.Height) - Math.Max(Top, other.Top);
            return wide <= 0 || high <= 0 ? 0 : wide * high;
        }
    }

    /// <summary>
    /// Where a Heron window opens (D-170): where it was left, or the middle of
    /// AutoCAD, and always whole on one screen. The window is modal and has no
    /// Windows title bar, so one opened off the screen would leave AutoCAD
    /// looking frozen.
    /// </summary>
    public static class WindowPlace
    {
        /// <param name="saved">The corner it was left at, or null.</param>
        /// <param name="owner">The window it belongs to, or null.</param>
        /// <param name="screens">Each screen without its taskbar, the main one first.</param>
        /// <returns>The box to use, or null when no screen is known: then leave it to Windows.</returns>
        public static PixelBox? Open(PixelBox? saved, PixelBox? owner, int width, int height, IReadOnlyList<PixelBox> screens)
        {
            if (screens.Count == 0) return null;
            if (saved is PixelBox left)
            {
                var there = new PixelBox(left.Left, left.Top, width, height);
                // Nothing of it on any screen: that screen is gone, so start again over AutoCAD.
                if (Best(there, screens) is PixelBox screen) return Within(there, screen);
            }
            // A minimised AutoCAD is on no screen.
            var over = owner is PixelBox acad && Best(acad, screens) != null ? acad : screens[0];
            var middle = new PixelBox(over.Left + (over.Width - width) / 2, over.Top + (over.Height - height) / 2, width, height);
            return Within(middle, Best(middle, screens) ?? Best(over, screens) ?? screens[0]);
        }

        /// <summary>The screen most of the box is on, or null when it is on none.</summary>
        public static PixelBox? Best(PixelBox box, IReadOnlyList<PixelBox> screens)
        {
            PixelBox? best = null;
            long most = 0;
            foreach (var screen in screens)
            {
                var overlap = box.Overlap(screen);
                if (overlap <= most) continue;
                most = overlap;
                best = screen;
            }
            return best;
        }

        /// <summary>
        /// Moved the least that puts it whole on the screen. One too big keeps its
        /// top-left corner there, so its header can still be read and dragged.
        /// </summary>
        public static PixelBox Within(PixelBox box, PixelBox screen)
        {
            var left = Math.Max(Math.Min(box.Left, screen.Left + screen.Width - box.Width), screen.Left);
            var top = Math.Max(Math.Min(box.Top, screen.Top + screen.Height - box.Height), screen.Top);
            return new PixelBox(left, top, box.Width, box.Height);
        }
    }

    /// <summary>
    /// The one thing a Heron window remembers on disk (D-170): its corner, two
    /// numbers. It is its own small file, never the plug-in's settings file, and
    /// it can carry nothing else: no switch is written to it or read from it
    /// (D-59). Missing, damaged or edited, it only means "the middle of AutoCAD".
    /// </summary>
    public static class WindowPlaceFile
    {
        /// <summary>Far more than any desktop is wide; anything beyond is damage.</summary>
        private const int Limit = 100000;

        /// <summary>For this Windows user on this PC: another PC has other screens.</summary>
        public static string SettingsWindowPath => Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Heron", "autocad", "settings-window-place.json");

        /// <summary>The saved corner (with no size), or null. Never throws.</summary>
        public static PixelBox? Load(string path)
        {
            try
            {
                var file = new FileInfo(path);
                if (!file.Exists || file.Length > 4096) return null;
                using (var doc = JsonDocument.Parse(File.ReadAllText(path, Encoding.UTF8)))
                {
                    var root = doc.RootElement;
                    if (root.ValueKind != JsonValueKind.Object) return null;
                    if (!Number(root, "left", out var left) || !Number(root, "top", out var top)) return null;
                    return new PixelBox(left, top, 0, 0);
                }
            }
            catch (Exception) { return null; }
        }

        /// <summary>False when it could not be written; the next opening is then as before. Never throws.</summary>
        public static bool Save(string path, int left, int top)
        {
            try
            {
                if (!InRange(left) || !InRange(top)) return false;
                AtomicFile.Write(path, "{\"left\": " + left + ", \"top\": " + top + "}\n");
                return true;
            }
            catch (Exception) { return false; }
        }

        private static bool Number(JsonElement root, string name, out int value)
        {
            value = 0;
            return root.TryGetProperty(name, out var found) && found.ValueKind == JsonValueKind.Number
                && found.TryGetInt32(out value) && InRange(value);
        }

        private static bool InRange(int value) => value >= -Limit && value <= Limit;
    }
}
