"""PNG pictures as rows of pixels: read one, cut pieces from it, write them (#344).

A preview's close-ups are cut from one big plot instead of being plotted one by
one. AutoCAD writes the big picture and Heron never scales it, so a cut piece
holds the plotter's own pixels. numpy does the sums (ezdxf, which Heron already
needs, brings it). A picture that cannot be read is None: the caller plots the
close-ups as before.
"""

from __future__ import annotations

import math
import struct
import zlib
from typing import Any

SIGNATURE = b"\x89PNG\r\n\x1a\n"
# PNG's colour types and how many 8-bit values a pixel has in each (3 is a palette: one number, three colours).
_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
_COLOUR_TYPE = {1: 0, 3: 2, 2: 4, 4: 6}
WHITE = 255


def size_of(png: bytes) -> tuple[int, int] | None:
    """A PNG's width and height from its first bytes, or None when it is not a PNG."""
    if png[:8] != SIGNATURE or png[12:16] != b"IHDR" or len(png) < 26:
        return None
    return struct.unpack(">II", png[16:24])


def read(png: bytes) -> Any | None:
    """The pixels as an array (rows, columns, values), or None for a picture this does not read.

    Read: 8 bits a value, not interlaced, whole. That is what a plotter writes; anything else is left alone.
    """
    import numpy as np

    if size_of(png) is None:
        return None
    try:
        at, data, head, palette = 8, [], b"", b""
        while at + 8 <= len(png):
            length, kind = int.from_bytes(png[at:at + 4], "big"), png[at + 4:at + 8]
            body = png[at + 8:at + 8 + length]
            if kind == b"IHDR":
                head = body
            elif kind == b"PLTE":
                palette = body
            elif kind == b"IDAT":
                data.append(body)
            at += length + 12
        width, height, depth, colour, _, _, interlaced = struct.unpack(">IIBBBBB", head)
        if depth != 8 or interlaced or colour not in _CHANNELS or not width or not height:
            return None
        channels = _CHANNELS[colour]
        raw = np.frombuffer(zlib.decompress(b"".join(data)), dtype=np.uint8)
        if raw.size != height * (width * channels + 1):
            return None
        rows = raw.reshape(height, width * channels + 1)
        pixels = _unfiltered(rows[:, 0], rows[:, 1:].reshape(height, width, channels))
        if pixels is None or colour != 3:
            return pixels
        colours = np.frombuffer(palette, dtype=np.uint8).reshape(-1, 3)
        return colours[pixels[:, :, 0]]
    except (zlib.error, struct.error, ValueError, IndexError):
        return None


def _unfiltered(kinds: Any, rows: Any) -> Any | None:
    """The pixels behind PNG's row filters (PNG 1.2, section 6), or None for a filter there is not."""
    import numpy as np

    if int(kinds.max()) > 4:
        return None
    if int(kinds.max()) <= 2:  # each row at once
        out = np.empty_like(rows)
        above = np.zeros_like(rows[0])
        for at, kind in enumerate(kinds):
            if kind == 0:
                out[at] = rows[at]
            elif kind == 1:
                np.add.accumulate(rows[at], axis=0, dtype=np.uint8, out=out[at])
            else:
                np.add(rows[at], above, out=out[at])
            above = out[at]
        return out
    # Average and Paeth need the pixel on the left first, so go slantwise: everything a pixel needs (left,
    # above, above left) lies on the two slanted lines before its own. slant[c + r, r + 1] is the pixel (r, c).
    height, width, channels = rows.shape
    slant = np.zeros((width + height - 1, height + 1, channels), dtype=np.uint8)
    for r in range(height):
        slant[r:r + width, r + 1] = rows[r]
    sub, up, average, paeth = (np.where(kinds == kind, 255, 0).astype(np.uint8)[:, None] for kind in (1, 2, 3, 4))
    nothing = np.zeros((height + 1, channels), dtype=np.uint8)
    for line in range(width + height - 1):
        low, high = max(0, line - width + 1), min(height, line + 1)  # the rows this line crosses
        before = slant[line - 1] if line else nothing
        left, above = before[low + 1:high + 1], before[low:high]
        corner = (slant[line - 2] if line > 1 else nothing)[low:high]
        guess = (left & sub[low:high]) | (above & up[low:high])
        guess |= ((left.astype(np.uint16) + above) >> 1).astype(np.uint8) & average[low:high]
        a, b, c = left.astype(np.int16), above.astype(np.int16), corner.astype(np.int16)
        to_left, to_above, to_corner = np.abs(b - c), np.abs(a - c), np.abs(a + b - 2 * c)
        nearest = np.where((to_left <= to_above) & (to_left <= to_corner), left, np.where(to_above <= to_corner, above, corner))
        guess |= nearest & paeth[low:high]
        slant[line, low + 1:high + 1] += guess
    out = np.empty_like(rows)
    for r in range(height):
        out[r] = slant[r:r + width, r + 1]
    return out


def write(pixels: Any) -> bytes:
    """The pixels as a PNG."""
    import numpy as np

    height, width, channels = pixels.shape
    rows = np.zeros((height, width * channels + 1), dtype=np.uint8)
    rows[:, 1:] = pixels.reshape(height, width * channels)

    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    head = struct.pack(">IIBBBBB", width, height, 8, _COLOUR_TYPE[channels], 0, 0, 0)
    return SIGNATURE + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(rows.tobytes(), 6)) + chunk(b"IEND", b"")


def cut(pixels: Any, left: int, top: int, width: int, height: int, size: tuple[int, int]) -> Any:
    """A piece of a picture, laid in the middle of a white one ``size`` (width, height) pixels big.

    That is how the plotter lays a window fitted to its paper. Nothing is scaled. A piece that reaches past
    the picture is white there; one a pixel bigger than ``size`` loses that pixel.
    """
    import numpy as np

    across, down = min(width, size[0]), min(height, size[1])
    sheet = np.full((size[1], size[0], pixels.shape[2]), WHITE, dtype=np.uint8)
    x, y = (size[0] - across) // 2, (size[1] - down) // 2
    x0, y0 = max(left, 0), max(top, 0)
    x1, y1 = min(left + across, pixels.shape[1]), min(top + down, pixels.shape[0])
    if x1 > x0 and y1 > y0:
        sheet[y + y0 - top:y + y1 - top, x + x0 - left:x + x1 - left] = pixels[y0:y1, x0:x1]
    return sheet


Box = tuple[list[float], list[float]]


def round_all(parts: list[Box]) -> Box:
    """The box that holds all of these."""
    return (
        [min(low[i] for low, _ in parts) for i in (0, 1)],
        [max(high[i] for _, high in parts) for i in (0, 1)],
    )


def density(box: Box, size: tuple[float, float]) -> float:
    """Pixels to a drawing unit when this box is fitted to a picture this size."""
    return min(size[0] / (box[1][0] - box[0][0]), size[1] / (box[1][1] - box[0][1]))


def least_size(whole: Box, part: Box, size: tuple[float, float]) -> tuple[int, int]:
    """The smallest picture of ``whole`` in which ``part`` is as sharp as on a picture ``size`` big of its own."""
    each = density(part, size)
    return tuple(math.ceil(round((whole[1][i] - whole[0][i]) * each, 6)) for i in (0, 1))


def place(whole: Box, part: Box, size: tuple[float, float]) -> tuple[int, int, int, int]:
    """Where ``part`` lies in the picture of ``whole`` fitted to ``size`` and centred: left, top, width, height."""
    each = density(whole, size)
    left = (size[0] - (whole[1][0] - whole[0][0]) * each) / 2 + (part[0][0] - whole[0][0]) * each
    top = (size[1] - (whole[1][1] - whole[0][1]) * each) / 2 + (whole[1][1] - part[1][1]) * each
    return (
        round(left), round(top),
        round((part[1][0] - part[0][0]) * each), round((part[1][1] - part[0][1]) * each),
    )
