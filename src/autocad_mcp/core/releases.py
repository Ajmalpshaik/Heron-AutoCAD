"""Which plug-in and which server were released together (#306, D-175).

Heron's plug-in in AutoCAD and its server for the chat carry version numbers of
their own, so "plug-in 1.10.0, server 1.12.0" looks like a fault and is one
release. This list is the only place that says which belong together. It is
Python, not a data file, so the server built as one .exe always carries it.

Raising either version means adding a line at the end, in the same change:
``unpaired`` is what tools/check_structure.py (CI) and tools/make_release.py
ask, and neither passes until the last line is the pair in the repository. A new
line raises **both**: the server carries this list, so a new line is already
another server, and one that keeps its old number cannot be told from the last
(1.9.0 and 1.9.1 had that; from D-181 on it is refused).
"""

from __future__ import annotations

# (plug-in, server), oldest first, as each release tag had them.
RELEASES: tuple[tuple[str, str], ...] = (
    ("1.8.0", "1.10.1"),
    ("1.8.1", "1.10.2"),
    ("1.9.0", "1.11.0"),
    ("1.9.1", "1.11.0"),
    ("1.9.2", "1.11.1"),
    ("1.10.0", "1.12.0"),
    ("1.11.0", "1.13.0"),
)

MATCH = "MATCH"
DIFFERENT = "DIFFERENT RELEASES"
NOT_KNOWN = "NOT KNOWN"
SEPARATE = "The plug-in and the server are numbered separately, so their numbers need not be the same."
NEWEST = "install the newest Heron release (AutoCAD closed)"


def pairing(plugin: str, server: str) -> str:
    """One line for autocad_status: MATCH, DIFFERENT RELEASES (and which part to update) or NOT KNOWN.

    DIFFERENT RELEASES only when both are in the list and never came together:
    a version the list does not have is "not known", never called a mismatch.
    """
    both = f"plug-in {plugin} and server {server}"
    if (plugin, server) in RELEASES:
        return f"{MATCH} - {both} were released together. {SEPARATE}"
    plugins = [at for at, pair in enumerate(RELEASES) if pair[0] == plugin]
    servers = [at for at, pair in enumerate(RELEASES) if pair[1] == server]
    if plugins and servers:
        if plugins[0] < servers[0]:
            fix = (
                f"The plug-in is the older part: {NEWEST}, then start AutoCAD again. Until then the jobs that need a "
                "newer plug-in say so."
            )
        else:
            fix = f"The server is the older part: {NEWEST}, then close and reopen the chat (or restart Claude)."
        return f"{DIFFERENT} - {both} did not come in one release. {fix} {SEPARATE}"
    return (
        f"{NOT_KNOWN} - this server's own list does not have {both}, so it cannot say whether they belong together. "
        f"To be sure, {NEWEST}: it brings both. {SEPARATE}"
    )


def _number(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split(".") if part.isdigit())


def _not_raised(plugin: str, server: str) -> str:
    """Which half of the newest line is not higher than in the line before it; "" when both are."""
    if len(RELEASES) < 2:
        return ""
    was_plugin, was_server = RELEASES[-2]
    if _number(server) <= _number(was_server):
        return (
            f"The plug-in went from {was_plugin} to {plugin}, but the server is {server} and was {was_server}. Its own "
            "list of releases is new, so it is a new server: raise its version too, in src/autocad_mcp/__init__.py "
            "and pyproject.toml, and in the last line of src/autocad_mcp/core/releases.py."
        )
    if _number(plugin) <= _number(was_plugin):
        return (
            f"The server went from {was_server} to {server}, but the plug-in is {plugin} and was {was_plugin}. A release "
            "is named after the plug-in: raise its version too, in autocad/Directory.Build.props, and in the last "
            "line of src/autocad_mcp/core/releases.py."
        )
    return ""


def unpaired(plugin: str, server: str) -> str:
    """What is wrong when the newest line is not the pair in the repository, or raises only one of the two; "" when right."""
    if RELEASES[-1] == (plugin, server):
        return _not_raised(plugin, server)
    return (
        f"src/autocad_mcp/core/releases.py ends with plug-in {RELEASES[-1][0]} and server {RELEASES[-1][1]}, but the "
        f"repository has plug-in {plugin} (autocad/Directory.Build.props) and server {server} "
        "(src/autocad_mcp/__init__.py). Add the new pair as its last line."
    )
