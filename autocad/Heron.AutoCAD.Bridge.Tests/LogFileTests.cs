using System.Diagnostics;
using System.Text.RegularExpressions;
using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>One log file a day that several AutoCADs write in at once (D-177).</summary>
public class LogFileTests : IDisposable
{
    private readonly string _dir = Path.Combine(Path.GetTempPath(), "heron-log-" + Guid.NewGuid().ToString("N"));
    private string File1 => Path.Combine(_dir, "logs", "addin-20261226.log");

    public void Dispose()
    {
        if (Directory.Exists(_dir)) Directory.Delete(_dir, true);
    }

    [Fact]
    public void A_line_says_which_AutoCAD_wrote_it()
    {
        var at = new DateTime(2026, 12, 26, 9, 15, 1, 123, DateTimeKind.Utc);
        Assert.Equal("09:15:01.123 [12345:1] begin x", LogFile.Line(at, 12345, 1, "begin x"));
    }

    [Fact]
    public void Several_AutoCADs_writing_at_once_lose_and_tear_no_line()
    {
        // Each has its own LogFile, as each AutoCAD has: Windows locks per opened file, not per program.
        const int Lines = 300;
        var writers = Enumerable.Range(1, 4).Select(process => new Thread(() =>
        {
            var log = new LogFile(() => File1, process);
            for (var i = 0; i < Lines; i++) log.Write("line " + i);
            // A line kept because the file was in use goes out with a later one.
            for (var i = 0; i < 20; i++)
            {
                Thread.Sleep(20);
                log.Write("done");
            }
        })).ToList();
        writers.ForEach(t => t.Start());
        writers.ForEach(t => t.Join());
        var lines = File.ReadAllLines(File1);
        Assert.All(lines, line => Assert.Matches(@"^\d\d:\d\d:\d\d\.\d{3} \[\d+:\d+\] (line \d+|done)$", line));
        foreach (var process in Enumerable.Range(1, 4))
        {
            var mine = lines.Where(l => l.Contains(" [" + process + ":")).Select(l => Regex.Match(l, @"line (\d+)$"))
                .Where(m => m.Success).Select(m => int.Parse(m.Groups[1].Value));
            Assert.Equal(Enumerable.Range(0, Lines), mine); // all of them, in order
        }
    }

    [WindowsFact]
    public void A_line_met_by_a_locked_file_is_written_later_and_AutoCAD_does_not_wait()
    {
        var log = new LogFile(() => File1, 7);
        log.Write("first");
        using (new FileStream(File1, FileMode.Open, FileAccess.Read, FileShare.None))
        {
            var clock = Stopwatch.StartNew();
            for (var i = 0; i < 50; i++) log.Write("held " + i);
            Assert.True(clock.Elapsed < TimeSpan.FromSeconds(2), clock.Elapsed.ToString());
        }
        log.Write("last");
        var lines = File.ReadAllLines(File1);
        Assert.Equal(52, lines.Length);
        Assert.EndsWith("] held 0", lines[1]);
        Assert.EndsWith("] last", lines[51]);
    }

    [WindowsFact]
    public void Too_many_kept_lines_are_said_not_hidden()
    {
        var log = new LogFile(() => File1, 7);
        log.Write("first");
        using (new FileStream(File1, FileMode.Open, FileAccess.Read, FileShare.None))
            for (var i = 0; i < LogFile.MostKept + 3; i++) log.Write("held");
        log.Write("last");
        Assert.Contains("4 older line(s) lost", File.ReadAllText(File1));
    }

    [Fact]
    public void Lines_of_an_older_plug_in_stay_as_they_are_and_the_new_ones_follow()
    {
        Directory.CreateDirectory(Path.GetDirectoryName(File1)!);
        File.WriteAllText(File1, "09:00:00.000 [1] begin old" + Environment.NewLine);
        new LogFile(() => File1, 7).Write("begin new");
        var lines = File.ReadAllLines(File1);
        Assert.Equal("09:00:00.000 [1] begin old", lines[0]);
        Assert.EndsWith("] begin new", lines[1]);
    }

    [Fact]
    public void A_folder_that_cannot_be_made_never_throws()
    {
        Directory.CreateDirectory(_dir);
        File.WriteAllText(Path.Combine(_dir, "logs"), "a file where the folder should be");
        new LogFile(() => File1, 7).Write("x");
    }
}
