"""The guard in conftest.py against a full run that stands still in Python's own socketpair (D-179). No AutoCAD."""

from __future__ import annotations

import socket
import sys

import conftest
import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Python has a socketpair of its own off Windows")


class LostFirst(socket.socket):
    """A local connection that never arrives, ``lose`` times: what the hung runs looked like."""

    lose = 0

    def connect(self, address):
        if LostFirst.lose:
            LostFirst.lose -= 1
            return
        super().connect(address)


@pytest.fixture
def losing(monkeypatch):
    def times(count):
        LostFirst.lose = count
        monkeypatch.setattr(conftest, "_Socket", LostFirst)

    return times


def joined(pair):
    left, right = pair
    with left, right:
        assert left.gettimeout() is None and right.gettimeout() is None  # as Python's own gives them
        left.sendall(b"up")
        right.sendall(b"down")
        return right.recv(2), left.recv(4)


def test_every_event_loop_in_the_run_gets_the_guarded_pair():
    assert socket.socketpair is conftest.guarded_socketpair


def test_a_pair_is_joined_with_no_warning(recwarn):
    assert joined(conftest.guarded_socketpair()) == (b"up", b"down")
    assert not recwarn


def test_a_connection_that_never_arrives_is_made_again_and_said(losing):
    losing(1)
    with pytest.warns(RuntimeWarning, match="never arrived"):
        pair = conftest.guarded_socketpair(wait=0.05)
    assert joined(pair) == (b"up", b"down")


def test_when_none_arrives_the_test_fails_instead_of_standing_still(losing):
    losing(99)
    with pytest.warns(RuntimeWarning), pytest.raises(TimeoutError, match="socketpair"):
        conftest.guarded_socketpair(wait=0.05)
    assert LostFirst.lose == 99 - conftest.PAIR_TRIES
