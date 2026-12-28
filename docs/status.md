# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon not started (phase 0, setup, done 2026-12-29).
- **Done:** repo wired (hooks, `rom.sha1`, `tools/skill.py`); PPSSPP v2.0.2 in `tools/ppsspp`, keyboard input proven with
  `tools/guikeys.py`; the shared headless fork (qa-4) passes `--selfcheck` on the original; `tools/build.py` writes an
  unmodified copy for now; `tools/smoke.py` cold-boots it to the title menu.
- **Next:** phase 1. Start from `docs/re/disc.md` (file list with guesses): look for earlier patches, decrypt the EBOOT
  (`pyeboot`), open `sol0N.scr`, `niko*.scr` and `data*.bin`, find how the game draws text (`irem_font.pgf`), survey
  every picture and movie with Japanese in it. The phase's `check` is still null: write a `tools/recon_check.py` or a
  test for it.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
