"""How far a long job got, kept across a cancelled call and a closed server (#313, D-176)."""

from __future__ import annotations

from pathlib import Path

from autocad_mcp.acad import play_record


def begin(tmp_path):
    record = play_record.load(tmp_path / "job.json")
    record.start("job", "f1", r"C:\a.dwg", afresh=True)
    return record


def done(record, number, name=None, **more):
    record.began(number, name)
    record.ended(number, name, **{"ok": True, "ran": True, "unknown": False, "word": "DONE", "drawing": r"C:\a.dwg", **more})


def test_what_was_played_and_kept_is_read_back(tmp_path):
    record = begin(tmp_path)
    done(record, 1, "Post", kept={"handle": "2A"})
    done(record, 2)
    again = play_record.load(tmp_path / "job.json")
    assert (again.last, again.ok, again.cut_off, again.played) == (2, True, None, {1, 2})
    assert (again.kept, again.drawing, again.fingerprint) == ({"post": {"handle": "2A"}}, r"C:\a.dwg", "f1")
    assert again == record  # the same facts, whether written or read


def test_a_step_that_never_answered_is_known(tmp_path):
    record = begin(tmp_path)
    done(record, 1)
    record.began(2, None)
    again = play_record.load(tmp_path / "job.json")
    assert (again.last, again.cut_off, again.begun) == (1, 2, True)


def test_a_failed_step_that_did_nothing_was_not_played(tmp_path):
    record = begin(tmp_path)
    done(record, 1, ok=False, ran=False, word="REFUSED")
    assert play_record.load(tmp_path / "job.json").played == set()


def test_starting_afresh_forgets_the_last_time(tmp_path):
    done(begin(tmp_path), 1, "post", kept={"handle": "2A"})
    begin(tmp_path)
    again = play_record.load(tmp_path / "job.json")
    assert (again.last, again.kept, again.begun) == (0, {}, False)


def test_a_damaged_line_costs_only_itself(tmp_path):
    record = begin(tmp_path)
    done(record, 1)
    with open(record.file, "a", encoding="utf-8") as handle:
        handle.write('{"ended": 9, "na\n[1]\n')
    assert play_record.load(tmp_path / "job.json").last == 1


def test_one_record_for_a_job_however_its_path_is_written(tmp_path):
    a, b = tmp_path / "Job.json", tmp_path / "x" / ".." / "Job.json"
    assert play_record.record_file(a) == play_record.record_file(b) != play_record.record_file(tmp_path / "Other.json")
    assert "played" in play_record.record_file(a).parts


def test_a_folder_that_cannot_be_written_is_said_not_raised(tmp_path, monkeypatch):
    monkeypatch.setattr(play_record, "heron_local", lambda: Path(__file__))
    record = play_record.load(tmp_path / "job.json")
    record.start("job", "f", "a.dwg", afresh=True)
    assert record.writes is False
