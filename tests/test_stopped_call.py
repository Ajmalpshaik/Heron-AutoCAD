"""A call its chat stops: Esc, Stop, a host's time-out, or the chat's program closing (#396, D-184).

The MCP library stops a call with an anyio CancelScope. Every later ``await``
is then cancelled again, in a ``finally`` too, and that is what an exception
raised once inside the work does not show: so these tests stop the call the
way the library does, and the last ones run the library's own server.
"""

from __future__ import annotations

import asyncio
import threading
import time
from contextlib import asynccontextmanager

import anyio
import pytest
import test_gate
from mcp.client import Client
from mcp.server.mcpserver import MCPServer
from mcp.shared.memory import create_client_server_memory_streams
from test_gate import audit_lines, ends, make_tool

from autocad_mcp.core import connection, gate, progress
from autocad_mcp.core.errors import CalledOff
from autocad_mcp.core.own_thread import own_thread
from autocad_mcp.core.registry import tool_errors
from autocad_mcp.tools import document, draw

env = test_gate.env  # the gate with the bridge and COM faked
FOUND = {"added": 1, "modified": 0, "erased": 0, "erased_handles": []}
ERASED = {"added": 1, "modified": 0, "erased": 2, "erased_handles": ["1A", "1B"]}
HELD = 30.0  # seconds that a stand-in holds a call back when no test lets it go
SOON = 10.0  # and what is well under that, also on a PC that is busy with something else


class Bridge(test_gate.FakeBridge):
    """The plug-in: it waits where a test holds it back, as at an open question."""

    asked = threading.Event()  # a question is open
    answer_now = threading.Event()  # the modeller answers
    begins = threading.Event()  # begin is at the plug-in
    begin_goes = threading.Event()
    ends_itself = True  # a plug-in that ends the job of a chat that has gone
    still: list = []

    def begin(self, *args):
        Bridge.begins.set()
        Bridge.begin_goes.wait(HELD)
        return super().begin(*args)

    def _question(self):
        Bridge.asked.set()
        Bridge.answer_now.wait(HELD)

    def ask_keep(self, *args):
        self._question()
        return super().ask_keep(*args)

    def ask_erase(self, *args):
        self._question()
        return super().ask_erase(*args)

    def ends_lost_jobs(self):
        return Bridge.ends_itself

    def still_working(self, job):
        Bridge.still.append(job)


@pytest.fixture
def at_gate(env, monkeypatch):
    for event in (Bridge.asked, Bridge.answer_now, Bridge.begins):
        event.clear()
    Bridge.begin_goes.set()
    Bridge.ends_itself, Bridge.still = True, []
    monkeypatch.setattr(gate, "Bridge", Bridge)
    monkeypatch.setattr(gate, "_last_change", None)
    monkeypatch.setattr(gate, "_no_undo", "nothing yet")
    monkeypatch.setattr(gate, "_lock", asyncio.Lock())  # one that was waited for belongs to its test's event loop
    monkeypatch.setattr(gate, "_closing", None)
    gate._waiting.clear()
    gate._activity.clear()
    yield env
    Bridge.answer_now.set()
    Bridge.begin_goes.set()
    left = {"a call being finished": gate._closing, "the gate": gate._lock.locked(), "calls waiting": gate._waiting, "a job": gate._current}
    assert not any(left.values()), f"this test left something for the next one: {left}"
    asyncio.run(asyncio.wait_for(connection.run(lambda: None), HELD))  # nor is AutoCAD's thread still held


async def until(true, said=None) -> None:
    """Wait for it by the clock. ``said``: what the call that should bring it there answered, if it ended before that.

    Each look waits longer than one tick of Windows' clock (15.6 ms). asyncio fires a shorter sleep at once
    while another task is awake: a thousand looks 5 ms apart were over in a few milliseconds, not in 5 seconds.
    """
    end = time.monotonic() + SOON
    while not true():
        assert not said, f"the call ended before it came that far: {said}"
        assert time.monotonic() < end, "it never came that far"
        await asyncio.sleep(0.02)


async def there(event: threading.Event, said=None) -> None:
    await until(event.is_set, said)


def stopped(tool, when: threading.Event, then=None, **args) -> float:
    """Call ``tool`` and stop it, as the library does, once ``when`` is set; ``then`` runs a moment later.

    Returns how many seconds it took from the stop until the call had ended.
    """
    took = 0.0

    async def main() -> None:
        nonlocal took

        async def stop() -> None:
            nonlocal took
            await there(when)
            scope.cancel()
            took = time.monotonic()
            await asyncio.sleep(0.05)
            if then:
                then()

        with anyio.CancelScope() as scope:
            stopping = asyncio.create_task(stop())
            await tool(**args)
            await asyncio.sleep(0)  # what the library does next: it sends the answer, and is stopped there
            raise AssertionError("the call was not stopped")
        took = time.monotonic() - took
        await stopping
        assert not gate._lock.locked()

    asyncio.run(asyncio.wait_for(main(), 3 * HELD))
    return took


def drawing_tool(name="autocad_draw_line", answer='{"created": true, "handle": "2A"}'):
    """A tool that writes on AutoCAD's thread and is held back there: before its write, and in the middle of it."""
    class Held:
        at_work, may_write = threading.Event(), threading.Event()
        writing, may_finish = threading.Event(), threading.Event()
        finished: list = []

    async def tool() -> str:
        def work() -> str:
            Held.at_work.set()
            Held.may_write.wait(HELD)
            connection.mark_writing()
            Held.writing.set()
            Held.may_finish.wait(HELD)
            Held.finished.append(len(test_gate.FakeBridge.calls))
            return answer

        return await connection.run(work)

    tool.__name__ = name
    return tool_errors(tool), Held


# --- the end and the log always happen ---------------------------------------


def test_a_stopped_call_still_sends_one_end_and_its_log_line(at_gate):
    waiting = threading.Event()

    async def tool() -> str:
        waiting.set()
        await asyncio.sleep(60)

    tool.__name__ = "autocad_list_layers"
    assert stopped(tool_errors(tool), waiting) < SOON
    assert [end[1:] for end in ends()] == [("job1", False, "cancelled")]
    line = audit_lines()[-1]
    assert (line["tool"], line["ok"], line["outcome"]) == ("autocad_list_layers", False, "cancelled")
    assert line["stopped"] == gate.STOPPED_BEFORE and "reason" not in line


def test_stopped_while_the_plugin_begins_the_job(at_gate):
    Bridge.begin_goes.clear()
    tool, calls = make_tool("autocad_draw_line")
    stopped(tool, Bridge.begins, then=Bridge.begin_goes.set)
    assert calls == [], "the work began although nobody wanted it any more"
    assert [end[3] for end in ends()] == ["cancelled"], "the plug-in was left with a job that never ends"
    assert audit_lines()[-1]["stopped"] == gate.STOPPED_BEFORE


def test_stopped_before_heron_reached_autocad(at_gate, monkeypatch):
    looking = threading.Event()

    async def probe():
        looking.set()
        await asyncio.sleep(60)

    monkeypatch.setattr(gate, "_probe", probe)
    tool, calls = make_tool("autocad_draw_line")
    stopped(tool, looking)
    assert calls == [] and test_gate.FakeBridge.calls == []
    assert audit_lines()[-1]["outcome"] == "cancelled"


def test_an_error_after_the_begin_still_sends_the_end(at_gate, monkeypatch):
    monkeypatch.setattr(gate, "replacing", lambda *_: 1 / 0)
    tool, _ = make_tool("autocad_draw_line")
    with pytest.raises(ZeroDivisionError):
        asyncio.run(tool())
    assert len(ends()) == 1


# --- the work on AutoCAD's thread ----------------------------------------------


def test_a_write_that_has_begun_is_finished_counted_and_told(at_gate):
    test_gate.FakeBridge.counted = FOUND
    tool, held = drawing_tool()
    held.may_write.set()
    stopped(tool, held.writing, then=held.may_finish.set)
    calls = [call[0] for call in test_gate.FakeBridge.calls]
    assert held.finished and calls == ["begin", "changes", "end"]
    assert held.finished[0] == 1, "the count or the end was asked before the write was over"
    line = audit_lines()[-1]
    assert line["stopped"] == gate.STOPPED_WORKING
    assert line["changes"] == {"added": 1, "modified": 0, "erased": 0}
    assert gate.activity()[0]["stopped"] == gate.STOPPED_WORKING
    assert gate.last_change() is None and "did not end cleanly" in gate.why_no_undo()


def test_work_that_has_not_written_yet_writes_nothing_any_more(at_gate):
    tool, held = drawing_tool()
    held.may_finish.set()
    before = connection.write_count()
    stopped(tool, held.at_work, then=held.may_write.set)
    assert not held.writing.is_set() and connection.write_count() == before
    assert audit_lines()[-1]["stopped"] == gate.STOPPED_BEFORE
    assert [end[3] for end in ends()] == ["cancelled"]


@pytest.mark.parametrize("when", ["before the line", "in the middle of it"])
def test_heron_s_own_line_tool_is_stopped_the_same_way(at_gate, monkeypatch, when):
    """Not a stand-in: the tool, its undo group and its write as they are, with only the drawing made up."""
    came, go, did = threading.Event(), threading.Event(), []

    def hold(here):
        if here == when:
            came.set()
            go.wait(HELD)

    class Line:
        Handle, ObjectName, Layer, Length, Angle = "2A", "AcDbLine", "0", 5000.0, 0.0

    class Doc:
        FullName = Name = r"C:\a.dwg"

        def __init__(self):
            self.ModelSpace = self

        def GetVariable(self, name):
            hold("before the line")
            return 0

        def StartUndoMark(self):
            did.append("group begins")

        def EndUndoMark(self):
            did.append("group ends")

        def AddLine(self, start, end):
            hold("in the middle of it")
            did.append("line")
            return Line()

    monkeypatch.setattr(draw, "get_doc", Doc)
    monkeypatch.setattr(draw, "get_space", lambda doc, space: doc)
    monkeypatch.setattr(draw, "ready_properties", lambda *_: None)
    monkeypatch.setattr(draw, "apply_properties", lambda *_: [])
    stopped(draw.autocad_draw_line, came, then=go.set, start=[0, 0], end=[5000, 0])
    line = audit_lines()[-1]
    if when == "before the line":
        assert did == [] and line["stopped"] == gate.STOPPED_BEFORE
    else:
        assert did == ["group begins", "line", "group ends"] and line["stopped"] == gate.STOPPED_WORKING
    assert [end[3] for end in ends()] == ["cancelled"]


def test_work_still_waiting_for_autocads_thread_never_runs(at_gate):
    busy, go, ran = threading.Event(), threading.Event(), []

    async def tool() -> str:
        first = asyncio.create_task(connection.run(lambda: (busy.set(), go.wait(HELD))))
        await there(busy)
        try:
            return await connection.run(lambda: ran.append(1))
        finally:
            first.cancel()

    tool.__name__ = "autocad_list_layers"
    stopped(tool_errors(tool), busy, then=go.set)
    assert ran == []


def test_a_busy_autocad_is_not_asked_again_for_a_stopped_call(at_gate):
    asked, tries = threading.Event(), []

    async def tool() -> str:
        def work():
            tries.append(1)
            asked.set()
            raise test_gate.BUSY

        return await connection.run(work)

    tool.__name__ = "autocad_draw_line"
    assert stopped(tool_errors(tool), asked) < connection.RETRY_WINDOW / 2
    assert len(tries) <= 2


@pytest.mark.parametrize("what", ["a save", "a new drawing", "a setting"])
def test_stopped_between_two_tries_of_a_busy_autocad_nothing_is_written(at_gate, monkeypatch, what):
    """The first try only asked, and AutoCAD turned it away: it had not begun, and the stop holds (#417)."""
    asked, tries, wrote = threading.Event(), [], []

    def write(*_):
        tries.append(1)
        asked.set()
        if len(tries) < 6:  # over a second: the stop comes in between
            raise test_gate.BUSY
        wrote.append(what)
        return Doc()

    class Doc:
        Name, FullName = "a.dwg", r"C:\a.dwg"
        Save = SetVariable = write
        Documents = type("Documents", (), {"Add": write})()

        def GetVariable(self, name):
            return 1.0

    monkeypatch.setattr(document, "get_doc", Doc)
    monkeypatch.setattr(document, "get_app", lambda **_: Doc())
    monkeypatch.setattr(document, "_units_of", lambda _: "millimetres")
    tool, args = {
        "a save": (document.autocad_save_drawing, {}),
        "a new drawing": (document.autocad_create_drawing, {}),
        "a setting": (document.autocad_set_variable, {"name": "LTSCALE", "value": "2"}),
    }[what]
    stopped(tool, asked, **args)
    assert wrote == [] and len(tries) < 6, "the stopped write went ahead on a later try"
    assert audit_lines()[-1]["stopped"] == gate.STOPPED_BEFORE


def test_what_has_begun_stays_begun_when_a_later_write_meets_a_busy_autocad(monkeypatch):
    """The pattern file is there, the support path is busy: the job is finished, not left half done."""
    ticket = connection.Ticket()
    monkeypatch.setattr(connection._attempt, "ticket", ticket, raising=False)

    def turned_away():
        with pytest.raises(type(test_gate.BUSY)), connection.one_write():
            raise test_gate.BUSY

    turned_away()
    with connection.one_write():
        pass
    turned_away()
    ticket.call_off()
    assert not ticket.off() and ticket.may_write()
    fresh = connection.Ticket()
    monkeypatch.setattr(connection._attempt, "ticket", fresh)
    turned_away()
    fresh.call_off()
    assert fresh.off() and not fresh.may_write()


def test_what_a_tool_puts_back_when_it_is_stopped_is_done(at_gate):
    working, go, back = threading.Event(), threading.Event(), []

    async def tool() -> str:
        try:
            return await connection.run(lambda: (working.set(), go.wait(HELD)))
        finally:
            await connection.run(lambda: (connection.mark_writing(), back.append("the view")))

    tool.__name__ = "autocad_list_layers"
    stopped(tool_errors(tool), working, then=go.set)
    assert back == ["the view"]
    assert ends()[-1][3] == "cancelled"


def test_the_first_write_decides_and_the_later_ones_are_finished():
    ticket = connection.Ticket()
    assert ticket.may_write()
    ticket.call_off()
    assert ticket.may_write() and not ticket.off()
    late = connection.Ticket()
    late.call_off()
    assert late.off() and not late.may_write()
    put_back = connection.Ticket(puts_back=True)
    put_back.call_off()
    assert not put_back.off() and put_back.may_write()


def test_called_off_is_a_plain_error_and_not_a_busy_autocad():
    from autocad_mcp.core.errors import AutocadError, is_busy, is_retryable

    assert isinstance(CalledOff(), AutocadError) and not is_retryable(CalledOff()) and not is_busy(CalledOff())


def test_a_stopped_dry_run_goes_back_to_its_mark(at_gate):
    test_gate.FakeBridge.counted = FOUND
    tool, held = drawing_tool()
    held.may_write.set()
    stopped(tool, held.writing, then=held.may_finish.set, dry_run=True)
    assert (at_gate["marks"], at_gate["discards"]) == (1, 1)
    assert [end[3] for end in ends()] == ["cancelled"]


def test_a_stopped_dry_run_that_cannot_go_back_says_so(at_gate, monkeypatch):
    async def busy():
        raise gate.AutocadError("AutoCAD is busy.")

    monkeypatch.setattr(gate, "_discard", busy)
    tool, held = drawing_tool()
    held.may_write.set()
    stopped(tool, held.writing, then=held.may_finish.set, dry_run=True)
    assert audit_lines()[-1]["outcome"] == "cancelled_dry_run_not_undone"


# --- a question is open in AutoCAD ----------------------------------------------


@pytest.mark.parametrize(("answer", "taken_back", "outcome"), [("discard", 1, "discarded"), ("keep", 0, "done")])
def test_a_late_answer_to_keep_or_discard_is_done(at_gate, answer, taken_back, outcome):
    test_gate.FakeBridge.ask_to_keep, test_gate.FakeBridge.answer = True, answer
    test_gate.FakeBridge.counted = FOUND
    tool, _ = make_tool("autocad_draw_line")
    stopped(tool, Bridge.asked, then=Bridge.answer_now.set)
    assert at_gate["discards"] == taken_back
    assert [end[3] for end in ends()] == [outcome]
    line = audit_lines()[-1]
    assert (line["outcome"], line["stopped"]) == (outcome, gate.STOPPED_ASKED)
    assert (gate.last_change() is None) is bool(taken_back)


def test_a_late_undo_the_whole_change_is_done(at_gate, monkeypatch):
    monkeypatch.setattr(gate, "replacing", lambda *_: "Join Curves")
    test_gate.FakeBridge.counted = ERASED
    test_gate.FakeBridge.erase_answer = {"answer": "undo_whole"}
    at_gate["back_on_undo"] = set(ERASED["erased_handles"])
    tool, _ = make_tool("autocad_join_curves")
    stopped(tool, Bridge.asked, then=Bridge.answer_now.set)
    assert at_gate["discards"] == 1
    line = audit_lines()[-1]
    assert (line["outcome"], line["stopped"]) == ("discarded", gate.STOPPED_ASKED)


def test_a_write_that_erased_is_still_asked_about_when_the_chat_stopped_it(at_gate):
    """A stopped chat must not get round the modeller's yes to an erase (D-50)."""
    test_gate.FakeBridge.counted = ERASED
    test_gate.FakeBridge.erase_answer = {"answer": "kept"}
    Bridge.answer_now.set()
    tool, held = drawing_tool("autocad_delete_entities")
    held.may_write.set()
    stopped(tool, held.writing, then=held.may_finish.set)
    assert "ask_erase" in [call[0] for call in test_gate.FakeBridge.calls]
    assert audit_lines()[-1]["outcome"] == "cancelled"


def test_the_next_call_is_told_why_it_waits(at_gate, monkeypatch):
    """The question may stay open for nine minutes: a chat that hears nothing would look broken.

    With the library's own client and a real stop: test_the_real_library_tells_every_call_behind_a_stopped_one.
    """
    monkeypatch.setattr(gate, "CLOSING_WAIT", 0.1)
    monkeypatch.setattr(gate, "LOOK_EVERY", 0.02)
    monkeypatch.setattr(progress, "current", lambda: object())
    halted = threading.Event()
    monkeypatch.setattr(progress, "stopped_by_chat", halted.is_set)
    monkeypatch.setattr(progress, "client_gone", lambda: False)
    test_gate.FakeBridge.ask_to_keep, test_gate.FakeBridge.answer = True, "discard"
    first, _ = make_tool("autocad_draw_line")
    second, calls = make_tool("autocad_draw_circle")
    why, asked_why = make_tool("autocad_why", "it says why", writes=False)

    async def main():
        stopped_one = asyncio.create_task(first())
        await there(Bridge.asked)
        halted.set()
        await until(lambda: gate._closing is not None)
        refused = await second()
        assert audit_lines()[-1]["outcome"] == "refused"
        assert gate._closing is not None and gate._lock.locked(), "the stopped call is still being finished"
        assert asked_why == [] and await why() == "it says why", "a tool that needs no AutoCAD had to wait too"
        assert calls == []
        halted.clear()
        Bridge.answer_now.set()
        await stopped_one
        test_gate.FakeBridge.ask_to_keep = False
        return refused, await second()

    refused, answered = asyncio.run(asyncio.wait_for(main(), 3 * HELD))
    assert refused.startswith("REFUSED") and "'Draw Line'" in refused and "answer the question Heron shows there" in refused
    assert answered.startswith("DONE") and calls == [1]
    assert at_gate["discards"] == 1


async def hears(client, tool: str, into: dict) -> None:
    into[tool] = (await client.call_tool(tool, {})).content[0].text


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_the_real_library_tells_every_call_behind_a_stopped_one_why_it_waits(at_gate, monkeypatch, mode):
    """One was at the gate already when the chat stopped the first call, and waited nine minutes in silence (#419)."""
    monkeypatch.setattr(gate, "CLOSING_WAIT", 0.3)
    monkeypatch.setattr(gate, "LOOK_EVERY", 0.02)
    test_gate.FakeBridge.ask_to_keep, test_gate.FakeBridge.answer = True, "discard"
    first, _ = make_tool("autocad_draw_line")
    waits, drawn = make_tool("autocad_draw_circle")
    later, drawn_later = make_tool("autocad_draw_arc")
    why, _ = make_tool("autocad_why", "it says why", writes=False)
    said: dict = {}
    first_said: dict = {}

    async def main():
        async with served(first, waits, later, why) as (wire, _, _ended):
            async with Client(wire(), mode=mode) as client, anyio.create_task_group() as calls:
                with anyio.CancelScope() as chat_waits:
                    async with anyio.create_task_group() as of_the_first:
                        of_the_first.start_soon(hears, client, "it", first_said)
                        await there(Bridge.asked, first_said)
                        calls.start_soon(hears, client, "autocad_draw_circle", said)
                        await asyncio.sleep(0.5)
                        assert said == {}, "with nothing stopped, a call waits for its turn as long as it takes"
                        chat_waits.cancel()  # Esc: the client tells the server that nobody wants the answer
                await until(lambda: "autocad_draw_circle" in said)  # it was waiting before the stop
                monkeypatch.setattr(gate, "CLOSING_WAIT", HELD)
                await hears(client, "autocad_why", said)  # a tool that needs no AutoCAD does not wait at all
                monkeypatch.setattr(gate, "CLOSING_WAIT", 0.1)
                await hears(client, "autocad_draw_arc", said)  # and one that came after the stop
                assert drawn == drawn_later == [] and at_gate["discards"] == 0, "the question is still open"
                Bridge.answer_now.set()
                await until(lambda: gate._closing is None and not gate._lock.locked())
                test_gate.FakeBridge.ask_to_keep = False
                await hears(client, "autocad_draw_circle", said_after)

    said_after: dict = {}
    asyncio.run(asyncio.wait_for(main(), 3 * HELD))
    assert said["autocad_why"] == "it says why"
    for tool in ("autocad_draw_circle", "autocad_draw_arc"):
        assert said[tool].startswith("REFUSED") and "'Draw Line'" in said[tool]
        assert "answer the question Heron shows there" in said[tool]
    assert said_after["autocad_draw_circle"].startswith("DONE") and drawn == [1]
    assert at_gate["discards"] == 1


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_the_call_right_after_a_stopped_one_is_done_time_after_time(at_gate, monkeypatch, mode):
    """In one server and one chat: nothing of the stopped call may stay behind to refuse or hold up the next one."""
    monkeypatch.setattr(gate, "CLOSING_WAIT", HELD)
    monkeypatch.setattr(gate, "LOOK_EVERY", 0.02)
    test_gate.FakeBridge.answer = "discard"
    first, _ = make_tool("autocad_draw_line")
    after, drawn = make_tool("autocad_draw_circle")
    times = 5

    async def main():
        async with served(first, after) as (wire, _, _ended), Client(wire(), mode=mode) as client:
            for n in range(times):
                Bridge.asked.clear()
                Bridge.answer_now.clear()
                test_gate.FakeBridge.ask_to_keep = True
                said: dict = {}
                async with anyio.create_task_group() as stopped_one:
                    stopped_one.start_soon(hears, client, "it", said)
                    await there(Bridge.asked, said)
                    stopped_one.cancel_scope.cancel()
                await until(lambda: gate._closing is not None)
                test_gate.FakeBridge.ask_to_keep = False
                async with anyio.create_task_group() as next_one:
                    next_one.start_soon(hears, client, "autocad_draw_circle", said)
                    await asyncio.sleep(0.05)  # it is at the gate while the stopped one is still being finished
                    Bridge.answer_now.set()
                assert said["autocad_draw_circle"].startswith("DONE"), (n, said)

    asyncio.run(asyncio.wait_for(main(), 3 * HELD))
    assert drawn == [1] * times and at_gate["discards"] == times


def test_calls_that_wait_behind_a_stopped_one_go_on_in_their_order_when_it_is_soon_over(at_gate, monkeypatch):
    monkeypatch.setattr(gate, "CLOSING_WAIT", HELD)
    tool, held = drawing_tool()
    held.may_write.set()
    order: list[str] = []

    def named(name):
        async def work() -> str:
            order.append(name)
            return "[]"

        work.__name__ = name
        return tool_errors(work)

    async def main():
        scope = anyio.CancelScope()
        running = asyncio.create_task(within(scope, tool))
        await there(held.writing)
        behind = [asyncio.create_task(named(name)()) for name in ("autocad_list_layers", "autocad_list_blocks", "autocad_status")]
        await asyncio.sleep(0.05)
        scope.cancel()
        await until(lambda: gate._closing is not None)
        assert order == []
        held.may_finish.set()
        await asyncio.gather(running, *behind)

    async def within(scope, work):
        with scope:
            await work()

    asyncio.run(asyncio.wait_for(main(), 3 * HELD))
    assert order == ["autocad_list_layers", "autocad_list_blocks", "autocad_status"]
    assert gate._closing is None and not gate._waiting


# --- the chat's program has closed -------------------------------------------------


@pytest.fixture
def gone(at_gate, monkeypatch):
    left = threading.Event()
    monkeypatch.setattr(progress, "current", lambda: object())
    monkeypatch.setattr(progress, "stopped_by_chat", lambda: False)
    monkeypatch.setattr(progress, "client_gone", left.is_set)
    monkeypatch.setattr(gate, "LOOK_EVERY", 0.02)
    monkeypatch.setattr(gate, "GONE_WAIT", 0.1)
    return left


@pytest.mark.parametrize("ends_itself", [True, False])
def test_with_its_program_gone_an_open_question_is_left(at_gate, gone, ends_itself):
    """The server closes with its client. A new plug-in ends the job itself; an older one needs the end."""
    Bridge.ends_itself = ends_itself
    test_gate.FakeBridge.ask_to_keep = True
    tool, _ = make_tool("autocad_draw_line")
    assert stopped(tool, Bridge.asked, then=gone.set) < SOON, "the server stayed for an answer nobody needs"
    assert [end[3] for end in ends()] == ([] if ends_itself else ["cancelled"])
    line = audit_lines()[-1]
    assert (line["ok"], line["outcome"], line["stopped"]) == (False, "cancelled", gate.STOPPED_GONE)


def test_with_its_program_gone_a_long_write_is_left(at_gate, gone):
    tool, held = drawing_tool()
    held.may_write.set()
    assert stopped(tool, held.writing, then=gone.set) < SOON
    held.may_finish.set()
    assert ends() == [] and audit_lines()[-1]["stopped"] == gate.STOPPED_GONE


def test_with_its_program_gone_a_short_write_is_finished(at_gate, gone, monkeypatch):
    monkeypatch.setattr(gate, "GONE_WAIT", 2.0)
    tool, held = drawing_tool()
    held.may_write.set()
    stopped(tool, held.writing, then=lambda: (gone.set(), held.may_finish.set()))
    assert [end[3] for end in ends()] == ["cancelled"]
    assert audit_lines()[-1]["stopped"] == gate.STOPPED_WORKING


def test_a_question_does_not_keep_the_server_from_closing():
    held, asked = threading.Event(), threading.Event()

    async def main():
        with anyio.move_on_after(0.05):
            await own_thread(lambda: (asked.set(), held.wait(HELD)))

    began = time.monotonic()
    asyncio.run(main())
    assert asked.is_set() and time.monotonic() - began < SOON
    held.set()


def test_a_long_piece_on_autocads_thread_does_not_keep_the_server_from_closing():
    held, working = threading.Event(), threading.Event()

    async def main():
        with anyio.move_on_after(0.05):
            await connection.run(lambda: (working.set(), held.wait(HELD)))

    began = time.monotonic()
    asyncio.run(main())
    assert working.is_set() and time.monotonic() - began < SOON
    held.set()


# --- a long job is not a lost one ----------------------------------------------------


def test_a_long_job_tells_the_plugin_that_it_goes_on(at_gate, monkeypatch):
    monkeypatch.setattr(gate, "STILL_EVERY", 0.02)

    async def tool() -> str:
        await asyncio.sleep(0.2)
        return "[]"

    tool.__name__ = "autocad_list_layers"
    asyncio.run(tool_errors(tool)())
    assert Bridge.still and set(Bridge.still) == {"job1"}
    told = len(Bridge.still)
    time.sleep(0.1)
    assert len(Bridge.still) == told


# --- the library's own server ------------------------------------------------------------


@asynccontextmanager
async def served(tool, *others):
    """The library's server with this tool ("it") and others by their own name, and the wire to it to cut."""
    server = MCPServer("heron test")
    server.tool(name="it")(tool)
    for other in others:
        server.tool(name=other.__name__)(other)
    progress.install(server)  # as registry.py does for Heron's own
    async with create_client_server_memory_streams() as (ours, theirs), anyio.create_task_group() as running:
        ended = anyio.Event()

        async def serve() -> None:
            low = server._lowlevel_server
            await low.run(*theirs, low.create_initialization_options())
            ended.set()

        running.start_soon(serve)

        @asynccontextmanager
        async def wire():
            yield ours

        yield wire, ours[1], ended


def heard(monkeypatch) -> dict:
    """Has progress say what it sees in the running call, at each look of the gate."""
    seen = {"stopped": False, "gone": False}
    stopped_by, gone_by = progress.stopped_by_chat, progress.client_gone

    def stopped_by_chat():
        seen["stopped"] = stopped_by() or seen["stopped"]
        return stopped_by()

    def client_gone():
        seen["gone"] = gone_by() or seen["gone"]
        return gone_by()

    monkeypatch.setattr(progress, "stopped_by_chat", stopped_by_chat)
    monkeypatch.setattr(progress, "client_gone", client_gone)
    return seen


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_the_real_library_stops_a_call_with_its_question_open(at_gate, monkeypatch, mode):
    monkeypatch.setattr(gate, "LOOK_EVERY", 0.02)
    seen = heard(monkeypatch)
    test_gate.FakeBridge.ask_to_keep, test_gate.FakeBridge.answer = True, "discard"
    tool, _ = make_tool("autocad_draw_line")

    async def main():
        said: dict = {}
        async with served(tool) as (wire, _, _ended):
            async with Client(wire(), mode=mode) as client, anyio.create_task_group() as calls:
                calls.start_soon(hears, client, "it", said)
                await there(Bridge.asked, said)
                calls.cancel_scope.cancel()  # the client sends notifications/cancelled, as a host does at Esc
            await until(lambda: seen["stopped"])
            Bridge.answer_now.set()
            await until(ends)

    asyncio.run(asyncio.wait_for(main(), 3 * HELD))
    assert seen["stopped"]
    assert at_gate["discards"] == 1 and [end[3] for end in ends()] == ["discarded"]


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_the_real_library_closes_with_its_client(at_gate, monkeypatch, mode):
    monkeypatch.setattr(gate, "LOOK_EVERY", 0.02)
    monkeypatch.setattr(gate, "GONE_WAIT", 0.1)
    seen = heard(monkeypatch)
    test_gate.FakeBridge.ask_to_keep = True
    tool, _ = make_tool("autocad_draw_line")
    closing = 0.0

    async def main():
        nonlocal closing
        async with served(tool) as (wire, to_server, ended):
            async with anyio.create_task_group() as calls:

                async def ask():
                    try:
                        async with Client(wire(), mode=mode) as client:
                            await hears(client, "it", said)
                    except Exception:  # noqa: BLE001 - the wire is cut under it
                        pass

                said: dict = {}
                calls.start_soon(ask)
                await there(Bridge.asked, said)
                await to_server.aclose()  # the host closes the server's stdin
                began = time.monotonic()
                await ended.wait()
                closing = time.monotonic() - began
                calls.cancel_scope.cancel()

    asyncio.run(asyncio.wait_for(main(), 3 * HELD))
    assert seen["gone"] and closing < SOON
    assert audit_lines()[-1]["stopped"] == gate.STOPPED_GONE
