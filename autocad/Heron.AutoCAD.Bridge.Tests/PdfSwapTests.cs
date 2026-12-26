using System;
using System.IO;
using System.Linq;
using System.Text;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>A PDF published over an earlier one (#334, D-167), on real files.</summary>
public sealed class PdfSwapTests : IDisposable
{
    private readonly string _folder = Path.Combine(Path.GetTempPath(), "heron-swap-" + Guid.NewGuid().ToString("N").Substring(0, 8));
    private readonly string _target;

    public PdfSwapTests()
    {
        Directory.CreateDirectory(_folder);
        _target = Path.Combine(_folder, "M-100 set.pdf");
    }

    public void Dispose()
    {
        foreach (var file in Directory.GetFiles(_folder, "*", SearchOption.AllDirectories)) File.SetAttributes(file, FileAttributes.Normal);
        Directory.Delete(_folder, true);
    }

    private static void Put(string path, string text) => File.WriteAllBytes(path, Encoding.ASCII.GetBytes(text));
    private static string Text(string path) => Encoding.ASCII.GetString(File.ReadAllBytes(path));
    private string[] Names() => Directory.GetFileSystemEntries(_folder).Select(p => Path.GetFileName(p)!).OrderBy(n => n, StringComparer.Ordinal).ToArray();
    private const string Old = "%PDF-1.7 old sheet";
    private const string New = "%PDF-1.7 the new sheet";

    private PdfSwap.Written Make(Action<string> publish, Func<string?>? doubt = null) => PdfSwap.Make(_target, publish, doubt, null, 5);
    private string Refused(Action<string> publish, Func<string?>? doubt = null) => Assert.Throws<RunRefusal>(() => Make(publish, doubt)).Message;

    [Fact]
    public void The_old_pdf_is_replaced_and_nothing_else_is_left()
    {
        Put(_target, Old);
        var earlier = DateTime.UtcNow.AddHours(-1);
        File.SetLastWriteTimeUtc(_target, earlier);
        var asked = "";
        var written = Make(path =>
        {
            asked = path;
            Assert.False(File.Exists(path)); // so AutoCAD has no 'File Exists Alert' to show
            Assert.Equal(Old, Text(_target)); // and the old one is still whole while it plots
            Put(path, New);
        });
        Assert.True(written.Replaced);
        Assert.Null(written.Leftover);
        Assert.Equal(New.Length, written.Bytes);
        Assert.Equal(New, Text(_target));
        Assert.True(File.GetLastWriteTimeUtc(_target) > earlier.AddMinutes(30)); // the server tells the new one by it
        Assert.Equal(new[] { "M-100 set.pdf" }, Names());
        // The PDF's own title may come from its file name, and the swap must stay on one disk.
        Assert.Equal("M-100 set.pdf", Path.GetFileName(asked));
        Assert.Equal(_folder, Path.GetDirectoryName(Path.GetDirectoryName(asked)));
    }

    [Fact]
    public void With_nothing_there_autocad_writes_straight_to_the_path()
    {
        var asked = "";
        var written = Make(path => { asked = path; Put(path, New); });
        Assert.Equal(_target, asked);
        Assert.False(written.Replaced);
        Assert.Equal(new[] { "M-100 set.pdf" }, Names());
    }

    [Theory]
    [InlineData(null, "wrote no PDF")]
    [InlineData("", "empty")]
    [InlineData("half a plot", "not a PDF")]
    public void A_bad_new_pdf_never_replaces_the_old_one(string? content, string why)
    {
        Put(_target, Old);
        var said = Refused(path => { if (content != null) Put(path, content); });
        Assert.Contains(why, said);
        Assert.Contains("is unchanged", said);
        Assert.Equal(Old, Text(_target));
        Assert.Equal(new[] { "M-100 set.pdf" }, Names());
    }

    [Theory]
    [InlineData(null, "wrote no PDF")]
    [InlineData("", "empty")]
    [InlineData("half a plot", "not a PDF")]
    public void A_bad_first_pdf_is_refused_and_not_left_behind(string? content, string why)
    {
        Assert.Contains(why, Refused(path => { if (content != null) Put(path, content); }));
        Assert.Empty(Names());
    }

    [Fact]
    public void A_publisher_that_breaks_leaves_the_old_one_and_no_temporary_file()
    {
        Put(_target, Old);
        var said = Refused(path => { Put(path, "%PDF-1.7 hal"); throw new InvalidOperationException("eNoDevice"); });
        Assert.Contains("eNoDevice", said);
        Assert.Contains("is unchanged", said);
        Assert.Equal(Old, Text(_target));
        Assert.Equal(new[] { "M-100 set.pdf" }, Names());
    }

    [WindowsFact]
    public void An_old_pdf_open_in_a_viewer_stays_and_the_new_one_is_kept_beside_it()
    {
        Put(_target, Old);
        Put(Path.Combine(_folder, "M-100 set (new).pdf"), "from an earlier try");
        string said;
        using (new FileStream(_target, FileMode.Open, FileAccess.Read, FileShare.Read))
            said = Refused(path => Put(path, New));
        Assert.Contains("NOT replaced", said);
        Assert.Contains("close it", said);
        Assert.Contains("M-100 set (new 2).pdf", said);
        Assert.Equal(Old, Text(_target));
        Assert.Equal(New, Text(Path.Combine(_folder, "M-100 set (new 2).pdf")));
        Assert.Equal(new[] { "M-100 set (new 2).pdf", "M-100 set (new).pdf", "M-100 set.pdf" }, Names());
    }

    [WindowsFact]
    public void A_viewer_that_opened_the_new_one_by_itself_does_not_stop_it()
    {
        Put(_target, Old);
        FileStream? viewer = null;
        try
        {
            var written = Make(path => { Put(path, New); viewer = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read); });
            Assert.True(written.Replaced);
            Assert.Equal(New, Text(_target));
            Assert.Contains("delete it by hand", written.Leftover); // the viewer still holds its copy
        }
        finally
        {
            viewer?.Dispose();
        }
    }

    [Fact]
    public void A_box_heron_closed_keeps_both()
    {
        Put(_target, Old);
        var said = Refused(path => Put(path, New), () => "NOT replaced: AutoCAD opened 'Plot'.");
        Assert.StartsWith("NOT replaced: AutoCAD opened 'Plot'.", said);
        Assert.Equal(Old, Text(_target));
        Assert.Equal(New, Text(Path.Combine(_folder, "M-100 set (new).pdf")));
    }

    [WindowsFact]
    public void A_read_only_pdf_is_refused_before_anything_is_plotted()
    {
        Put(_target, Old);
        File.SetAttributes(_target, FileAttributes.ReadOnly);
        Assert.Contains("read-only", Refused(_ => Assert.Fail("plotted")));
        Assert.Equal(Old, Text(_target));
    }

    [WindowsFact]
    public void A_path_with_no_room_for_the_temporary_folder_is_refused_before_plotting()
    {
        var target = Path.Combine(_folder, new string('x', PdfSwap.LongestPath - _folder.Length - 6) + ".pdf");
        Put(target, Old);
        var said = Assert.Throws<RunRefusal>(() => PdfSwap.Make(target, _ => Assert.Fail("plotted"), null, null, 5)).Message;
        Assert.Contains("too long", said);
        Assert.Equal(Old, Text(target));
    }

    [Fact]
    public void A_swap_that_breaks_half_way_puts_the_old_one_back()
    {
        // What Windows' ReplaceFile can leave: the old file renamed, the new one not in its place.
        Put(_target, Old);
        var said = Assert.Throws<RunRefusal>(() => PdfSwap.Make(_target, path => Put(path, New), null, (_, target, spare) =>
        {
            File.Move(target, spare);
            throw new IOException("the network went away");
        }, 5)).Message;
        Assert.Contains("the network went away", said);
        Assert.Contains("is unchanged", said);
        Assert.Equal(Old, Text(_target));
        Assert.Equal(new[] { "M-100 set (new).pdf", "M-100 set.pdf" }, Names());
    }

    [Fact]
    public void An_old_one_that_cannot_go_back_is_never_deleted()
    {
        Put(_target, Old);
        var said = Assert.Throws<RunRefusal>(() => PdfSwap.Make(_target, path => Put(path, New), null, (_, target, spare) =>
        {
            File.Move(target, spare);
            Directory.CreateDirectory(target); // nothing can be put back at that name
            throw new IOException("lost");
        }, 5)).Message;
        Assert.Contains("It is safe in '", said);
        var kept = Directory.GetFiles(_folder, "M-100 set (old).pdf", SearchOption.AllDirectories).Single();
        Assert.Contains(kept, said);
        Assert.Equal(Old, Text(kept));
    }
}
