using System.IO.Pipes;
using System.Text;
using System.Text.Json;
using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>
/// A job keeps its guard to its real end (the S21b follow-up of D-184): its end may come while its own
/// operation still goes on in AutoCAD, and a job ended by time alone is asked for its quiet seconds.
/// </summary>
public class LongJobTests
{
    private const string Token = "tok";
    private static readonly ChatProcess A = new(100, 1);
    private static readonly ChatProcess B = new(200, 2);
    private readonly HashSet<ChatProcess> _gone = new();
    private readonly FakeHost _host = new();
    private readonly HeronConfig _config = new() { WriteEnabled = true, PublishEnabled = true, AskBeforeKeeping = true };
    private Action? _onClock;
    private string? _command;
    private Exception? _wrong;
    private DateTime _now = new(2026, 12, 26, 9, 0, 0, DateTimeKind.Utc);
    private readonly BridgeProtocol _protocol;

    public LongJobTests() =>
        _protocol = new BridgeProtocol(_host, () => _config, Token, new HeronHold(p => _gone.Contains(p)), Now)
        {
            CurrentCommand = () => _command,
        };

    private DateTime Now()
    {
        _onClock?.Invoke();
        return _now;
    }

    private JsonElement Send(object request, ChatProcess? from = null) =>
        JsonDocument.Parse(_protocol.Handle(JsonSerializer.Serialize(request), from ?? A)).RootElement;

    private JsonElement Begin(string conversation, string job, ChatProcess? from = null, string risk = "publish") => Send(new
    {
        op = "begin", token = Token, conversation, job, tool = "autocad_publish_pdf", risk, summary = "Publish PDF", drawing = "a.dwg",
    }, from);

    private JsonElement End(string conversation, string job, string outcome = "unknown", ChatProcess? from = null) =>
        Send(new { op = "end", token = Token, conversation, job, ok = false, outcome, summary = "Publish PDF", ms = 5 }, from);

    private JsonElement Publish(string conversation, string job, ChatProcess? from = null)
    {
        var reply = Send(new { op = "run", token = Token, conversation, job, operation = "publish_pdf", args = new { } }, from);
        if (_wrong != null) throw new InvalidOperationException("while it published", _wrong);
        return reply;
    }

    /// <summary>AutoCAD publishes, and this happens meanwhile.</summary>
    private void WhilePublishing(Action happens) => _host.OnRun = _ =>
    {
        try
        {
            happens();
        }
        catch (Exception ex)
        {
            _wrong = ex; // the protocol answers for what its host throws: raised again in Publish
        }
        return RunResult.Done(null);
    };

    [Fact]
    public void An_end_that_comes_while_its_own_operation_goes_on_waits_for_it()
    {
        // The server waits five minutes for a PDF and then ends the job. The count and the dialog watch (and for
        // a change the save guard) went off with it, while AutoCAD still published: PdfSwap then knew of no box and put a
        // PDF with a sheet missing in place of the good one (#334).
        Begin("chat-a", "j1");
        var during = -1;
        WhilePublishing(() =>
        {
            _now = _now.AddMinutes(5);
            Assert.True(End("chat-a", "j1").GetProperty("ok").GetBoolean());
            End("chat-a", "j1", "done"); // sent twice: the first one counts
            during = _host.Ended.Count;
        });
        Publish("chat-a", "j1");
        Assert.Equal(0, during);
        var end = Assert.Single(_host.Ended);
        Assert.Equal("j1", end.Job);
        Assert.Equal("unknown", end.Outcome);
        Assert.False(end.Lost);
        End("chat-a", "j1");
        Assert.Single(_host.Ended);
        Assert.False(_protocol.Working);
        Assert.True(Begin("chat-a", "j2").GetProperty("ok").GetBoolean());
    }

    [Fact]
    public void The_end_is_given_on_too_when_the_operation_throws()
    {
        Begin("chat-a", "j1");
        _host.OnRun = _ =>
        {
            End("chat-a", "j1");
            throw new InvalidOperationException("AutoCAD threw");
        };
        Publish("chat-a", "j1");
        Assert.Equal("j1", Assert.Single(_host.Ended).Job);
        Assert.False(_protocol.Working);
    }

    [Fact]
    public void The_dialog_watch_still_knows_the_boxes_when_a_long_publish_comes_back()
    {
        // As AcadJobHost and PublishPdf drive it.
        var watch = new DialogWatch();
        _host.OnBegin = job => watch.Begin(job.Job, new long[0], _now);
        _host.OnEnd = end => watch.End(end.Job);
        Begin("chat-a", "j1");
        IReadOnlyList<string> refused = new string[0];
        WhilePublishing(() =>
        {
            _now = _now.AddMinutes(6);
            End("chat-a", "j1");
            var box = new DialogSeen { Handle = 7, Title = "Missing reference", ClassName = "#32770", OwnerDisabled = true, Enabled = true, Buttons = new DialogButton[0] };
            watch.Look(box, _ => true, _now);
            watch.Look(box, _ => true, _now.AddSeconds(1));
            refused = watch.Refused();
        });
        Publish("chat-a", "j1");
        Assert.Equal(new[] { "Missing reference" }, refused);
        Assert.False(watch.Watching);
    }

    [Fact]
    public void No_job_begins_while_an_earlier_one_of_its_chat_still_works_in_AutoCAD()
    {
        // The add-in knows one job at a time: a status asked during the publish took its watch away.
        Begin("chat-a", "j1");
        JsonElement same = default, other = default;
        WhilePublishing(() =>
        {
            End("chat-a", "j1");
            same = Begin("chat-a", "j2", A, "read").Clone();
            other = Begin("chat-b", "j3", B, "read").Clone();
        });
        Publish("chat-a", "j1");
        Assert.Equal("Busy", same.GetProperty("refusedBy").GetString());
        Assert.Contains("Publish PDF", same.GetProperty("message").GetString());
        Assert.EndsWith(Texts.NothingSent, same.GetProperty("message").GetString());
        Assert.Equal("InUse", other.GetProperty("refusedBy").GetString());
        Assert.Equal("j1", Assert.Single(_host.Begun).Job);
        Assert.True(Begin("chat-a", "j4").GetProperty("ok").GetBoolean());
    }

    [Fact]
    public void Nothing_begins_before_the_add_in_was_told_of_the_kept_end()
    {
        Begin("chat-a", "j1");
        WhilePublishing(() => End("chat-a", "j1"));
        JsonElement then = default;
        _host.OnEnd = _ => then = Begin("chat-a", "j2").Clone();
        Publish("chat-a", "j1");
        Assert.False(then.GetProperty("ok").GetBoolean());
    }

    [Fact]
    public void A_job_whose_end_is_kept_does_nothing_more()
    {
        Begin("chat-a", "j1");
        JsonElement again = default;
        WhilePublishing(() =>
        {
            End("chat-a", "j1");
            again = Send(new { op = "changes", token = Token, conversation = "chat-a", job = "j1" }).Clone();
        });
        Publish("chat-a", "j1");
        Assert.Equal("Job", again.GetProperty("refusedBy").GetString());
    }

    [Fact]
    public void Disconnected_while_it_publishes_the_job_is_ended_once_when_that_is_over()
    {
        Begin("chat-a", "j1");
        WhilePublishing(() =>
        {
            Assert.True(_protocol.Close());
            End("chat-a", "j1");
            _now = _now.AddMinutes(30);
            Assert.False(_protocol.EndLeftJobs());
            _now = _now.AddSeconds(4);
            Assert.False(_protocol.EndLeftJobs());
        });
        Publish("chat-a", "j1");
        Assert.Equal("j1", Assert.Single(_host.Ended).Job);
        Assert.True(_protocol.EndLeftJobs());
        Assert.Single(_host.Ended);
    }

    [Fact]
    public void An_operation_of_half_an_hour_is_no_silence()
    {
        // An older server says nothing while it waits: the twenty minutes count from when the operation came back.
        Begin("chat-a", "j1");
        WhilePublishing(() => _now = _now.AddMinutes(30));
        Publish("chat-a", "j1");
        Assert.Equal(0, _protocol.EndLostJobs());
        _now = _now.Add(BridgeProtocol.LeftQuiet);
        Assert.Equal(0, _protocol.EndLostJobs());
        Assert.False(_protocol.LookSoon);
    }

    /// <summary>The add-in's own lists behind the protocol, as AcadJobHost has them.</summary>
    private (DialogWatch Watch, BannerJobs Banner, ActivityLog Activity) AddIn()
    {
        var watch = new DialogWatch();
        var banner = new BannerJobs();
        var activity = new ActivityLog(() => _now);
        _host.OnBegin = job =>
        {
            watch.Begin(job.Job, new long[0], _now);
            banner.Begin(job, _now);
            activity.Begin(job, _now);
        };
        _host.OnGoesOn = job =>
        {
            watch.GoesOn(job, _now);
            banner.GoesOn(job, _now);
            activity.GoesOn(job);
        };
        return (watch, banner, activity);
    }

    private static DialogSeen Box(long handle, string title) => new()
    {
        Handle = handle, Title = title, ClassName = "#32770", OwnerDisabled = true, Enabled = true, Buttons = new DialogButton[0],
    };

    [Theory]
    [InlineData("ping")] // what a server of D-184 says every four minutes
    [InlineData("changes")] // a step of the work itself
    public void A_batch_of_an_hour_keeps_its_dialog_watch_its_banner_and_the_palettes_busy_sign(string op)
    {
        var addIn = AddIn();
        Begin("chat-a", "j1", null, "change");
        addIn.Watch.Look(Box(1, "First"), _ => true, _now);
        addIn.Watch.Look(Box(1, "First"), _ => true, _now.AddSeconds(1));
        for (var i = 0; i < 15; i++)
        {
            _now = _now.AddMinutes(4);
            Send(new { op, token = Token, conversation = "chat-a", job = "j1" });
            addIn.Watch.Look(null, _ => false, _now);
            Assert.False(addIn.Banner.AllDone(_now));
        }
        Assert.True(addIn.Watch.Watching);
        Assert.True(addIn.Activity.Busy);
        // The box closed in the first minute is still told of at the end.
        Assert.Equal("First", Assert.Single(addIn.Watch.Notes("j1")).Title);
        // Silence still gives it up: a lost end must not keep them for good.
        _now = _now.Add(DialogWatch.MostJob).AddSeconds(1);
        addIn.Watch.Look(null, _ => false, _now);
        Assert.False(addIn.Watch.Watching);
        Assert.True(addIn.Banner.AllDone(_now));
        Assert.False(addIn.Activity.Busy);
    }

    [Fact]
    public void A_publish_of_half_an_hour_keeps_its_watch_with_a_server_that_says_nothing()
    {
        // Server 1.12 and older wait in silence. The timer looks every ten seconds and sees the operation at work.
        var addIn = AddIn();
        Begin("chat-a", "j1");
        WhilePublishing(() =>
        {
            for (var i = 0; i < 6; i++)
            {
                _now = _now.AddMinutes(5);
                if (i == 1) End("chat-a", "j1");
                Assert.Equal(0, _protocol.EndLostJobs());
                addIn.Watch.Look(null, _ => false, _now);
            }
            Assert.True(addIn.Watch.Watching);
        });
        Publish("chat-a", "j1");
        Assert.Single(_host.Ended);
    }

    [Fact]
    public void What_is_not_running_is_not_brought_back_by_a_word_of_it()
    {
        var addIn = AddIn();
        addIn.Watch.GoesOn("j1", _now);
        addIn.Banner.GoesOn("j1", _now);
        addIn.Activity.GoesOn("j1");
        Assert.False(addIn.Watch.Watching);
        Assert.True(addIn.Banner.AllDone(_now));
        Assert.False(addIn.Activity.Busy);
    }

    [Fact]
    public void The_host_is_told_which_chat_a_job_is_of()
    {
        // JobChanges needs it: "undo that" is asked per chat.
        Begin("chat-a", "j1");
        Assert.Equal("chat-a", Assert.Single(_host.Begun).Conversation);
    }

    [Fact]
    public void The_quiet_seconds_begin_only_when_a_job_is_over_the_limit()
    {
        // AutoCAD had been quiet since minute 1, so at minute 20 the job was ended at the first look: a job that
        // reads for a long time over COM is quiet too, and its next step can come within those seconds.
        Begin("chat-a", "j1");
        for (var i = 0; i < 119; i++)
        {
            _now = _now.AddSeconds(10);
            Assert.Equal(0, _protocol.EndLostJobs());
        }
        _now = _now.AddSeconds(10);
        Assert.Equal(0, _protocol.EndLostJobs());
        _now = _now.AddSeconds(2);
        Assert.Equal(0, _protocol.EndLostJobs());
        _now = _now.AddSeconds(1);
        Assert.Equal(1, _protocol.EndLostJobs());
    }

    [Fact]
    public void The_quiet_seconds_begin_anew_after_the_PC_slept()
    {
        Begin("chat-a", "j1");
        _now = _now.Add(HeronHold.MostJob);
        Assert.Equal(0, _protocol.EndLostJobs());
        _now = _now.AddHours(1); // asleep: nobody looked, and nothing could work
        Assert.Equal(0, _protocol.EndLostJobs());
        _now = _now.Add(BridgeProtocol.LeftQuiet);
        Assert.Equal(1, _protocol.EndLostJobs());
    }

    [Fact]
    public void A_command_whose_end_was_never_told_does_not_keep_a_lost_job_for_ever()
    {
        // His Ctrl+S stayed refused, for a job of a chat that was gone.
        var tracker = new CommandTracker();
        Begin("chat-a", "j1");
        tracker.Started("LINE");
        _command = tracker.Current;
        _gone.Add(A);
        Assert.Equal(0, _protocol.EndLostJobs());
        tracker.NoneRuns(); // AutoCAD waits, and CMDACTIVE is 0
        _command = tracker.Current;
        Assert.Equal(1, _protocol.EndLostJobs());
    }

    [Fact]
    public void After_a_disconnect_too()
    {
        Begin("chat-a", "j1");
        _protocol.Close();
        Assert.False(_protocol.EndLeftJobs());
        _now = _now.AddHours(1);
        Assert.False(_protocol.EndLeftJobs());
        _now = _now.Add(BridgeProtocol.LeftQuiet);
        Assert.True(_protocol.EndLeftJobs());
    }

    [Fact]
    public void An_end_that_comes_while_the_lost_jobs_are_ended_is_not_told_twice()
    {
        // Two lost at once: the end of the one arrives while the add-in is told of the other.
        Begin("chat-a", "j1");
        _command = "LINE"; // so that beginning j2 cannot end j1 yet
        Begin("chat-a", "j2");
        _command = null;
        _gone.Add(A);
        _host.OnEnd = end => End("chat-a", end.Job == "j1" ? "j2" : "j1");
        Assert.Equal(2, _protocol.EndLostJobs());
        Assert.Equal(new[] { "j1", "j2" }, _host.Ended.Select(end => end.Job).OrderBy(job => job));
    }

    [Fact]
    public void A_job_ended_by_time_does_not_hold_AutoCAD_three_minutes_more()
    {
        Begin("chat-a", "j1", A);
        _now = _now.Add(HeronHold.MostJob);
        _protocol.EndLostJobs();
        _now = _now.Add(BridgeProtocol.LeftQuiet);
        Assert.Equal(1, _protocol.EndLostJobs());
        Assert.True(Begin("chat-b", "j2", B).GetProperty("ok").GetBoolean());
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public void An_answered_Discard_is_known_before_the_job_can_be_ended_for_its_chat(bool keepQuestion)
    {
        // The chat is gone and the modeller says Discard: whoever ends the job in the next moment must say that
        // it was not taken back.
        _host.Report = new ChangeReport { Erased = 1 };
        _host.Answer = "discard";
        _host.EraseReply = new EraseAnswer { Answer = EraseWords.UndoWhole };
        Begin("chat-a", "j1", A, "change");
        var looking = false;
        _host.OnAsk = () =>
        {
            _gone.Add(A);
            _onClock = () =>
            {
                if (looking) return;
                looking = true;
                _protocol.EndLostJobs(); // the timer, at every moment it could come
                looking = false;
            };
        };
        if (keepQuestion) Send(new { op = "ask_keep", token = Token, conversation = "chat-a", job = "j1", handles = new[] { "A1" } });
        else Send(new { op = "ask_erase", token = Token, conversation = "chat-a", job = "j1", whole = true });
        _protocol.EndLostJobs();
        Assert.Equal(Texts.NotTakenBack, Assert.Single(_host.Ended).Outcome);
    }
}

/// <summary>What BridgeServer hands on and how often it looks, over the real server with a clock of the test's own (S21b).</summary>
[Collection(Alone.Name)]
public class LongJobServerTests : IDisposable
{
    private readonly string _dir = Path.Combine(Path.GetTempPath(), "heron-long-" + Guid.NewGuid().ToString("N"));
    private readonly FakeHost _host = new();
    private readonly BridgeServer _server;
    private long _ahead; // ticks
    private int _looks;

    public LongJobServerTests()
    {
        _server = new BridgeServer(_host, () => new HeronConfig { WriteEnabled = true, PublishEnabled = true }, "26.0", "1.0.0", _dir,
            "heron.autocad.test." + Guid.NewGuid().ToString("N"))
        {
            LostJobsEvery = TimeSpan.FromMilliseconds(500),
            LeftJobsEvery = TimeSpan.FromMilliseconds(50),
            Clock = () => DateTime.UtcNow.AddTicks(Interlocked.Read(ref _ahead)),
            CurrentCommand = () =>
            {
                Interlocked.Increment(ref _looks);
                return null;
            },
        };
    }

    public void Dispose()
    {
        _server.Stop();
        if (Directory.Exists(_dir)) Directory.Delete(_dir, true);
    }

    private JsonElement Ask(string op, string job, string token)
    {
        using var client = new NamedPipeClientStream(".", _server.PipeName, PipeDirection.InOut);
        client.Connect(5000);
        var line = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(new
        {
            op, token, client = "pc", conversation = "chat-a", job, tool = "autocad_publish_pdf", risk = "publish",
            summary = "Publish PDF", drawing = "a.dwg", operation = "publish_pdf", args = new { },
        }) + "\n");
        client.Write(line, 0, line.Length);
        using var reader = new StreamReader(client, Encoding.UTF8);
        return JsonDocument.Parse(reader.ReadLine()!).RootElement.Clone();
    }

    private void OverTheLimit() => Interlocked.Add(ref _ahead, HeronHold.MostJob.Ticks);

    [WindowsFact]
    public void The_server_looks_often_once_a_job_is_over_the_limit()
    {
        _server.Start();
        Ask("begin", "j1", _server.Token!);
        OverTheLimit();
        var before = Volatile.Read(ref _looks);
        // Twice a second would be 5 looks in the 2.5 seconds before the job is ended; every 50 ms is far more.
        Assert.True(SpinWait.SpinUntil(() => Volatile.Read(ref _looks) > before + 12, TimeSpan.FromSeconds(2.5)));
        Assert.True(SpinWait.SpinUntil(() => _host.Ended.Count == 1, TimeSpan.FromSeconds(20)));
    }

    [WindowsFact]
    public void What_is_drawn_reaches_the_rule_that_ends_a_silent_job()
    {
        long drawn = 0;
        var drawing = true;
        _server.Counted = () => Volatile.Read(ref drawing) ? Interlocked.Increment(ref drawn) : Interlocked.Read(ref drawn);
        _server.Start();
        Ask("begin", "j1", _server.Token!);
        OverTheLimit();
        Assert.False(SpinWait.SpinUntil(() => _host.Ended.Count > 0, TimeSpan.FromSeconds(4.5)));
        Volatile.Write(ref drawing, false);
        Assert.True(SpinWait.SpinUntil(() => _host.Ended.Count == 1, TimeSpan.FromSeconds(20)));
    }

    [WindowsFact]
    public void After_a_new_connection_no_job_begins_over_a_publish_that_still_goes_on()
    {
        // The new connection has rules of its own and knew nothing of the old one's work: its first job took
        // the dialog watch and the count away from it.
        using var publishing = new ManualResetEventSlim();
        using var over = new ManualResetEventSlim();
        _host.OnRun = _ =>
        {
            publishing.Set();
            over.Wait(TimeSpan.FromSeconds(30));
            return RunResult.Done(null);
        };
        _server.Start();
        var token = _server.Token!;
        Ask("begin", "j1", token);
        var run = Task.Run(() => Ask("run", "j1", token));
        Assert.True(publishing.Wait(TimeSpan.FromSeconds(10)));
        _server.Stop();
        _server.Start();
        var refused = Ask("begin", "j2", _server.Token!);
        Assert.Equal("Busy", refused.GetProperty("refusedBy").GetString());
        Assert.Contains("Publish PDF", refused.GetProperty("message").GetString());
        over.Set();
        Assert.True(SpinWait.SpinUntil(() => Ask("begin", "j3", _server.Token!).GetProperty("ok").GetBoolean(), TimeSpan.FromSeconds(20)));
        try { run.Wait(TimeSpan.FromSeconds(10)); } catch (AggregateException) { } // its pipe was closed by the disconnect
    }
}
