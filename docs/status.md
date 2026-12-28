# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translation next (phases 0 to 5 passed, 2026-12-29).
- **Done:** repo wired; recon (`tools/recon_check.py`, `docs/re/`); debug tool (`docs/re/debug.md`): warp to any event
  (`tools/debug/warp.py`), 48 scenes regenerated with proofs (`tools/debug/regen.py`), string viewer
  (`tools/debug/show.py`), opcode handler map (`tools/opcodes.py`, `tools/debug/cover.py`). Identity build
  (`python -X utf8 tools/identity.py`, also in `tools/check.py`) repacked all 7,015 files byte-for-byte and
  verified the re-signed EBOOT's ELF separately. Cold boot reached the title menu. Phase 4 extracted 41,225 JSON
  rows. `python -X utf8 tools/extract.py check` passed, as did the loader comparison and `tools/check.py`.
- **Marker check:** `python -X utf8 tools/marker.py` builds `build/markers.iso` with 40,759 IDs in 60 files,
  scans with jp_left, boots to NewGame, measures 47 display groups and runs boxes.py. The first tour runs
  19 emulator routes. Matching screenshots are cached in `work/qa/marker/` with index.tsv and text.tsv.
  Use --tour to refresh. Keep the stock font. See `docs/re/text.md` and `docs/boxes.tsv` for limits.
  Full tour and repeat check passed, as did `tools/check.py` (17 tests and 41,225 rows).
- **Next:** phase 6. Follow the skill's translation and independent review steps. Read `docs/decisions.md`,
  prepare the synopsis and glossary before batches, and check the longest names in the live UI. The cast
  includes food names (Danish, Cornet, Peter, Pudding, Bread, Savarin, Muffin, Roll, Croque, Panini).
  The normal build already reads en. Run `tools/batches.py fit` with an entry key for its actual limits.
- **Watch for:** EBOOT suffixes share storage. Move references for full terms that need more space under D4.
  Check the whole item dictionary against its 16-bit index as translations land. The firmware preview uses
  a synthetic slot. Test actual saves, variable expansions, populated magic and skill lists, and all graphics
  in the English build. Marker overruns are deliberate stress cases.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
