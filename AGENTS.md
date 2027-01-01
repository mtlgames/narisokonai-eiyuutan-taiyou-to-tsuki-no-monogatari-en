# Narisokonai Eiyuutan: Taiyou to Tsuki no Monogatari (PSP) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `~/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game/SKILL.md`). `python tools/skill.py` prints its folder; `python tools/skill.py X.py ...` runs one of its scripts. Read SKILL.md before ROM, text or QA work.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`  -> build/narisokonai_en.iso (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Extract:  `python -X utf8 tools/extract.py check` (original ISO vs script/; `dump` creates missing files only)
- Smoke:    `python -X utf8 tools/smoke.py`  (builds, then `emu.py --smoke` to the title menu with tools/routes/boot.txt; `--no-build` skips the build)
- Emulator: `python -X utf8 tools/skill.py emu.py <iso> --out work/qa/<name> --route-str "700 -;6 circle;200 -" --sheet` (never pipe it: the exit code is the result)
- GUI keys: `python -X utf8 tools/guikeys.py` (proves tools/ppsspp takes keyboard input; takes the foreground for ~3 s)
- Warp:     `python -X utf8 tools/debug/warp.py SCRIPT EVENT`; all scenes `tools/debug/regen.py`; any line `tools/debug/show.py SCRIPT:OFFSET` (docs/re/debug.md). Never ask the user to play to a scene
- Text:     `python -X utf8 tools/phase6.py` (all text, review and graphics gates, ~20 s); fix lines with `tools/batches.py fix FILE --since none` (id<TAB>English), then `tools/echo.py`; story chapters in play order: `tools/chapters.py`, stale ones: `tools/review.py recheck CHAPTER` (steps in docs/status.md)
- Graphics: `python -X utf8 tools/gfx.py check`; movies `tools/movies.py build|check` (output in gfx/out/, not in git), then after any movie change `tools/movieplay.py` (plays them to the end in the PPSSPP app, 90 s to 6 min; the headless build hides cut movies)
- Release:  `python -X utf8 tools/release.py` (phase 9; patch + verify; never publish without the user)
- Clean:    `python -X utf8 tools/skill.py clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Fresh clone: `git config core.hooksPath tools/hooks`, then `python tools/skill.py fetch_emu.py ppsspp` and `... ppsspp-headless`

## Paths
- Original ISO: `rom/Narisokonai Eiyuutan - Taiyou to Tsuki no Monogatari.iso` (gitignored; ULJS00177 v1.03; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulator: PPSSPP v2.0.2 in `tools/ppsspp/` for playing (https://github.com/hrydgard/ppsspp/releases/download/v2.0.2/PPSSPP-v2.0.2-Windows-x64.zip; default keys: X = Circle, Z = Cross, Space = Start); QA runs use the shared PPSSPPHeadless fork qa-4. No Lua on PSP: `scene_states.py` and Lua probes don't apply, script it through the skill's `psp.py`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Keep commands quick: run independent slow jobs side by side; a check script should finish in about a minute.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
