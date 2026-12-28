# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool not started (phases 0 and 1 done, 2026-12-29).
- **Done:** repo wired; recon (`tools/recon_check.py`): script format and opcodes (`tools/scr.py`), pak archives
  (`tools/pak.py`), graphics survey (`docs/re/graphics.md`), RAM dumps (`tools/memdump.py`), contact sheets
  (`tools/survey.py`).
- **Next:** phase 2, the debug tool: warp to any event, scene, battle and ending from a cold boot. The script
  interpreter (0x0882EBD0, `docs/re/text.md`) and the `sol%02d` loader (0x08807584) are the way in; no Lua on PSP, so
  use the websocket in the skill's `psp.py` (`tools/memdump.py` shows how) or an EBOOT patch under `tools/debug/`.
  Set the phase's `check` to the `scene_states.py regen` command.
- **Watch for:** script buffers nearly full (phase 5 must move them), `phead.pak` duplicates pak headers, about 33,000
  unique lines (485,000 characters) to translate in phase 6. Cast names on the disc are foods (Danish, Cornet, Peter,
  Pudding, Bread, Savarin, Muffin, Roll, Croque, Panini): settle spellings in `glossary.md` before batches.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
