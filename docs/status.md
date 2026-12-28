# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract next (phases 0 to 3 done, 2026-12-29).
- **Done:** repo wired; recon (`tools/recon_check.py`, `docs/re/`); debug tool (`docs/re/debug.md`): warp to any event
  (`tools/debug/warp.py`), 48 scenes regenerated with proofs (`tools/debug/regen.py`), string viewer
  (`tools/debug/show.py`), opcode handler map (`tools/opcodes.py`, `tools/debug/cover.py`). Identity build
  (`python -X utf8 tools/identity.py`, also in `tools/check.py`) repacked all 7,015 files byte-for-byte and
  verified the re-signed EBOOT's ELF separately. Cold boot reached the title menu.
- **Next:** phase 4. Extract the 57 scripts, `sol00.bin` tables and EBOOT strings. Prove byte-exact text
  decode/encode and full range coverage. Start from `docs/re/text.md`, `tools/scr.py` and `tools/sol.py`.
  Only the initial 224 names and opcode-size table are parsed in `sol00.bin` so far. Check the remaining
  records against the loader. Set the phase 4 check to the roundtrip and coverage test.
- **Watch for:** script buffers nearly full (phase 5 must move them), `phead.pak` duplicates pak headers, about 33,000
  unique lines (485,000 characters) to translate in phase 6. Cast names on the disc are foods (Danish, Cornet, Peter,
  Pudding, Bread, Savarin, Muffin, Roll, Croque, Panini): settle spellings in `glossary.md` before batches.
  ASCII draws in the dialogue box already (half width); the box types text out, so wait before a shot.
- **Scene list gaps to grow:** book memo and quest entries, magic and skill lists with entries (empty in a new game;
  fill them by injecting items, instruction `0x8092`), save screen (no save in the field menu).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
