using System.IO.Pipes;
using System.Text;
using System.Text.Json;
using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>
/// Heron disconnected, or a begin nobody heard, in the middle of a job (D-177): the job's
/// end never comes, and with Publish off the save guard stopped the modeller's own Ctrl+S.
/// Over a real pipe, with the add-in's own guard behind it.
/// </summary>
[Collection(Alone.Name)]
public class DisconnectTests : IDisposable
{
    private readonly string _dir = Path.Combine(Path.GetTempPath(), "heron-off-" + Guid.NewGuid().ToString("N"));
    private readonly FakeHost _host = new();
    private readonly PublishGuard _guard = new(() => DateTime.UtcNow);
    private readonly BridgeServer _server;
    private volatile string? _command;

    public DisconnectTests()
    {
        _host.OnBegin = job => _guard.Begin(job.Job, job.Risk);
        _host.OnEnd = end => _guard.End(end.Job);
        _server = new BridgeServer(_host, () => new HeronConfig { WriteEnabled = true }, "26.0", "1.0.0", _dir,
            "heron.autocad.test." + Guid.NewGuid().ToString("N"))
        {
            CurrentCommand = () => _command,
        };
    }

    public void Dispose()
    {
        _server.Stop();
        if (Directory.Exists(_dir)) Directory.Delete(_dir, true);
    }

    private NamedPipeClientStream Ask(string job)
    {
        var client = new NamedPipeClientStream(".", _server.PipeName, PipeDirection.InOut);
        client.Connect(5000);
        var line = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(new
        {
            op = "begin", token = _server.Token, client = "pc", conversation = "chat-a", job,
            tool = "autocad_draw_line", risk = "change", summary = "Draw Line", drawing = "a.dwg",
        }) + "\n");
        client.Write(line, 0, line.Length);
        return client;
    }

    private void Begin(string job)
    {
        using var client = Ask(job);
        using var reader = new StreamReader(client, Encoding.UTF8);
        Assert.True(JsonDocument.Parse(reader.ReadLine()!).RootElement.GetProperty("ok").GetBoolean());
    }

    private bool Saves() => _guard.Veto("QSAVE", new HeronConfig { WriteEnabled = true }) == null;

    [WindowsFact]
    public void Disconnecting_in_the_middle_of_a_job_gives_the_modeller_Ctrl_S_back()
    {
        _server.Start();
        Begin("j1");
        Assert.False(Saves());
        _server.Stop();
        Assert.True(SpinWait.SpinUntil(Saves, TimeSpan.FromSeconds(20)));
        Assert.Equal("j1", Assert.Single(_host.Ended).Job);
    }

    [WindowsFact]
    public void Connecting_again_does_not_lose_the_job_the_disconnect_left_or_stop_the_new_one()
    {
        _server.Start();
        Begin("j1");
        _server.Stop();
        _server.Start();
        Begin("j2");
        Assert.False(SpinWait.SpinUntil(() => _host.Ended.Count > 0, TimeSpan.FromSeconds(5)));
        _server.Stop();
        Assert.True(SpinWait.SpinUntil(Saves, TimeSpan.FromSeconds(20)));
        Assert.Equal(new[] { "j1", "j2" }, _host.Ended.Select(end => end.Job).OrderBy(job => job));
    }

    [WindowsFact]
    public void A_begin_whose_chat_gave_up_waiting_is_ended_too()
    {
        // The server waits 5 s, then says "did not answer" and never sends an end.
        using var gaveUp = new ManualResetEventSlim();
        _host.OnBegin = job =>
        {
            _guard.Begin(job.Job, job.Risk);
            gaveUp.Wait(10000);
        };
        _server.Start();
        var client = Ask("j1");
        Assert.True(SpinWait.SpinUntil(() => _guard.InJob, TimeSpan.FromSeconds(5)));
        client.Dispose();
        gaveUp.Set();
        Assert.True(SpinWait.SpinUntil(() => _server.Protocol!.EndLostJobs() > 0 || _host.Ended.Count > 0, TimeSpan.FromSeconds(9)));
        Assert.Equal("j1", Assert.Single(_host.Ended).Job);
    }
}
