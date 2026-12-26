"""A job stays in the drawing it began in, whatever another call of the same chat does between its steps (D-180)."""

from __future__ import annotations

import asyncio
from pathlib import Path
from types import SimpleNamespace

import anyio
import pytest
from test_gate import FakeBridge
from test_gate import env as gate_env  # noqa: F401 - the gate's own fixture, used by name in acad
from test_play_steps import CIRCLE, LAYERS, LISP, SAVE, acad, play  # noqa: F401 - the player's own fixture

from autocad_mcp.acad import play_record
from autocad_mcp.core import gate
from autocad_mcp.core.drawing_events import Mark
from autocad_mcp.tools import play_steps

A, B, C = r"C:\a.dwg", r"C:\issue\b.dwg", r"C:\c.dwg"


class Chat:
    """The same chat's other calls, through the real gate: they wait for their turn like any call."""

    def __init__(self, acad):  # noqa: F811
        self.acad, self.calls, self.does = acad, [], {}
        acad.at = self.at

    def at(self, step, *calls):
        """These calls come in while that step runs."""
        self.does[step] = calls

    def now(self, *calls):
        self.calls += [asyncio.create_task(call()) for call in calls]

    def switch_to(self, drawing):
        async def work():
            self.acad.env["drawing"] = drawing
            await asyncio.sleep(0)
            return "{}"

        return lambda: gate.guarded("autocad_switch_drawing", work)

    @staticmethod
    async def status():
        async def work():
            return "{}"

        return await gate.guarded("autocad_status", work)


@pytest.fixture
def chat(acad, monkeypatch):  # noqa: F811
    """What each step landed in, and a hook for what comes in while it runs."""
    monkeypatch.setattr(gate, "_lock", asyncio.Lock())  # a lock that was waited for belongs to that test's event loop
    chat = Chat(acad)
    acad.landed = []

    class Ran(list):
        def append(self, call):
            super().append(call)
            acad.landed.append(acad.env["drawing"])
            chat.now(*chat.does.get(len(self), ()))

    acad.ran = Ran()
    yield chat
    went_wrong = [call.exception() for call in chat.calls if not call.cancelled() and call.exception()]
    assert not went_wrong, went_wrong


@pytest.fixture
def plugin(monkeypatch):
    """A plug-in that keeps AutoCAD's document events (#48), and the mark of a check made before the job."""
    log = {"epoch": "e1", "seq": 4, "active": A, "lost": False, "events": []}

    def happened(kind, drawing, was=""):
        log["seq"] += 1
        log["events"].append({"seq": log["seq"], "kind": kind, "drawing": drawing, "was": was, "at": "10:00"})
        log["active"] = drawing

    monkeypatch.setattr(FakeBridge, "drawing_events", lambda self, since: {**log, "events": [e for e in log["events"] if e["seq"] > since]}, raising=False)
    monkeypatch.setattr(FakeBridge, "drawing_mark", lambda self: (log["epoch"], log["seq"]), raising=False)
    return happened


def start_in(drawing):
    gate.reset(looked_at=drawing, mark=Mark(1234, "e1", 4))


class TestAnotherCallChecksAnotherDrawing:
    def test_calls_that_waited_for_their_turn_go_first_and_the_next_step_is_not_sent(self, acad, chat):  # noqa: F811
        chat.at(1, chat.switch_to(C), chat.status)
        path = acad.job(CIRCLE, CIRCLE, CIRCLE)
        line, out = play(path)
        assert acad.landed == [A]
        stop = out["stopped_at"]
        assert (stop["step"], stop["did_its_work"]) == (2, False) and "a.dwg" in stop["why"] and "c.dwg" in stop["why"]
        assert line == "DONE - only step 1 of 3: the job STOPPED at step 2." and "start_at=2" in out["go_on"]
        record = play_record.load(Path(path))
        assert (record.last, record.cut_off, record.drawing) == (1, None, A)

    def test_it_goes_on_once_the_right_drawing_is_checked_again(self, acad, chat):  # noqa: F811
        chat.at(1, chat.switch_to(C), chat.status)
        path = acad.job(CIRCLE, CIRCLE, CIRCLE)
        play(path)
        acad.env["drawing"] = A
        gate.reset(looked_at=A)
        assert play(path, start_at=2)[1]["status"] == "finished" and acad.landed == [A, A, A]

    def test_a_call_that_comes_in_at_the_last_moment_waits_for_the_step(self, acad, chat, monkeypatch):  # noqa: F811
        look, looks = play_steps._checked_now, []

        def looked():
            looks.append(look())
            if len(acad.ran) == 1 and not chat.calls and gate._lock.locked() is False:
                # The player looks before step 2: these are there from now on, and the step is not at the gate yet.
                chat.now(chat.switch_to(C), chat.status)
            return looks[-1]

        monkeypatch.setattr(play_steps, "_checked_now", looked)
        out = play(acad.job(CIRCLE, CIRCLE, CIRCLE))[1]
        assert acad.landed == [A, A] and out["stopped_at"]["step"] == 3

    def test_a_check_that_comes_in_while_another_call_runs_is_seen_too(self, acad, chat):  # noqa: F811
        async def switch():
            chat.now(chat.status)  # it queues behind the player, which waits for this call already
            await asyncio.sleep(0.01)
            acad.env["drawing"] = C
            return "{}"

        chat.at(1, lambda: gate.guarded("autocad_switch_drawing", switch))
        assert play(acad.job(CIRCLE, CIRCLE))[1]["stopped_at"]["step"] == 2 and acad.landed == [A]

    def test_a_read_step_is_not_sent_either(self, acad, chat):  # noqa: F811
        chat.at(1, chat.switch_to(C), chat.status)
        assert play(acad.job(CIRCLE, LAYERS))[1]["status"] == "stopped" and acad.landed == [A]

    def test_the_same_drawing_checked_again_stops_nothing(self, acad, chat):  # noqa: F811
        chat.at(1, chat.status, chat.status)
        assert play(acad.job(CIRCLE, CIRCLE))[1]["status"] == "finished"

    def test_with_the_plugins_events_another_drawing_is_still_another(self, acad, chat, plugin):  # noqa: F811
        start_in(A)

        async def comes_to_the_front():
            plugin("activated", C)
            return await chat.switch_to(C)()

        chat.at(1, comes_to_the_front, chat.status)
        assert play(acad.job(CIRCLE, CIRCLE))[1]["stopped_at"]["step"] == 2 and acad.landed == [A]


class TestTheModellerBringsAnotherDrawingToTheFront:
    """No call checked it, so Heron still holds the job to its own drawing; a change was refused, a read was not (#421)."""

    def to_front(self, acad, drawing):  # noqa: F811
        async def work():
            acad.env["drawing"] = drawing

        return work

    def test_a_read_step_does_not_answer_from_it(self, acad, chat):  # noqa: F811
        chat.at(1, self.to_front(acad, C))
        path = acad.job(CIRCLE, LAYERS, CIRCLE)
        line, out = play(path)
        assert acad.landed == [A] and (out["stopped_at"]["step"], out["stopped_at"]["did_its_work"]) == (2, False)
        why = out["stopped_at"]["why"]
        assert "a.dwg" in why and "c.dwg" in why
        assert "reads only in the job's own drawing" in why and "change" not in why  # it was no change (#421)
        acad.env["drawing"] = A
        assert play(path, start_at=2)[1]["status"] == "finished" and acad.landed == [A, A, A]

    def test_handles_read_there_never_reach_a_change_here(self, acad, chat):  # noqa: F811
        """Every drawing uses the same handles: read in one, they are other objects in the job's own."""
        chat.at(1, self.to_front(acad, C))
        chat.at(2, self.to_front(acad, A))  # the modeller comes back before the next change
        acad.answer = {2: {"layers": [], "handles": ["2F"]}}
        move = {"tool": "autocad_move_entities", "args": {"handles": "{{found.handles}}", "displacement": [1, 0]}}
        out = play(acad.job(CIRCLE, {**LAYERS, "name": "found"}, move))[1]
        assert out["status"] == "stopped" and "move_entities" not in [name for name, _ in acad.ran]

    def test_with_the_plugins_events_too(self, acad, chat, plugin):  # noqa: F811
        start_in(A)

        async def to_front():
            plugin("activated", C)
            acad.env["drawing"] = C

        chat.at(1, to_front)
        assert play(acad.job(CIRCLE, LAYERS))[1]["stopped_at"]["step"] == 2 and acad.landed == [A]

    def test_a_read_of_the_chat_itself_is_as_before(self, acad):  # noqa: F811
        acad.env["drawing"] = C
        call = asyncio.run(play_steps.mcp.call_tool("autocad_list_layers", {}))
        assert "Error" not in call.content[0].text and len(acad.ran) == 1

    def test_and_so_it_is_after_a_job(self, acad, chat):  # noqa: F811
        play(acad.job(CIRCLE, LAYERS))
        self.test_a_read_of_the_chat_itself_is_as_before(SimpleNamespace(env=acad.env, ran=Counted(acad)))


class Counted:
    """The calls that ran since this was made."""

    def __init__(self, acad):  # noqa: F811
        self.acad, self.before = acad, len(acad.ran)

    def __len__(self):
        return len(self.acad.ran) - self.before


class TestASaveAsIsTheSameDrawing:
    def saved_as(self, acad, plugin, new):  # noqa: F811
        async def work():
            plugin("saved", new, was=acad.env["drawing"])
            acad.env["drawing"] = new

        return work

    def test_by_a_step_of_the_job(self, acad, chat, plugin):  # noqa: F811
        start_in(A)

        class Ran(type(acad.ran)):
            def append(self, call):
                super().append(call)
                if call[0] == "save_drawing":
                    plugin("saved", B, was=A)
                    acad.env["drawing"] = B

        acad.ran = Ran()
        path = acad.job(CIRCLE, {**SAVE, "args": {"path": B}}, CIRCLE, LISP, CIRCLE)
        assert play(path)[1]["status"] == "finished" and acad.landed == [A, A, B, B, B]
        assert play_record.load(Path(path)).drawing == B
        assert "already played in this drawing" in play(path)[1]

    def test_by_the_modeller_while_the_job_plays(self, acad, chat, plugin):  # noqa: F811
        start_in(A)
        chat.at(1, self.saved_as(acad, plugin, B))
        path = acad.job(CIRCLE, CIRCLE, CIRCLE, CIRCLE)
        assert play(path)[1]["status"] == "finished" and acad.landed == [A, B, B, B]
        assert play_record.load(Path(path)).drawing == B  # the last step included

    def test_a_read_after_it_with_a_plugin_that_cannot_tell(self, acad, chat):  # noqa: F811
        """No events, so the gate still has the old name; the job knows the new one from its own save."""

        class Ran(type(acad.ran)):
            def append(self, call):
                super().append(call)
                if call[0] == "save_drawing":
                    acad.env["drawing"] = B

        acad.ran = Ran()
        assert play(acad.job(CIRCLE, {**SAVE, "args": {"path": B}}, LAYERS))[1]["status"] == "finished"

    def test_a_read_after_one_by_the_modeller(self, acad, chat, plugin):  # noqa: F811
        start_in(A)
        chat.at(1, self.saved_as(acad, plugin, B))
        assert play(acad.job(CIRCLE, LAYERS, CIRCLE))[1]["status"] == "finished" and acad.landed == [A, B, B]

    def test_a_part_that_ends_right_after_it_says_to_look_at_the_drawing_again(self, acad, chat, monkeypatch):  # noqa: F811
        # The gate follows the new name at the next change, so until then this chat still has the old one.
        ticks = iter(range(0, 100_000, 100))
        monkeypatch.setattr(play_steps, "time", SimpleNamespace(monotonic=lambda: next(ticks)))
        out = play(acad.job({**SAVE, "args": {"path": B}}, CIRCLE, CIRCLE), max_seconds=5)[1]
        assert out["status"] == "paused" and out["next_step"] == 2
        assert any("b.dwg" in note and "autocad_status" in note for note in out["notes"])


class TestAfterAStoppedCall:
    """A call the chat stopped gives the gate back: the player waits for it before each step (#396, D-184)."""

    @staticmethod
    async def stopped(scope, began):
        """A call that is stopped as the MCP library does it, while it works."""

        async def work():
            began.set()
            await asyncio.sleep(60)

        with scope:
            await gate.guarded("autocad_draw_line", work)

    def test_a_job_played_after_it_goes_on(self, acad, chat):  # noqa: F811
        async def stop_one():
            scope, began = anyio.CancelScope(), asyncio.Event()
            running = asyncio.create_task(self.stopped(scope, began))
            await began.wait()
            scope.cancel()
            await asyncio.wait_for(running, 5)

        asyncio.run(stop_one())
        assert not gate._lock.locked() and gate._closing is None
        line, out = play(acad.job(CIRCLE, CIRCLE))
        assert out["status"] == "finished" and acad.landed == [A, A]

    def test_a_job_that_plays_when_it_is_stopped_goes_on(self, acad, chat):  # noqa: F811
        began, seen = asyncio.Event(), []

        async def another():
            scope = anyio.CancelScope()
            asyncio.get_running_loop().call_later(0.05, scope.cancel)
            await self.stopped(scope, began)
            seen.append(gate._lock.locked())

        chat.at(1, another)
        line, out = play(acad.job(CIRCLE, CIRCLE, CIRCLE))
        assert out["status"] == "finished" and acad.landed == [A, A, A]
        assert began.is_set() and len(seen) == 1
        assert [call[3] for call in FakeBridge.calls if call[0] == "end"].count("cancelled") == 1

    def test_one_with_its_question_still_open_stops_the_job_with_the_reason(self, acad, chat, monkeypatch):  # noqa: F811
        """The player waited behind it in silence for up to nine minutes (#419)."""
        monkeypatch.setattr(gate, "CLOSING_WAIT", 0.1)
        over = asyncio.Event()

        async def still_being_finished():
            async with gate._lock:
                call = gate._Call(anyio.CancelScope(), "Draw Line")
                call.asking = True
                gate._finishing(call)
                await over.wait()
                gate._finishing(None)

        async def main():
            chat.at(1, still_being_finished)
            path = acad.job(CIRCLE, CIRCLE)
            said = await play_steps.mcp.call_tool("autocad_play_steps", {"path": path})
            over.set()
            await asyncio.gather(*chat.calls)
            return path, said

        path, said = asyncio.run(asyncio.wait_for(main(), 10))
        text = said.content[0].text
        assert "Step 2 was not sent" in text and "'Draw Line'" in text and "answer the question Heron shows there" in text
        assert acad.landed == [A] and not gate._lock.locked()
        assert play(path, start_at=2)[1]["status"] == "finished" and acad.landed == [A, A]

    def test_a_waiting_call_stopped_at_that_very_moment_does_not_hold_it_for_ever(self, monkeypatch):
        """A stopped waiter leaves the queue only when it gets its turn on the loop, and nothing gave it one."""
        async def main() -> int:
            lock = asyncio.Lock()
            monkeypatch.setattr(gate, "_lock", lock)
            monkeypatch.setattr(gate, "_closing", None)
            await lock.acquire()
            waiting = asyncio.create_task(lock.acquire())
            await asyncio.sleep(0)
            waiting.cancel()
            lock.release()  # in the same instant: the stopped one is in the queue still
            turns, take = [], gate._turn

            async def counted():
                turns.append(1)
                assert len(turns) < 50, "it goes round for ever: no other task gets a turn"
                return await take()

            monkeypatch.setattr(gate, "_turn", counted)
            assert await gate.let_waiting_calls_through() == ""
            assert not lock.locked()
            await asyncio.gather(waiting, return_exceptions=True)
            return len(turns)

        assert asyncio.run(asyncio.wait_for(main(), 10)) <= 2

    def test_a_played_job_that_is_stopped_finishes_its_step_and_can_go_on(self, acad, chat):  # noqa: F811
        path = acad.job(CIRCLE, CIRCLE, CIRCLE)

        async def stop_in_step_2():
            with anyio.CancelScope() as scope:
                chat.does[2] = [lambda: asyncio.sleep(0, scope.cancel())]
                await play_steps.mcp.call_tool("autocad_play_steps", {"path": path})

        asyncio.run(asyncio.wait_for(stop_in_step_2(), 10))
        ended = [call[3] for call in FakeBridge.calls if call[0] == "end"]
        assert len(ended) == len([call for call in FakeBridge.calls if call[0] == "begin"]) and not gate._lock.locked()
        assert play(path, start_at=len(acad.landed) + 1)[1]["status"] == "finished" and acad.landed == [A, A, A]
