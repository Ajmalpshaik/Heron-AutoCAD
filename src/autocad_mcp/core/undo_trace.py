"""What a drawing shows over COM of work that is not Heron's, where the plug-in does not see it (#397, D-184).

A plug-in of 1.10.0 or older tells the server of drawn objects only. A layer, a
style or a setting the modeller changed after Heron's job went unseen, and
"undo that" took it. So the server reads a few plain facts when Heron's job
ends and compares them before it types an UNDO: how many layers, styles and
layouts there are, the current settings a drafter changes, the UCS, how many
UNDO marks there are, and the view. All are in Autodesk's own reference: the
Count of a collection, and system variables that can be read at any time.

It is a second look, never a proof: a layer that was only renamed, frozen or
recoloured shows in none of them. A newer plug-in sees that. It is still held
against the view when Heron put no UNDO mark down: whether a turn of the mouse
wheel raises a command's events is not known (NEEDS-CHECKING CK17).
"""

from __future__ import annotations

from typing import Any

from .errors import is_retryable

TABLES = ("Layers", "Linetypes", "TextStyles", "DimStyles", "Layouts", "Views", "UserCoordinateSystems")
SETTINGS = ("CLAYER", "CECOLOR", "CELTYPE", "CELWEIGHT", "LTSCALE", "TEXTSTYLE", "DIMSTYLE")
# Each tab has its own; compared only when the same tab is open.
OF_THE_TAB = ("UCSORG", "UCSXDIR", "UCSYDIR")
VIEW = ("CTAB", "VIEWCTR", "VIEWSIZE")
MARKS = "UNDOMARKS"  # the marks put down with UNDO Mark that are still in the undo list
WINDOW = "HWND"  # one file can be open twice, under one name


def read(doc: Any) -> dict[str, Any]:
    """The facts now; one that cannot be read is left out. A busy AutoCAD goes up as busy: nothing is known then."""
    found: dict[str, Any] = {}
    for name in (WINDOW, *TABLES, *SETTINGS, *OF_THE_TAB, *VIEW, MARKS):
        try:
            if name == WINDOW:
                value = doc.HWND
            else:
                value = getattr(doc, name).Count if name in TABLES else doc.GetVariable(name)
        except Exception as exc:  # noqa: BLE001 - one fact less
            if is_retryable(exc):
                raise
            continue
        found[name] = list(value) if isinstance(value, (tuple, list)) else value
    return found


def forget_the_view(facts: dict[str, Any] | None) -> None:
    """Heron itself turned the view, and an orthographic one may bring its own UCS."""
    for name in (*VIEW, *OF_THE_TAB):
        (facts or {}).pop(name, None)


def difference(before: dict[str, Any] | None, now: dict[str, Any] | None) -> str | None:
    """"another" window, "changed" when his work shows, "looked" when only the view is another one, else None."""
    if not before or not now:
        return None
    other = {name for name in before.keys() & now.keys() if before[name] != now[name]}
    if WINDOW in other:
        return "another"
    if "CTAB" in other:
        other -= set(OF_THE_TAB)
    if other - set(VIEW):
        return "changed"
    return "looked" if other else None
