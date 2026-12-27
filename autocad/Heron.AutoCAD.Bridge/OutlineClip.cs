using System;
using System.Collections.Generic;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// What of an outline lies in one tile. AutoCAD clips a picture inside a clipped block to the rectangle
    /// round the outline only (#477), so a super hatch gives each picture the outline crosses a clip of its own.
    /// </summary>
    public static class OutlineClip
    {
        /// <summary>The four corners of a tile laid at a place, turned and drawn at a scale, counter-clockwise.</summary>
        public static List<double[]> Tile(double[] place, double width, double height, double angle)
        {
            double cos = Math.Cos(angle), sin = Math.Sin(angle);
            double[] At(double x, double y) => new[] { place[0] + x * cos - y * sin, place[1] + x * sin + y * cos };
            return new List<double[]> { At(0, 0), At(width, 0), At(width, height), At(0, height) };
        }

        /// <summary>
        /// The part of the outline inside a convex tile given counter-clockwise (Sutherland and Hodgman). An
        /// outline that enters the tile twice gives one ring whose parts are joined along the tile's edge: they
        /// have no width there, so nothing shows. Empty when they do not meet.
        /// </summary>
        public static List<double[]> Inside(IReadOnlyList<double[]> outline, IReadOnlyList<double[]> tile)
        {
            var ring = new List<double[]>(outline);
            for (var i = 0; i < tile.Count && ring.Count > 0; i++)
            {
                var a = tile[i];
                var b = tile[(i + 1) % tile.Count];
                double Side(double[] p) => (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]);
                var kept = new List<double[]>();
                for (var j = 0; j < ring.Count; j++)
                {
                    var from = ring[j];
                    var to = ring[(j + 1) % ring.Count];
                    double here = Side(from), there = Side(to);
                    if (here >= 0) kept.Add(from);
                    if ((here > 0 && there < 0) || (here < 0 && there > 0))
                    {
                        var share = here / (here - there);
                        kept.Add(new[] { from[0] + share * (to[0] - from[0]), from[1] + share * (to[1] - from[1]) });
                    }
                }
                ring = kept;
            }
            return Math.Abs(Area(ring)) > 0 ? ring : new List<double[]>();
        }

        /// <summary>The area of a ring; below zero when it runs clockwise.</summary>
        public static double Area(IReadOnlyList<double[]> ring)
        {
            var twice = 0.0;
            for (var i = 0; i < ring.Count; i++)
            {
                var a = ring[i];
                var b = ring[(i + 1) % ring.Count];
                // From the first point, so a drawing far from 0,0 loses no digits.
                twice += (a[0] - ring[0][0]) * (b[1] - ring[0][1]) - (b[0] - ring[0][0]) * (a[1] - ring[0][1]);
            }
            return twice / 2;
        }
    }
}
