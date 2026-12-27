using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>
/// A camera's lens and field (#60, D-86): a 24 mm lens inside a room, AutoCAD's
/// default 50 mm, and the view sized so the lens and the field agree.
/// </summary>
public class CameraLensTests
{
    [Theory]
    [InlineData(24.0, 1.5, 72.113)]
    [InlineData(24.0, 1.0, 63.492)]
    [InlineData(50.0, 1.5, 38.525)]
    public void The_field_of_view_is_what_the_picture_shows_across(double lens, double aspect, double degrees)
    {
        Assert.Equal(degrees, CameraLens.FieldOfViewDegrees(lens, aspect), 3);
    }

    [Theory]
    [InlineData(1.0)]
    [InlineData(1.194)]
    [InlineData(1.5)]
    [InlineData(2.4)]
    public void The_lens_is_measured_over_the_diagonal_as_AutoCAD_does_whatever_the_screens_shape(double aspect)
    {
        CameraLens.Field(6807.5, 24, aspect, out var width, out var height);
        Assert.Equal(24.0, 42.0 * 6807.5 / Math.Sqrt(width * width + height * height), 9);
        Assert.Equal(aspect, width / height, 9);
    }

    [Fact]
    public void A_view_of_AutoCADs_own_CAMERA_has_the_same_size()
    {
        // Measured in AutoCAD 2027 on 2026-12-27: CAMERA, lens 24, eye to target (5700, 3700, -400), saved it 9912.1 by 6608.07.
        CameraLens.Field(Math.Sqrt(5700.0 * 5700 + 3700.0 * 3700 + 400.0 * 400), 24, 1.5, out var width, out var height);
        Assert.InRange(width, 9911.0, 9913.5);
        Assert.InRange(height, 6607.0, 6609.0);
    }

    [Fact]
    public void A_longer_lens_sees_less()
    {
        Assert.True(CameraLens.FieldOfViewDegrees(85, 1.5) < CameraLens.FieldOfViewDegrees(50, 1.5));
        Assert.True(CameraLens.FieldOfViewDegrees(24, 1.5) > CameraLens.FieldOfViewDegrees(35, 1.5));
    }

    [Fact]
    public void The_view_is_the_field_at_the_target()
    {
        // 4.8 m from the target through 24 mm: 8.4 m from corner to corner, so 6.72 m by 5.04 m at 4:3.
        CameraLens.Field(4800, 24, 4.0 / 3.0, out var width, out var height);
        Assert.Equal(6720.0, width, 9);
        Assert.Equal(5040.0, height, 9);
    }

    [Theory]
    [InlineData(double.NaN)]
    [InlineData(0.0)]
    [InlineData(-1.0)]
    [InlineData(100.0)]
    [InlineData(0.1)]
    public void An_aspect_that_cannot_be_a_screen_is_four_to_three(double aspect)
    {
        Assert.Equal(4.0 / 3.0, CameraLens.Aspect(aspect), 12);
    }

    [Fact]
    public void A_wide_screen_keeps_its_shape()
    {
        Assert.Equal(16.0 / 9.0, CameraLens.Aspect(16.0 / 9.0), 12);
    }

    [Theory]
    [InlineData(10.0)]
    [InlineData(24.0)]
    [InlineData(600.0)]
    public void Lenses_from_10_to_600_mm_are_taken(double lens)
    {
        Assert.Null(CameraLens.Check(lens));
    }

    [Theory]
    [InlineData(9.9)]
    [InlineData(0.0)]
    [InlineData(-24.0)]
    [InlineData(601.0)]
    [InlineData(double.NaN)]
    [InlineData(double.PositiveInfinity)]
    public void Other_lenses_are_refused_saying_the_range(double lens)
    {
        Assert.Contains("10-600 mm", CameraLens.Check(lens));
    }
}

/// <summary>The sun's date and time (#61, D-86): only what the chat gave changes.</summary>
public class SunClockTests
{
    private static readonly DateTime Autumn = new DateTime(2026, 9, 21, 15, 0, 0);

    [Fact]
    public void A_date_and_a_time_replace_both()
    {
        Assert.Null(SunClock.Compose(Autumn, 2026, 6, 21, 10, 30, out var when));
        Assert.Equal(new DateTime(2026, 6, 21, 10, 30, 0), when);
    }

    [Fact]
    public void A_time_alone_keeps_the_date()
    {
        Assert.Null(SunClock.Compose(Autumn, null, null, null, 7, 45, out var when));
        Assert.Equal(new DateTime(2026, 9, 21, 7, 45, 0), when);
    }

    [Fact]
    public void A_date_alone_keeps_the_time()
    {
        Assert.Null(SunClock.Compose(Autumn, 2027, 12, 21, null, null, out var when));
        Assert.Equal(new DateTime(2027, 12, 21, 15, 0, 0), when);
    }

    [Fact]
    public void Nothing_given_changes_nothing()
    {
        Assert.Null(SunClock.Compose(Autumn, null, null, null, null, null, out var when));
        Assert.Equal(Autumn, when);
    }

    [Theory]
    [InlineData(2026, 2, 29, "no day 29")]
    [InlineData(2026, 13, 1, "month")]
    [InlineData(1800, 1, 1, "year")]
    public void A_date_that_does_not_exist_is_refused(int year, int month, int day, string words)
    {
        Assert.Contains(words, SunClock.Compose(Autumn, year, month, day, null, null, out var when));
        Assert.Equal(Autumn, when);
    }

    [Fact]
    public void A_leap_day_is_a_day()
    {
        Assert.Null(SunClock.Compose(Autumn, 2028, 2, 29, 12, 0, out _));
    }

    [Theory]
    [InlineData(24, 0, "hour")]
    [InlineData(10, 60, "minute")]
    [InlineData(-1, 0, "hour")]
    public void A_time_that_does_not_exist_is_refused(int hour, int minute, string words)
    {
        Assert.Contains(words, SunClock.Compose(Autumn, null, null, null, hour, minute, out _));
    }

    [Fact]
    public void Half_a_date_or_half_a_time_is_refused()
    {
        Assert.Contains("year, month and day", SunClock.Compose(Autumn, 2026, 6, null, null, null, out _));
        Assert.Contains("hour and minute", SunClock.Compose(Autumn, null, null, null, 10, null, out _));
    }
}

/// <summary>Which lights a switch means (#63, D-87): by handle, else every light of that name.</summary>
public class LightPickTests
{
    private static readonly LightTag[] Lights =
    {
        new LightTag("2A1", "LIVING-DL-01"),
        new LightTag("2A2", "LIVING-DL-02"),
        new LightTag("3F0", "DL"), // inside the DOWNLIGHT block
        new LightTag("4B0", "DL"), // inside the PENDANT block
        new LightTag("2A3", ""),
    };

    [Fact]
    public void A_name_is_matched_whatever_its_case()
    {
        Assert.Null(LightPick.Resolve(Lights, new[] { "living-dl-02" }, out var picked));
        Assert.Equal(new[] { 1 }, picked);
    }

    [Fact]
    public void A_handle_is_matched_first()
    {
        Assert.Null(LightPick.Resolve(Lights, new[] { "3f0" }, out var picked));
        Assert.Equal(new[] { 2 }, picked);
    }

    [Fact]
    public void A_name_in_two_blocks_means_both()
    {
        Assert.Null(LightPick.Resolve(Lights, new[] { "DL" }, out var picked));
        Assert.Equal(new[] { 2, 3 }, picked);
    }

    [Fact]
    public void Each_light_is_picked_once_in_the_drawings_order()
    {
        Assert.Null(LightPick.Resolve(Lights, new[] { "LIVING-DL-02", "2A1", "living-dl-01", " " }, out var picked));
        Assert.Equal(new[] { 0, 1 }, picked);
    }

    [Fact]
    public void One_unknown_name_refuses_them_all_and_lists_what_there_is()
    {
        var why = LightPick.Resolve(Lights, new[] { "LIVING-DL-01", "KITCHEN-DL" }, out var picked);
        Assert.Empty(picked);
        Assert.Contains("'KITCHEN-DL'", why);
        Assert.Contains("LIVING-DL-01, LIVING-DL-02, DL, 2A3", why);
        Assert.Contains("autocad_list_lights", why);
    }

    private static readonly LightKind Spot = new("SPOT", "spot", "cd", "");
    private static readonly LightKind Distant = new("SW", "distant", "lux", "");

    private static string? Change(LightKind light, bool position = false, bool target = false, bool direction = false, string unit = "") =>
        LightChange.Check(new[] { light }, position, target, direction, unit);

    [Fact]
    public void A_light_takes_what_it_has()
    {
        // #325: brightness, colour and shadows (nothing asked here) go on any light, in a block too.
        foreach (var kind in new[] { "point", "spot", "web", "distant" })
            Assert.Null(Change(new LightKind("L", kind, kind == "distant" ? "lux" : "lm", "DOWNLIGHT")));
        Assert.Null(Change(Spot, position: true, target: true, unit: "lm"));
        Assert.Null(Change(Spot, direction: true));
        Assert.Null(Change(new LightKind("P", "point", "cd", ""), position: true));
        Assert.Null(Change(Distant, direction: true, unit: "lux"));
        Assert.Null(Change(Distant, position: true, target: true));
        Assert.Null(Change(new LightKind("P", "point", "lux", ""), unit: "lux")); // already in lux: it stays so
    }

    [Fact]
    public void A_light_is_refused_what_it_has_not()
    {
        Assert.Contains("no aim", Change(new LightKind("P", "point", "cd", ""), target: true));
        Assert.Contains("Give direction", Change(Distant, target: true));
        Assert.Contains("no place", Change(Distant, position: true));
        Assert.Contains("no place", Change(Distant, position: true, direction: true));
        Assert.Contains("lux, not lm", Change(Distant, unit: "lm"));
        Assert.Contains("not lux", Change(Spot, unit: "lux"));
        Assert.Contains("block 'DOWNLIGHT'", Change(new LightKind("DL", "spot", "lm", "DOWNLIGHT"), direction: true));
        Assert.Contains("one at a time", LightChange.Check(new[] { Spot, Spot }, true, false, false, ""));
    }

    [Fact]
    public void A_drawing_without_lights_says_so()
    {
        Assert.Contains("no lights", LightPick.Resolve(Array.Empty<LightTag>(), new[] { "DL" }, out _));
    }

    [Fact]
    public void A_long_list_is_cut_short_and_counted()
    {
        var many = Enumerable.Range(1, 25).Select(i => new LightTag(i.ToString("X"), "L" + i)).ToArray();
        var why = LightPick.Available(many);
        Assert.Contains("L20 and 5 more", why);
        Assert.DoesNotContain("L21", why);
    }

    [Fact]
    public void Nothing_asked_is_nothing_picked()
    {
        Assert.Null(LightPick.Resolve(Lights, Array.Empty<string>(), out var picked));
        Assert.Empty(picked);
    }

    [Fact]
    public void A_distant_lights_target_is_straight_ahead_as_far_as_it_was()
    {
        // Row BW3: up at 10,000, aimed at 5000,0,0, turned to shine straight down.
        Assert.Equal(new[] { 0.0, 0.0, 5000.0 }, LightAim.Target(new[] { 0.0, 0.0, 10000.0 }, new[] { 0.0, 0.0, -2.0 }, 5000));
    }

    [Theory]
    [InlineData(0.0)]
    [InlineData(double.NaN)]
    [InlineData(double.PositiveInfinity)]
    public void A_target_that_sat_on_the_light_goes_one_unit_ahead(double was)
    {
        Assert.Equal(new[] { 6.0, 5.0, 5.0 }, LightAim.Target(new[] { 5.0, 5.0, 5.0 }, new[] { 3.0, 0.0, 0.0 }, was));
    }

    [Fact]
    public void A_distant_light_travels_from_its_place_to_its_target()
    {
        // Row BW3: AutoCAD's undo brings the target back and not Direction, and a copy of the light holds no Direction at all.
        Assert.Equal(new[] { 0.0, 0.0, -1.0 }, LightAim.Way(new[] { 0.0, 0.0, 10000.0 }, new[] { 0.0, 0.0, 5000.0 }, new[] { 0.0, -0.1, 1.0 }));
    }

    [Theory]
    [InlineData(5.0)]
    [InlineData(double.NaN)]
    public void A_distant_light_whose_target_says_nothing_keeps_the_way_it_is_held(double x)
    {
        Assert.Equal(new[] { 0.0, 0.0, -1.0 }, LightAim.Way(new[] { 5.0, 5.0, 5.0 }, new[] { x, 5.0, 5.0 }, new[] { 0.0, 0.0, -3.0 }));
        Assert.Null(LightAim.Way(new[] { 5.0, 5.0, 5.0 }, new[] { x, 5.0, 5.0 }, null));
        Assert.Null(LightAim.Way(new[] { 5.0, 5.0, 5.0 }, new[] { x, 5.0, 5.0 }, new[] { 0.0, 0.0, 0.0 }));
    }

    [Fact]
    public void A_light_that_points_nowhere_has_no_target()
    {
        Assert.Throws<ArgumentException>(() => LightAim.Target(new[] { 0.0, 0, 0 }, new[] { 0.0, 0, 0 }, 1));
    }
}
