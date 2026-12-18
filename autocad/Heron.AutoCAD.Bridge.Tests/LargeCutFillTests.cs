using System.Text.Json;
using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>
/// A section's large cut faces get a pattern (#298, D-160): off unless the
/// modeller gives an area; above it a face is re-patterned at the scale given,
/// at or below it the face keeps what AutoCAD made.
/// </summary>
public class LargeCutFillTests
{
    private static RunArgs Args(object value) => RunArgs.Parse(JsonSerializer.Serialize(value));

    [Fact]
    public void Without_an_area_nothing_is_re_patterned()
    {
        using var args = Args(new { hatch = true });
        Assert.Null(LargeCutFill.From(args));
    }

    [Fact]
    public void A_null_area_is_the_same_as_none()
    {
        using var args = Args(new { large_cut_area = (double?)null, large_cut_scale = 10.0 });
        Assert.Null(LargeCutFill.From(args));
    }

    [Fact]
    public void The_coil_face_of_2026_12_06_is_patterned_and_a_small_face_is_not()
    {
        using var args = Args(new { large_cut_area = 300000.0, large_cut_pattern = "ANSI31", large_cut_scale = 10.0 });
        var fill = LargeCutFill.From(args)!;
        Assert.Equal("ANSI31", fill.Pattern);
        Assert.Equal(10.0, fill.Scale);
        // About 1 m x 0.3 m.
        Assert.True(fill.Applies(1000.0 * 300.0 + 1.0));
        Assert.False(fill.Applies(300000.0));
        Assert.False(fill.Applies(50.0 * 50.0));
    }

    [Fact]
    public void The_pattern_defaults_to_ANSI31_and_is_trimmed()
    {
        using (var args = Args(new { large_cut_area = 1.0, large_cut_scale = 1.0 }))
            Assert.Equal("ANSI31", LargeCutFill.From(args)!.Pattern);
        using (var args = Args(new { large_cut_area = 1.0, large_cut_scale = 1.0, large_cut_pattern = "  ansi37 " }))
            Assert.Equal("ANSI37", LargeCutFill.From(args)!.Pattern);
    }

    [Theory]
    [InlineData(0.0, 10.0, "ANSI31", "large_cut_area")]
    [InlineData(-5.0, 10.0, "ANSI31", "large_cut_area")]
    [InlineData(300000.0, 0.0, "ANSI31", "large_cut_scale")]
    [InlineData(300000.0, 10.0, "AN SI31", "pattern")]
    [InlineData(300000.0, 10.0, "..\\evil", "pattern")]
    public void A_bad_setting_is_refused_and_named(double area, double scale, string pattern, string named)
    {
        using var args = Args(new { large_cut_area = area, large_cut_scale = scale, large_cut_pattern = pattern });
        var refusal = Assert.Throws<RunRefusal>(() => LargeCutFill.From(args));
        Assert.Contains(named, refusal.Message);
    }

    [Fact]
    public void An_area_without_a_scale_is_refused_rather_than_guessed()
    {
        using var args = Args(new { large_cut_area = 300000.0 });
        var refusal = Assert.Throws<RunRefusal>(() => LargeCutFill.From(args));
        Assert.Contains("large_cut_scale", refusal.Message);
    }
}
