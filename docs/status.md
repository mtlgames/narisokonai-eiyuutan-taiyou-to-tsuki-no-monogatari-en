# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build next (phases 0 to 4 done, 2026-12-29).
- **Done:** repo wired; recon (`tools/recon_check.py`, `docs/re/`); debug tool (`docs/re/debug.md`): warp to any event
  (`tools/debug/warp.py`), 48 scenes regenerated with proofs (`tools/debug/regen.py`), string viewer
  (`tools/debug/show.py`), opcode handler map (`tools/opcodes.py`, `tools/debug/cover.py`). Identity build
  (`python -X utf8 tools/identity.py`, also in `tools/check.py`) repacked all 7,015 files byte-for-byte and
  verified the re-signed EBOOT's ELF separately. Cold boot reached the title menu. Phase 4 extracted 41,225 JSON
  rows. `python -X utf8 tools/extract.py check` passed, as did the loader comparison and `tools/check.py`.
- **Next:** phase 5. Read `docs/re/text.md`, `tools/textfields.py`, `tools/extract.py` and the skill's marker and
  PSP notes. Wire the insertion path, relocate buffers, build and boot markers, verify text vs data, measure every
  box with proof shots, adapt the width lint and pass the boxes.py gate before translation.
- **Watch for:** absolute section links in sol00.bin, fixed RAM strides, EBOOT suffix sharing and inline copies,
  script buffers nearly full, `phead.pak` duplicates pak headers. Cast names on the disc are foods (Danish, Cornet, Peter,
  Pudding, Bread, Savarin, Muffin, Roll, Croque, Panini): settle spellings in `glossary.md` before batches.
  ASCII draws in the dialogue box already (half width); the box types text out, so wait before a shot.
- **Scene list gaps to grow:** book memo and quest entries, magic and skill lists with entries (empty in a new game;
  fill them by injecting items, instruction `0x8092`), save screen (no save in the field menu).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
