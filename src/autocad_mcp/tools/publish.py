"""Several sheets in one PDF, done by the Heron plug-in: of the open drawing,
or of a folder or a list of drawings (#67, D-91).

COM can plot one layout to one file; a multi-sheet PDF needs AutoCAD's
publisher, which only the plug-in can reach (D-40). The idea and the DSD
settings come from Autodesk's BatchPublish sample (docs/11-adn-repos-study.md,
item 1); the code is written fresh.

For several drawings the list is made here (acad/publish_files.py): only
.dwg files that are there, each once, a folder sorted the way a drafter reads
it. A drawing of the set open in AutoCAD with unsaved changes is refused here,
over COM, before the plug-in is asked; the plug-in then reads every drawing
for its layouts and refuses one whose xrefs cannot be found.
"""

from __future__ import annotations

import os
from typing import Annotated, Any

from pydantic import Field

from ..acad.publish_files import pdf_drawings, unsaved_among
from ..core import releases
from ..core.answers import NO_NEW_FILE
from ..core.bridge import OLD_PLUGIN
from ..core.connection import get_app, get_doc, one_write, require_idle, run
from ..core.errors import AutocadError, raise_if_busy
from ..core.gate import boxes_so_far, quiet_sender
from ..core.registry import dumps, mcp, tool_errors, tool_meta
from ._shared import free_command_line, in_plugin, plugin_read
from .document import AC_EXTENTS

# A set of many heavy sheets takes longer than the five minutes other operations are waited for. A chat whose own
# time-out is shorter stops the call; the server still waits for AutoCAD to be done before it ends the job (D-184).
PUBLISH_TIMEOUT = 1800.0


def _expand(path: str) -> str:
    return os.path.expandvars(os.path.expanduser(path.strip().strip('"')))


def _stamp(path: str) -> tuple[int, int] | None:
    """(time, size) of the file at the path, or None. Only ever held against another
    stamp of the same path: a network share's clock need not be this PC's."""
    try:
        found = os.stat(path)
    except OSError:
        return None
    return found.st_mtime_ns, found.st_size


def _not_published(target: str, before: tuple[int, int] | None) -> str | None:
    """Why the file at the path is not the PDF just asked for, or None when it is (#334, D-167).

    A plug-in from before D-167 answers published: true when any file is at
    the path, so the server looks for itself.
    """
    after = _stamp(target)
    if after is None:
        return (
            f"NOT published: Heron in AutoCAD said it was, but no file is there at '{target}'. "
            f"Look in AutoCAD's publish log before publishing again. {NO_NEW_FILE}"
        )
    if after == before:
        return (
            f"NOT published: '{target}' is still the earlier PDF, unchanged, so it does not show the "
            "drawing as it is now. The Heron plug-in in AutoCAD is an older one, which cannot replace a "
            "PDF that is already there. Update the Heron plug-in; until then, publish to another name, or "
            f"have the modeller move the earlier PDF away first. {NO_NEW_FILE}"
        )
    try:
        with open(target, "rb") as file:
            starts = file.read(4)
    except OSError as exc:
        return f"NOT published for certain: a file is at '{target}', but Heron could not read it to check ({exc.strerror})."
    if starts != b"%PDF":
        return (
            f"NOT published: what AutoCAD wrote at '{target}' is {'empty' if not after[1] else 'not a PDF'}. "
            "Do not use that file; look in AutoCAD's publish log, then publish again."
        )
    return None


@mcp.tool(name="autocad_publish_pdf", **tool_meta("Publish Sheets To One PDF"))
@tool_errors
async def autocad_publish_pdf(
    path: Annotated[str, Field(min_length=1, description="Full path of the PDF to write, e.g. 'D:\\\\Issue\\\\M-100 set.pdf'.")],
    layouts: Annotated[
        list[str] | None,
        Field(default=None, description="The layout (sheet) names to include, as autocad_list_layouts shows them. Omit for every sheet, in tab order."),
    ] = None,
    include_model: Annotated[bool, Field(default=False, description="Put the Model tab in as the first page when no layouts are named (of each drawing, with folder or drawings).")] = False,
    overwrite: Annotated[bool, Field(default=False, description="Replace a PDF already at that path.")] = False,
    folder: Annotated[
        str | None,
        Field(default=None, description="Publish every .dwg in this folder instead of the open drawing, sorted by name the way a drafter reads it (M-2 before M-10). Each must be saved and have its xrefs."),
    ] = None,
    drawings: Annotated[
        list[str] | None,
        Field(default=None, description="Publish these drawings, by full .dwg path, in this order, instead of the open drawing. Each must be saved and have its xrefs."),
    ] = None,
    recursive: Annotated[bool, Field(default=False, description="With folder: take the .dwg files in its sub-folders too.")] = False,
) -> str:
    """Publish sheets to ONE multi-page PDF, in tab order (AutoCAD's PUBLISH): of the open drawing, or of a folder or a list of drawings.

    Each layout is plotted with its own page setup - paper, scale, plot style
    - as PUBLISH does, and sheets never opened are set up first so they do
    not come out blank. The PDF is made from the drawings as last saved, so
    save first: a drawing with unsaved changes is refused rather than
    published out of date.

    With overwrite=true the new PDF is made beside the old one first and takes
    its place only when it is there and is a PDF; if anything fails, the old
    PDF stays as it was and the answer is an error, never published.

    With folder or drawings, every drawing's sheets go in, drawing by drawing
    (layouts then picks the same-named sheets from each). Every drawing is
    checked first: one open in AutoCAD with unsaved changes, or one that
    attaches an xref whose file cannot be found, is refused by name and
    nothing is published, so a sheet never comes out with its background
    missing. Unloaded xrefs are left as they are.

    Nothing in any drawing changes. Writes a file, so it needs the Changes and
    Publish padlocks.

    Args:
        path (str): full path of the PDF.
        layouts (Optional[list[str]]): sheets to include; omit for all.
        include_model (bool): add the Model tab first.
        overwrite (bool): replace an existing PDF.
        folder (Optional[str]): a folder of drawings to publish.
        drawings (Optional[list[str]]): drawings to publish, in order.
        recursive (bool): with folder, its sub-folders too.

    Returns:
        str: JSON: {"published": true, "path": str, "count": int,
             "sheets": [str], "drawings": int,
             "pages": [{"drawing": str, "layout": str}]}  # pages and drawings with folder / drawings
             A plug-in built from D-167 adds "replaced" (an earlier PDF was
             replaced), "size_bytes", and "leftover" when Heron could not remove
             its temporary folder. "warning" says AutoCAD opened a box that
             Heron closed: look at the PDF first. "note" says the Model page
             can lack what was drawn last: pass it on.

    Examples:
        - Use when: "publish all the sheets to one PDF for issue".
        - Use when: "make a PDF set of M-101 to M-104" — layouts=['M-101',
          'M-102', 'M-103', 'M-104'].
        - Use when: "batch plot the layouts into a single PDF".
        - Use when: "one PDF of every drawing in the Issue folder" —
          folder='D:\\Job\\Issue'.
        - Use when: "a PDF set of these five drawings" — drawings=[...].
        - Don't use when: you want one area or one layout fitted to a sheet -
          autocad_export with a .pdf path.
        - Don't use when: you only need a picture to check the drawing -
          autocad_preview.

    Error Handling:
        - A drawing never saved, or with unsaved changes, is refused: save it
          with autocad_save_drawing first.
        - With folder / drawings: a file that is not there, not a .dwg, open
          with unsaved changes, or with an xref that cannot be found, is named,
          and nothing is published.
        - A layout name that is not in the drawing(s) is named.
        - A PDF already at the path is refused unless overwrite=true.
        - An old PDF that is open in a viewer cannot be replaced: it stays, the
          new one is kept beside it as '<name> (new).pdf', and the error says so.
        - "NOT published" means the file at the path is not the new one: pass
          that on, never call it issued.
        - Needs the Heron plug-in in AutoCAD, for folder and drawings too.
          Every released one (1.8.0 or newer) can do it.
    """
    target = os.path.abspath(_expand(path))
    if not target.lower().endswith(".pdf"):
        raise AutocadError(f"'{target}' does not end in .pdf.")
    if os.path.isdir(target):
        raise AutocadError(f"'{target}' is a folder. Give the PDF's own full path.")
    pdf_folder = os.path.dirname(target)
    if not os.path.isdir(pdf_folder):
        raise AutocadError(f"The folder '{pdf_folder}' does not exist.")
    if os.path.exists(target) and not overwrite:
        raise AutocadError(f"'{target}' is already there. Give another name, or overwrite=true to replace it.")
    names = [name.strip() for name in (layouts or []) if name and name.strip()]
    files: list[str] | None = None
    if folder or drawings:
        try:
            files = pdf_drawings(folder, drawings, recursive)
        except ValueError as exc:
            raise AutocadError(f"Nothing was published: {exc}.") from None
        if any(os.path.normcase(f) == os.path.normcase(target) for f in files):
            raise AutocadError("The PDF path is one of the drawings.")

    before = _stamp(target)

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        if files:
            # A plug-in from before #67 does not read "drawings" and would publish the
            # open drawing in their place. It does not have active_sheet either (added
            # with it), so that read tells, before anything is published.
            _, why_not = plugin_read("active_sheet")
            if why_not and ("does not have the operation" in why_not or why_not == OLD_PLUGIN):
                raise AutocadError(
                    "Publishing several drawings needs a newer Heron plug-in than the one running in "
                    f"AutoCAD. To update it, {releases.NEWEST}, then start AutoCAD again. "
                    "Nothing was published."
                )
            unsaved = unsaved_among(files, _open_drawings())
            if unsaved:
                raise AutocadError(
                    "Nothing was published: "
                    + ", ".join(f"'{name}'" for name in unsaved)
                    + " is open in AutoCAD with unsaved changes, and the PDF is made from the "
                    "saved files. Save them first (autocad_save_drawing), then publish."
                )
        args = {
            "path": target,
            "layouts": names or None,
            "include_model": bool(include_model),
            "overwrite": bool(overwrite),
            "drawings": files,
        }
        behind = None if files else _model_on_extents(doc)
        with one_write():
            try:
                done = in_plugin("publish_pdf", args, "Publishing sheets to one PDF", changes=False, timeout=PUBLISH_TIMEOUT)
            except AutocadError as exc:
                if not str(exc).startswith("Outcome unknown"):
                    free_command_line(quiet_sender())
                raise
            free_command_line(quiet_sender())
        boxes = boxes_so_far()
        if boxes:
            named = ", ".join(f"'{box.get('title', '')}'" for box in boxes)
            done["warning"] = (
                f"AutoCAD opened {named} while it published and Heron closed it without a yes, so a sheet may "
                "be missing or wrong. Open the PDF and look at every page before it is issued."
            )
        if behind and behind.lower() in {str(sheet).lower() for sheet in done.get("sheets") or []}:
            done["note"] = (
                f"The page of '{behind}' can lack what was drawn last: its page setup plots the extents, and AutoCAD's publisher "
                "takes the extents it had before. Look at that page. autocad_export makes a complete PDF of model space."
            )
        return done

    result = await run(work)
    # First of all: a "delete that PDF" said over the good old one would lose it.
    wrong = _not_published(target, before)
    if wrong:
        raise AutocadError(wrong)
    if files and "pages" not in result:
        raise AutocadError(
            f"Heron in AutoCAD published, but not the drawings asked: an older plug-in published the "
            f"open drawing's sheets to '{target}' instead. That PDF is not the set: delete it, update "
            "Heron, and publish again."
        )
    return dumps(result)


def _model_on_extents(doc: Any) -> str | None:
    """The Model tab's name when its page setup plots the extents, else None.

    AutoCAD's publisher takes the extents it had before for that page. In AutoCAD 2027 it lacked what was drawn last,
    whatever was done before the save: a regen, a zoom to the extents, the plot area set again, another tab and back,
    or publishing twice (#486). autocad_export plots it right.
    """
    try:
        for index in range(int(doc.Layouts.Count)):
            layout = doc.Layouts.Item(index)
            if bool(layout.ModelType):
                return str(layout.Name) if int(layout.PlotType) == AC_EXTENTS else None
    except BaseException as exc:  # noqa: BLE001 - not known: nothing is said of it
        raise_if_busy(exc)
    return None


def _open_drawings() -> list[tuple[str, bool]]:
    """(full path, saved) for every drawing open in AutoCAD; a read, so a busy AutoCAD is retried."""
    app = get_app()
    found = []
    for index in range(int(app.Documents.Count)):
        item = app.Documents.Item(index)
        name, full = str(item.Name), str(item.FullName)
        found.append((full if full != name else "", bool(item.Saved)))
    return found
