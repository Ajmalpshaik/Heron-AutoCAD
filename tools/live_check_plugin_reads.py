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
    "BE9": _OLD + "; then a plan with 2,000 tagged blocks timed both ways, and Ctrl+Z pressed by hand",
    "BI5": _OLD + "; then a plan of 20,000 objects timed both ways, and Ctrl+Z pressed by hand",
    "BJ4": "needs a viewport freeze and a layer filter set up by hand, and which layers stay written down both ways",
    "BJ5": "needs a proxy object from another application, and a second server started with --no-bridge",
    "BJ7": _OLD + "; then a plan with 20,000 objects on the old layers merged and timed both ways",
    "BK2": "needs Keep or Discard answered by hand and the count written down both ways",
    "BK7": _OLD + "; then 2,000 cells written and timed both ways",
}
