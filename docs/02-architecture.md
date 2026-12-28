# 02 - Architecture

How a request from the chat becomes work in AutoCAD, and why it is built this way. For developers and AI agents.

New to the code? Start with the [project map](PROJECT-MAP.md): which folder owns what.

This page describes release 1.11.0. What comes with a decision numbered **D-160 or higher** needs 1.11.0 or newer.

| I want to know | Go to |
|---|---|
| which way a call takes to AutoCAD | [How a call reaches AutoCAD](#how-a-call-reaches-autocad) |
| what is checked before anything is drawn | [The Heron gate](#the-heron-gate) |
| which file does what | [Layers of the code](#layers-of-the-code) |
| why there are Python, AutoLISP and C# | [Why Python and AutoLISP](#why-python-and-autolisp) |
| what COM allows | [Two COM facts](#two-com-facts-that-shape-everything) |

---

## How a call reaches AutoCAD

Two programs work together. The **server** is a Python program outside AutoCAD that speaks MCP, the language between Claude and its tools. The
**plug-in** is a C# add-in inside AutoCAD. The server draws mostly over **COM**, AutoCAD's own interface for other programs. The plug-in guards, shows,
and does what COM cannot ([D-14](DECISIONS.md)).

```mermaid
flowchart TD
    C["<b>Claude</b>"] -->|"MCP: stdio or http"| S["<b>The server</b> (Python)<br/>one tool call at a time"]
    S --> G{"<b>The gate</b><br/>core/gate.py"}
    G <-->|"named pipe:<br/>begin, Keep or Discard, end"| P["<b>The plug-in</b> (C#)<br/>connection, padlocks, banner"]
    G -->|"allowed"| W["<b>One COM worker thread</b><br/>core/connection.py"]
    W -->|"typed calls over COM,<br/>one round trip each"| D(["<b>Your open drawing</b>"])
    W -->|"named pipe:<br/>run, send_quiet"| P
    P -->|"its own operations through .NET,<br/>AutoLISP for a whole batch"| D
```

| Way into the drawing | Used for | How it gets there |
|---|---|---|
| **Typed COM calls** | Most tools: one object, one setting, one read | pywin32, from the worker thread |
| **AutoLISP** | Many objects at once (`autocad_batch_draw`), and `autocad_run_lisp` | A batch's expressions are typed by the plug-in with the echo off (`send_quiet`, [D-22](DECISIONS.md)). Without it, when AutoCAD does not start them within 3 seconds ([D-188](DECISIONS.md)), and always for `autocad_run_lisp`, they go with COM's `SendCommand` |
| **Plug-in operations** | What COM has no call for ([D-40](DECISIONS.md)), and reads over the whole drawing that COM does one object at a time ([D-114](DECISIONS.md)) | The `run` message on the pipe. [The list](06-heron-plugin.md#6a-what-the-plug-in-does-itself-plug-in-120) |

For the reads, COM stays the fall-back, and the answer is the same either way. Which tools may move into the plug-in next, and why:
[13 - Moving tools into the plug-in](13-moving-tools-into-the-plug-in.md).

## The Heron gate

Every tool call passes through [`core/gate.py`](../src/autocad_mcp/core/gate.py). One call at a time, in this order:

1. **Look** which AutoCAD and which drawing are in front. Nothing changes.
2. **Guard the drawing.** A change is refused when the drawing in front is not the one `autocad_status` last checked.
3. **Ask the plug-in to `begin`.** It checks that Heron is connected, that no other chat holds this AutoCAD, and the padlock for the tool's level
   (from `core/risk.py`). Then it shows the banner.
4. **Put an UNDO mark down**, when it will ask Keep or Discard, for a dry run, and always for a tool that replaces objects.
5. **Run the tool.**
6. **Ask**, after a change: Keep or Discard, and the erase question. Discard goes back to the mark, and Heron checks that the new objects are gone.
7. **`end`, and one audit line**, whatever happened.

From step 3 on, a chat that stops the call stops only the tool's own work. Work that began to write is finished, what the modeller answers is done, and `end`
is always sent ([D-184](DECISIONS.md)).

**Outside this order:**

- A parameter the tool does not have is refused before the gate ([D-161](DECISIONS.md)).
- `autocad_play_steps` does not hold the gate itself. It sends each step of its file through as a call of its own, with that step's own padlock
  ([D-176](DECISIONS.md)). There a step that only reads is held to the job's drawing too ([D-186](DECISIONS.md)).
- `autocad_why`, `autocad_gaps`, `autocad_read_file`, `autocad_layer_standard` and `autocad_use_autocad` begin no job in a drawing. The first four need
  no AutoCAD at all.

The plug-in's side, and every message on the pipe: [06](06-heron-plugin.md#6-how-the-server-and-the-plug-in-talk-protocol-1).

## Layers of the code

```
src/autocad_mcp/
  server.py        entry point and command line
  palette.py       the Heron palette's Run
  tools/           the MCP tools, grouped by subject       (knows MCP)
  acad/            AutoCAD domain: entities, selections,   (knows AutoCAD, not MCP)
                   layers, AutoLISP, units, shapes
  core/            COM link, the gate, the pipe, errors    (knows COM and the plug-in)
```

**Imports only point down:** `tools` -> `acad` -> `core`. Nothing in `acad` or `core` imports a tool, so the AutoCAD logic can be tested and used
again without MCP.

The files to know first:

| File | Job |
|---|---|
| `core/registry.py` | The shared FastMCP server and its instructions, undo grouping, the error wrapper that calls the gate |
| `core/gate.py` | The gate: the order of checks, Keep or Discard, audit |
| `core/bridge.py` | Finds this AutoCAD's plug-in pipe and talks to it |
| `core/connection.py` | The worker thread, the retry on "busy", access to the application and the document |
| `core/risk.py` | The level of every tool |
| `acad/lisp.py` | Makes AutoLISP, and gets the result back |

<details>
<summary><b>Every file in core/, and the main ones in acad/</b></summary>

<br>

| File | Job |
|---|---|
| `core/message_filter.py` | The worker thread's COM message filter: a call AutoCAD turned away is asked again, up to 3 seconds in all for each job ([D-57](DECISIONS.md)) |
| `core/variants.py` | Points and arrays in the form COM wants (SAFEARRAY, VARIANT) |
| `core/errors.py` | Turns COM errors into messages that say what to do |
| `core/sessions.py` | Which AutoCAD this chat works in, when several are connected ([D-49](DECISIONS.md), [D-164](DECISIONS.md)) |
| `core/processes.py` | What Windows says of a process: when it was created, its program, Administrator ([D-164](DECISIONS.md)) |
| `core/inputs.py`, `core/unused.py` | A parameter the tool does not have is refused ([D-161](DECISIONS.md)); a name not used inside a list is told ([D-178](DECISIONS.md)) |
| `core/answers.py`, `core/quiet.py` | The plain first line of a change's answer ([D-62](DECISIONS.md)); quiet answers |
| `core/drawing_events.py` | Opened, switched, saved, closed: what the plug-in saw, for the wrong-drawing guard ([D-98](DECISIONS.md)) |
| `core/diagnose.py`, `core/releases.py` | What is wrong with this installation; which plug-in and server belong together ([D-175](DECISIONS.md)) |
| `core/shipped.py` | The files besides Python that a release must carry ([D-181](DECISIONS.md)) |
| `core/own_thread.py` | A question to the plug-in that never holds up the server's exit ([D-184](DECISIONS.md)) |
| `core/left_open.py` | Ends a typed command that was left waiting for a click or an answer ([D-210](DECISIONS.md)) |
| `core/undo_trace.py` | What a drawing shows of work that is not Heron's, looked at before an undo, where an older plug-in does not see it ([D-184](DECISIONS.md)) |
| `core/folders.py`, `core/project_notes.py`, `core/companion.py`, `core/progress.py` | Where Heron keeps its files; the project's notes; the Companion page; how far a long job is |
| `core/audit.py` | One JSON line for each call |
| `acad/entities.py` | Entities as JSON, looking a handle up |
| `acad/selection.py` | DXF filters and selection sets, blocks by real name, AutoCAD's wildcards |
| `acad/tables.py` | Layers, linetypes, setting common properties |
| `acad/units.py` | The drawing's units, degrees and radians |
| `acad/coords.py`, `acad/sheets.py`, `acad/shapes.py` | The arithmetic of the UCS, of sheets and of shapes, with no AutoCAD in it |

</details>

Every tool file: [src/autocad_mcp/README](../src/autocad_mcp/README.md).

## Why Python and AutoLISP

AutoLISP is AutoCAD's own language. It is faster for many objects, because it runs inside AutoCAD and does not cross to another program for each one. But it
cannot be the MCP server: MCP needs a program that Claude can talk to, and AutoLISP cannot answer another program. So each language does what it is best at:

| Job | Uses | Why |
|---|---|---|
| Talking MCP | Python | AutoLISP cannot |
| One object at a time | COM | Real objects and values come back, and every field is checked |
| Many objects | AutoLISP `entmake` | One round trip instead of hundreds, about 9x faster |
| Xdata, dictionaries, xrecords, custom properties | AutoLISP | COM does not reach them well |
| Guarding, showing, and what COM has no call for | C#, in the plug-in | It runs inside AutoCAD and uses AutoCAD's .NET interface |

**How AutoLISP answers.** COM has no call that runs LISP and gives the result back. A small result comes back through the `USERS1` system variable
(`autocad_run_lisp`). A large one is written to a temporary file that Python reads (`autocad_batch_draw`).

**No LISP file is ever loaded.** A batch is sent as short expressions, so AutoCAD's SECURELOAD never asks ([D-21](DECISIONS.md)).

Measured on AutoCAD 2020, 200 lines:

| Method | Time | Rate |
|---|---:|---:|
| One at a time with `autocad_draw_*` | 20.3 s | 10/s |
| `autocad_batch_draw` | 2.2 s | 93/s |
| `autocad_batch_draw`, `return_handles=false` | 1.2 s | 173/s |

## Two COM facts that shape everything

**COM wants one thread.** Every call must come from one thread that has called `CoInitialize`. The tools run on asyncio's loop, so all COM work goes to one
worker thread.

**AutoCAD turns calls away while it is busy.** An open box, a command that waits, or a regen gives `RPC_E_CALL_REJECTED`. Heron asks again, for 10 seconds at
most, and only while nothing has been written, so nothing is drawn twice. Then it says *"press Esc in AutoCAD"*, which is what clears it.

## PDF export

| Tool | How it plots |
|---|---|
| `autocad_export` | One area. Heron sets the layout's plotter to `DWG To PDF.pc3`, plots to the path only, then puts the page setup back. Giving the plotter as the second argument of `PlotToFile` fails on AutoCAD 2027 ([D-04](DECISIONS.md)) |
| `autocad_publish_pdf` | Many sheets in one file. The plug-in's publisher does it, from the saved drawings ([D-41](DECISIONS.md), [D-91](DECISIONS.md)) |

---

**See also:** [Project map](PROJECT-MAP.md) · [06 - The plug-in](06-heron-plugin.md) · [05 - Known limits](05-known-limits.md) ·
[All documents](README.md)
