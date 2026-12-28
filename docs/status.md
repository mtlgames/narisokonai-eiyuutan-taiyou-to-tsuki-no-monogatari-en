# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build not started (phases 0 to 2 done, 2026-12-29).
- **Done:** repo wired; recon (`tools/recon_check.py`, `docs/re/`); debug tool (`docs/re/debug.md`): warp to any event
  (`tools/debug/warp.py`), 48 scenes regenerated with proofs (`tools/debug/regen.py`), string viewer
  (`tools/debug/show.py`), opcode handler map (`tools/opcodes.py`, `tools/debug/cover.py`).
- **Next:** phase 3, identity build: unpack and repack every container the patch will touch (ISO, `.pak.gz` with
  `phead.pak`, `.scr`, `sol00.bin`, EBOOT decrypt and re-sign) with no edits, byte-identical where the format allows,
  as a test. Set the phase's `check` to that test.
- **Watch for:** script buffers nearly full (phase 5 must move them), `phead.pak` duplicates pak headers, about 33,000
  unique lines (485,000 characters) to translate in phase 6. Cast names on the disc are foods (Danish, Cornet, Peter,
  Pudding, Bread, Savarin, Muffin, Roll, Croque, Panini): settle spellings in `glossary.md` before batches.
  ASCII draws in the dialogue box already (half width); the box types text out, so wait before a shot.
- **Scene list gaps to grow:** book memo and quest entries, magic and skill lists with entries (empty in a new game;
  fill them by injecting items, instruction `0x8092`), save screen (no save in the field menu).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
