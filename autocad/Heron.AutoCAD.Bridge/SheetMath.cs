using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// The arithmetic behind a sheet the plug-in makes (Sheets in the add-in,
    /// #64, #65, D-90): which of a plotter's sheet sizes was meant, where a
    /// viewport's view centre is once the view is twisted, the name of a scale,
    /// and whether a clip outline is a shape at all. Pure, so it is tested
    /// offline; the add-in only hands the answers to AutoCAD.
    /// </summary>
    public static class SheetMath
    {
        // Media names look like "ISO_full_bleed_A3_(420.00_x_297.00_MM)".
        private static readonly Regex MediaName = new Regex(@"^(?<label>.*?) ?\((?<w>[\d.]+) x (?<h>[\d.]+) \w+\)$");
        private static readonly HashSet<string> Orientations = new HashSet<string> { "portrait", "landscape" };
        // Words in a sheet's name that make it another size than the size in it: "A3 Extra", "Super A3".
        private static readonly HashSet<string> OtherSize = new HashSet<string> { "extra", "super", "plus", "oversize", "envelope" };
        // Some Windows printer drivers name a sheet by its print schema keyword, with no dimensions:
        // "psk:ISOA3". Only the plain sheets, spelled as Microsoft's PageMediaSize page has them, and
        // only the whole name: "psk:ISOA3Extra" and "psk:ISOA3Rotated" are other sheets.
        private static readonly Regex SchemaName = new Regex(
            @"^psk:(?:iso(?<iso>[abc](?:[0-9]|10))|jis(?<jis>b(?:[0-9]|10))|northamerica(?<plain>letter|legal|tabloid)"
            + @"|northamericaarchitecture(?<arch>[a-e])sheet|northamerica(?<ansi>[cde])sheet)$", RegexOptions.CultureInvariant);

        private static string Normal(string name) => Regex.Replace(name ?? "", @"[\s_]+", " ").Trim().ToLowerInvariant();

        /// <summary>
        /// A plotter's canonical media name for a paper size, or null when it has none.
        /// Exact canonical or display names are used as given, also with an orientation word
        /// after them; a full name not offered word for word matches on its size words. Short names such as "A3",
        /// "ANSI D" or "A1 portrait" match on their size words: the landscape sheet unless
        /// "portrait" is asked for, and the full-bleed variant first, because it leaves
        /// no unprintable margin round a PDF. A sheet named by its print schema keyword
        /// ("psk:ISOA3") matches only when the whole name is that size. "A3" is never
        /// "A3 Extra" or "Super A3". The same rule as the server's _match_media.
        /// </summary>
        public static string? MatchMedia(IList<string> names, string wanted)
        {
            var request = Normal(wanted);
            var given = request.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
            // The exact name, with any orientation word put after it: the full name
            // "ISO_full_bleed_A1_(841.00_x_594.00_MM)" with create_layout's orientation
            // was refused on 2026-12-02 although the plotter offers it (D-157).
            var bare = string.Join(" ", given.Where(w => !Orientations.Contains(w)));
            foreach (var name in names)
            {
                var normal = Normal(name);
                if (normal == request || normal == bare) return name;
            }

            var words = new HashSet<string>(given);
            var portrait = words.Contains("portrait");
            words.ExceptWith(Orientations);
            var exact = MediaName.Match(bare);
            if (exact.Success)
            {
                // A full media name this plotter does not offer word for word: its size
                // words, the way round its own dimensions say unless an orientation was asked.
                words = new HashSet<string>(exact.Groups["label"].Value.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries));
                words.ExceptWith(new[] { "full", "bleed", "expand" }); // the variant is a preference, not the size
                if (!given.Contains("portrait") && !given.Contains("landscape")
                    && double.TryParse(exact.Groups["w"].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out var w)
                    && double.TryParse(exact.Groups["h"].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out var h))
                    portrait = h > w;
            }
            if (words.Count == 0) return null;

            string? best = null;
            (int wrongWay, int variant, int index) bestRank = (int.MaxValue, int.MaxValue, int.MaxValue);
            for (var index = 0; index < names.Count; index++)
            {
                var match = MediaName.Match(Normal(names[index]));
                if (!match.Success) continue;
                var label = match.Groups["label"].Value;
                var labelWords = new HashSet<string>(label.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries));
                if (!words.IsSubsetOf(labelWords)) continue;
                if (labelWords.Any(w => OtherSize.Contains(w) && !words.Contains(w))) continue;
                if (!double.TryParse(match.Groups["w"].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out var width)) continue;
                if (!double.TryParse(match.Groups["h"].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out var height)) continue;
                var wrongWay = width != height && (width < height) != portrait ? 1 : 0;
                var variant = label.Contains("full bleed") ? 0 : label.Contains("expand") ? 2 : 1;
                var rank = (wrongWay, variant, index);
                if (rank.CompareTo(bestRank) < 0)
                {
                    bestRank = rank;
                    best = names[index];
                }
            }
            return best ?? (exact.Success ? null : names.FirstOrDefault(name => IsSchemaSize(name, bare)));
        }

        /// <summary>The size a print schema media name stands for: "iso a3" for psk:ISOA3, "" for any other name.</summary>
        public static string SchemaSize(string? media)
        {
            var match = SchemaName.Match((media ?? "").Trim().ToLowerInvariant());
            if (!match.Success) return "";
            if (match.Groups["plain"].Success) return match.Groups["plain"].Value;
            var kind = new[] { "iso", "jis", "arch", "ansi" }.First(k => match.Groups[k].Success);
            return kind + " " + match.Groups[kind].Value;
        }

        /// <summary>
        /// Whether a print schema media name is the size asked for ("a3", "iso a3", "ansi d"), word
        /// for word. A bare "B4" is not matched: ISO and JIS each have one, of another size.
        /// </summary>
        private static bool IsSchemaSize(string media, string asked)
        {
            var size = SchemaSize(media);
            if (size.Length == 0) return false;
            if (size == asked || (size.StartsWith("iso a", StringComparison.Ordinal) && size == "iso " + asked)) return true;
            return (asked == "ansi a" && size == "letter") || (asked == "ansi b" && size == "tabloid");
        }

        /// <summary>The distinct sheet sizes on offer, e.g. "ISO A3", "ANSI B", for a refusal.</summary>
        public static List<string> MediaSizes(IEnumerable<string> names)
        {
            var sizes = new List<string>();
            foreach (var name in names)
            {
                var cut = name.IndexOf("_(", StringComparison.Ordinal);
                var label = (cut >= 0 ? name.Substring(0, cut) : name).Replace("_full_bleed", "").Replace("_expand", "").Replace("_", " ");
                if (!sizes.Contains(label)) sizes.Add(label);
            }
            return sizes;
        }

        /// <summary>
        /// Where a plan viewport's view centre is, in its display coordinates, for a
        /// world point to sit in the middle of it. A viewport looking straight down
        /// at the world origin with a twist of t shows the world turned by t, so the
        /// point is turned by t as well (display = rotate(world, +t)).
        /// </summary>
        public static void ViewCentre(double x, double y, double twistDegrees, out double dx, out double dy)
        {
            var t = twistDegrees * Math.PI / 180.0;
            var cos = Math.Cos(t);
            var sin = Math.Sin(t);
            dx = x * cos - y * sin;
            dy = x * sin + y * cos;
        }

        /// <summary>
        /// The same for a viewport whose target is not the world origin: the view centre is
        /// measured from the target, so it is taken off before the turn.
        /// </summary>
        public static void ViewCentre(double x, double y, double twistDegrees, double targetX, double targetY, out double dx, out double dy) =>
            ViewCentre(x - targetX, y - targetY, twistDegrees, out dx, out dy);

        /// <summary>The world point in the middle of a plan viewport, from its view centre: ViewCentre the other way.</summary>
        public static void LookingAt(double dx, double dy, double twistDegrees, double targetX, double targetY, out double x, out double y)
        {
            ViewCentre(dx, dy, -twistDegrees, out var fromX, out var fromY);
            x = fromX + targetX;
            y = fromY + targetY;
        }

        /// <summary>
        /// A viewport's scale, paper to drawing. What it shows (its height on the paper
        /// over the height of its view) decides when that and the custom scale disagree.
        /// </summary>
        public static double ViewportScale(double customScale, double paperHeight, double viewHeight)
        {
            if (!(paperHeight > 0) || !(viewHeight > 0)) return customScale;
            var shown = paperHeight / viewHeight;
            return customScale > 0 && Math.Abs(customScale / shown - 1.0) < 1e-6 ? customScale : shown;
        }

        /// <summary>
        /// The order of the sheet tabs with one put at a place among the others, 1 for the
        /// first (#340): no place, or one past the end, is last.
        /// </summary>
        public static List<string> TabsWith(IEnumerable<string> others, string name, int? place)
        {
            var order = others.ToList();
            var at = place ?? order.Count + 1;
            order.Insert(Math.Min(Math.Max(at, 1), order.Count + 1) - 1, name);
            return order;
        }

        /// <summary>
        /// Whether a sheet on this medium must plot turned 90 degrees to come out the way
        /// asked (D-125). The medium is matched the right way round whenever the plotter
        /// offers it (an A1 landscape is the 841 x 594 one), so this is false and the plot
        /// is not turned: a template's own 90 degrees is not kept, or the landscape medium
        /// would come out upright. Only a medium the plotter offers one way round only
        /// (a printer's 594 x 841 for "A1 landscape") is turned. No orientation asked, a
        /// square sheet, or a name with no size in it: not turned. A print schema name
        /// ("psk:ISOA3") is the upright sheet, so landscape is turned.
        /// </summary>
        public static bool PlotTurned(string media, string orientation)
        {
            var key = (orientation ?? "").Trim().ToLowerInvariant();
            if (key != "portrait" && key != "landscape") return false;
            if (SchemaSize(media).Length > 0) return key == "landscape";
            var match = MediaName.Match(Normal(media));
            if (!match.Success) return false;
            if (!double.TryParse(match.Groups["w"].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out var width)) return false;
            if (!double.TryParse(match.Groups["h"].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out var height)) return false;
            if (width == height) return false;
            return (width < height) != (key == "portrait");
        }

        /// <summary>
        /// A layout's sheet and margins as paper space sees them. AutoCAD keeps them in
        /// millimetres and the media's own way round: divide by <paramref name="perUnit"/>
        /// (25.4 for an inch layout) and swap the sides when the plot is turned 90 or 270
        /// degrees. Margins come back as left, bottom, right, top.
        /// </summary>
        public static void PaperInUnits(double width, double height, double left, double bottom, double right, double top,
            double perUnit, bool turned, out double[] sheet, out double[] margins)
        {
            var per = perUnit > 0 ? perUnit : 1.0;
            sheet = turned ? new[] { height / per, width / per } : new[] { width / per, height / per };
            margins = turned
                ? new[] { bottom / per, left / per, top / per, right / per }
                : new[] { left / per, bottom / per, right / per, top / per };
        }

        /// <summary>A scale as it goes on the sheet: 0.02 is "1:50", 2 is "2:1".</summary>
        public static string ScaleName(double ratio)
        {
            if (!(ratio > 0) || double.IsInfinity(ratio)) throw new ArgumentOutOfRangeException(nameof(ratio), "A scale must be above zero.");
            return ratio >= 1.0 ? Tidy(ratio) + ":1" : "1:" + Tidy(1.0 / ratio);
        }

        /// <summary>The paper and drawing units of an annotation scale: 1:50 is 1 paper to 50 drawing.</summary>
        public static void ScaleUnits(double ratio, out double paper, out double drawing)
        {
            if (ratio >= 1.0)
            {
                paper = ratio;
                drawing = 1.0;
            }
            else
            {
                paper = 1.0;
                drawing = 1.0 / ratio;
            }
        }

        /// <summary>True when an annotation scale of paper:drawing is the viewport's scale.</summary>
        public static bool SameScale(double paper, double drawing, double ratio) =>
            paper > 0 && drawing > 0 && ratio > 0 && Math.Abs(paper / drawing / ratio - 1.0) < 1e-6;

        private static string Tidy(double number)
        {
            var rounded = Math.Round(number, 4);
            if (Math.Abs(rounded - Math.Round(rounded)) < 1e-9) return Math.Round(rounded).ToString("0", CultureInfo.InvariantCulture);
            return rounded.ToString("0.####", CultureInfo.InvariantCulture);
        }

        /// <summary>
        /// A clip outline from flat paper coordinates [x1, y1, x2, y2, ...], closed:
        /// a last point that repeats the first is dropped. Null and the reason when
        /// it is not a shape (fewer than three corners, no area). The server checks
        /// the outline fully first (acad/sheets.py clip_outline); this is the plug-in's
        /// own guard, so a bad request never reaches AutoCAD.
        /// </summary>
        public static List<(double x, double y)>? Outline(double[] flat, out string? refusal)
        {
            refusal = null;
            if (flat == null || flat.Length < 6 || flat.Length % 2 != 0)
            {
                refusal = "A clip outline needs at least three corners, as [x, y] pairs on the paper.";
                return null;
            }
            var points = new List<(double x, double y)>();
            for (var i = 0; i < flat.Length; i += 2)
            {
                var p = (flat[i], flat[i + 1]);
                if (double.IsNaN(p.Item1) || double.IsNaN(p.Item2) || double.IsInfinity(p.Item1) || double.IsInfinity(p.Item2))
                {
                    refusal = "A clip outline's corners must be numbers.";
                    return null;
                }
                if (points.Count > 0 && Near(points[points.Count - 1], p)) continue;
                points.Add(p);
            }
            if (points.Count > 1 && Near(points[0], points[points.Count - 1])) points.RemoveAt(points.Count - 1);
            if (points.Count < 3)
            {
                refusal = "A clip outline needs at least three different corners.";
                return null;
            }
            if (Math.Abs(Area(points)) < 1e-9)
            {
                refusal = "That clip outline has no area: its corners are on one line.";
                return null;
            }
            return points;
        }

        /// <summary>The signed area of a closed outline (positive when it runs anticlockwise).</summary>
        public static double Area(IList<(double x, double y)> points)
        {
            var sum = 0.0;
            for (var i = 0; i < points.Count; i++)
            {
                var a = points[i];
                var b = points[(i + 1) % points.Count];
                sum += a.x * b.y - b.x * a.y;
            }
            return sum / 2.0;
        }

        /// <summary>The box round an outline: min x, min y, max x, max y.</summary>
        public static (double x1, double y1, double x2, double y2) Bounds(IEnumerable<(double x, double y)> points)
        {
            var list = points.ToList();
            return (list.Min(p => p.x), list.Min(p => p.y), list.Max(p => p.x), list.Max(p => p.y));
        }

        private static bool Near((double x, double y) a, (double x, double y) b) =>
            Math.Abs(a.x - b.x) < 1e-9 && Math.Abs(a.y - b.y) < 1e-9;
    }
}
