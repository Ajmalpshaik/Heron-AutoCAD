using System.Linq;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// Which cut faces of a 2D section get a pattern instead of the fill AutoCAD
    /// made (#298, D-160). A big face filled SOLID prints as a black slab; the
    /// modeller gives an area, and every cut-face hatch bigger than it is
    /// re-patterned at the scale given. Off unless the area is given, so a
    /// section is otherwise exactly what AutoCAD's section settings make. Pure,
    /// so it is tested offline; the plug-in does the AutoCAD part.
    /// </summary>
    public sealed class LargeCutFill
    {
        public const string DefaultPattern = "ANSI31";

        private LargeCutFill(double area, string pattern, double scale)
        {
            Area = area;
            Pattern = pattern;
            Scale = scale;
        }

        /// <summary>A face bigger than this (drawing units squared) is re-patterned.</summary>
        public double Area { get; }

        /// <summary>The hatch pattern's name, as AutoCAD's pattern file has it, upper case.</summary>
        public string Pattern { get; }

        /// <summary>The pattern's scale (HPSCALE): how far apart its lines are.</summary>
        public double Scale { get; }

        /// <summary>The setting from the operation's arguments; null when no area was given (off).</summary>
        public static LargeCutFill? From(RunArgs args)
        {
            if (!args.Has("large_cut_area")) return null;
            var area = args.Number("large_cut_area");
            if (!(area > 0))
                throw new RunRefusal("large_cut_area must be an area above zero, in drawing units squared (300000 for 0.3 m² in a millimetre drawing).");
            if (!args.Has("large_cut_scale"))
                throw new RunRefusal("Give large_cut_scale with large_cut_area: the pattern's scale is not guessed (10 in a millimetre drawing puts ANSI31's lines about 32 mm apart).");
            var scale = args.Number("large_cut_scale");
            if (!(scale > 0))
                throw new RunRefusal("large_cut_scale must be above zero.");
            var pattern = args.Text("large_cut_pattern").Trim().ToUpperInvariant();
            if (pattern.Length == 0) pattern = DefaultPattern;
            if (pattern.Length > 64 || !pattern.All(c => char.IsLetterOrDigit(c) || c == '_' || c == '-'))
                throw new RunRefusal("'" + pattern + "' is not a hatch pattern name: give one from AutoCAD's pattern file, such as ANSI31 or ANSI37.");
            return new LargeCutFill(area, pattern, scale);
        }

        /// <summary>True when a cut face of this area is bigger than the setting's.</summary>
        public bool Applies(double faceArea) => faceArea > Area;
    }
}
