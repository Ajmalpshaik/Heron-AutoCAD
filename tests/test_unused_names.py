"""A name inside a list that the tool does not read is named in the answer (D-178, #366).

The work is done as before; ``warning`` and ``not_used`` say what was left out.
``LISTS`` below holds every parameter of every tool that takes an object or a
list of them, found from the registered schemas: a new one fails the test until
somebody says here what happens to a name it does not read.
"""

from __future__ import annotations

import asyncio
import inspect
import json
import re

import pytest
import test_drafting_plugin
import test_play_steps
import test_plugin_standards_reads
import test_settings
import test_sheets_plugin
from test_batch_space import TabDoc
from test_create_styles_plugin import FakeDrawing, FakeTextStyle
from test_tables import FakeDoc, FakeTable

from autocad_mcp.acad import checklist
from autocad_mcp.acad import shapes as shape_library
from autocad_mcp.acad.block_attributes import AttributeSpecError, plan_definitions
from autocad_mcp.core import connection, inputs, unused
from autocad_mcp.core.errors import AutocadError
from autocad_mcp.core.quiet import quiet
from autocad_mcp.core.registry import mcp
from autocad_mcp.tools import (
    batch,
    checklist_share,
    checklists,
    convert,
    drafting,
    drawing_tools,
    geometry_tools,
    labels,
    patterns,
    register_all,
    settings,
    shapes,
    sheet_set,
    sheets,
    standards,
    tables,
)

register_all()
cad = test_drafting_plugin.cad
drawing = test_sheets_plugin.drawing
acad = test_play_steps.acad
gate_env = test_play_steps.gate_env
standards_cad = pytest.fixture(name="standards_cad")(inspect.unwrap(test_plugin_standards_reads.cad))



@pytest.fixture(autouse=True)
def never_the_real_autocad(monkeypatch):
    """A tool called here with a drawing nobody faked must not find the one open on this PC."""
    reached = []

    def get_app(*args, **kwargs):
        reached.append(args)
        raise AutocadError("offline test: no AutoCAD")

    monkeypatch.setattr(connection, "get_app", get_app)
    yield
    assert not reached, "this test asked for the real AutoCAD"


LINE = {"type": "line", "start": [0, 0], "end": [100, 0]}
OUTLINE = [[0, 0], [100, 0], [100, 50], [0, 50]]


# ---- every tool that takes an object, from the schemas -------------------------

NAMED = "does the work and names what it did not read"
REFUSED = "refuses a name it does not take"
OWN_NAMES = "the names are the drawing's own, and the ones not found are listed"
SEQUENCE = "a step list, checked by the sequence itself (D-161)"

LISTS = {
    ("autocad_batch_draw", "operations"): NAMED,
    ("autocad_check_standards", "rules"): NAMED,
    ("autocad_checklist", "checks"): NAMED,
    ("autocad_create_hatch_pattern", "families"): NAMED,
    ("autocad_create_styles", "dim_styles"): NAMED,
    ("autocad_create_styles", "text_styles"): NAMED,
    ("autocad_edit_spline", "edits"): NAMED,
    ("autocad_place_from_csv", "rows"): NAMED,  # z; any other column is an attribute, listed when not found
    ("autocad_place_title_block", "per_layout_attributes"): NAMED,
    ("autocad_set_table_cells", "cells"): NAMED,
    ("autocad_share_checklist", "checks"): NAMED,
    ("autocad_batch_labels", "labels"): REFUSED,
    ("autocad_checklist", "changes"): REFUSED,
    ("autocad_create_styles", "multileader_styles"): REFUSED,
    ("autocad_create_styles", "table_styles"): REFUSED,
    ("autocad_make_block", "attributes"): REFUSED,
    ("autocad_make_shape", "settings"): REFUSED,
    ("autocad_manage_layouts", "rename"): REFUSED,
    ("autocad_remap_layers", "rules"): REFUSED,
    ("autocad_share_checklist", "changes"): REFUSED,
    ("autocad_sheet_set", "sheets"): REFUSED,
    ("autocad_sync_attributes", "add_attributes"): REFUSED,
    ("autocad_insert_block", "attributes"): OWN_NAMES,  # attributes_not_found
    ("autocad_place_along", "attributes"): OWN_NAMES,
    ("autocad_place_title_block", "attributes"): OWN_NAMES,
    ("autocad_set_attributes", "rows"): OWN_NAMES,  # unknown_tags, unmatched_rows
    ("autocad_set_attributes", "values"): OWN_NAMES,
    ("autocad_set_dynamic_properties", "values"): OWN_NAMES,  # failed
    ("autocad_sheet_set", "attributes"): OWN_NAMES,
    ("autocad_saved_command", "inputs"): SEQUENCE,
    ("autocad_saved_command", "steps"): SEQUENCE,
    ("autocad_sequence", "steps"): SEQUENCE,
}


def takes_an_object(schema) -> bool:
    if isinstance(schema, dict):
        if not {"type", "anyOf", "oneOf", "allOf", "enum", "const", "$ref"} & set(schema):
            return True  # anything at all
        if "additionalProperties" in schema or "properties" in schema or "$ref" in schema or schema.get("type") == "object":
            return True
        if schema.get("type") == "array" and not schema.get("items"):
            return True  # a list of anything
        inside = [schema["items"]] if "items" in schema else []
        return any(takes_an_object(one) for one in inside + schema.get("anyOf", []) + schema.get("oneOf", []) + schema.get("allOf", []))
    return False


def test_every_list_of_objects_says_what_happens_to_a_name_it_does_not_read():
    found = {
        (tool.name, name)
        for tool in mcp._tool_manager.list_tools()
        for name, schema in tool.parameters.get("properties", {}).items()
        if takes_an_object(schema)
    }
    assert found == set(LISTS), (
        "A tool gained or lost a parameter that takes objects. Refuse a name it does not read, or read it "
        "through core/unused.py and add it to LISTS here (D-178)."
    )


def test_every_tool_marked_named_reads_through_the_one_check():
    for (tool, _), what in LISTS.items():
        body = inspect.getsource(inspect.unwrap(mcp._tool_manager.get_tool(tool).fn))
        if what is NAMED:
            assert "unused.say(" in body, tool


# Objects read from a file are not in a schema. Nothing drops them unseen: the player calls each step's own
# tool, which names them itself; the other two read the file into the parameter tested below.
FROM_A_FILE = {("autocad_play_steps", "path"), ("autocad_check_standards", "rules_path"), ("autocad_place_from_csv", "csv_path")}


def test_the_tools_that_read_their_list_from_a_file_are_known():
    for tool, name in FROM_A_FILE:
        assert name in mcp._tool_manager.get_tool(tool).parameters["properties"]


def test_a_played_job_goes_on_and_passes_on_what_was_not_used(acad):
    told = unused.say({"created": True, "handle": "A1"}, [unused.Unused("operations", "linetype", 0, first=0)])
    acad.answer = {1: told}
    _, out = test_play_steps.play(acad.job(test_play_steps.CIRCLE, test_play_steps.CIRCLE))
    assert out["status"] == "finished" and out["ran"]["count"] == 2
    assert told["warning"] in json.dumps(out) and '"not_used"' in json.dumps(out)


# ---- helpers -------------------------------------------------------------------


def now(monkeypatch, module, doc):
    async def run(fn):
        return fn()

    monkeypatch.setattr(module, "run", run)
    monkeypatch.setattr(module, "get_doc", lambda: doc)
    if hasattr(module, "require_idle"):
        monkeypatch.setattr(module, "require_idle", lambda d: None)


def answer(coro) -> dict:
    text = asyncio.run(coro)
    assert not text.startswith("Error"), text
    return json.loads(text)


@pytest.fixture
def draw(monkeypatch):
    def call(operations, ucs=None, **kwargs):
        doc = TabDoc()
        doc.vars.update(ucs or {})
        now(monkeypatch, batch, doc)
        monkeypatch.setattr(batch, "ensure_layer", lambda d, name: (None, False))
        monkeypatch.setattr(batch, "quiet_sender", lambda: None)
        return answer(batch.autocad_batch_draw(operations=operations, **kwargs))

    return call


# ---- autocad_batch_draw ----------------------------------------------------------


def test_a_linetype_on_a_line_is_drawn_without_it_and_named(draw):
    out = draw([LINE, LINE, {**LINE, "linetype": "HIDDEN"}])
    assert out["not_used"] == {"operations": {"linetype": {"count": 1, "items": [2]}}}
    assert "'linetype' in operations 2 (counted from 0)" in out["warning"]
    assert list(out)[:2] == ["warning", "not_used"]
    assert out["created"] == 1 and out["failed"] == 0  # drawn as before
    assert "HIDDEN" not in json.dumps(out)


def test_what_is_read_is_not_named(draw):
    out = draw([
        {**LINE, "layer": "M-DUCT", "color": 1},
        {"type": "polyline", "points": OUTLINE, "closed": True, "bulges": [0, 1, 0, 0], "width": 5, "elevation": 10},
        {"type": "rectangle", "corner1": [0, 0], "corner2": [100, 50]},
        {"type": "circle", "center": [0, 0], "radius": 5},
        {"type": "circle", "center": [0, 0], "diameter": 5},
        {"type": "hatch", "points": OUTLINE, "holes": [{"points": OUTLINE, "bulges": [0, 0, 0, 0]}, OUTLINE], "pattern": "SOLID"},
    ])  # fmt: skip
    assert "not_used" not in out and "warning" not in out, out.get("warning")


def examples() -> list[dict]:
    """The example of every type in the tool's own description."""
    text = mcp._tool_manager.get_tool("autocad_batch_draw").parameters["properties"]["operations"]["description"]
    out = []
    for found in re.finditer(r'\{"type"', text):
        out.append(json.JSONDecoder().raw_decode(text[found.start() :])[0])
    assert {one["type"] for one in out} == set(batch.BUILDERS)
    return out


UCS = {"UCSORG": (1000.0, 0.0, 0.0), "UCSXDIR": (0.0, 1.0, 0.0), "UCSYDIR": (-1.0, 0.0, 0.0)}
WORLD_AND_UCS = pytest.mark.parametrize("where", [{}, {"ucs": UCS, "coords": "ucs"}], ids=["world", "turned"])


@WORLD_AND_UCS
def test_the_example_of_every_type_has_nothing_unused(draw, where):
    out = draw(examples(), **where)
    assert "not_used" not in out, out["warning"]


@WORLD_AND_UCS
def test_a_strange_name_on_every_type_is_named_once_per_item(draw, where):
    given = [{**one, "nonsense": 1} for one in examples()]
    out = draw(given, **where)
    assert out["not_used"] == {"operations": {"nonsense": {"count": len(given), "items": list(range(len(given)))[:10]}}}


def test_a_field_of_another_type_and_the_second_of_two_ways_are_named(draw):
    out = draw([{**LINE, "radius": 5}, {"type": "circle", "center": [0, 0], "radius": 5, "diameter": 12}])
    assert out["not_used"]["operations"] == {
        "radius": {"count": 1, "items": [0]},
        "diameter": {"count": 1, "items": [1]},
    }


def test_a_near_miss_is_suggested_and_a_name_given_as_nothing_is_not_told(draw):
    out = draw([{**LINE, "colour": 1, "linetype": None}])
    assert out["not_used"] == {"operations": {"colour": {"count": 1, "items": [0], "did_you_mean": "color"}}}
    assert "did you mean 'color'?" in out["warning"]


def test_a_hole_of_a_hatch_is_looked_into(draw):
    out = draw([{"type": "hatch", "points": OUTLINE, "holes": [{"points": OUTLINE, "bulge": [0, 0, 0, 0]}]}])
    assert out["not_used"] == {"operations.holes": {"bulge": {"count": 1, "items": [0], "did_you_mean": "bulges"}}}
    assert "'bulge' in operations.holes of item 0" in out["warning"]


@WORLD_AND_UCS
def test_the_same_is_said_in_a_turned_ucs(draw, where):
    out = draw(
        [
            {**LINE, "linetype": "HIDDEN"},
            {"type": "rectangle", "corner1": [0, 0], "corner2": [100, 50], "rotation": 30},
            {"type": "hatch", "points": OUTLINE, "holes": [{"points": OUTLINE, "note": "x"}]},
            {"type": "dimension", "point1": [0, 0], "point2": [100, 0], "ucs_rotatio": 1},
        ],
        **where,
    )
    assert out["not_used"] == {
        "operations": {
            "linetype": {"count": 1, "items": [0]},
            "rotation": {"count": 1, "items": [1]},
            "ucs_rotatio": {"count": 1, "items": [3]},  # Heron's own inner name is never suggested
        },
        "operations.holes": {"note": {"count": 1, "items": [2]}},
    }


def test_one_name_in_five_hundred_items_is_one_line(draw):
    out = draw([{**LINE, "linetype": "HIDDEN"} for _ in range(500)])
    assert out["not_used"]["operations"]["linetype"] == {"count": 500, "items": list(range(10))}
    assert "operations 0, 1, 2 and 497 more" in out["warning"]
    assert len(json.dumps(out["not_used"])) + len(out["warning"]) < 500


def test_many_strange_and_long_names_stay_a_short_answer(draw):
    out = draw([{**LINE, **{f"wrong{i} {'x' * 500}\n": "secret" for i in range(40)}}])
    assert len(out["not_used"]["operations"]) == inputs.MOST_NAMES
    assert out["not_used_more"] == 40 - inputs.MOST_NAMES
    assert all(len(name) <= inputs.LONGEST_NAME for name in out["not_used"]["operations"])
    assert "\n" not in out["warning"] and "and 35 more names" in out["warning"]
    assert len(out["warning"]) < 1000 and "secret" not in json.dumps(out)


def test_a_quiet_answer_says_it_too(draw):
    items = [{**LINE, "linetype": "HIDDEN"} for _ in range(30)]
    loud, out = draw(items), draw(items, quiet=True)
    assert out["warning"] == loud["warning"] and out["not_used"] == loud["not_used"]
    # And again as a step of a quiet sequence, which goes through the same cut twice.
    for again in (quiet(loud), quiet(quiet(loud))):
        assert again["warning"] == loud["warning"] and again["not_used"] == loud["not_used"]


def test_a_refused_batch_keeps_its_own_words(monkeypatch):
    now(monkeypatch, batch, TabDoc())
    text = asyncio.run(batch.autocad_batch_draw(operations=[{"type": "line", "start": [0, 0], "linetype": "HIDDEN"}]))
    assert text.startswith("Error") and "not_used" not in text and "Operation 0" in text


def test_every_shape_of_the_library_draws_with_nothing_unused(draw):
    """A dry run of autocad_make_shape gives operations to pass on to the batch."""
    samples = {
        "polygon": {"sides": 6, "radius": 10}, "hexagon": {"across_flats": 24}, "star": {"points": 5, "outer_radius": 10},
        "slot": {"length": 120, "width": 40}, "rounded_rectangle": {"width": 100, "height": 50, "radius": 5},
        "spiral": {"turns": 3, "start_radius": 0, "end_radius": 50},
        "bolt_circle": {"count": 8, "pitch_diameter": 160, "hole_diameter": 18},
        "flange": {"outer_diameter": 200, "bolt_count": 8, "pitch_diameter": 160, "hole_diameter": 18, "bore": 100},
        "elbow": {"centreline_radius": 300, "angle": 90, "width": 200},
        "duct_transition": {"width_in": 400, "width_out": 300, "length": 500},
        "stair": {"risers": 14, "rise": 175, "going": 280, "width": 1200}, "ladder": {"height": 3000, "width": 400, "rungs": 10},
        "grating": {"width": 1000, "height": 500, "spacing": 40}, "truss": {"span": 6000, "depth": 600, "panels": 6},
        "zigzag": {"length": 100, "amplitude": 5, "cycles": 6},
        "steel_section": {"profile": "i", "depth": 200, "width": 100, "web": 6, "flange_thickness": 9},
        "cone_development": {"bottom_diameter": 200, "top_diameter": 100, "height": 150},
        "gear": {"teeth": 20, "pitch_diameter": 100}, "detail_bubble": {"number": "3", "radius": 5, "sheet": "A-101"},
        "section_mark": {"length": 100, "label": "A", "filled": True}, "north_arrow": {"size": 20, "filled": True},
        "scale_bar": {"scale": "1:50", "length": 100, "filled": True}, "level_mark": {"level": 3000, "filled": True}, "revision_tag": {"number": 1},
    }  # fmt: skip
    assert set(samples) == set(shape_library.SHAPES)
    for name, given in samples.items():
        operations = shape_library.build(name, given)
        assert "not_used" not in draw(operations), name


# ---- the other tools that drop a name ----------------------------------------------


@pytest.mark.parametrize("dry_run", [True, False])
def test_a_family_of_a_hatch_pattern(monkeypatch, tmp_path, dry_run):
    now(monkeypatch, patterns, None)
    family = {"angle": 45, "offset": [0, 3], "origin": [0, 0], "dashes": [3, -1]}
    kwargs = {"name": "TEST", "preset": "custom", "folder": str(tmp_path), "add_to_support_path": False, "dry_run": dry_run}
    out = answer(patterns.autocad_create_hatch_pattern(families=[family, {"angle": 0, "offset": [0, 3], "spacing": 7}], **kwargs))
    assert out["not_used"] == {"families": {"spacing": {"count": 1, "items": [1]}}}
    assert out["file_text"]


@pytest.mark.parametrize("dry_run", [True, False])
def test_a_table_cell(monkeypatch, dry_run):
    table = FakeTable(rows=4, columns=3)
    now(monkeypatch, tables, FakeDoc(table=table))
    monkeypatch.setattr(tables, "resolve_handle", lambda d, h: table)
    cells = [{"cell": "A2", "value": "x"}, {"cell": "B2", "value": "y", "row": 3, "text_height": 5}, {"row": 4, "column": 1, "value": "z"}]
    out = answer(tables.autocad_set_table_cells(handle="2F", cells=cells, dry_run=dry_run))
    assert out["not_used"] == {"cells": {"row": {"count": 1, "items": [2]}, "text_height": {"count": 1, "items": [2]}}}
    assert "(counted from 1)" in out["warning"]


def test_an_edit_of_a_spline(cad):
    doc, plugin = cad()
    doc.objects["6D0"] = test_drafting_plugin.Spline("6D0", test_drafting_plugin.FIT)
    edits = [{"move": 1, "to": [100, 80], "point": [1, 1]}, {"remove": 0, "to": [5, 5]}]
    out = answer(drafting.autocad_edit_spline(handle="6D0", edits=edits))
    assert out["not_used"] == {"edits": {"point": {"count": 1, "items": [0]}, "to": {"count": 1, "items": [1]}}}
    assert plugin.calls  # done all the same


@pytest.fixture
def styles(monkeypatch):
    doc = FakeDrawing([])
    now(monkeypatch, settings, doc)
    made = FakeTextStyle("MECH")
    doc.DimStyles = type("Dims", (), {"Count": 0, "Add": lambda self, name: made})()
    return doc


def test_text_and_dimension_styles(styles, monkeypatch):
    monkeypatch.setattr(settings, "_make_dim_style", lambda doc, name, wanted, entry, replace: {"name": name, "current": entry.get("current")})
    out = answer(settings.autocad_create_styles(
        text_styles=[{"name": "NOTES", "font_name": "romans.shx", "width_factor": 0.8}],
        dim_styles=[{"name": "MECH", "scale": 50, "text_heigth": 2.5, "variables": {"DIMTIH": 0}}],
    ))  # fmt: skip
    assert out["not_used"] == {
        "text_styles": {"font_name": {"count": 1, "items": [1]}},
        "dim_styles": {"text_heigth": {"count": 1, "items": [1], "did_you_mean": "text_height"}},
    }


def test_the_options_of_a_style_already_there_are_not_called_unknown(styles):
    given = {"name": "Standard", "font": "romans.shx", "height": 0, "width_factor": 0.8, "oblique": 0, "big_font": "", "current": False}
    out = answer(settings.autocad_create_styles(text_styles=[given]))
    assert "not_used" not in out and out["text_styles"][0]["name"] == "Standard"


def test_the_options_of_a_dimension_style_already_there_are_not_called_unknown(monkeypatch):
    doc = test_settings.FakeDrawing(DIMTIH=1)
    now(monkeypatch, settings, doc)
    given = {"name": "MECH", "scale": 50, "text_height": 2.5, "current": False, "variables": {"DIMTIH": 0}}
    for created in (True, False):  # made, then found to be there
        out = answer(settings.autocad_create_styles(dim_styles=[given]))
        assert out["dim_styles"][0]["created"] is created and "not_used" not in out
    out = answer(settings.autocad_create_styles(dim_styles=[{**given, "text_colr": 1}]))
    assert out["not_used"] == {"dim_styles": {"text_colr": {"count": 1, "items": [1], "did_you_mean": "text_colour"}}}


CHECK = {"check": "text_heights", "id": "TH", "label": "x", "params": {"heights": [2.5]}, "severity": "low", "clause": "c", "advice": "a"}


def test_a_check_saved_in_a_list():
    odd = {"check": "nothing_on_layer_0", "level": "high"}
    out = answer(checklists.autocad_checklist(action="save", name="mine", checks=[CHECK, odd, {**CHECK, "id": "T2", "params": {"heights": [2.5], "styles": ["A"]}}]))
    assert out["checks"] == 3
    assert out["not_used"] == {
        "checks": {"level": {"count": 1, "items": [2]}},
        "checks.params": {"styles": {"count": 1, "items": [3]}},
    }


def test_a_check_shared_with_the_office(tmp_path):
    checklists.set_office_folder(str(tmp_path))
    share = {"share": "office_list", "name": "Office", "checks": [{**CHECK, "on": False}]}
    for _ in range(2):  # written, then found to be there already
        out = answer(checklist_share.autocad_share_checklist(**share))
        assert out["not_used"] == {"checks": {"on": {"count": 1, "items": [1]}}}
        assert "published" not in out  # with a warning, that word changes the first line (answers.py, #334)


def test_a_list_is_saved_exactly_as_it_was_before():
    """Watching what is read does not change what is kept, unknown params included."""
    checks = [CHECK, {**CHECK, "id": "T2", "params": {"heights": [2.5], "styles": ["A"]}}]
    kept = checklist.validate(unused.watch(checks))
    assert kept == checklist.validate(checks) and type(kept[1]["params"]) is dict
    assert kept[1]["params"] == {"heights": [2.5], "styles": ["A"]}


def test_a_value_wanted_of_a_layer():
    rules = {
        "layers": {"M-DUCT": {"color": 4, "lineweight": 25}, "GONE": {"linetype": "CONTINUOUS"}},
        "require_bylayer_colour": True,
    }
    wanted = unused.watch(rules)
    report = standards.check([{"name": "M-DUCT", "color": 4, "linetype": "CONTINUOUS"}], [], wanted)
    assert report["unknown_rules"] == ["require_bylayer_colour"]  # as before
    assert [(row.where, row.name, row.item, row.meant) for row in unused.find("rules", wanted)] == [
        ("rules.layers", "lineweight", "M-DUCT", None),
        ("rules", "require_bylayer_colour", None, "require_bylayer_color"),
    ]


def test_the_standards_check_names_it_beside_its_own_warning(standards_cad):
    rules = {"forbid_entities_on_layer_0": True, "layers": {"M-PIPE": {"color": 4, "lineweight": 25}}, "no_such_rule": 1}
    out = answer(standards.autocad_check_standards(rules=rules, max_entities=1))
    assert out["not_used"] == {"rules": {"no_such_rule": {}}, "rules.layers": {"lineweight": {"count": 1, "items": ["M-PIPE"]}}}
    assert "'lineweight' in rules.layers M-PIPE" in out["warning"] and "Only the first 1 objects were read" in out["warning"]
    assert out["unknown_rules"] == ["no_such_rule"]


def test_blocks_from_rows_say_the_height_was_left_out(monkeypatch):
    class Placed:
        Handle = "8A0"

    class Drawing:
        Blocks = type("Blocks", (), {"Item": lambda self, name: name})()
        ModelSpace = type("Space", (), {"InsertBlock": lambda self, *given: Placed()})()

        def StartUndoMark(self): ...
        def EndUndoMark(self): ...

    now(monkeypatch, geometry_tools, Drawing())
    monkeypatch.setattr(geometry_tools, "apply_properties", lambda *a: {})
    monkeypatch.setattr(geometry_tools, "_fill", lambda ref, attributes: [])
    rows = [{"x": 0, "y": 0, "z": 0}, {"x": 5, "y": 0, "z": 2500}]
    out = answer(geometry_tools.autocad_place_from_csv(rows=rows, block_name="CAMERA"))
    assert out["placed"] == 2 and out["not_used"] == {"rows": {"z": {"count": 1, "items": [2]}}}
    assert "2500" not in json.dumps(out)


def test_a_height_in_a_row_of_a_csv():
    rows = [{"x": 0, "y": 0, "z": 0}, {"x": 0, "y": 0, "Z": "2500"}, {"x": 0, "y": 0, "z": ""}, {"x": 1, "y": 1, "z": "FFL"}]
    found = geometry_tools.heights_not_used(rows)
    assert [(row.name, row.item) for row in found] == [("Z", 2), ("z", 4)]


def test_a_sheet_that_is_not_one_of_those_filled(drawing):
    doc, _ = drawing
    out = answer(sheets.autocad_place_title_block(
        block="TTLB-A1", layouts=["Layout1"],
        per_layout_attributes={"layout1": {"dwg_no": "M-101"}, "Layuot1": {"dwg_no": "M-102"}},
    ))  # fmt: skip
    assert out["placed"][0]["attributes_set"] == ["DWG_NO"]
    assert out["not_used"] == {"per_layout_attributes": {"Layuot1": {"did_you_mean": "Layout1"}}}
    assert "M-102" not in json.dumps(out)


@pytest.mark.parametrize("shape, given", [("polygon", {"sides": 6, "radius": 10}), ("elbow", {"centreline_radius": 300, "angle": 90, "width": 200})])
def test_a_centreline_layer_a_shape_has_no_use_for(shape, given):
    out = answer(shapes.autocad_make_shape(shape=shape, settings={**given, "centreline_layer": "CL"}, dry_run=True))
    assert ("not_used" in out) == (shape == "polygon")
    out = answer(shapes.autocad_make_shape(shape=shape, settings=given, centreline_layer="CL", dry_run=True))
    assert out.get("not_used") == ({"parameters": {"centreline_layer": {}}} if shape == "polygon" else None)


# ---- the ones that refuse, with the words they had ----------------------------------


CHANGE = [{"id": "TH", "severity": "low", "nonsense": 1}]
REFUSALS = {
    ("autocad_batch_labels", "labels"): lambda: labels.check_labels([{"text": "A", "arrow": [0, 0], "position": [9, 9], "nonsense": 1}], {}),
    ("autocad_checklist", "changes"): lambda: checklist.validate_changes(checklist.validate([CHECK]), CHANGE),
    ("autocad_share_checklist", "changes"): lambda: checklist.validate_changes(checklist.validate([CHECK]), CHANGE),
    ("autocad_create_styles", "multileader_styles"): lambda: settings.plan_plugin_styles({"multileader_styles": [{"name": "A", "nonsense": 1}]}, False),
    ("autocad_create_styles", "table_styles"): lambda: settings.plan_plugin_styles({"table_styles": [{"name": "A", "nonsense": 1}]}, False),
    ("autocad_make_block", "attributes"): lambda: plan_definitions([{"tag": "A", "nonsense": 1}], [0, 0], 2.5),
    ("autocad_sync_attributes", "add_attributes"): lambda: plan_definitions([{"tag": "A", "nonsense": 1}], [0, 0], 2.5),
    ("autocad_remap_layers", "rules"): lambda: convert.validate_rules([{"name_like": "*", "layer": "A", "nonsense": 1}]),
    ("autocad_make_shape", "settings"): lambda: said(shapes.autocad_make_shape(shape="polygon", settings={"sides": 6, "radius": 1, "nonsense": 1}, dry_run=True)),
    ("autocad_sheet_set", "sheets"): lambda: said(sheet_set.autocad_sheet_set(sheets=[{"number": "M-101", "nonsense": 1}])),
    ("autocad_manage_layouts", "rename"): lambda: said(drawing_tools.autocad_manage_layouts(rename={"nonsense": "M-101"})),
}


def said(coro):
    text = asyncio.run(coro)
    if text.startswith("Error"):
        raise ValueError(text)


@pytest.mark.parametrize("which", [key for key, what in LISTS.items() if what is REFUSED], ids=".".join)
def test_the_ones_that_refuse_still_name_it_and_do_nothing(drawing, monkeypatch, which):
    now(monkeypatch, drawing_tools, drawing[0])
    with pytest.raises((ValueError, AutocadError, AttributeSpecError), match="nonsense|takes only|may only|Nothing else"):
        REFUSALS[which]()


def test_a_3d_shape_refuses_too():
    with pytest.raises(ValueError, match="nonsense"):
        said(shapes.autocad_make_shape(shape="duct_run", settings={"points": [[0, 0, 0], [9, 0, 0]], "nonsense": 1}, dry_run=True))


# ---- the check itself -----------------------------------------------------------------


def test_a_watched_item_is_still_the_same_object_to_the_code():
    item = unused.watch({"a": 1, "holes": [{"b": 2}], "at": [1, 2]})
    assert isinstance(item, dict) and item == {"a": 1, "holes": [{"b": 2}], "at": [1, 2]}
    assert json.loads(json.dumps(item)) == {"a": 1, "holes": [{"b": 2}], "at": [1, 2]}


def test_a_copy_goes_on_remembering():
    items = unused.watch([{"a": 1, "b": 2, "c": 3}])
    items[0].copy().get("a")
    assert items[0].copy().pop("b") == 2
    assert [row.name for row in unused.find("list", items)] == ["c"]


def test_an_answer_with_nothing_to_say_is_the_same_answer():
    result = {"created": 1}
    assert unused.say(result, []) is result
    assert unused.say("Error: x", [unused.Unused("list", "a")]) == "Error: x"


def test_a_warning_the_tool_gave_itself_is_kept():
    out = unused.say({"warning": "Only the first 10 were read.", "n": 1}, [unused.Unused("list", "a", 0, first=0)])
    assert out["warning"].endswith("Only the first 10 were read.") and "'a' in list 0" in out["warning"]
