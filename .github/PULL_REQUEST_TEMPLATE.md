## What this changes

<!-- One or two sentences, in plain words. -->

## Checked

- [ ] `ruff check .` passes
- [ ] `pytest -m "not live"` passes, and the other gates in [CONTRIBUTING](../CONTRIBUTING.md) (structure, secrets, the plug-in's tests when `autocad/` changed)
- [ ] Live, with AutoCAD open (name the AutoCAD version): `pytest -m live` / `tools/smoke_test.py`
- [ ] A drawing change was checked from a PNG or PDF plot
- [ ] Docs updated: tools reference, folder README, CHANGELOG, DECISIONS if a choice was made
