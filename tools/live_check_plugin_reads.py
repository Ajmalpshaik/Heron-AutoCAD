"""Reads and changes the plug-in does in one go: blocks, lengths, texts, attributes, standards, merge (AU-BK).

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.
Nothing here is measured. The rows whose pass is that the plug-in's answer is the same
text as the same call over COM are in ``live_check_compare.py``, which makes both calls
in one process. The ones left need an older plug-in installed, a drawing of thousands of
objects with both times written down, Excel, Keep or Discard answered, or a set-up made
by hand. Their reasons are below.
"""

from __future__ import annotations

from live_common import Check

CHECKS: tuple[Check, ...] = ()

_OVER_COM = (
    "compares the plug-in's answer, character by character, with the same call to a second server started with "
    "--no-bridge, and reads the plug-in's log; the runner starts no second server"
)
_OLD = "needs plug-in 1.8.1 installed instead of the current one, and the add-in log read"

BY_EYE: dict[str, str] = {
    "AU5": _OLD,
    "BB10": _OLD + "; then a plan with 20,000 texts and 20,000 curves timed both ways, and Ctrl+Z pressed by hand",
    "BE4": "writes attributes on a copy of a real drawing with and without --no-bridge, and Ctrl+Z is pressed by hand",
    "BE5": "needs two cells edited in Excel and saved, and " + _OVER_COM,
    "BE9": _OLD + "; then a plan with 2,000 tagged blocks timed both ways, and Ctrl+Z pressed by hand",
    "BI5": _OLD + "; then a plan of 20,000 objects timed both ways, and Ctrl+Z pressed by hand",
    "BJ2": "needs Keep or Discard answered by hand, a second copy of the drawing, and " + _OVER_COM,
    "BJ3": "needs Ctrl+Z pressed by hand and the layers looked at in the layer manager",
    "BJ4": "needs a viewport freeze and a layer filter set up by hand, and which layers stay written down both ways",
    "BJ5": "needs a proxy object from another application, and a second server started with --no-bridge",
    "BJ7": _OLD + "; then a plan with 20,000 objects on the old layers merged and timed both ways",
    "BK1": "writes attributes on a copy of a real drawing with and without --no-bridge, and Ctrl+Z is pressed by hand",
    "BK2": "needs Keep or Discard answered by hand and the count written down both ways",
    "BK3": "needs cells edited in Excel and saved, and " + _OVER_COM,
    "BK7": _OLD + "; then 2,000 cells written and timed both ways",
}
