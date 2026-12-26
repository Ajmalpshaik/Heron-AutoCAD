using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>The erase question's words (D-50), and the whole-change question for replace jobs (D-136).</summary>
public class EraseWordsTests
{
    private const string Setting = "Ask before keeping erased objects";

    [Fact]
    public void The_usual_question_never_says_Heron_did_the_erasing()
    {
        // Every tool but the four replace tools keeps exactly this box (D-136). It counts every
        // erase while the job ran, the modeller's own too (#302), so it says that (D-162).
        var words = EraseWords.For(2, whole: false, Setting);
        Assert.Equal("2 objects were erased while this job ran.", words.Headline);
        Assert.Equal("Bring them back", words.DefaultChoice);
        Assert.Equal("Every one of them comes back as it was, also one you erased yourself in that time. The rest of the job stays.", words.DefaultNote);
        Assert.Equal("Keep them erased", words.KeepChoice);
        Assert.Equal("They stay erased, with the rest of the job.", words.KeepNote);
        Assert.Equal("Nothing is erased for good until you say so.", words.Note);
        Assert.Equal("Esc or closing this window brings them back. To stop this question, turn off \"" + Setting + "\" in Settings.", words.Footer);
        Assert.Equal("1 object was erased while this job ran.", EraseWords.For(1, false, Setting).Headline);
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void Both_questions_name_what_was_erased_when_it_is_known(bool whole)
    {
        var words = EraseWords.For(2, whole, Setting, "1 polyline, 1 viewport");
        Assert.Contains("Erased: 1 polyline, 1 viewport.", words.Note);
        Assert.EndsWith("Nothing is erased for good until you say so.", words.Note);
        Assert.DoesNotContain("Erased:", EraseWords.For(2, whole, Setting).Note);
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void Both_questions_say_the_modellers_own_work_goes_back_too(bool whole)
    {
        var words = EraseWords.For(2, whole, Setting, "2 lines");
        Assert.Contains("you", words.DefaultNote);
        Assert.Contains("yourself in that time", words.DefaultNote);
        foreach (var text in new[] { words.Headline, words.DefaultNote, words.KeepNote, words.Note, words.Footer })
            Assert.DoesNotContain("Heron erased", text);
    }

    [Fact]
    public void The_whole_change_question_asks_keep_the_change_or_undo_the_whole_change()
    {
        var words = EraseWords.For(1, whole: true, Setting);
        Assert.Equal("Keep the change, or undo the whole change?", words.Headline);
        Assert.Equal("Undo the whole change", words.DefaultChoice);
        Assert.Contains("exactly as it was before this job", words.DefaultNote);
        Assert.Contains("Nothing is left doubled", words.DefaultNote);
        Assert.Equal("Keep the change", words.KeepChoice);
        Assert.StartsWith("1 object was erased while this job ran.", words.Note);
        Assert.StartsWith("Esc or closing this window undoes the whole change.", words.Footer);
        Assert.Contains(Setting, words.Footer);
        Assert.StartsWith("3 objects were erased while this job ran.", EraseWords.For(3, true, Setting).Note);
    }

    [Fact]
    public void The_whole_change_question_never_promises_to_bring_only_the_erased_back()
    {
        var words = EraseWords.For(4, whole: true, Setting);
        foreach (var text in new[] { words.Headline, words.DefaultChoice, words.DefaultNote, words.Footer })
            Assert.DoesNotContain("brings them back", text);
    }
}
