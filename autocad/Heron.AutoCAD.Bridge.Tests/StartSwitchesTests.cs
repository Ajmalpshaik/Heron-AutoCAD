using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>The modeller's own default for the switches (D-193). Nothing here writes the registry.</summary>
public class StartSwitchesTests
{
    private const string Me = "S-1-5-21-1111111111-222222222-3333333333-1001";
    private static readonly StartSwitches Owner = new(changes: true, admin: true, publish: true, askToKeep: false, eraseQuestion: false);

    private static HeronConfig Start(StartSwitches? saved, IHeronPolicy? policy = null) =>
        new HeronPadlocks(policy ?? new NoPolicy(), saved).Snapshot(new HeronConfig());

    [Fact]
    public void Nothing_saved_is_the_safe_start_as_before()
    {
        Assert.True(StartSwitches.From(Start(null)).Same(StartSwitches.Safe));
        Assert.True(StartSwitches.From(new HeronPadlocks(new NoPolicy()).Snapshot(new HeronConfig())).Same(StartSwitches.Safe));
    }

    [Fact]
    public void Every_combination_starts_as_it_was_saved()
    {
        for (var i = 0; i < 32; i++)
        {
            var saved = new StartSwitches((i & 1) != 0, (i & 2) != 0, (i & 4) != 0, (i & 8) != 0, (i & 16) != 0);
            var read = StartSwitches.Parse(saved.Text);
            Assert.True(saved.Same(read));
            Assert.True(saved.Same(StartSwitches.From(Start(read))));
        }
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("1")]
    [InlineData(1)]
    [InlineData("Changes=1")]
    [InlineData("changes=1,admin=1,publish=1,asktokeep=0,erasequestion=0")]
    [InlineData("Changes=1,Admin=1,Publish=1,AskToKeep=0,EraseQuestion=2")]
    [InlineData("Changes=1,Admin=1,Publish=1,AskToKeep=0,EraseQuestion=0\n")]
    [InlineData(" Changes=1,Admin=1,Publish=1,AskToKeep=0,EraseQuestion=0")]
    [InlineData("Admin=1,Changes=1,Publish=1,AskToKeep=0,EraseQuestion=0")]
    [InlineData("Changes=1,Admin=1,Publish=1,AskToKeep=0,EraseQuestion=0,More=1")]
    public void Anything_else_there_counts_as_nothing_saved(object? value) => Assert.Null(StartSwitches.Parse(value));

    [Fact]
    public void A_policy_still_holds_a_padlock_off_and_lifting_it_does_not_bring_the_default_back()
    {
        var policy = new FakePolicy { Holds = new PolicyHolds(false, true, true) };
        var padlocks = new HeronPadlocks(policy, Owner);
        Assert.True(padlocks.IsOn(Padlock.Changes));
        Assert.False(padlocks.IsOn(Padlock.Admin));
        Assert.False(padlocks.IsOn(Padlock.Publish));
        policy.Holds = PolicyHolds.None;
        Assert.False(padlocks.IsOn(Padlock.Admin));
        Assert.False(padlocks.IsOn(Padlock.Publish));
    }

    [Fact]
    public void A_click_changes_this_AutoCAD_and_not_the_default()
    {
        var padlocks = new HeronPadlocks(new NoPolicy(), Owner);
        padlocks.TurnOff(Padlock.Admin);
        padlocks.TurnOn(Padlock.EraseQuestion);
        Assert.False(padlocks.IsOn(Padlock.Admin));
        Assert.True(padlocks.IsOn(Padlock.EraseQuestion));
        Assert.True(Start(Owner).AdminEnabled);
    }

    [Fact]
    public void The_modellers_own_default_for_the_erase_question_wins_over_the_policys_start()
    {
        var policy = new FakePolicy { Holds = new PolicyHolds(false, false, false, eraseQuestionOff: true) };
        Assert.False(Start(null, policy).AskBeforeErasing);
        Assert.True(Start(new StartSwitches(true, false, false, false, true), policy).AskBeforeErasing);
    }

    [Fact]
    public void Windows_is_asked_for_one_value_of_this_user_only()
    {
        Assert.Equal(
            "add \"HKLM\\SOFTWARE\\Heron\\AutoCAD\\StartSwitches\" /v " + Me
            + " /t REG_SZ /d Changes=1,Admin=1,Publish=1,AskToKeep=0,EraseQuestion=0 /f /reg:64",
            StartSwitches.RegArguments(Me, Owner));
    }

    [Fact]
    public void The_normal_start_is_saved_by_taking_the_value_away()
    {
        Assert.Equal("delete \"HKLM\\SOFTWARE\\Heron\\AutoCAD\\StartSwitches\" /v " + Me + " /f /reg:64",
            StartSwitches.RegArguments(Me, StartSwitches.Safe));
    }

    [Theory]
    [InlineData("")]
    [InlineData("Everyone")]
    [InlineData("S-1-5-21-1 /d x")]
    [InlineData("S-1-5-21-1\n")]
    public void Only_a_users_number_goes_into_the_command(string user) =>
        Assert.Throws<ArgumentException>(() => StartSwitches.RegArguments(user, Owner));

    [Fact]
    public void Reading_never_throws_and_the_user_has_a_number()
    {
        _ = StartSwitches.Saved();
        Assert.Contains(StartSwitches.User(), StartSwitches.RegArguments(StartSwitches.User(), Owner));
    }

    [Fact]
    public void The_words_say_which_are_on_and_which_are_off()
    {
        Assert.Equal("Changes, Admin and Publish ON; Ask to Keep and the erase question OFF", Owner.Words);
        Assert.Equal("the erase question ON; Changes, Admin, Publish and Ask to Keep OFF", StartSwitches.Safe.Words);
        Assert.Equal("every switch OFF", new StartSwitches(false, false, false, false, false).Words);
        Assert.Equal("every switch ON", new StartSwitches(true, true, true, true, true).Words);
    }

    [Fact]
    public void Settings_says_what_the_next_start_will_be()
    {
        Assert.Equal(SettingsRows.BackToOff, SettingsRows.NextStart(null));
        Assert.Equal("At every AutoCAD start: " + Owner.Words + ".", SettingsRows.NextStart(Owner));
        var off = new HeronConfig { AskBeforeErasing = false };
        Assert.EndsWith("On again at the next AutoCAD start.", SettingsRows.For(Padlock.EraseQuestion, off, false, null).Line);
        Assert.EndsWith("Off at every start: your default.", SettingsRows.For(Padlock.EraseQuestion, off, false, Owner).Line);
    }

    [Fact]
    public void The_button_is_there_only_when_pressing_it_would_change_the_default()
    {
        Assert.False(SettingsRows.CanSave(StartSwitches.Safe, null));
        Assert.True(SettingsRows.CanSave(Owner, null));
        Assert.False(SettingsRows.CanSave(Owner, Owner));
        Assert.True(SettingsRows.CanSave(StartSwitches.Safe, Owner));
    }
}
