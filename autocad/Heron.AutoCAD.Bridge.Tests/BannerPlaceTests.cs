using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>The card sits on AutoCAD's window as it does on Revit's: 16 from the top, in the middle (D-189).</summary>
public class BannerPlaceTests
{
    [Theory]
    [InlineData(0, 0, 1920, 96u, 712, -2)] // the frame round the card is 18 wide, so the card itself is at 16
    [InlineData(100, 50, 1100, 96u, 352, 48)] // a smaller window somewhere else: the card goes along
    [InlineData(-1920, 0, 0, 96u, -1208, -2)] // a screen left of the main one
    [InlineData(0, 0, 3840, 144u, 1672, -3)] // 150%
    [InlineData(0, 0, 1920, 0u, 712, -2)] // Windows gave no scaling
    public void It_is_in_the_middle_of_the_window_at_its_top(int left, int top, int right, uint dpi, int x, int y) =>
        Assert.Equal((x, y), BannerPlace.At(left, top, right, 496, 18, dpi));

    [Theory]
    [InlineData(0, 0, 1920, 1040, true)]
    [InlineData(-1928, -8, 8, 1048, true)]
    [InlineData(-32000, -32000, -31840, -31972, false)] // minimised
    [InlineData(0, 0, 0, 0, false)]
    public void A_minimised_window_is_no_place_for_it(int left, int top, int right, int bottom, bool there) =>
        Assert.Equal(there, BannerPlace.OnScreen(left, top, right, bottom));
}
