"""The check scripts never pick between two connected AutoCADs, and work in the one they are told (no AutoCAD)."""

from __future__ import annotations

import asyncio
import contextlib
import json
import types

import pytest
from live_fakes import load

from autocad_mcp.core import sessions
from autocad_mcp.tools import document

smoke_test = load("smoke_test")
memory_check = load("memory_check")
protocol_check = load("protocol_check")

ONE = {"pid": 1111, "acad_version": "26.0", "plugin_version": "1.10.0", "connected_since": "", "drawing": "PLAN-A.dwg"}
TWO = {**ONE, "pid": 2222, "acad_version": "25.0", "drawing": ""}


class Went(Exception):
    """The script went on to AutoCAD."""


@pytest.fixture
def connected(monkeypatch):
    """The AutoCADs whose Heron button is pressed; nothing past the pick is ever reached."""
    found = [ONE, TWO]
    monkeypatch.setattr(sessions, "connected", lambda: list(found))
    monkeypatch.setattr(sessions, "with_drawings", lambda acads: list(acads))
    sessions._chosen = None

    async def went(*args, **kwargs):
        raise Went(sessions.chosen())

    monkeypatch.setattr(document, "autocad_status", went)
    monkeypatch.setattr("autocad_mcp.core.connection.run", went)
    yield found
    sessions._chosen = None


HERE = {"smoke_test": lambda pid=None: smoke_test.main(pid), "memory_check": lambda pid=None: memory_check.main(10, pid)}


@pytest.mark.parametrize("name", sorted(HERE))
class TestTheScriptsInThisProcess:
    def test_two_connected_and_none_named_stops_with_the_choice(self, connected, capsys, name):
        assert asyncio.run(HERE[name]()) == 1
        said = capsys.readouterr().out
        assert "--autocad" in said and "1111" in said and "2222" in said and "PLAN-A.dwg" in said
        assert sessions.chosen() is None

    def test_the_one_named_is_the_one_it_works_in(self, connected, name):
        with pytest.raises(Went) as went:
            asyncio.run(HERE[name](2222))
        assert went.value.args == (2222,)

    def test_a_number_that_is_not_connected_stops_it(self, connected, capsys, name):
        assert asyncio.run(HERE[name](3333)) == 1
        assert "Cannot work in process 3333" in capsys.readouterr().out

    def test_with_one_connected_nothing_is_asked(self, connected, name):
        connected.remove(TWO)
        with pytest.raises(Went):
            asyncio.run(HERE[name]())


class _Server:
    """The server under test, as the protocol check's client sees it."""

    def __init__(self, acads):
        self.acads, self.calls = acads, []

    async def initialize(self):
        return types.SimpleNamespace(server_info=types.SimpleNamespace(name="heron", version="1"), instructions="")

    async def list_tools(self):
        return types.SimpleNamespace(tools=[])

    async def call_tool(self, name, arguments):
        self.calls.append((name, arguments))
        if name == "autocad_use_autocad":
            known = arguments.get("pid") in (None, *(acad["pid"] for acad in self.acads))
            text = json.dumps({"connected": self.acads}) if known else "Error: No AutoCAD connected to Heron has it."
        elif name == "autocad_status":
            text = json.dumps({"connected": True, "version": "26.0"})
        else:
            text = "Error: no such object"
        return types.SimpleNamespace(content=[types.SimpleNamespace(text=text)])


@pytest.fixture
def server(monkeypatch):
    made = _Server([ONE, TWO])

    @contextlib.asynccontextmanager
    async def client(params):
        yield None, None

    @contextlib.asynccontextmanager
    async def session(read, write):
        yield made

    monkeypatch.setattr(protocol_check.os.path, "isfile", lambda path: True)
    monkeypatch.setattr(protocol_check, "stdio_client", client)
    monkeypatch.setattr(protocol_check, "ClientSession", session)
    return made


class TestTheProtocolCheck:
    """Its Heron is another process, so the pick goes over the wire like every other call."""

    def test_two_connected_is_no_pass(self, server, capsys):
        assert asyncio.run(protocol_check.main()) == 1
        said = capsys.readouterr().out
        assert "--autocad" in said and "protocol layer is fine" not in said
        assert "autocad_status" not in [name for name, _ in server.calls]

    def test_the_one_named_is_picked_before_the_status(self, server):
        assert asyncio.run(protocol_check.main(2222)) == 0
        assert [call for call in server.calls if call[0] != "autocad_get_entity"] == [
            ("autocad_use_autocad", {"pid": 2222}), ("autocad_status", {}),
        ]

    def test_a_number_that_is_not_connected_stops_it(self, server):
        assert asyncio.run(protocol_check.main(3333)) == 1

    @pytest.mark.parametrize("acads", [[], [ONE]])
    def test_with_one_or_none_it_goes_on(self, server, acads):
        server.acads = acads
        assert asyncio.run(protocol_check.main()) == 0
