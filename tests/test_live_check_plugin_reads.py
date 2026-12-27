"""The AU, BB, BE, BI, BJ and BK rows left to a person each have a reason; the others are measured in live_check_compare."""

from __future__ import annotations

from live_fakes import load, scripted_later

reads = load("live_check_plugin_reads")
compare = load("live_check_compare")


def test_nothing_is_measured_here():
    assert reads.CHECKS == ()


def test_every_row_has_its_reason_or_is_compared():
    want = {f"AU{n}" for n in range(1, 9)} | {f"BB{n}" for n in range(1, 11)} | {f"BE{n}" for n in range(1, 11)} | {f"BI{n}" for n in range(1, 6)} | {f"BJ{n}" for n in range(1, 8)} | {f"BK{n}" for n in range(1, 8)}
    compared = {c.row for c in compare.CHECKS if c.group != "AS"}
    assert not compared & set(reads.BY_EYE)
    later = scripted_later("AU", "BB", "BE", "BI", "BJ", "BK")
    assert not later & (compared | set(reads.BY_EYE))
    assert compared | set(reads.BY_EYE) | later == want


def test_no_reason_is_just_a_label():
    assert all(len(why.split()) >= 6 for why in reads.BY_EYE.values())
