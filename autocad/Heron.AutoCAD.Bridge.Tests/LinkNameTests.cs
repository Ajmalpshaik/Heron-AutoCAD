using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>The name a data link gets, which AutoCAD has to take (row AC7).</summary>
public class LinkNameTests
{
    [Fact]
    public void The_colon_of_a_cell_range_is_not_in_the_name()
    {
        Assert.Equal("Heron pumps Sheet1 A1-D6", LinkName.For("pumps", "Sheet1", "A1:D6"));
    }

    [Fact]
    public void A_name_that_was_right_stays_as_it_was()
    {
        Assert.Equal("Heron pumps (rev 2) Sheet1", LinkName.For("pumps (rev 2)", "Sheet1", ""));
    }

    [Fact]
    public void Every_character_AutoCAD_does_not_take_is_replaced()
    {
        var name = LinkName.For("a<b>c", "d/e\\f\"g", ";?*|,=`:\tz");
        Assert.Equal("Heron a-b-c d-e-f-g ---------z", name);
        Assert.Equal(-1, name.IndexOfAny(LinkName.NotAllowed.ToCharArray()));
    }

    [Fact]
    public void A_very_long_file_name_leaves_room_for_a_number()
    {
        Assert.Equal(LinkName.Longest, LinkName.For(new string('p', 400), "Sheet1", "A1:D6").Length);
    }
}
