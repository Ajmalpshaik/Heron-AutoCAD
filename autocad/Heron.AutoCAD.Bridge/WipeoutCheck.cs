using System;
using System.Collections.Generic;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// The outline of a wipeout the plug-in makes (#291, D-156), checked and
    /// put in the form AutoCAD keeps it: corners in world X and Y, no corner
    /// twice in a row, and the first corner again at the end, as WIPEOUT stores
    /// its own frame. No AutoCAD here, so it is tested offline; the server
    /// checks the same outline first.
    /// </summary>
    public static class WipeoutCheck
    {
        private const double Same = 1e-9;

        /// <summary>
        /// The closed outline (first corner repeated at the end) from x, y pairs,
        /// or null with why it cannot be a wipeout: at least three different
        /// corners, every one a real number, and some area inside them.
        /// </summary>
        public static List<double[]>? Outline(double[] flat, out string? problem)
        {
            problem = null;
            if (flat == null || flat.Length == 0 || flat.Length % 2 != 0)
            {
                problem = "The corners must come as x, y for each corner.";
                return null;
            }
            var corners = new List<double[]>();
            for (var i = 0; i < flat.Length; i += 2)
            {
                double x = flat[i], y = flat[i + 1];
                if (double.IsNaN(x) || double.IsInfinity(x) || double.IsNaN(y) || double.IsInfinity(y))
                {
                    problem = "A corner is not a number.";
                    return null;
                }
                if (corners.Count > 0 && Near(corners[corners.Count - 1], x, y)) continue;
                corners.Add(new[] { x, y });
            }
            if (corners.Count > 1 && Near(corners[0], corners[corners.Count - 1][0], corners[corners.Count - 1][1]))
                corners.RemoveAt(corners.Count - 1);
            if (corners.Count < 3)
            {
                problem = "A wipeout needs at least three different corners.";
                return null;
            }
            if (Math.Abs(Area(corners)) < Same)
            {
                problem = "Those corners are in a line, so the wipeout would have no area.";
                return null;
            }
            corners.Add(new[] { corners[0][0], corners[0][1] });
            return corners;
        }

        /// <summary>The signed area inside corners taken in order (positive anticlockwise).</summary>
        public static double Area(IList<double[]> corners)
        {
            var sum = 0.0;
            for (var i = 0; i < corners.Count; i++)
            {
                var a = corners[i];
                var b = corners[(i + 1) % corners.Count];
                sum += a[0] * b[1] - b[0] * a[1];
            }
            return sum / 2.0;
        }

        private static bool Near(double[] corner, double x, double y) =>
            Math.Sqrt((corner[0] - x) * (corner[0] - x) + (corner[1] - y) * (corner[1] - y)) <= Same;
    }
}
