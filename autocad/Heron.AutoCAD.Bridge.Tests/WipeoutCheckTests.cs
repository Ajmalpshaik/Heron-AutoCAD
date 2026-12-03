using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>The wipeout outline the plug-in hands to Wipeout.SetFrom (#291, D-156).</summary>
public class WipeoutCheckTests
{
    [Fact]
    public void The_outline_is_closed_as_WIPEOUT_stores_it()
    {
        var outline = WipeoutCheck.Outline(new[] { 0.0, 0.0, 1200.0, 0.0, 1200.0, 450.0, 0.0, 450.0 }, out var problem);
        Assert.Null(problem);
        Assert.NotNull(outline);
        Assert.Equal(5, outline!.Count);
        Assert.Equal(new[] { 0.0, 0.0 }, outline[4]);
    }

    [Fact]
    public void A_closing_corner_given_is_not_doubled()
    {
        var outline = WipeoutCheck.Outline(new[] { 0.0, 0.0, 10.0, 0.0, 10.0, 10.0, 0.0, 0.0 }, out _);
        Assert.Equal(4, outline!.Count);
    }

    [Fact]
    public void A_corner_twice_in_a_row_counts_once()
    {
        var outline = WipeoutCheck.Outline(new[] { 0.0, 0.0, 10.0, 0.0, 10.0, 0.0, 10.0, 10.0 }, out _);
        Assert.Equal(4, outline!.Count);
    }

    [Fact]
    public void The_issue_291_outline_is_taken()
    {
        var outline = WipeoutCheck.Outline(new[] { 7441.94, -591.02, 7457.5, -624.54, 7457.5, -584.54, 7441.94, -551.02 }, out var problem);
        Assert.Null(problem);
        Assert.Equal(5, outline!.Count);
    }

    [Theory]
    [InlineData(new[] { 0.0, 0.0, 10.0, 0.0 })]
    [InlineData(new[] { 0.0, 0.0, 10.0, 0.0, 20.0, 0.0 })]
    [InlineData(new[] { 0.0, 0.0, 10.0, 0.0, 10.0 })]
    [InlineData(new double[0])]
    [InlineData(new[] { 0.0, 0.0, 10.0, double.NaN, 10.0, 10.0 })]
    public void A_bad_outline_is_refused_with_a_reason(double[] flat)
    {
        Assert.Null(WipeoutCheck.Outline(flat, out var problem));
        Assert.False(string.IsNullOrEmpty(problem));
    }

    [Fact]
    public void Add_wipeout_is_a_change()
    {
        Assert.True(PluginOperations.TryLevel("add_wipeout", out var level));
        Assert.Equal(Risk.Change, level);
    }
}
