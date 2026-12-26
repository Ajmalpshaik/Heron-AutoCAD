using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>What of the modeller's doing an undo could take from him (#397).</summary>
public class DrawingWorkTests
{
    [Theory]
    [InlineData("ZOOM", true)]
    [InlineData("'_.zoom", true)]
    [InlineData("-PLOT", true)]
    [InlineData("HERONSTOP", true)]
    [InlineData("LAYOUT_CONTROL", true)] // a click on a sheet tab
    [InlineData("MODEL", true)]
    [InlineData("AI_SELALL", true)] // Ctrl+A
    // Each of these can change the drawing without one object event.
    [InlineData("UCS", false)]
    [InlineData("UNDO", false)]
    [InlineData("U", false)]
    [InlineData("REDO", false)]
    [InlineData("OOPS", false)]
    [InlineData("-VIEW", false)] // it also makes a named view
    [InlineData("LAYOUT", false)]
    [InlineData("PAGESETUP", false)]
    [InlineData("DRAWORDER", false)]
    [InlineData("AUTOLISP", false)]
    [InlineData("", false)]
    [InlineData(null, false)]
    public void Only_a_command_known_to_change_nothing_only_looks(string? command, bool looks) =>
        Assert.Equal(looks, DrawingWork.OnlyLooks(command));

    [Theory]
    [InlineData("CLAYER", true)]
    [InlineData("clayer", true)]
    [InlineData("DIMSCALE", true)]
    [InlineData("LTSCALE", true)]
    // AutoCAD sets these itself, on a tab switch or while it works.
    [InlineData("CTAB", false)]
    [InlineData("TILEMODE", false)]
    [InlineData("EXTMAX", false)]
    [InlineData("TDUPDATE", false)]
    [InlineData("UCSORG", false)]
    [InlineData(null, false)]
    public void Only_a_setting_a_modeller_sets_counts(string? variable, bool counts) =>
        Assert.Equal(counts, DrawingWork.IsSetting(variable));
}
