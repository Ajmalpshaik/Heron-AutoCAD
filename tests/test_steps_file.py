"""Reading a long prepared job from disk (#313, D-176): pure data, no AutoCAD."""

from __future__ import annotations

import json

import pytest

from autocad_mcp.acad import steps_file
from autocad_mcp.acad.steps_file import (
    StepsFileError,
    compare,
    fill,
    look,
    read,
    sample,
)

LINE = {"tool": "autocad_draw_line", "args": {"start": [0, 0], "end": [1, 0]}}


def put(folder, name, data):
    path = folder / name
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


class TestReading:
    def test_a_list_of_steps(self, tmp_path):
        job = read(put(tmp_path, "walls.json", [LINE, {**LINE, "name": "door", "label": "the door line"}]))
        assert (job.name, job.drawing, job.problems) == ("walls", None, [])
        assert [(s.number, s.name, s.label) for s in job.steps] == [(1, None, None), (2, "door", "the door line")]
        assert job.steps[1].where == "Step 2 'door' (walls.json)"

    def test_a_job_with_a_name_and_its_drawing(self, tmp_path):
        job = read(put(tmp_path, "a.json", {"name": "Plant room", "drawing": "M-101.dwg", "steps": [LINE]}))
        assert (job.name, job.drawing) == ("Plant room", "M-101.dwg")

    def test_a_folder_is_read_in_the_order_a_person_would_number_it(self, tmp_path):
        for number in (10, 9, 1):
            put(tmp_path, f"{number}-part.json", {**LINE, "label": str(number)})
        put(tmp_path, "read me.txt", "not a step")
        (tmp_path / "old").mkdir()
        put(tmp_path / "old", "0.json", LINE)
        job = read(tmp_path)
        assert [s.label for s in job.steps] == ["1", "9", "10"]
        assert job.name == tmp_path.name

    def test_two_drawings_in_one_folder_are_refused(self, tmp_path):
        put(tmp_path, "1.json", {"drawing": "A.dwg", "steps": [LINE]})
        put(tmp_path, "2.json", {"drawing": "B.dwg", "steps": [LINE]})
        with pytest.raises(StepsFileError, match="two drawings"):
            read(tmp_path)

    def test_the_fingerprint_changes_with_the_steps(self, tmp_path):
        path = put(tmp_path, "a.json", [LINE])
        before = read(path).fingerprint
        assert read(path).fingerprint == before
        put(tmp_path, "a.json", [LINE, LINE])
        assert read(path).fingerprint != before

    def test_a_file_saved_by_notepad_is_read(self, tmp_path):
        path = tmp_path / "a.json"
        path.write_text(json.dumps([LINE]), encoding="utf-8-sig")
        assert len(read(path).steps) == 1


class TestWhatIsRefused:
    def test_not_there_not_json_and_empty(self, tmp_path):
        with pytest.raises(StepsFileError, match="no file or folder"):
            read(tmp_path / "none.json")
        with pytest.raises(StepsFileError, match=r"\.json"):
            read(put(tmp_path, "a.lsp", "(princ)"))
        with pytest.raises(StepsFileError, match="holds no steps"):
            read(put(tmp_path, "b.json", []))
        (tmp_path / "empty").mkdir()
        with pytest.raises(StepsFileError, match="no .json file"):
            read(tmp_path / "empty")

    def test_a_file_that_is_not_json_says_where_and_never_what(self, tmp_path):
        with pytest.raises(StepsFileError) as said:
            read(put(tmp_path, "a.json", '{"password": "hunter2" "x": 1}'))
        assert "line 1" in str(said.value) and "hunter2" not in str(said.value)

    def test_a_json_file_of_something_else_is_not_repeated_back(self, tmp_path):
        with pytest.raises(StepsFileError) as said:
            read(put(tmp_path, "a.json", {"token": "hunter2"}))
        assert "steps" in str(said.value) and "hunter2" not in str(said.value)
        problems = read(put(tmp_path, "b.json", ["hunter2"])).problems
        assert len(problems) == 1 and "hunter2" not in problems[0]

    @pytest.mark.parametrize(("text", "why"), [
        ('[{"tool": "a", "tool": "b"}]', "twice"),
        ('[{"tool": "a", "args": {"x": NaN}}]', "not a number"),
        ('[{"tool": "a", "args": {"x": 1e999}}]', "not a number"),
        ("[" * 100_000, "deep"),
        ('[{"tool": "a", "args": ' + '{"x":' * 60 + "1" + "}" * 60 + "}]", "deep"),
    ])  # fmt: skip
    def test_json_that_can_be_read_two_ways_or_not_at_all(self, tmp_path, text, why):
        with pytest.raises(StepsFileError, match=why):
            read(put(tmp_path, "a.json", text))

    def test_too_big_and_too_many_say_the_limit(self, tmp_path, monkeypatch):
        monkeypatch.setattr(steps_file, "MAX_STEPS", 3)
        with pytest.raises(StepsFileError, match="4 steps.*at most 3"):
            read(put(tmp_path, "a.json", [LINE] * 4))
        monkeypatch.setattr(steps_file, "MAX_BYTES", 20)
        with pytest.raises(StepsFileError, match="at most"):
            read(put(tmp_path, "a.json", [LINE]))

    @pytest.mark.parametrize(("step", "why"), [
        ({**LINE, "tol": 1}, "has no 'tol'"),
        ({**LINE, "expects": "DONE"}, "expect"),
        ({**LINE, "arguments": {}}, "both"),
        ({"tool": "autocad_draw_line", "args": [1]}, "must be an object"),
        ({"args": {}}, "has no 'tool'"),
        ({**LINE, "name": "12"}, "only digits"),
        ({**LINE, "name": "a{b"}, "name"),
        ({**LINE, "name": 5}, "name"),
        ({**LINE, "expect": 5}, "'expect'"),
        ({**LINE, "expect": {}}, "'expect'"),
    ])  # fmt: skip
    def test_a_badly_made_step_is_named(self, tmp_path, step, why):
        problems = read(put(tmp_path, "a.json", [LINE, step])).problems
        assert len(problems) == 1 and problems[0].startswith("Step 2") and why in problems[0]

    def test_a_name_used_twice(self, tmp_path):
        problems = read(put(tmp_path, "a.json", [{**LINE, "name": "Door"}, {**LINE, "name": "door"}])).problems
        assert "already the name of step 1" in problems[0]


class TestReferences:
    def job(self, folder, *steps):
        return read(put(folder, "job.json", list(steps)))

    def test_a_later_step_uses_the_handle_of_an_earlier_one(self, tmp_path):
        job = self.job(
            tmp_path,
            {**LINE, "name": "post 1.2"},
            {"tool": "x", "args": {"handles": ["{{post 1.2.handle}}"], "all": "{{Post 1.2.handles}}",
                                   "expression": '(entget (handent "{{ post 1.2.handles.0 }}"))',
                                   "gap": "{{post 1.2.length}}"}},
        )  # fmt: skip
        assert job.problems == []
        assert job.wanted == {1: {"handle", "handles", "handles.0", "length"}}
        kept = {"post 1.2": {"handle": "2A", "handles": ["2A", "2B"], "handles.0": "2A", "length": 12.5}}
        assert fill(job.steps[1].args, job, lambda step, path: kept[step.name][path]) == {
            "handles": ["2A"], "all": ["2A", "2B"], "expression": '(entget (handent "2A"))', "gap": 12.5,
        }  # fmt: skip
        assert fill(job.steps[1].args, job, sample)["all"] == ["1F"]

    def test_autocads_own_double_braces_are_left_alone(self, tmp_path):
        text = {"text": r"{{\fArial|b0;NOTE 1.2}} and {{NAME}}"}
        job = self.job(tmp_path, {"tool": "x", "args": text})
        assert job.problems == [] and fill(job.steps[0].args, job, sample) == text

    @pytest.mark.parametrize(("ref", "why"), [
        ("{{pots.handle}}", "no step"),
        ("{{self.handle}}", "before"),
        ("{{later.handle}}", "before"),
        ("a {{post.handles}} b", "a list"),
        ("{{post.}}", "field"),
    ])  # fmt: skip
    def test_a_reference_that_cannot_work_is_found_before_anything_runs(self, tmp_path, ref, why):
        job = self.job(
            tmp_path, {**LINE, "name": "post"}, {"tool": "x", "name": "self", "args": {"h": ref}}, {**LINE, "name": "later"}
        )
        assert len(job.problems) == 1 and why in job.problems[0] and job.problems[0].startswith("Step 2")

    @pytest.mark.parametrize("value", ['1F") (command "_.QUIT', "layer one", "", None, True, ["2A", "x y"], {"a": 1}, float("inf")])
    @pytest.mark.parametrize("path", ["handle", "handles", "length", "new_handles.0"])
    def test_only_handles_and_numbers_are_ever_put_into_a_step(self, value, path):
        """A drawing's own words must never become AutoLISP code (D-176)."""
        assert steps_file.usable(value, path) is not None

    def test_handles_and_numbers_are_usable(self):
        for value, path in (("2A", "handle"), (["2A"], "handles"), ("FF", "new_handles.0"), (3, "count"), (1.5, "area")):
            assert steps_file.usable(value, path) is None


class TestLooking:
    ANSWER = {"handle": "2A", "rows": [{"n": 1}, {"n": 2}], "closed": True, "area": 12.000000001}

    def test_a_field_by_its_path(self):
        assert look(self.ANSWER, "rows.1.n") == 2
        for path in ("rows.7.n", "none", "handle.x"):
            with pytest.raises(KeyError):
                look(self.ANSWER, path)

    @pytest.mark.parametrize("expect", [
        {"handle": "2A"}, {"area": 12}, {"rows.0.n": 1, "closed": True}, {"rows": [{"n": 1}, {"n": 2}]}, "2A",
    ])  # fmt: skip
    def test_what_matches(self, expect):
        assert compare(self.ANSWER, json.dumps(self.ANSWER), expect) == []

    @pytest.mark.parametrize(("expect", "why"), [
        ({"handle": "2B"}, "expected '2B', got '2A'"),
        ({"closed": 1}, "closed"),
        ({"area": 12.1}, "area"),
        ({"count": 1}, "has no 'count'"),
        ({"rows": [{"n": 1}]}, "rows"),
        ("OUTCOME", "OUTCOME"),
    ])  # fmt: skip
    def test_what_does_not(self, expect, why):
        found = compare(self.ANSWER, json.dumps(self.ANSWER), expect)
        assert len(found) == 1 and why in found[0]


def test_start_at_takes_a_name_or_a_number(tmp_path):
    job = read(put(tmp_path, "a.json", [LINE, {**LINE, "name": "Door"}]))
    assert [job.number_of(at) for at in (1, "2", "door", " Door ")] == [1, 2, 2, 2]
    for wrong, why in ((0, "1 to 2"), (3, "1 to 2"), ("dor", "Door")):
        with pytest.raises(StepsFileError, match=why):
            job.number_of(wrong)


def test_a_file_named_with_a_superscript_is_still_put_in_order(tmp_path):
    put(tmp_path, "m\u00b2.json", LINE)
    put(tmp_path, "m2.json", LINE)
    assert len(read(tmp_path).steps) == 2
