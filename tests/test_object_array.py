"""object_array hands AutoCAD a flat array, even of objects that are collections.

A block definition (AcadBlock) is a COM collection: it has Count and Item, so
pywin32's CDispatch wrapper looks like a Python sequence. Given one block, or
blocks that hold the same number of objects, pywin32 took the array for a
nested one and AutoCAD answered "Incorrect SafeArray dimension"
(autocad_import_from_drawing kind=blocks, 2026-11-08). The raw IDispatch is
never a sequence, so the array stays flat.
"""

from __future__ import annotations

import sys

import pytest

from autocad_mcp.core.variants import object_array


class _Raw:
    """Stands in for a raw PyIDispatch: not a sequence."""


class _Collection:
    """Stands in for pywin32's CDispatch round a COM collection (a block)."""

    def __init__(self, count: int) -> None:
        self._oleobj_ = _Raw()
        self._count = count

    def __len__(self) -> int:
        return self._count

    def __getitem__(self, index: int) -> object:
        if index >= self._count:
            raise IndexError(index)
        return object()


def test_a_collection_goes_as_its_raw_object() -> None:
    block = _Collection(3)
    assert object_array([block]).value == (block._oleobj_,)


def test_several_collections_and_plain_objects_stay_in_order() -> None:
    first, second = _Collection(2), _Collection(2)
    plain = object()
    assert object_array([first, plain, second]).value == (first._oleobj_, plain, second._oleobj_)


@pytest.mark.skipif(sys.platform != "win32", reason="needs pywin32 and Windows' Scripting runtime")
@pytest.mark.parametrize("counts", [(3,), (3, 3), (0,)])
def test_collections_cross_com_as_a_flat_array(counts: tuple[int, ...]) -> None:
    """The real thing: collections through pywin32 into a COM call and back, one level deep."""
    import win32com.client

    def collection(count: int) -> object:
        made = win32com.client.Dispatch("Scripting.Dictionary")
        for i in range(count):
            made.Add(f"k{i}", i)
        return made

    holder = win32com.client.Dispatch("Scripting.Dictionary")
    holder.Add("array", object_array([collection(n) for n in counts]))
    back = holder.Item("array")
    assert len(back) == len(counts)
    assert all(type(item).__name__ == "CDispatch" for item in back)
