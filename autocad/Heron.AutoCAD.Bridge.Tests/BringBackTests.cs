using System.Text.Json;
using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>"Bring them back" with more than one drawing open (#358, D-177).</summary>
public class BringBackTests
{
    private readonly OpenDrawings _open = new();
    private readonly JobChanges _changes = new();
    /// <summary>A stand-in for AutoCAD: what is erased in each open drawing, from any time.</summary>
    private readonly Dictionary<string, HashSet<string>> _erased = new();
    private readonly Dictionary<string, string> _names = new();

    private string Open(long address, string name, params string[] erasedBefore)
    {
        var id = _open.Opened(address);
        _erased[id] = new HashSet<string>(erasedBefore);
        _names[id] = name;
        return id;
    }

    private void Close(long address)
    {
        var id = _open.At(address);
        _open.Closed(address, _names[id]);
        _erased.Remove(id);
    }

    private void Erase(long address, params string[] handles)
    {
        foreach (var handle in handles)
        {
            _erased[_open.At(address)].Add(handle);
            _changes.Erased(handle, true, _open.At(address));
        }
    }

    private BringBack Restore() => BringBack.Run(_changes.Read("j1")!.AllErased, (drawing, handles) =>
    {
        if (!_erased.TryGetValue(drawing, out var there)) return null;
        var done = new DrawingBack { Name = _names[drawing] };
        foreach (var handle in handles)
            if (there.Remove(handle)) done.Back++;
            else done.Leave(BringBack.Gone);
        return done;
    }, _open.ClosedName);

    [Fact]
    public void Each_object_comes_back_in_its_own_drawing_and_nothing_else_does()
    {
        // 2F was erased in A long before the job; the job erased 2F in B.
        var a = Open(1, @"C:\Jobs\A.dwg", "2F");
        var b = Open(2, @"C:\Jobs\B.dwg");
        _changes.Begin("j1", Risk.Change);
        Erase(2, "2F", "30");
        Erase(1, "31");
        var done = Restore();
        Assert.Equal((3, 3, ""), (done.Asked, done.Back, done.Message));
        Assert.Equal(new[] { "2F" }, _erased[a]); // still erased, as before the job
        Assert.Empty(_erased[b]);
    }

    [Fact]
    public void A_drawing_closed_meanwhile_is_said_and_the_other_one_still_gets_its_own()
    {
        Open(1, @"C:\Jobs\A.dwg", "2F");
        Open(2, @"C:\Jobs\B.dwg");
        _changes.Begin("j1", Risk.Change);
        Erase(2, "2F", "30");
        Erase(1, "31");
        Close(2);
        var done = Restore();
        Assert.Equal(1, done.Back);
        Assert.Equal("1 of 3 erased object(s) came back. Still erased: 2 in B.dwg (that drawing is closed now).", done.Message);
    }

    [Fact]
    public void A_drawing_opened_where_a_closed_one_was_is_another_drawing()
    {
        // AutoCAD may give the new drawing the closed one's address, and a new unsaved one its name.
        Open(1, "Drawing1.dwg");
        _changes.Begin("j1", Risk.Change);
        Erase(1, "2F");
        Close(1);
        var next = Open(1, "Drawing1.dwg", "2F");
        var done = Restore();
        Assert.Equal(0, done.Back);
        Assert.Contains(BringBack.DrawingClosed, done.Message);
        Assert.Equal(new[] { "2F" }, _erased[next]);
    }

    [Fact]
    public void A_drawing_AutoCAD_did_not_name_is_never_guessed()
    {
        var done = BringBack.Run(new[] { new ErasedObject("", "2F") }, (_, _) => throw new InvalidOperationException("asked"));
        Assert.Equal(0, done.Back);
        Assert.Contains(BringBack.DrawingUnknown, done.Message);
    }

    [Fact]
    public void One_drawing_AutoCAD_will_not_change_does_not_stop_the_others()
    {
        var log = new List<string>();
        var erased = new[] { new ErasedObject("d1", "A"), new ErasedObject("d2", "B") };
        var done = BringBack.Run(erased,
            (drawing, handles) => drawing == "d1" ? throw new InvalidOperationException("eLockViolation") : new DrawingBack { Name = "b.dwg", Back = handles.Length },
            drawing => drawing == "d1" ? "a.dwg" : "", (what, _) => log.Add(what));
        Assert.Equal("1 of 2 erased object(s) came back. Still erased: 1 in a.dwg (AutoCAD refused it: eLockViolation).", done.Message);
        Assert.Single(log);
    }

    [Fact]
    public void Two_drawings_with_one_file_name_are_said_with_their_folders()
    {
        Open(1, @"C:\Old\Plan.dwg");
        Open(2, @"C:\New\Plan.dwg");
        _changes.Begin("j1", Risk.Change);
        Erase(1, "A");
        Erase(2, "B");
        Close(1);
        Close(2);
        Assert.Contains(@"1 in C:\Old\Plan.dwg", Restore().Message);
    }

    [Fact]
    public void All_of_a_big_erase_come_back_not_only_the_200_the_chat_is_told()
    {
        Open(1, "a.dwg");
        Open(2, "b.dwg");
        _changes.Begin("j1", Risk.Change);
        var handles = Enumerable.Range(1, 300).Select(i => i.ToString("X")).ToArray();
        Erase(1, handles);
        Erase(2, handles);
        Assert.Equal(JobChanges.MostHandles, _changes.Read("j1")!.ErasedHandles.Length);
        var done = Restore();
        Assert.Equal((600, 600), (done.Asked, done.Back));
        Assert.All(_erased.Values, Assert.Empty);
    }

    [Fact]
    public void Only_so_many_closed_names_are_kept()
    {
        for (var i = 1; i <= OpenDrawings.MostClosed + 1; i++)
        {
            _open.Opened(1);
            _open.Closed(1, i + ".dwg");
        }
        Assert.Equal("", _open.ClosedName("d1"));
        Assert.Equal("2.dwg", _open.ClosedName("d2"));
    }

    [Fact]
    public void The_question_gets_the_drawing_with_every_handle_and_the_answer_says_what_stayed_erased()
    {
        var host = new FakeHost
        {
            Report = new ChangeReport
            {
                Erased = 2, AllErasedHandles = new[] { "2F", "2F" }, AllErased = new[] { new ErasedObject("d1", "2F"), new ErasedObject("d2", "2F") },
            },
            EraseReply = new EraseAnswer { Answer = "restored", Restored = 1, Message = "1 of 2 came back." },
        };
        var protocol = new BridgeProtocol(host, () => new HeronConfig { WriteEnabled = true }, "tok", new HeronHold(), () => DateTime.UtcNow);
        JsonElement Send(object request) => JsonDocument.Parse(protocol.Handle(JsonSerializer.Serialize(request))).RootElement;
        Send(new { op = "begin", token = "tok", conversation = "a", job = "j1", tool = "t", risk = "change", summary = "s", drawing = "a.dwg" });
        var reply = Send(new { op = "ask_erase", token = "tok", conversation = "a", job = "j1", summary = "s" });
        Assert.Equal(new[] { "d1", "d2" }, Assert.Single(host.EraseAsked).Erased.Select(o => o.Drawing));
        Assert.Equal(1, reply.GetProperty("restored").GetInt32());
        Assert.Equal("1 of 2 came back.", reply.GetProperty("message").GetString());
    }
}
