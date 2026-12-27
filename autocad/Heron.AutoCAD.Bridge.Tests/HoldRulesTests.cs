using System.Text.Json;
using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>What the one-chat hold says and does through the protocol (#316, #343, D-165).</summary>
public class HoldRulesTests
{
    private const string Token = "tok";
    private readonly FakeHost _host = new();
    private readonly HeronConfig _config = new() { WriteEnabled = true };
    private DateTime _now = new(2026, 12, 26, 9, 0, 0, DateTimeKind.Utc);
    private readonly BridgeProtocol _protocol;

    public HoldRulesTests() =>
        _protocol = new BridgeProtocol(_host, () => _config, Token, new HeronHold(), () => _now);

    private JsonElement Send(object request) => JsonDocument.Parse(_protocol.Handle(JsonSerializer.Serialize(request))).RootElement;

    private JsonElement Begin(string conversation, string job) => Send(new
    {
        op = "begin", token = Token, conversation, job, tool = "autocad_draw_line", risk = "change", summary = "Draw Line", drawing = "a.dwg",
    });

    private JsonElement End(string conversation, string job) => Send(new
    {
        op = "end", token = Token, conversation, job, ok = true, outcome = "done", summary = "Draw Line", ms = 5,
    });

    private string Refusal(string conversation = "chat-b", string job = "j9")
    {
        var reply = Begin(conversation, job);
        Assert.Equal("InUse", reply.GetProperty("refusedBy").GetString());
        return reply.GetProperty("message").GetString()!;
    }

    [Fact]
    public void The_refusal_says_when_it_was_last_used_and_how_to_free_it()
    {
        Begin("chat-a", "j1");
        End("chat-a", "j1");
        _now = _now.AddSeconds(40);
        var words = Refusal();
        Assert.StartsWith("This AutoCAD is in use by another chat.", words);
        Assert.Contains("40 s ago", words);
        Assert.Contains("3 quiet minutes", words);
        Assert.Contains("Free this AutoCAD", words);
        Assert.Contains("HERONFREE", words);
        Assert.EndsWith(Texts.NothingSent, words);
    }

    [Fact]
    public void Ending_a_job_does_not_take_back_a_hold_the_modeller_freed()
    {
        Begin("chat-a", "j1");
        Assert.Equal(HoldFree.Freed, _protocol.Hold.Free());
        End("chat-a", "j1");
        Assert.True(Begin("chat-b", "j2").GetProperty("ok").GetBoolean());
    }

    [Fact]
    public void Another_chat_cannot_get_in_while_the_modeller_is_being_asked()
    {
        // Discard sends UNDO Back: a job of another chat begun meanwhile would go with it.
        _config.AskBeforeKeeping = true;
        Begin("chat-a", "j1");
        JsonElement? other = null;
        _host.OnAsk = () =>
        {
            _now = _now.AddMinutes(12); // the modeller was away from the PC
            other = Begin("chat-b", "j2");
        };
        Send(new { op = "ask_keep", token = Token, conversation = "chat-a", job = "j1", summary = "Draw Line", handles = new string[0] });
        Assert.Equal("InUse", other!.Value.GetProperty("refusedBy").GetString());
        // And straight after: the undo comes next.
        Refusal();
    }

    [Fact]
    public void Another_chat_cannot_get_in_while_the_erase_question_is_open()
    {
        _host.Report = new ChangeReport { Erased = 1 };
        Begin("chat-a", "j1");
        JsonElement? other = null;
        _host.OnAsk = () =>
        {
            _now = _now.AddMinutes(12);
            other = Begin("chat-b", "j2");
        };
        Send(new { op = "ask_erase", token = Token, conversation = "chat-a", job = "j1", summary = "Erase" });
        Assert.Equal("InUse", other!.Value.GetProperty("refusedBy").GetString());
    }
}

/// <summary>The hold itself, with the processes behind the chats faked (#316, D-165).</summary>
public class HoldProcessTests
{
    private static readonly DateTime T0 = new(2026, 12, 26, 9, 0, 0, DateTimeKind.Utc);
    private static readonly ChatProcess A = new(100, 1);
    private static readonly ChatProcess B = new(200, 2);

    /// <summary>Processes that are gone, and ones Windows will not say anything about.</summary>
    private readonly HashSet<ChatProcess> _gone = new();
    private readonly HashSet<ChatProcess> _hidden = new();

    private HeronHold Hold() => new(process => _hidden.Contains(process) ? null : _gone.Contains(process));

    [Fact]
    public void The_hold_of_a_chat_whose_process_is_gone_is_let_go_at_once()
    {
        var hold = Hold();
        hold.TryTake("chat-a", T0, A);
        Assert.False(hold.TryTake("chat-b", T0.AddSeconds(5), B));
        _gone.Add(A);
        Assert.Equal(HoldLook.Free, hold.Look("chat-b", T0.AddSeconds(6)).State);
        Assert.True(hold.TryTake("chat-b", T0.AddSeconds(6), B));
        Assert.Equal("chat-b", hold.Holder);
    }

    [Fact]
    public void A_running_operation_is_never_broken_even_when_its_chat_is_gone()
    {
        var hold = Hold();
        Assert.True(hold.TryPin("chat-a", T0, A));
        _gone.Add(A);
        Assert.False(hold.TryTake("chat-b", T0.AddMinutes(10), B));
        hold.Unpin(T0.AddMinutes(10));
        Assert.True(hold.TryTake("chat-b", T0.AddMinutes(10), B));
    }

    [Fact]
    public void A_chat_reopened_in_a_new_process_keeps_its_hold()
    {
        // The same chat after a restart (D-61): its old process is gone, the new one is there.
        var hold = Hold();
        hold.TryTake("chat-a", T0, A);
        var again = new ChatProcess(300, 3);
        hold.TryTake("chat-a", T0.AddSeconds(10), again);
        _gone.Add(A);
        Assert.False(hold.TryTake("chat-b", T0.AddSeconds(11), B));
        _gone.Add(again);
        Assert.True(hold.TryTake("chat-b", T0.AddSeconds(12), B));
    }

    [Fact]
    public void A_process_that_cannot_be_looked_at_is_never_taken_as_gone()
    {
        var hold = Hold();
        _hidden.Add(A);
        hold.TryTake("chat-a", T0, A);
        Assert.False(hold.TryTake("chat-b", T0.AddMinutes(2.9), B));
        Assert.True(hold.TryTake("chat-b", T0.AddMinutes(3), B));
    }

    [Fact]
    public void One_request_from_a_process_not_named_leaves_it_to_the_three_minutes()
    {
        var hold = Hold();
        hold.TryTake("chat-a", T0, A);
        hold.TryTake("chat-a", T0.AddSeconds(1));
        _gone.Add(A);
        Assert.False(hold.TryTake("chat-b", T0.AddMinutes(1), B));
        Assert.True(hold.TryTake("chat-b", T0.AddMinutes(3.1), B));
    }

    [Fact]
    public void A_job_still_running_over_COM_is_not_quiet()
    {
        // A plot or a long AutoLISP says nothing to the plug-in between its begin and its end.
        var hold = Hold();
        hold.TryTake("chat-a", T0, A);
        hold.JobBegan("chat-a", "j1", T0);
        Assert.False(hold.TryTake("chat-b", T0.AddMinutes(8), B));
        Assert.True(hold.Look("chat-b", T0.AddMinutes(8)).Working);
        hold.JobEnded("chat-a", "j1", T0.AddMinutes(9));
        Assert.False(hold.TryTake("chat-b", T0.AddMinutes(11), B));
        Assert.True(hold.TryTake("chat-b", T0.AddMinutes(12), B));
    }

    [Fact]
    public void A_job_whose_end_never_came_does_not_hold_for_good()
    {
        var hold = Hold();
        hold.TryTake("chat-a", T0, A);
        hold.JobBegan("chat-a", "j1", T0);
        Assert.False(hold.TryTake("chat-b", T0.AddMinutes(19), B));
        Assert.True(hold.TryTake("chat-b", T0.AddMinutes(20), B));
    }

    [Fact]
    public void A_job_of_a_chat_that_cannot_be_looked_at_counts_as_quiet_after_three_minutes_as_before()
    {
        var hold = Hold();
        hold.TryTake("chat-a", T0);
        hold.JobBegan("chat-a", "j1", T0);
        Assert.True(hold.TryTake("chat-b", T0.AddMinutes(3.1), B));
    }

    [Fact]
    public void The_modellers_Free_works_under_a_job_over_COM_as_before()
    {
        var hold = Hold();
        hold.TryTake("chat-a", T0, A);
        hold.JobBegan("chat-a", "j1", T0);
        Assert.Equal(HoldFree.Freed, hold.Free());
        Assert.True(hold.TryTake("chat-b", T0.AddSeconds(1), B));
    }

    [Fact]
    public void A_chat_releases_only_its_own_hold()
    {
        var hold = Hold();
        hold.TryTake("chat-a", T0, A);
        Assert.False(hold.Release("chat-b"));
        Assert.Equal("chat-a", hold.Holder);
        Assert.True(hold.Release("chat-a"));
        Assert.Null(hold.Holder);
        Assert.False(hold.Release("chat-a"));
    }

    [Fact]
    public void A_chat_does_not_release_its_hold_under_its_own_work()
    {
        var hold = Hold();
        hold.TryPin("chat-a", T0, A);
        Assert.False(hold.Release("chat-a"));
        hold.Unpin(T0);
        hold.JobBegan("chat-a", "j1", T0);
        Assert.False(hold.Release("chat-a", T0));
        hold.JobEnded("chat-a", "j1", T0);
        Assert.True(hold.Release("chat-a", T0));
    }
}

/// <summary>The protocol with the chats' processes faked: release, ping and jobs that lost their end (D-165).</summary>
public class LostChatTests
{
    private const string Token = "tok";
    private static readonly ChatProcess A = new(100, 1);
    private static readonly ChatProcess B = new(200, 2);
    private readonly HashSet<ChatProcess> _gone = new();
    private readonly FakeHost _host = new();
    private readonly HeronConfig _config = new() { WriteEnabled = true };
    private string? _command;
    private DateTime _now = new(2026, 12, 26, 9, 0, 0, DateTimeKind.Utc);
    private readonly BridgeProtocol _protocol;

    public LostChatTests() =>
        _protocol = new BridgeProtocol(_host, () => _config, Token, new HeronHold(p => _gone.Contains(p)), () => _now)
        {
            CurrentCommand = () => _command,
        };

    private JsonElement Send(object request, ChatProcess? from) =>
        JsonDocument.Parse(_protocol.Handle(JsonSerializer.Serialize(request), from)).RootElement;

    private JsonElement Begin(string conversation, string job, ChatProcess? from) => Send(new
    {
        op = "begin", token = Token, conversation, job, tool = "autocad_draw_line", risk = "change", summary = "Draw Line", drawing = "a.dwg",
    }, from);

    private JsonElement End(string conversation, string job, ChatProcess? from) =>
        Send(new { op = "end", token = Token, conversation, job, ok = true, outcome = "done", summary = "Draw Line", ms = 5 }, from);

    private JsonElement Release(string conversation, ChatProcess? from) => Send(new { op = "release", token = Token, conversation }, from);

    private string Hold(string conversation) =>
        Send(new { op = "ping", token = Token, conversation }, null).GetProperty("hold").GetProperty("state").GetString()!;

    [Fact]
    public void Ping_says_who_has_this_AutoCAD_without_naming_the_other_chat()
    {
        Assert.Equal("free", Hold("chat-a"));
        Begin("chat-a", "j1", A);
        Assert.Equal("yours", Hold("chat-a"));
        Assert.Equal("other", Hold("chat-b"));
        var ping = _protocol.Handle(JsonSerializer.Serialize(new { op = "ping", token = Token, conversation = "chat-b" }));
        Assert.DoesNotContain("chat-a", ping);
        Assert.True(JsonDocument.Parse(ping).RootElement.GetProperty("hold").GetProperty("working").GetBoolean());
    }

    [Fact]
    public void Release_says_whether_it_let_go_and_never_touches_another_chats_hold()
    {
        Begin("chat-a", "j1", A);
        Assert.False(Release("chat-a", A).GetProperty("released").GetBoolean()); // its own job is still running
        End("chat-a", "j1", A);
        var others = Release("chat-b", B);
        Assert.False(others.GetProperty("released").GetBoolean());
        Assert.Equal("other", others.GetProperty("hold").GetProperty("state").GetString());
        Assert.Equal("yours", Hold("chat-a"));
        Assert.True(Release("chat-a", A).GetProperty("released").GetBoolean());
        Assert.True(Begin("chat-b", "j2", B).GetProperty("ok").GetBoolean());
    }

    [Fact]
    public void The_refusal_while_a_job_runs_does_not_promise_three_minutes()
    {
        Begin("chat-a", "j1", A);
        _now = _now.AddMinutes(5);
        var words = Begin("chat-b", "j2", B).GetProperty("message").GetString()!;
        Assert.StartsWith(Texts.InUseStart, words);
        Assert.Contains("running right now", words);
        Assert.DoesNotContain("quiet minutes", words);
        Assert.Contains("Free this AutoCAD", words);
        Assert.EndsWith(Texts.NothingSent, words);
    }

    [Fact]
    public void The_job_of_a_killed_chat_is_ended_so_the_modellers_own_save_works_again()
    {
        // The add-in's save guard, as AcadJobHost drives it: with Publish off it stops QSAVE during a job.
        var guard = new PublishGuard(() => _now);
        _host.OnEnd = end => guard.End(end.Job);
        Begin("chat-a", "j1", A);
        guard.Begin("j1", Risk.Change);
        _gone.Add(A);
        _now = _now.AddMinutes(30);
        Assert.True(guard.InJob); // what the modeller met: Ctrl+S refused for good

        Assert.Equal(1, _protocol.EndLostJobs());
        _now = _now.AddSeconds(4);
        Assert.False(guard.InJob);
        var end = Assert.Single(_host.Ended);
        Assert.Equal("j1", end.Job);
        Assert.False(end.Ok);
        Assert.False(end.Marked);
        Assert.Equal("Draw Line", end.Summary);
        Assert.Equal(0, _protocol.EndLostJobs()); // once
    }

    [Fact]
    public void What_a_killed_chat_typed_is_watched_until_AutoCAD_is_done_with_it()
    {
        // Its AutoLISP runs on without it: ended now, a QSAVE inside would get through with Publish off.
        Begin("chat-a", "j1", A);
        _gone.Add(A);
        _command = "AutoLISP";
        Assert.Equal(0, _protocol.EndLostJobs());
        _command = null;
        Assert.Equal(1, _protocol.EndLostJobs());
    }

    [Fact]
    public void A_job_of_a_chat_that_is_there_is_not_ended_for_it_within_twenty_minutes()
    {
        // Until D-184 "never": a server older than that skips the end of a call its chat stopped, stays
        // there itself, and its job blocked the modeller's save for good. So never became "not yet".
        Begin("chat-a", "j1", A);
        Assert.Equal(0, _protocol.EndLostJobs());
        Begin("chat-c", "j3", null);
        _now = _now.Add(HeronHold.MostJob).AddSeconds(-10);
        Assert.Equal(0, _protocol.EndLostJobs());
        _now = _now.AddSeconds(9);
        Assert.Equal(0, _protocol.EndLostJobs());
        Assert.Empty(_host.Ended);
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)] // D-177: Windows did not name that chat, so nobody can see it go
    public void A_job_nothing_was_heard_of_for_twenty_minutes_is_ended_once_AutoCAD_is_quiet(bool named)
    {
        Begin("chat-a", "j1", named ? A : null);
        _now = _now.Add(HeronHold.MostJob).AddSeconds(-1);
        Assert.Equal(0, _protocol.EndLostJobs());
        _now = _now.AddMinutes(1);
        _command = "AutoLISP";
        Assert.Equal(0, _protocol.EndLostJobs()); // still working
        _command = null;
        Assert.Equal(0, _protocol.EndLostJobs()); // the gap between two pieces of it, as after a disconnect
        _now = _now.AddSeconds(2);
        _command = "LINE";
        Assert.Equal(0, _protocol.EndLostJobs());
        _command = null;
        Assert.Equal(0, _protocol.EndLostJobs());
        _now = _now.Add(BridgeProtocol.LeftQuiet);
        Assert.Equal(1, _protocol.EndLostJobs());
        Assert.False(Assert.Single(_host.Ended).Ok);
    }

    [Fact]
    public void A_long_job_whose_chat_goes_on_asking_keeps_its_guard()
    {
        Begin("chat-a", "j1", A);
        for (var i = 0; i < 6; i++)
        {
            _now = _now.AddMinutes(15);
            // A step of its work names the job; a server of D-184 also says every few minutes that it goes on.
            var op = i % 2 == 0 ? "changes" : "ping";
            Send(new { op, token = Token, conversation = "chat-a", job = "j1" }, A);
            Assert.Equal(0, _protocol.EndLostJobs());
            _now = _now.AddSeconds(10);
            Assert.Equal(0, _protocol.EndLostJobs());
        }
        // A ping that does not name the job is no sign of it: a server whose chat stopped the call sends those too.
        _now = _now.AddMinutes(15);
        Send(new { op = "ping", token = Token, conversation = "chat-a" }, A);
        Assert.Equal(0, _protocol.EndLostJobs());
        // Over the limit now: from here the quiet seconds count, not from when AutoCAD was last at work.
        _now = _now.AddMinutes(5);
        Assert.Equal(0, _protocol.EndLostJobs());
        _now = _now.Add(BridgeProtocol.LeftQuiet);
        Assert.Equal(1, _protocol.EndLostJobs());
    }

    [Fact]
    public void Another_chat_is_kept_out_while_a_long_job_says_that_it_goes_on()
    {
        Begin("chat-a", "j1", A);
        for (var i = 0; i < 6; i++)
        {
            _now = _now.AddMinutes(5);
            Send(new { op = "ping", token = Token, conversation = "chat-a", job = "j1" }, A);
        }
        _now = _now.AddMinutes(4);
        Assert.False(Begin("chat-b", "j2", B).GetProperty("ok").GetBoolean());
    }

    [Fact]
    public void What_is_drawn_starts_the_quiet_seconds_again_and_not_the_twenty_minutes()
    {
        // An older server draws over COM without a word to the plug-in, and AutoCAD is in no command then: the
        // objects are the only sign. But the modeller's own drawing is counted too, so it may not keep a job for good.
        long counted = 0;
        _protocol.Counted = () => counted;
        Begin("chat-a", "j1", A);
        _now = _now.Add(HeronHold.MostJob);
        for (var i = 0; i < 5; i++)
        {
            counted++;
            Assert.Equal(0, _protocol.EndLostJobs());
            _now = _now.AddSeconds(10);
        }
        Assert.Equal(1, _protocol.EndLostJobs());
    }

    [Fact]
    public void The_server_looks_more_often_once_a_job_is_over_the_limit()
    {
        Assert.False(_protocol.LookSoon);
        Begin("chat-a", "j1", A);
        Assert.False(_protocol.LookSoon);
        _now = _now.Add(HeronHold.MostJob);
        Assert.True(_protocol.LookSoon);
    }

    [Fact]
    public void A_job_its_chat_began_anew_over_is_ended_as_soon_as_AutoCAD_is_free()
    {
        // The end of j1 was lost; when j2 began, what j1 had typed was still running.
        Begin("chat-a", "j1", A);
        _command = "AutoLISP";
        Begin("chat-a", "j2", A);
        Assert.Empty(_host.Ended);
        _command = null;
        Assert.Equal(1, _protocol.EndLostJobs());
        Assert.Equal("j1", Assert.Single(_host.Ended).Job);
        Assert.True(_host.Ended[0].Lost); // so the banner does not say "stopped" over j2
    }

    [Fact]
    public void A_chat_Windows_did_not_name_is_known_by_its_own_name()
    {
        Begin("chat-c", "j1", null);
        Begin("chat-c", "j2", null);
        Assert.Equal("j1", Assert.Single(_host.Ended).Job);
    }

    [Fact]
    public void One_job_that_cannot_be_ended_yet_does_not_hold_back_the_others()
    {
        // Before D-184 all of them had to be lost: a stopped chat's job kept a killed chat's job there too.
        Begin("chat-a", "j1", A);
        _now = _now.Add(HeronHold.Idle).AddMinutes(1);
        _gone.Add(A);
        _command = "AutoLISP";
        Assert.True(Begin("chat-b", "j2", B).GetProperty("ok").GetBoolean());
        Assert.Empty(_host.Ended); // what the killed chat typed still runs
        _command = null;
        Assert.Equal(1, _protocol.EndLostJobs());
        Assert.Equal("j1", Assert.Single(_host.Ended).Job);
        Assert.Equal("yours", Hold("chat-b"));
        End("chat-b", "j2", B);
        Assert.Equal(new[] { "j1", "j2" }, _host.Ended.Select(end => end.Job));
    }

    [Fact]
    public void An_end_that_comes_after_the_job_was_ended_here_is_not_told_twice()
    {
        Begin("chat-a", "j1", A);
        _now = _now.Add(HeronHold.MostJob);
        _protocol.EndLostJobs();
        _now = _now.Add(BridgeProtocol.LeftQuiet);
        Assert.Equal(1, _protocol.EndLostJobs());
        Assert.True(End("chat-a", "j1", A).GetProperty("ok").GetBoolean());
        Assert.Single(_host.Ended);
    }

    [Theory]
    [InlineData("discard", true)]
    [InlineData("keep", false)]
    public void A_discard_nobody_did_is_said(string answer, bool told)
    {
        // The server goes back to its mark, not the plug-in: with the chat gone the change stays, and
        // silence would leave the modeller sure that his Discard was done.
        _config.AskBeforeKeeping = true;
        Begin("chat-a", "j1", A);
        _host.Answer = answer;
        Send(new { op = "ask_keep", token = Token, conversation = "chat-a", job = "j1", summary = "Draw Line" }, A);
        Assert.Equal(0, _protocol.EndLostJobs()); // the chat is there: it is taking it back
        _gone.Add(A);
        Assert.Equal(1, _protocol.EndLostJobs());
        Assert.Equal(told, Assert.Single(_host.Ended).Outcome == Texts.NotTakenBack);
        Assert.Contains("may still be there", Texts.NotTakenBack);
    }

    [Fact]
    public void Undo_the_whole_change_that_nobody_did_is_said_too()
    {
        Begin("chat-a", "j1", A);
        _host.Report = new ChangeReport { Erased = 1 };
        _host.EraseReply = new EraseAnswer { Answer = EraseWords.UndoWhole };
        Send(new { op = "ask_erase", token = Token, conversation = "chat-a", job = "j1", summary = "Overkill", whole = true }, A);
        _gone.Add(A);
        Assert.Equal(1, _protocol.EndLostJobs());
        Assert.Equal(Texts.NotTakenBack, Assert.Single(_host.Ended).Outcome);
    }

    [Fact]
    public void A_job_not_yet_with_the_add_in_is_not_ended()
    {
        // Killed while its begin waits for AutoCAD: an end before the begin would leave the add-in on for good.
        _host.OnBegin = _ =>
        {
            _gone.Add(A);
            Assert.Equal(0, _protocol.EndLostJobs());
        };
        Begin("chat-a", "j1", A);
        Assert.Equal(1, _protocol.EndLostJobs());
    }

    [Fact]
    public void After_a_disconnect_the_job_is_ended_once_AutoCAD_has_been_quiet_for_three_seconds()
    {
        Begin("chat-a", "j1", A);
        Assert.True(_protocol.Close());
        _command = "AutoLISP"; // what the chat had sent runs on: a QSAVE inside must still be stopped
        _now = _now.AddMinutes(1);
        Assert.False(_protocol.EndLeftJobs());
        _command = null;
        Assert.False(_protocol.EndLeftJobs());
        _now = _now.AddSeconds(2);
        _command = "AutoLISP"; // the next piece of it
        Assert.False(_protocol.EndLeftJobs());
        _command = null;
        Assert.False(_protocol.EndLeftJobs());
        _now = _now.Add(BridgeProtocol.LeftQuiet);
        Assert.Empty(_host.Ended);
        Assert.True(_protocol.EndLeftJobs());
        var end = Assert.Single(_host.Ended);
        Assert.Equal(("j1", false, "disconnected"), (end.Job, end.Ok, end.Outcome));
        Assert.True(_protocol.EndLeftJobs()); // once
        Assert.Single(_host.Ended);
    }

    [Fact]
    public void After_a_disconnect_an_open_question_is_waited_for()
    {
        Begin("chat-a", "j1", A);
        _host.Report = new ChangeReport { Erased = 1, AllErasedHandles = new[] { "A" } };
        _host.OnAsk = () =>
        {
            Assert.True(_protocol.Close());
            Assert.False(_protocol.EndLeftJobs());
            _now = _now.AddMinutes(5);
            Assert.False(_protocol.EndLeftJobs());
        };
        Send(new { op = "ask_erase", token = Token, conversation = "chat-a", job = "j1", summary = "Erase" }, A);
        Assert.Empty(_host.Ended);
    }

    [Fact]
    public void After_a_disconnect_no_job_begins_and_with_none_running_nothing_is_left()
    {
        Assert.False(_protocol.Close());
        Assert.False(Begin("chat-a", "j1", A).GetProperty("ok").GetBoolean());
        Assert.Empty(_host.Begun);
        Assert.False(_protocol.Working);
    }

    [Fact]
    public void A_begin_nobody_heard_is_ended_and_no_longer_holds_this_AutoCAD()
    {
        Begin("chat-a", "j1", A);
        Assert.Equal(0, _protocol.EndLostJobs()); // its chat is there, and as far as is known it works
        _protocol.Unheard(JsonSerializer.Serialize(new { op = "begin", token = Token, conversation = "chat-a", job = "j1" }), "{\"ok\":true}");
        Assert.Equal(1, _protocol.EndLostJobs());
        _now = _now.Add(HeronHold.Idle);
        Assert.Equal("free", Hold("chat-b"));
    }

    private JsonElement Unheard(string conversation, string job) =>
        Send(new { op = "unheard", token = Token, conversation, job }, A);

    [Fact]
    public void A_chat_that_says_it_never_heard_its_begin_leaves_no_job_behind()
    {
        // #421: the answer was in the pipe already when the chat stopped waiting, so writing it did not fail.
        Begin("chat-a", "j1", A);
        Assert.True(Unheard("chat-a", "j1").GetProperty("ok").GetBoolean());
        Assert.Equal("j1", Assert.Single(_host.Ended).Job);
        Assert.False(_protocol.Working);
    }

    [Fact]
    public void A_begin_never_heard_is_ended_only_once_AutoCAD_is_in_no_command()
    {
        Begin("chat-a", "j1", A);
        _command = "LINE";
        Unheard("chat-a", "j1");
        Assert.Empty(_host.Ended);
        _command = null;
        Assert.Equal(1, _protocol.EndLostJobs());
    }

    [Fact]
    public void A_begin_that_is_not_over_yet_is_not_ended_before_it()
    {
        // The end would reach the add-in first, and its save guard would stay on for a job nobody ends.
        _host.OnBegin = _ =>
        {
            Assert.True(Unheard("chat-a", "j1").GetProperty("ok").GetBoolean());
            Assert.Empty(_host.Ended);
        };
        Begin("chat-a", "j1", A);
        Assert.Empty(_host.Ended);
        Assert.Equal(1, _protocol.EndLostJobs());
    }

    [Fact]
    public void Nobody_ends_the_job_of_another_chat_by_saying_it_was_not_heard()
    {
        Begin("chat-a", "j1", A);
        Assert.True(Unheard("chat-b", "j1").GetProperty("ok").GetBoolean());
        Assert.True(Unheard("chat-a", "no-such-job").GetProperty("ok").GetBoolean());
        Assert.Equal(0, _protocol.EndLostJobs());
        Assert.True(_protocol.Working);
    }

    [Fact]
    public void A_refused_begin_nobody_heard_does_not_touch_the_job_that_runs()
    {
        Begin("chat-a", "j1", A);
        var line = JsonSerializer.Serialize(new { op = "begin", token = "wrong", conversation = "chat-a", job = "j1" });
        _protocol.Unheard(line, _protocol.Handle(line, A));
        Assert.Equal(0, _protocol.EndLostJobs());
    }

    [Fact]
    public void A_chat_that_goes_on_with_its_job_did_hear_the_begin()
    {
        Begin("chat-a", "j1", A);
        _protocol.Unheard(JsonSerializer.Serialize(new { op = "begin", token = Token, conversation = "chat-a", job = "j1" }), "{\"ok\":true}");
        Send(new { op = "changes", token = Token, conversation = "chat-a", job = "j1" }, A);
        Assert.Equal(0, _protocol.EndLostJobs());
    }

    [Fact]
    public void The_next_begin_ends_what_the_killed_chat_left_before_it_starts()
    {
        Begin("chat-a", "j1", A);
        _gone.Add(A);
        Assert.True(Begin("chat-b", "j2", B).GetProperty("ok").GetBoolean());
        Assert.Equal("j1", Assert.Single(_host.Ended).Job);
        Assert.Equal(new[] { "j1", "j2" }, _host.Begun.Select(job => job.Job));
    }

    [Fact]
    public void A_server_that_begins_again_lost_the_end_of_its_job_before()
    {
        Begin("chat-a", "j1", A);
        Begin("chat-a", "j2", A);
        Assert.Equal("j1", Assert.Single(_host.Ended).Job);
    }
}
