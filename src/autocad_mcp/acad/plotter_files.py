"""A plotter of Heron's own for one picture: AutoCAD's PNG plotter with one paper size added (#344).

AutoCAD's PNG plotter offers pictures up to about 1600 pixels across, and neither COM nor the .NET API
can add a size: a size lives in the plotter's .pmp file, which its .pc3 file names. So this copies the
modeller's own PNG plotter, under a name of its own, with one size in it. The files are taken away
after the picture; the modeller's own plotter files are only read, never written.

How the two files are built was read from the PNG plotter AutoCAD 2027 installs: a first line of
48 bytes, three numbers (the Adler-32 of the packed text, its length unpacked and packed), then the
text packed with zlib. Anything that does not look like that is refused, and the caller plots as before.
"""

from __future__ import annotations

import binascii
import contextlib
import os
import re
import struct
import time
import uuid
import zlib

HEAD = b"PIAFILEVERSION_2.0,PC3VER1,compress\r\npmzlibcodec"
# Only files with exactly this name are ever taken away.
_OURS = re.compile(r"^Heron preview \d+x\d+ [0-9a-f]{8}\.(pc3|pmp)$")
# A file of ours this old was left by a server that ended in the middle of a picture.
LEFT_BEHIND_SECONDS = 3600


class NotThisKind(ValueError):
    """The plotter's files are not built the way this module knows."""


def unpack(data: bytes) -> str:
    """The text in a .pc3 or .pmp file."""
    if data[:len(HEAD)] != HEAD or len(data) < len(HEAD) + 12:
        raise NotThisKind("not a packed plotter file of the version Heron knows")
    check, plain, packed = struct.unpack("<III", data[len(HEAD):len(HEAD) + 12])
    body = data[len(HEAD) + 12:]
    try:
        text = zlib.decompress(body)
    except zlib.error as exc:
        raise NotThisKind(f"the plotter file does not unpack ({exc})") from exc
    if (check, plain, packed) != (zlib.adler32(body), len(text), len(body)):
        raise NotThisKind("the plotter file's own check numbers do not fit it")
    return text.decode("latin-1")


def pack(text: str) -> bytes:
    """A .pc3 or .pmp file holding this text."""
    plain = text.encode("latin-1")
    body = zlib.compress(plain, 9)
    return HEAD + struct.pack("<III", zlib.adler32(body), len(plain), len(body)) + body


def _number(value: float) -> str:
    """A number as these files keep it: eleven digits, then its eight bytes and a check of them, uuencoded.

    The check is a CRC-16 (polynomial A001, starting at C0C1). Found by trying: it fits each of the 40
    different numbers in the plotter files AutoCAD 2027 installs.
    """
    exact = struct.pack("<d", value)
    check = 0xC0C1
    for byte in exact:
        check ^= byte
        for _ in range(8):
            check = (check >> 1) ^ 0xA001 if check & 1 else check >> 1
    packed = binascii.b2a_uu(exact + struct.pack(">H", check)).decode("ascii")
    return f"{value:#.11g} ({packed[1:15]})"


def _pointing_at(text: str, pmp_path: str) -> str:
    """The file's text with this .pmp as the one its sizes come from."""
    changed, count = re.subn(
        r'(?m)^( user_defined_model_pathname=").*$', lambda found: found.group(1) + pmp_path, text, count=1)
    if count != 1:
        raise NotThisKind("the plotter file does not name a .pmp file")
    return changed


def _size_blocks(width: int, height: int) -> str:
    turned = "Landscape" if width >= height else "Portrait"
    w, h = f"{width}.00", f"{height}.00"
    described = (
        f"UserDefinedRaster {turned} {w}W x {h}H - (0, 0) x ({width - 1}, {height - 1}) ={width * height} Pixels"
    )
    return (
        "  size{\n   0{\n    caps_type=2\n"
        f'    name="UserDefinedRaster ({w} x {h}Pixels)\n'
        f'    localized_name="Heron preview ({w} x {h} Pixels)\n'
        f'    media_description_name="{described}\n'
        f"    media_group=16\n    landscape_mode={'TRUE' if width >= height else 'FALSE'}\n   }}\n  }}\n"
        "  description{\n   0{\n    caps_type=2\n"
        f'    name="{described}\n'
        f"    media_bounds_urx={width}.0\n    media_bounds_ury={height}.0\n"
        "    printable_bounds_llx=0.0\n    printable_bounds_lly=0.0\n"
        f"    printable_bounds_urx={width - 1}.0\n    printable_bounds_ury={height - 1}.0\n"
        f"    printable_area={_number(float((width - 1) * (height - 1)))}\n"
        "    dimensional=FALSE\n   }\n  }\n"
    )


def with_one_size(pmp: str, width: int, height: int) -> str:
    """The .pmp's text with this one size in place of the modeller's added ones."""
    found = re.search(r"(?ms)^udm\{\n.*?^ media\{\n(?P<body>.*?)^ \}\n", pmp)
    if not found:
        raise NotThisKind("the .pmp file has no place for added sizes")
    body = re.sub(r"(?ms)^  (?:size|description)\{\n.*?^  \}\n", "", found.group("body"))
    if "{" in body:
        raise NotThisKind("the .pmp file holds more about its sizes than Heron knows")
    return pmp[:found.start("body")] + body + _size_blocks(width, height) + pmp[found.end("body"):]


class OwnPlotter:
    """The two files of one picture's plotter. ``name`` is what a layout's ConfigName takes."""

    def __init__(self, plotters: str, models: str, source: str, width: int, height: int) -> None:
        """Read the modeller's ``source`` .pc3 and its .pmp, and write the pair beside them."""
        stem = f"Heron preview {width}x{height} {uuid.uuid4().hex[:8]}"
        with open(os.path.join(plotters, source), "rb") as fh:
            pc3 = unpack(fh.read())
        with open(os.path.join(models, os.path.splitext(source)[0] + ".pmp"), "rb") as fh:
            pmp = unpack(fh.read())
        self.name = stem + ".pc3"
        model = os.path.join(models, stem + ".pmp")
        files = {
            model: pack(_pointing_at(with_one_size(pmp, width, height), model)),
            os.path.join(plotters, self.name): pack(_pointing_at(pc3, model)),
        }
        for folder in {plotters, models}:
            _clear_left_behind(folder)
        self._written: list[str] = []
        try:
            for path, data in files.items():
                with open(path, "xb") as fh:
                    self._written.append(path)
                    fh.write(data)
        except OSError:
            self.remove()
            raise

    def remove(self) -> list[str]:
        """Take the files away. What would not go is given back; the next picture's plotter tries it again."""
        self._written = [path for path in self._written if not _removed(path)]
        return list(self._written)


def _removed(path: str) -> bool:
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    except OSError:
        return False
    return True


def _clear_left_behind(folder: str) -> None:
    """Take away files of ours that a server which ended in the middle of a picture left here."""
    with contextlib.suppress(OSError):
        for name in os.listdir(folder):
            path = os.path.join(folder, name)
            if _OURS.match(name) and time.time() - os.path.getmtime(path) > LEFT_BEHIND_SECONDS:
                _removed(path)
