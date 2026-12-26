using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Text.Json;
using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>
/// This AutoCAD's own line in Windows' list of running objects (D-164), and
/// what the address file says about the process that wrote it.
/// </summary>
public class RunningObjectTests : IDisposable
{
    [ComVisible(true)]
    public sealed class StandIn
    {
        public int Number => 7;
    }

    private readonly string _dir = Path.Combine(Path.GetTempPath(), "heron-rot-" + Guid.NewGuid().ToString("N"));

    public void Dispose()
    {
        if (Directory.Exists(_dir)) Directory.Delete(_dir, true);
    }

    [DllImport("ole32.dll")]
    private static extern int GetRunningObjectTable(uint reserved, out IRunningObjectTable table);

    [DllImport("ole32.dll", CharSet = CharSet.Unicode)]
    private static extern int CreateItemMoniker(string delimiter, string item, out IMoniker moniker);

    /// <summary>What another program gets for this name, or null when it is not on the list.</summary>
    private static object? Ask(string name)
    {
        Marshal.ThrowExceptionForHR(GetRunningObjectTable(0, out var table));
        Marshal.ThrowExceptionForHR(CreateItemMoniker("!", name, out var moniker));
        return table.GetObject(moniker, out var found) == 0 ? found : null;
    }

    private BridgeServer Server() => new(new FakeHost(), () => new HeronConfig(), "26.0", "1.0.0", _dir,
        "heron.autocad.test." + Guid.NewGuid().ToString("N"));

    private static JsonElement Address(BridgeServer server) => JsonDocument.Parse(File.ReadAllText(server.AddressPath)).RootElement;

    [WindowsFact]
    public void Connected_it_is_listed_under_its_process_number_and_disconnected_it_is_not()
    {
        var name = RunningObject.NameFor(Process.GetCurrentProcess().Id);
        var standIn = new StandIn();
        var server = Server();
        server.Automation = () => standIn;
        Assert.Null(Ask(name));
        server.Start();
        try
        {
            Assert.Same(standIn, Ask(name));
            Assert.Equal(name, Address(server).GetProperty("runningObject").GetString());
        }
        finally
        {
            server.Stop();
        }
        Assert.Null(Ask(name));
        server.Start(); // pressed again
        Assert.Same(standIn, Ask(name));
        server.Stop();
        Assert.Null(Ask(name));
    }

    [WindowsFact]
    public void A_list_that_refuses_never_stops_the_connect_and_is_said_in_the_log()
    {
        var server = Server();
        var said = new List<string>();
        server.Automation = () => throw new InvalidOperationException("no Automation here");
        server.Problem = (what, ex) => said.Add(what + ": " + ex.Message);
        server.Start();
        try
        {
            Assert.True(server.IsRunning);
            Assert.Contains("no Automation here", Assert.Single(said));
            Assert.False(Address(server).TryGetProperty("runningObject", out _));
        }
        finally
        {
            server.Stop();
        }
    }

    [WindowsFact]
    public void The_address_file_says_which_process_wrote_it()
    {
        var server = Server();
        server.Start();
        try
        {
            using var me = Process.GetCurrentProcess();
            var address = Address(server);
            Assert.Equal(me.StartTime.ToFileTimeUtc(), address.GetProperty("processCreated").GetInt64());
            Assert.True(address.TryGetProperty("elevated", out _));
        }
        finally
        {
            server.Stop();
        }
    }

    [WindowsFact]
    public void A_process_is_known_by_its_number_and_its_creation_time()
    {
        var me = ChatProcess.Of(Process.GetCurrentProcess().Id)!;
        Assert.False(ChatProcess.Gone(me));
        // The same number, another process: Windows gave the number out again.
        Assert.True(ChatProcess.Gone(new ChatProcess(me.Id, me.Created - 1)));
        Assert.True(ChatProcess.Gone(new ChatProcess(4_000_000, 1)));
    }
}
