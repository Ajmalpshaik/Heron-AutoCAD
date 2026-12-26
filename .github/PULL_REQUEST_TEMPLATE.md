## What this changes

<!-- One or two sentences, in plain words: what does somebody who uses Heron get? Name the issue it closes. -->

## Checked

<!-- Tick only what you really ran. The commands: https://github.com/Ajmalpshaik/Heron-AutoCAD/blob/main/CONTRIBUTING.md#the-gates -->

- [ ] `ruff check .` passes
- [ ] `pytest -m "not live"` passes
- [ ] `tools/check_structure.py` and `tools/check_secrets.py` say OK
- [ ] `dotnet test autocad/Heron.AutoCAD.Bridge.Tests` passes (when `autocad/` changed)
- [ ] Live, with AutoCAD open: `pytest -m live` or `tools/smoke_test.py`. AutoCAD version:
- [ ] A change to what is drawn was looked at in a PNG or a PDF
- [ ] Documents updated: tools reference, folder README, CHANGELOG, NEEDS-CHECKING rows, DECISIONS if a choice was made

## Not run

<!-- What only AutoCAD can prove and nobody has run yet. Write "nothing" if nothing. -->
