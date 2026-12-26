# archive: stopped work, kept for reference

Nothing here is used or maintained. Do not build on it. `ruff` skips this folder ([D-06](../docs/DECISIONS.md)).

| Folder | What it was | Why it stopped |
|---|---|---|
| `revit_encl/` | An experiment: a 3D model of a CCTV pole enclosure in Revit, sent as raw C# through the bridge pipe of Heron AI for Revit. `heron_send.py` sends it; `cs/probe.cs` is the one piece of C# that is left | Stopped by the owner on 2026-10-22: Heron must be used through its own tools, never with raw C# from here ([D-08](../docs/DECISIONS.md)) |

`heron_send.py` finds the Heron AI for Revit repository through the environment variable `HERON_REVIT_CLIENT`. The rest is left as it
was on purpose.
