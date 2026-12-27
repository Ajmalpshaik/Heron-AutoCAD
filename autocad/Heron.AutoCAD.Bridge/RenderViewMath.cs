using System;
using System.Collections.Generic;
using System.Linq;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// A camera view's lens (D-86). AutoCAD's lens length is in millimetres on a
    /// 35 mm camera (LENSLENGTH, 50 mm by default), measured over the picture's
    /// diagonal of 42 mm: seen in the views its own CAMERA command saves (D-198).
    /// Heron sizes the saved view that way at the target, so the lens and the
    /// view's size agree on any shape of screen. Pure, so it is tested offline.
    /// </summary>
    public static class CameraLens
    {
        public const double Shortest = 10.0;
        public const double Longest = 600.0;

        /// <summary>The frame of a 35 mm camera from corner to corner, in millimetres, as AutoCAD takes it.</summary>
        public const double FrameDiagonal = 42.0;

        /// <summary>Null when the lens can be used, else why not.</summary>
        public static string? Check(double lens) =>
            double.IsNaN(lens) || double.IsInfinity(lens) || lens < Shortest || lens > Longest
                ? "The lens must be " + Shortest.ToString("0") + "-" + Longest.ToString("0") + " mm (24 mm is a wide room shot, 50 mm a normal eye)."
                : null;

        /// <summary>The field of view across a picture of this shape, from its left edge to its right, in degrees.</summary>
        public static double FieldOfViewDegrees(double lens, double aspect)
        {
            Field(1.0, lens, aspect, out var width, out _);
            return 2.0 * Math.Atan(width / 2.0) * 180.0 / Math.PI;
        }

        /// <summary>The width and height the view sees at the target, this far from the eye.</summary>
        public static void Field(double distance, double lens, double aspect, out double width, out double height)
        {
            var shape = Aspect(aspect);
            height = distance * FrameDiagonal / lens / Math.Sqrt(1.0 + shape * shape);
            width = height * shape;
        }

        /// <summary>A usable width-to-height ratio; 4:3 when the one given is not.</summary>
        public static double Aspect(double aspect) =>
            double.IsNaN(aspect) || double.IsInfinity(aspect) || aspect < 0.2 || aspect > 5.0 ? 4.0 / 3.0 : aspect;
    }

    /// <summary>
    /// The sun's date and time (D-86). AutoCAD keeps them on the active
    /// viewport's sun as a date and a clock time at the site; only the parts the
    /// chat gave change. Pure, so it is tested offline.
    /// </summary>
    public static class SunClock
    {
        public const int FirstYear = 1900;
        public const int LastYear = 2200;

        /// <summary>Null and the new date and time, or why not. Year, month and day come together; so do hour and minute.</summary>
        public static string? Compose(DateTime current, int? year, int? month, int? day, int? hour, int? minute, out DateTime result)
        {
            result = current;
            var dated = year.HasValue || month.HasValue || day.HasValue;
            var timed = hour.HasValue || minute.HasValue;
            if (dated && !(year.HasValue && month.HasValue && day.HasValue)) return "A date needs its year, month and day.";
            if (timed && !(hour.HasValue && minute.HasValue)) return "A time needs its hour and minute.";

            var y = year ?? current.Year;
            var mo = month ?? current.Month;
            var d = day ?? current.Day;
            var h = hour ?? current.Hour;
            var mi = minute ?? current.Minute;
            var s = timed ? 0 : current.Second;
            if (y < FirstYear || y > LastYear) return "The year must be " + FirstYear + "-" + LastYear + ".";
            if (mo < 1 || mo > 12) return "The month must be 1-12.";
            if (d < 1 || d > DateTime.DaysInMonth(y, mo)) return y + "-" + mo.ToString("00") + " has no day " + d + ".";
            if (h < 0 || h > 23) return "The hour must be 0-23.";
            if (mi < 0 || mi > 59) return "The minute must be 0-59.";
            result = new DateTime(y, mo, d, h, mi, s, DateTimeKind.Unspecified);
            return null;
        }
    }

    /// <summary>A light the drawing has, as the chat names it.</summary>
    public readonly struct LightTag
    {
        public LightTag(string handle, string name)
        {
            Handle = handle ?? "";
            Name = name ?? "";
        }

        public string Handle { get; }
        public string Name { get; }
    }

    /// <summary>What a light is, as far as changing it goes (D-169).</summary>
    public readonly struct LightKind
    {
        public LightKind(string label, string kind, string unit, string block)
        {
            Label = label ?? "";
            Kind = kind ?? "";
            Unit = unit ?? "";
            Block = block ?? "";
        }

        public string Label { get; }

        /// <summary>point, spot, web or distant.</summary>
        public string Kind { get; }

        /// <summary>cd, lm or lux: what its brightness is given in now.</summary>
        public string Unit { get; }

        /// <summary>The block definition it is in; empty in model space.</summary>
        public string Block { get; }

        /// <summary>It shines at a point: a spot or a web light.</summary>
        public bool Aimed => Kind == "spot" || Kind == "web";
    }

    /// <summary>
    /// What an existing light cannot be given (#325, D-169), said before anything
    /// is written. Pure, so it is tested offline.
    /// </summary>
    public static class LightChange
    {
        /// <summary>Null when every light can take the change, else why not.</summary>
        /// <param name="unit">The unit asked for, or empty to keep each light's own.</param>
        public static string? Check(IReadOnlyList<LightKind> lights, bool position, bool target, bool direction, string unit)
        {
            if (position && lights.Count > 1)
                return "A new place is for one light, and " + lights.Count + " were named. Change them one at a time.";
            foreach (var light in lights)
            {
                var who = "'" + light.Label + "'";
                var distant = light.Kind == "distant";
                if (light.Block.Length > 0 && (position || target || direction))
                    return who + " is inside the block '" + light.Block + "', where a place or an aim is the block's own and turns with every insert. "
                        + "Move or aim it in the Block Editor; its brightness, colour and shadows can be changed here.";
                if (light.Kind == "point" && (target || direction))
                    return who + " is a point light: it shines all round and has no aim.";
                if (distant && target && !position)
                    return who + " is a distant light: it has a direction, not a place, so a target alone does not aim it. Give direction, or position and target together.";
                if (distant && position && !target)
                    return who + " is a distant light: it has no place, only a direction. Give direction instead of position.";
                if (distant && unit.Length > 0 && unit != "lux")
                    return who + " is a distant light, which is set in lux, not " + unit + ".";
                if (!distant && unit == "lux" && light.Unit != "lux")
                    return who + " is a " + light.Kind + " light, which is set in lm (lumens) or cd (candela), not lux.";
            }
            return null;
        }
    }

    /// <summary>
    /// The point a distant light is aimed at. A drawing file keeps a light's place
    /// and its target (DXF groups 10 and 11), and no direction, so a distant light
    /// that is given a direction alone is saved with its old aim. Pure, so it is
    /// tested offline.
    /// </summary>
    public static class LightAim
    {
        /// <summary>The target straight ahead of a light at <paramref name="place"/>, as far away as its target was.</summary>
        /// <param name="way">The way the light travels; any length but nothing.</param>
        /// <param name="was">How far the target was; 1 when it sat on the light.</param>
        public static double[] Target(double[] place, double[] way, double was)
        {
            var length = Math.Sqrt(way[0] * way[0] + way[1] * way[1] + way[2] * way[2]);
            if (!(length > 0) || double.IsInfinity(length)) throw new ArgumentException("The light points nowhere.", nameof(way));
            var reach = was > 1e-9 && !double.IsInfinity(was) ? was : 1.0;
            return new[]
            {
                place[0] + way[0] / length * reach,
                place[1] + way[1] / length * reach,
                place[2] + way[2] / length * reach,
            };
        }

        /// <summary>
        /// The way a distant light's rays travel, one long: from its place to its target, or null when nothing says it (D-205).
        /// Those two are what a drawing keeps and what AutoCAD's undo brings back. The Direction property is neither:
        /// after one Ctrl+Z it still read the undone way, and a copy of the light read AutoCAD's default.
        /// </summary>
        /// <param name="held">What Direction reads: only for a light whose target sits on it.</param>
        public static double[]? Way(double[] place, double[] target, double[]? held) =>
            Unit(new[] { target[0] - place[0], target[1] - place[1], target[2] - place[2] }) ?? (held == null ? null : Unit(held));

        private static double[]? Unit(double[] way)
        {
            var length = Math.Sqrt(way[0] * way[0] + way[1] * way[1] + way[2] * way[2]);
            if (!(length > 1e-9) || double.IsInfinity(length)) return null;
            return new[] { way[0] / length, way[1] / length, way[2] / length };
        }
    }

    /// <summary>
    /// Which lights the chat means (D-87): a word is the light with that handle,
    /// else every light of that name (a light inside a block definition repeats
    /// in each block, so a name can mean several). Pure, so it is tested offline.
    /// </summary>
    public static class LightPick
    {
        /// <summary>How many names a refusal lists.</summary>
        public const int Listed = 20;

        /// <summary>Null and the indexes picked (each once, in the drawing's order), or why not.</summary>
        public static string? Resolve(IReadOnlyList<LightTag> lights, IEnumerable<string> asked, out List<int> picked)
        {
            picked = new List<int>();
            var chosen = new HashSet<int>();
            var unknown = new List<string>();
            foreach (var raw in asked ?? Enumerable.Empty<string>())
            {
                var word = (raw ?? "").Trim();
                if (word.Length == 0) continue;
                var byHandle = Find(lights, l => string.Equals(l.Handle, word, StringComparison.OrdinalIgnoreCase));
                var found = byHandle.Count > 0 ? byHandle : Find(lights, l => string.Equals(l.Name, word, StringComparison.OrdinalIgnoreCase));
                if (found.Count == 0) unknown.Add(word);
                foreach (var index in found) chosen.Add(index);
            }
            if (unknown.Count > 0)
            {
                picked.Clear();
                return "No light called " + string.Join(", ", unknown.Select(u => "'" + u + "'")) + ". " + Available(lights);
            }
            picked.AddRange(chosen.OrderBy(i => i));
            return null;
        }

        /// <summary>What the drawing does have, for a refusal.</summary>
        public static string Available(IReadOnlyList<LightTag> lights)
        {
            if (lights.Count == 0) return "This drawing has no lights.";
            var names = lights.Select(l => l.Name.Length > 0 ? l.Name : l.Handle)
                .Distinct(StringComparer.OrdinalIgnoreCase).ToList();
            var shown = string.Join(", ", names.Take(Listed));
            return "The lights are: " + shown + (names.Count > Listed ? " and " + (names.Count - Listed) + " more" : "")
                + ". autocad_list_lights gives each one's handle.";
        }

        private static List<int> Find(IReadOnlyList<LightTag> lights, Func<LightTag, bool> match)
        {
            var found = new List<int>();
            for (var i = 0; i < lights.Count; i++)
                if (match(lights[i])) found.Add(i);
            return found;
        }
    }
}
