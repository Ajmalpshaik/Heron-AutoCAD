"""Which plug-in and which server were released together (#306, D-175).

Heron's plug-in in AutoCAD and its server for the chat carry version numbers of
their own, so "plug-in 1.10.0, server 1.12.0" looks like a fault and is one
release. This list is the only place that says which belong together. It is
Python, not a data file, so the server built as one .exe always carries it.

Raising either version means adding a line at the end, in the same change:
``unpaired`` is what tools/check_structure.py (CI) and tools/make_release.py
ask, and neither passes until the last line is the pair in the repository.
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


def unpaired(plugin: str, server: str) -> str:
    """What is wrong when the newest line is not the pair in the repository; "" when it is right."""
    if RELEASES[-1] == (plugin, server):
        return ""
    return (
        f"src/autocad_mcp/core/releases.py ends with plug-in {RELEASES[-1][0]} and server {RELEASES[-1][1]}, but the "
        f"repository has plug-in {plugin} (autocad/Directory.Build.props) and server {server} "
        "(src/autocad_mcp/__init__.py). Add the new pair as its last line."
    )
