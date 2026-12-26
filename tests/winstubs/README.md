# Stand-ins for pywin32 (not used on Windows)

For developers who run Heron's tests on Linux, for example in a cloud session. On a Windows PC you can ignore this folder.

**Why it is here.** Heron's server talks to Windows through the package pywin32, which installs only on Windows. Without it, the
offline tests could not even start on Linux
([#102](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/102), [D-72](../../docs/DECISIONS.md)).

**When it is used.** Only when pywin32 is missing. `tests/conftest.py` and `tools/check_structure.py` put this folder on the import
path only if `pythoncom` cannot be found. On Windows, and in the Windows CI, it is never used.

**What the stand-ins do.** Just enough for the code to import and for faked COM objects to work: `com_error`, the `VT_*` numbers, a
`VARIANT` that keeps its type and value, `pywintypes.error`. They talk to nothing.

| File | Stands in for |
|---|---|
| `pythoncom.py`, `pywintypes.py` | The COM basics: errors, number types, variants |
| `win32api.py`, `win32con.py`, `win32event.py`, `win32file.py`, `win32gui.py`, `win32pipe.py`, `win32process.py` | The other pywin32 modules of the same name |
| `win32com/` | `win32com.client` |
| `_any.py` | A helper: a name that a stand-in does not define answers 0 or does nothing |
| `_ctypes_names.py`, `sitecustomize.py` | The Windows names of Python's own `ctypes`, so the code imports; also in a child process a test starts |

A test that really needs Windows (named pipes, the COM message filter on a real thread, Windows paths) is marked to skip off
Windows, with the reason. Windows CI runs every test.

**See also:** [tests](../README.md)
