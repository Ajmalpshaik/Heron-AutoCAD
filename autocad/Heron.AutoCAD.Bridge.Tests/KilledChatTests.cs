using System.Diagnostics;
using System.IO.Pipes;
using System.Text;
using System.Text.Json;
using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>
/// The one-chat hold when the chat that had it is gone (#316, D-165), over a
/// real pipe and from a real other process: what the plug-in reads itself is
/// the only thing that counts, never what a chat says about itself.
/// Alone, because it waits seconds for that process to start.
/// </summary>
[Collection(Alone.Name)]
public class KilledChatTests : IDisposable
{
    private readonly string _dir = Path.Combine(Path.GetTempPath(), "heron-kill-" + Guid.NewGuid().ToString("N"));
    private readonly FakeHost _host = new();
    private readonly HeronConfig _config = new() { WriteEnabled = true };
    private readonly BridgeServer _server;
    private Process? _chat;

    public KilledChatTests() =>
        _server = new BridgeServer(_host, () => _config, "26.0", "1.0.0", _dir, "heron.autocad.test." + Guid.NewGuid().ToString("N"));

    public void Dispose()
    {
        EndChat();
        _server.Stop();
        if (Directory.Exists(_dir)) Directory.Delete(_dir, true);
    }

    private void EndChat()
    {
        if (_chat == null) return;
        if (!_chat.HasExited) _chat.Kill();
        _chat.WaitForExit(10000);
        _chat.Dispose();
        _chat = null;
    }

    private string BeginLine(string conversation, string job) => JsonSerializer.Serialize(new
    {
        op = "begin", token = _server.Token, client = "pc", conversation, job,
        tool = "autocad_draw_line", risk = "change", summary = "Draw Line", drawing = "a.dwg",
    });

    /// <summary>Another process begins a job over the pipe, says so, and stays alive until it is ended.</summary>
    private void OtherProcessBegins(string conversation, string job)
    {
        var line = Convert.ToBase64String(Encoding.UTF8.GetBytes(BeginLine(conversation, job)));
        var script =
            "$p = New-Object System.IO.Pipes.NamedPipeClientStream('.', '" + _server.PipeName + "', 'InOut'); $p.Connect(20000);" +
            "$w = New-Object System.IO.StreamWriter($p); $w.AutoFlush = $true; $r = New-Object System.IO.StreamReader($p);" +
            "$w.WriteLine([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('" + line + "')));" +
            "[Console]::Out.WriteLine($r.ReadLine()); [Console]::Out.Flush(); Start-Sleep -Seconds 120";
        _chat = Process.Start(new ProcessStartInfo("powershell.exe",
            "-NoProfile -NonInteractive -EncodedCommand " + Convert.ToBase64String(Encoding.Unicode.GetBytes(script)))
        {
            RedirectStandardOutput = true, UseShellExecute = false, CreateNoWindow = true,
        })!;
        var reply = _chat.StandardOutput.ReadLine();
        Assert.True(JsonDocument.Parse(reply!).RootElement.GetProperty("ok").GetBoolean(), reply);
    }

    private JsonElement Send(string line)
    {
        using var client = new NamedPipeClientStream(".", _server.PipeName, PipeDirection.InOut);
        client.Connect(5000);
        var bytes = Encoding.UTF8.GetBytes(line + "\n");
        client.Write(bytes, 0, bytes.Length);
        using var reader = new StreamReader(client, Encoding.UTF8);
        return JsonDocument.Parse(reader.ReadLine()!).RootElement;
    }

    [WindowsFact]
    public void A_chat_whose_process_was_killed_lets_go_at_once()
    {
        _server.Start();
        OtherProcessBegins("chat-a", "j1");
        // Alive, only quiet: another chat waits, as before.
        Assert.Equal("InUse", Send(BeginLine("chat-b", "j2")).GetProperty("refusedBy").GetString());
        EndChat();
        Assert.True(Send(BeginLine("chat-b", "j3")).GetProperty("ok").GetBoolean());
    }
}
