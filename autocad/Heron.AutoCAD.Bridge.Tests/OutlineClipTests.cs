using System;
using System.Collections.Generic;
using System.Linq;
using Heron.AutoCAD.Bridge;
using Xunit;

namespace Heron.AutoCAD.Bridge.Tests
{
    /// <summary>The clip of one picture of a super hatch (#477).</summary>
    public class OutlineClipTests
    {
        private static List<double[]> Ring(params double[] numbers) =>
            Enumerable.Range(0, numbers.Length / 2).Select(i => new[] { numbers[2 * i], numbers[2 * i + 1] }).ToList();

        // The L of live row AH12: 3000 x 2400 without its corner beyond 2000, 1500.
        private static List<double[]> L(double x = 0, double y = 0) =>
            Ring(x, y, x + 3000, y, x + 3000, y + 1500, x + 2000, y + 1500, x + 2000, y + 2400, x, y + 2400);

        private static double Shown(List<double[]> outline, double x, double y, double angle = 0) =>
            Math.Abs(OutlineClip.Area(OutlineClip.Inside(outline, OutlineClip.Tile(new[] { x, y }, 600, 300, angle))));

        [Theory]
        [InlineData(0, 0, 180000)]         // wholly inside
        [InlineData(2400, 1800, 0)]        // in the corner the L leaves out
        [InlineData(1800, 1800, 60000)]    // crossed by the L's inner edge: 200 of 600
        [InlineData(1800, 1350, 120000)]   // round the inner corner: 600 x 150 and 200 x 150
        [InlineData(5000, 0, 0)]           // far away
        [InlineData(3000, 0, 0)]           // only touching
        public void Shows_only_what_is_inside(double x, double y, double area) => Assert.Equal(area, Shown(L(), x, y), 3);

        [Fact]
        public void A_clockwise_outline_is_the_same()
        {
            var turned = L();
            turned.Reverse();
            Assert.Equal(120000, Shown(turned, 1800, 1350), 3);
        }

        [Fact]
        public void Far_from_zero_loses_nothing() => Assert.Equal(120000, Shown(L(3.2e6, 2.8e6), 3.2e6 + 1800, 2.8e6 + 1350), 1);

        [Fact]
        public void Two_parts_in_one_tile_are_both_kept()
        {
            // A U: the tile lies across both legs, 100 wide each, and the gap between them shows nothing.
            var u = Ring(0, 0, 600, 0, 600, 900, 500, 900, 500, 100, 100, 100, 100, 900, 0, 900);
            Assert.Equal(2 * 100 * 300, Shown(u, 0, 300), 3);
        }

        [Theory]
        [InlineData(0.0)]
        [InlineData(0.5)]
        [InlineData(1.9)]
        public void Turned_tiles_side_by_side_add_up_to_the_outline(double angle)
        {
            Assert.Null(TileGrid.Positions(new[] { 0.0, 0.0 }, new[] { 3000.0, 2400.0 }, new[] { 0.0, 0.0 }, 600, 300, angle,
                new[] { 0.0, 0.0 }, new[] { 600.0, 300.0 }, out var places));
            Assert.Equal(3000 * 1500 + 2000 * 900, places.Sum(p => Shown(L(), p[0], p[1], angle)), 1);
        }
    }
}
