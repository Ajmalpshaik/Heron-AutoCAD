using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>The words and states of the Settings window (D-170, #353).</summary>
public class SettingsRowsTests
{
    private static readonly Padlock[] All = { Padlock.Changes, Padlock.Admin, Padlock.Publish, Padlock.AskToKeep, Padlock.EraseQuestion };

    private static SettingsRow Row(Padlock padlock, HeronConfig config, bool rest = false) => SettingsRows.For(padlock, config, rest);

    [Fact]
    public void A_fresh_AutoCAD_shows_every_padlock_off_and_the_erase_question_on()
    {
        var config = new HeronPadlocks(new FakePolicy()).Snapshot(new HeronConfig());
        foreach (var padlock in All)
            Assert.Equal(padlock == Padlock.EraseQuestion ? "ON" : "OFF", Row(padlock, config).Word);
    }

    [Theory]
    [InlineData(Padlock.Admin)]
    [InlineData(Padlock.Publish)]
    public void Admin_and_Publish_say_on_their_own_row_that_they_do_nothing_while_Changes_is_off(Padlock padlock)
    {
        var config = new HeronConfig { AdminEnabled = true, PublishEnabled = true };
        var row = Row(padlock, config);
        Assert.Equal(SwitchState.OnNoEffect, row.State);
        Assert.Equal("ON", row.Word);
        Assert.Equal("On, but it does nothing until Changes is on.", row.Line);
        Assert.Contains("no effect", row.Spoken);

        config.WriteEnabled = true;
        Assert.Equal(SwitchState.On, Row(padlock, config).State);
        Assert.DoesNotContain("nothing", Row(padlock, config).Line);
    }

    /// <summary>The row must tell the same story as the gate.</summary>
    [Theory]
    [InlineData(Padlock.Admin, Risk.Admin)]
    [InlineData(Padlock.Publish, Risk.Publish)]
    public void A_row_with_no_effect_is_one_the_gate_refuses(Padlock padlock, Risk risk)
    {
        foreach (var changes in new[] { false, true })
        {
            var config = new HeronConfig { WriteEnabled = changes, AdminEnabled = true, PublishEnabled = true };
            Assert.Equal(Permissions.Refusal(risk, config) == null, Row(padlock, config).State == SwitchState.On);
        }
    }

    [Fact]
    public void A_held_padlock_says_so_and_the_two_questions_are_never_held()
    {
        var config = new HeronPadlocks(new FakePolicy { Holds = new PolicyHolds(true, true, true) }).Snapshot(new HeronConfig());
        foreach (var padlock in new[] { Padlock.Changes, Padlock.Admin, Padlock.Publish })
        {
            var row = Row(padlock, config);
            Assert.Equal("HELD", row.Word);
            Assert.False(row.On);
            Assert.Equal("A Windows policy on this PC holds this off.", row.Line);
            Assert.EndsWith("held off", row.Spoken);
            Assert.Contains("administrator", row.ToolTip);
        }
        Assert.Equal(SwitchState.Off, Row(Padlock.AskToKeep, config).State);
        Assert.Equal(SwitchState.On, Row(Padlock.EraseQuestion, config).State);
    }

    [Fact]
    public void A_screen_reader_hears_which_switch_and_its_state()
    {
        var config = new HeronConfig { WriteEnabled = true };
        Assert.Equal("Changes, ON", Row(Padlock.Changes, config).Spoken);
        Assert.Equal("Ask to Keep, OFF", Row(Padlock.AskToKeep, config).Spoken);
        Assert.Equal("Ask before keeping erased objects, ON", Row(Padlock.EraseQuestion, config).Spoken);
    }

    /// <summary>"Heron can draw" beside OFF read as if it could.</summary>
    [Fact]
    public void A_padlocks_line_is_true_beside_off_and_on()
    {
        foreach (var padlock in new[] { Padlock.Changes, Padlock.Admin, Padlock.Publish })
            Assert.StartsWith("Lets Heron ", Row(padlock, new HeronConfig()).Line);
    }

    [Fact]
    public void The_two_questions_keep_their_lines()
    {
        var on = new HeronConfig { AskBeforeKeeping = true };
        Assert.Equal("Shows each change first: Keep it or Discard it.", Row(Padlock.AskToKeep, on).Line);
        Assert.Equal("Keeping the rest of this job without asking.", Row(Padlock.AskToKeep, on, rest: true).Line);
        Assert.Equal("Shows each change first: Keep it or Discard it.", Row(Padlock.AskToKeep, new HeronConfig(), rest: true).Line);

        Assert.StartsWith("After a job erases anything", Row(Padlock.EraseQuestion, new HeronConfig()).Line);
        Assert.EndsWith("On again at the next AutoCAD start.", Row(Padlock.EraseQuestion, new HeronConfig { AskBeforeErasing = false }).Line);
        Assert.EndsWith("This PC's administrator setting starts it off.",
            Row(Padlock.EraseQuestion, new HeronConfig { AskBeforeErasing = false, EraseQuestionOffByPolicy = true }).Line);
        Assert.EndsWith("Off at every start on this PC.",
            Row(Padlock.EraseQuestion, new HeronConfig { AskBeforeErasing = false, Held = new PolicyHolds(false, false, false, true) }).Line);
    }

    [Fact]
    public void Each_Alt_letter_is_used_once_and_the_name_is_unchanged()
    {
        var names = All.Select(SettingsRows.AccessName).Append(SettingsRows.CloseAccessName).ToArray();
        var letters = names.Select(n => char.ToUpperInvariant(n[n.IndexOf('_') + 1])).ToArray();
        Assert.Equal(letters.Length, letters.Distinct().Count());
        foreach (var padlock in All) Assert.Equal(SettingsRows.Name(padlock), SettingsRows.AccessName(padlock).Replace("_", ""));
    }

    [Fact]
    public void The_error_line_says_the_state_read_back()
    {
        Assert.Equal("Could not change Changes: it is still OFF. Boom.", SettingsRows.Problem(Padlock.Changes, false, false, "Boom."));
        Assert.Equal("Changes is now ON, but a step after it failed. Boom.", SettingsRows.Problem(Padlock.Changes, false, true, "Boom."));
    }

    [Fact]
    public void The_window_says_the_padlocks_go_back_and_does_not_say_it_of_the_erase_question()
    {
        foreach (var name in new[] { "Changes", "Admin", "Publish", "Ask to Keep" }) Assert.Contains(name, SettingsRows.BackToOff);
        Assert.DoesNotContain("erase", SettingsRows.BackToOff);
    }

    [Fact]
    public void Only_a_real_difference_redraws_a_row()
    {
        var config = new HeronConfig { AskBeforeKeeping = true };
        Assert.True(Row(Padlock.AskToKeep, config).Same(Row(Padlock.AskToKeep, config)));
        Assert.False(Row(Padlock.AskToKeep, config).Same(Row(Padlock.AskToKeep, config, rest: true)));
        Assert.False(Row(Padlock.AskToKeep, config).Same(null));
    }
}

/// <summary>Where the window opens, and the two numbers it remembers (D-170, #353).</summary>
public class WindowPlaceTests : IDisposable
{
    private static readonly PixelBox Main = new(0, 0, 1920, 1040);
    private static readonly PixelBox LeftScreen = new(-2560, -200, 2560, 1400);
    private static readonly PixelBox Acad = Main;
    private readonly string _folder = Path.Combine(Path.GetTempPath(), "heron-place-" + Guid.NewGuid().ToString("N"));

    public WindowPlaceTests() => Directory.CreateDirectory(_folder);

    public void Dispose() => Directory.Delete(_folder, true);

    private string Written(string content)
    {
        var path = Path.Combine(_folder, "place.json");
        File.WriteAllText(path, content);
        return path;
    }

    private static (int, int)? Open(PixelBox? saved, PixelBox? owner, params PixelBox[] screens)
    {
        var box = WindowPlace.Open(saved, owner, 500, 600, screens);
        return box is PixelBox b ? (b.Left, b.Top) : null;
    }

    private static PixelBox At(int left, int top) => new(left, top, 0, 0);

    [Fact]
    public void The_first_time_it_opens_in_the_middle_of_AutoCAD()
    {
        Assert.Equal((710, 220), Open(null, Acad, Main));
        Assert.Equal((-1530, 200), Open(null, LeftScreen, Main, LeftScreen));
    }

    [Fact]
    public void It_opens_where_it_was_left_on_any_screen()
    {
        Assert.Equal((100, 50), Open(At(100, 50), Acad, Main));
        Assert.Equal((-2000, -150), Open(At(-2000, -150), Acad, Main, LeftScreen));
    }

    [Fact]
    public void Partly_off_a_screen_it_is_moved_whole_onto_it()
    {
        Assert.Equal((1420, 440), Open(At(1800, 900), Acad, Main));
        Assert.Equal((0, 0), Open(At(-300, -40), Acad, Main));
    }

    [Fact]
    public void A_screen_that_is_gone_means_the_middle_of_AutoCAD()
    {
        Assert.Equal((710, 220), Open(At(-2000, -150), Acad, Main));
        Assert.Equal((710, 220), Open(At(100000, 100000), Acad, Main));
    }

    [Fact]
    public void A_minimised_or_unknown_AutoCAD_means_the_middle_of_the_main_screen()
    {
        Assert.Equal((710, 220), Open(null, new PixelBox(-32000, -32000, 160, 28), Main, LeftScreen));
        Assert.Equal((710, 220), Open(null, null, Main, LeftScreen));
    }

    [Fact]
    public void One_bigger_than_the_screen_keeps_its_top_left_corner_there()
    {
        var small = new PixelBox(0, 40, 400, 300);
        Assert.Equal((0, 40), Open(At(50, 50), Acad, small));
        Assert.Equal((0, 40), Open(null, small, small));
    }

    [Fact]
    public void With_no_screens_known_Windows_decides() => Assert.Null(Open(At(1, 1), Acad));

    [Fact]
    public void The_corner_is_saved_and_read_back_negative_too()
    {
        var path = Path.Combine(_folder, "new", "place.json");
        Assert.True(WindowPlaceFile.Save(path, -2000, 35));
        Assert.True(WindowPlaceFile.Save(path, -2001, 36));
        var read = WindowPlaceFile.Load(path)!.Value;
        Assert.Equal((-2001, 36), (read.Left, read.Top));
        Assert.Single(Directory.GetFiles(Path.GetDirectoryName(path)!));
    }

    [Theory]
    [InlineData("")]
    [InlineData("not json")]
    [InlineData("[1, 2]")]
    [InlineData("{}")]
    [InlineData("{\"left\": 5}")]
    [InlineData("{\"left\": \"5\", \"top\": 5}")]
    [InlineData("{\"left\": true, \"top\": 5}")]
    [InlineData("{\"left\": 2.5, \"top\": 5}")]
    [InlineData("{\"left\": 1e400, \"top\": 5}")]
    [InlineData("{\"left\": 99999999, \"top\": 5}")]
    [InlineData("{\"left\": -2147483648, \"top\": 5}")]
    [InlineData("{\"left\": NaN, \"top\": 5}")]
    public void A_damaged_or_edited_file_is_ignored(string content) => Assert.Null(WindowPlaceFile.Load(Written(content)));

    [Fact]
    public void A_missing_or_huge_file_is_ignored()
    {
        Assert.Null(WindowPlaceFile.Load(Path.Combine(_folder, "none.json")));
        Assert.Null(WindowPlaceFile.Load(Written("{\"left\": 1, \"top\": 2}" + new string(' ', 5000))));
    }

    [Fact]
    public void A_failed_save_says_so_and_leaves_nothing_behind()
    {
        // The target is a folder, so the swap must fail.
        var blocked = Path.Combine(_folder, "blocked");
        Directory.CreateDirectory(blocked);
        Assert.False(WindowPlaceFile.Save(blocked, 1, 2));
        Assert.Empty(Directory.GetFiles(_folder));
        Assert.False(WindowPlaceFile.Save(Path.Combine(_folder, "x.json"), int.MinValue, 0));
    }

    /// <summary>D-59: whatever is written in this file, no switch can come out of it, and none goes in.</summary>
    [Fact]
    public void The_file_holds_two_numbers_and_never_a_switch()
    {
        var path = Written("{\"left\": 7, \"top\": 8, \"write.enabled\": true, \"admin.enabled\": true, \"publish.enabled\": true}");
        Assert.Equal(7, WindowPlaceFile.Load(path)!.Value.Left);
        Assert.True(WindowPlaceFile.Save(path, 9, 10));
        Assert.Equal("{\"left\": 9, \"top\": 10}", File.ReadAllText(path).Trim());
        Assert.NotEqual(Path.GetFullPath(HeronConfig.DefaultPath), Path.GetFullPath(WindowPlaceFile.SettingsWindowPath));
        Assert.NotEqual(Path.GetFileName(HeronConfig.DefaultPath), Path.GetFileName(WindowPlaceFile.SettingsWindowPath));
    }
}
