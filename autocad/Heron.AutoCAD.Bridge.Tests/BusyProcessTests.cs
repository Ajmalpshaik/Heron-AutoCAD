using System.IO.Pipes;
using System.Text;
using System.Text.Json;
using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>
/// Tests that keep .NET's own worker threads waiting run with no other test
/// beside them: the others need those threads too.
/// </summary>
[CollectionDefinition(Name, DisableParallelization = true)]
public class Alone
{
    public const string Name = "alone";
}

/// <summary>AutoCAD's process is shared with every other add-in: Heron listens however busy its worker threads are.</summary>
[Collection(Alone.Name)]
public class BusyProcessTests : IDisposable
{
    private readonly string _dir = Path.Combine(Path.GetTempPath(), "heron-busy-" + Guid.NewGuid().ToString("N"));
    private readonly ManualResetEventSlim _done = new();

    public void Dispose()
    {
        _done.Set();
        if (Directory.Exists(_dir)) Directory.Delete(_dir, true);
    }

    [WindowsFact]
    public void Once_the_address_is_written_a_chat_can_connect_even_with_every_worker_thread_taken()
    {
        ThreadPool.GetMinThreads(out var workers, out _);
        for (var i = 0; i < workers * 2; i++) ThreadPool.QueueUserWorkItem(_ => _done.Wait(TimeSpan.FromSeconds(30)));

        var server = new BridgeServer(new FakeHost(), () => new HeronConfig(), "26.0", "1.0.0", _dir,
            "heron.autocad.test." + Guid.NewGuid().ToString("N"));
        server.Start();
        try
        {
            var token = JsonDocument.Parse(File.ReadAllText(server.AddressPath)).RootElement.GetProperty("token").GetString();
            using var client = new NamedPipeClientStream(".", server.PipeName, PipeDirection.InOut);
            client.Connect(1000);
            _done.Set();
            var line = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(new { op = "ping", token, conversation = "c" }) + "\n");
            client.Write(line, 0, line.Length);
            using var reader = new StreamReader(client, Encoding.UTF8);
            Assert.True(JsonDocument.Parse(reader.ReadLine()!).RootElement.GetProperty("ok").GetBoolean());
        }
        finally
        {
            _done.Set();
            server.Stop();
        }
    }
}
