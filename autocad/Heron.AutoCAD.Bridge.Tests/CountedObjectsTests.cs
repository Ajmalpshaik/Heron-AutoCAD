using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>What was counted is named by type and command, and naming never changes the count (D-162).</summary>
public class CountedObjectsTests
{
    private readonly JobChanges _changes = new();

    public CountedObjectsTests() => _changes.Begin("j1", Risk.Change);

    private static Func<CountedNote> Is(string type, string during = "") => () => new CountedNote(type, during);

    private ChangeReport Report()
    {
        var report = _changes.Read("j1")!;
        // Whatever happened: the rows add up to the counts, always.
        Assert.Equal(report.Modified, report.Objects.Where(r => r.What == "modified").Sum(r => r.Count));
        Assert.Equal(report.Erased, report.Objects.Where(r => r.What == "erased").Sum(r => r.Count));
        return report;
    }

    [Fact]
    public void Changed_and_erased_objects_are_grouped_by_type_and_command()
    {
        _changes.Appended("N1");
        _changes.Modified("T1", "", Is("table"));
        _changes.Modified("V1", "", Is("viewport", "AUTOLISP"));
        _changes.Modified("V2", "", Is("viewport", "AUTOLISP"));
        _changes.Erased("L1", true, "", Is("line", "ERASE"));
        var rows = Report().Objects;
        Assert.Equal(3, rows.Length); // what was added is the job's own answer to give
        Assert.Equal(("modified", "viewport", 2, "AUTOLISP"), (rows[0].What, rows[0].Type, rows[0].Count, rows[0].During));
        Assert.Equal(new[] { "V1", "V2" }, rows[0].Handles);
        Assert.Equal(("modified", "table", 1, ""), (rows[1].What, rows[1].Type, rows[1].Count, rows[1].During));
        Assert.Equal(("erased", "line", 1, "ERASE"), (rows[2].What, rows[2].Type, rows[2].Count, rows[2].During));
    }

    [Fact]
    public void An_object_changed_and_then_erased_is_named_once_as_erased()
    {
        _changes.Modified("V1", "", Is("viewport"));
        _changes.Erased("V1", true, "", Is("viewport", "ERASE"));
        _changes.Modified("V1", "", Is("viewport"));
        _changes.Erased("V1", true, "", Is("viewport"));
        var row = Assert.Single(Report().Objects);
        Assert.Equal(("erased", 1, "ERASE"), (row.What, row.Count, row.During));
    }

    [Fact]
    public void An_object_changed_erased_and_brought_back_is_still_changed()
    {
        // It used to drop out of the count altogether: a change hidden.
        _changes.Modified("V1", "", Is("viewport", "MOVE"));
        _changes.Erased("V1", true, "", Is("viewport", "ERASE"));
        _changes.Erased("V1", false, "", Is("viewport", "UNDO"));
        var report = Report();
        Assert.Equal((1, 0), (report.Modified, report.Erased));
        Assert.Equal("MOVE", Assert.Single(report.Objects).During);
    }

    [Fact]
    public void An_object_made_in_one_drawing_never_hides_an_erase_in_another()
    {
        // Every new drawing hands out the same handles.
        _changes.Appended("2F", "A");
        _changes.RecordMade("30", "A");
        _changes.Erased("2F", true, "B", Is("line"));
        _changes.Erased("30", true, "B", Is("layer"));
        var report = Report();
        Assert.Equal((1, 2), (report.Added, report.Erased));
        Assert.Equal(new[] { "2F", "30" }, report.AllErasedHandles); // handles as the server knows them
        Assert.Equal(new[] { "2F" }, report.AddedHandles);
    }

    [Fact]
    public void The_same_handle_changed_in_two_drawings_is_two_changes()
    {
        _changes.Modified("2F", "A", Is("line"));
        _changes.Modified("2F", "B", Is("line"));
        Assert.Equal(new[] { "2F", "2F" }, Report().ModifiedHandles);
    }

    [Fact]
    public void An_object_that_cannot_say_what_it_is_is_still_counted()
    {
        _changes.Modified("X1", "", () => throw new InvalidOperationException("no class"));
        _changes.Erased("X2", true, "", () => throw new InvalidOperationException("no class"));
        _changes.Erased("X3", true);
        var report = Report();
        Assert.Equal((1, 2), (report.Modified, report.Erased));
        Assert.All(report.Objects, r => Assert.Equal("object", r.Type));
    }

    [Fact]
    public void An_object_is_asked_what_it_is_only_once()
    {
        // A grip drag modifies one object hundreds of times.
        var asked = 0;
        for (var i = 0; i < 500; i++) _changes.Modified("V1", "", () => { asked++; return new CountedNote("viewport", ""); });
        Assert.Equal(1, asked);
        Assert.Equal(1, Report().Modified);
    }

    [Fact]
    public void Many_kinds_and_many_objects_still_add_up()
    {
        for (var i = 0; i < 900; i++) _changes.Modified(i.ToString("X"), "", Is("kind" + i % 45));
        var report = Report();
        Assert.Equal(900, report.Modified);
        Assert.Equal(CountedRows.MostRows, report.Objects.Length);
        Assert.Equal(CountedRows.Rest, report.Objects.Last().Type);
        Assert.All(report.Objects, r => Assert.InRange(r.Handles.Length, 1, CountedRows.MostHandles));
    }

    [Fact]
    public void A_new_job_starts_with_nothing_named()
    {
        _changes.Modified("V1", "", Is("viewport"));
        _changes.Erased("V1", true, "", Is("viewport"));
        _changes.Begin("j2", Risk.Change);
        _changes.Erased("V1", false);
        var report = _changes.Read("j2")!;
        Assert.Equal((0, 0), (report.Modified, report.Erased));
        Assert.Empty(report.Objects);
    }

    [Fact]
    public void The_erase_question_says_one_kind_of_count_in_words()
    {
        _changes.Erased("V1", true, "", Is("viewport"));
        _changes.Erased("L1", true, "", Is("line", "ERASE"));
        _changes.Erased("L2", true, "", Is("line"));
        _changes.Modified("T1", "", Is("table"));
        var rows = Report().Objects;
        Assert.Equal("2 lines, 1 viewport", CountedRows.Say(rows, "erased"));
        Assert.Equal("1 table", CountedRows.Say(rows, "modified"));
        Assert.Equal("", CountedRows.Say(new CountedRow[0], "erased"));
    }

    [Theory]
    [InlineData("VIEWPORT", "AcDbViewport", "viewport")]
    [InlineData("LWPOLYLINE", "AcDbPolyline", "polyline")]
    [InlineData("INSERT", "AcDbBlockReference", "block reference")]
    [InlineData("layer", "AcDbLayerTableRecord", "layer")]
    // Not known: AutoCAD's own name, never a guess (#338).
    [InlineData("VX_TABLE_RECORD", "AcDbVXTableRecord", "VX_TABLE_RECORD object")]
    [InlineData("", "AcDbVXTableRecord", "AcDbVXTableRecord object")]
    [InlineData(null, null, "object")]
    public void A_type_is_a_plain_word_or_AutoCADs_own_name(string? dxf, string? className, string word) =>
        Assert.Equal(word, ObjectKinds.Word(dxf, className));

    [Theory]
    [InlineData(1, "hatch", "1 hatch")]
    [InlineData(3, "hatch", "3 hatches")]
    [InlineData(2, "body", "2 bodies")]
    [InlineData(2, "ray", "2 rays")]
    [InlineData(44, "viewport", "44 viewports")]
    public void A_count_reads_as_a_sentence_would(int count, string word, string said) =>
        Assert.Equal(said, ObjectKinds.Count(count, word));
}
