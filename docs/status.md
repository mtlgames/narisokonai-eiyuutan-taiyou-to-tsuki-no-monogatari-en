# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release: not started (phases 0 to 8 passed). `python -X utf8 tools/phase8.py` re-checks all emulator QA gates
  (~20 s; checks tests/lint/boxes, `jp_scan.py`, smoke, 30-sheet visual-QA gate, 32-chapter story-pass gate, `inkbox_check.py`,
  and `textcover.py`). `python -X utf8 tools/phase7.py` rebuilds and re-checks the disc/EBOOT diff (~35 s).
- **Phase 8 QA (passed):**
  - 30-scene cold-boot EN & JP reference tour (`tools/tour.py`, `work/qa/tour/` vs `work/qa/tour_jp/`), covering title/boot,
    hero select & Latin OSK, install & No Memory Stick check, real in-game save & cold-boot load, all 3 save icons, field
    buttons (`1636_0`), core menus, stress inventory/magic/quests/timeline (long months `Twin Leaves`, `Red Leaves`, `Sprout`),
    shop & bestiary, world map & events, battle commands (`Fight/Defend/Arts/Team Skill`), battle log (`readied Team Skill!`,
    damage/fall), battle comments, random battle, `"*"` condensed nicknames, stress names, `--zoom 2` dialogue crops across
    `sol00`–`sol05` + widest lines, all 5 edited movies (`v7_op_m`, `v7_op_w`, `v7_title`, `v7_tako`, `end_roll` incl. `~ Cast ~`,
    plus unedited movies), and zoomed `1636_0`/`1647_0`/`1648_0` textures + save icons.
  - Visual QA verdicts (`vqa.py` with `claude:claude-sonnet-5-6`, `docs/visual-qa-brief.md`): 30/30 `ok`, 0 issues, 0 stale,
    0 unticked polish items. OCR backstop (`ocr_jp.py`): 0 unexplained Japanese frames across all tour shots.
  - Centred boxes (`tools/inkbox_check.py`): 9/9 system prompts, Yes/No blocks, travel strip, header bar, and OSK prompt pass.
  - Text coverage (`tools/cover_sweep.py` + `textcover.py`): 22,308/40,962 strings verified directly in PPSSPP (206 from
    `0x0881E660` tour draw logs + 22,102 stepped through the real dialogue engine), 18,654 waived with per-group reasons in
    `docs/text_unshown.tsv`, 0 failing.
  - **Phase 8 fixes landed:** separated nicknames from NPC names with a space (`tools/engine.py` `nickname_space`), uncondensed
    full-width `Team Skill` in the battle-log copy stub (`0x088B0EC0`), tightened `inventory` limit to 19 in `docs/boxes.tsv` so
    20-char key items stay clear of `99`, added `Defense` (`tables:0533E9`) to `compare` in `tools/windows.py` to fix
    `Defense15` overlap on the shop compare panel, shifted Status equipped-item names right by 1 space (`tables:053468`..`053481`)
    to fix `TrinketNone`, settled 4 chapter-32 Minor polish items and shortened 2 over-17-cell name plates (`The fruit's down!`,
    `World Tree fruit`), and re-verified chapter 32 (`32/32` story chapters `ok`).
- **Done:** repo wired; recon (`tools/recon_check.py`, `docs/re/`); debug tool (`docs/re/debug.md`, 48 scenes); identity build;
  extraction (41,225 rows); marker build; translation & 32-chapter play-order story pass; EBOOT engine patches, redrawn
  textures/icons/movies, and Phase 7 build verification; Phase 8 full emulator QA, visual-QA verdicts, inkbox, and text coverage.
- **Next:** phase 9: agent playtests across chapters on the release candidate (`docs/bugs.md`), 4 committed project-page
  screenshots in `docs/screenshots/`, fill README base/patched hashes & placeholders, wire `tools/release.py` (from
  `$SKILL/assets/release.py`) and run `python -X utf8 tools/release.py --version 1.0` to build and verify the xdelta3 release zip
  (never run `gh release create` or change repo visibility).
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking.
  - Still shortened, even condensed: 27 rows in `docs/long-text.tsv` (save titles, a few battle lines and Spirit comments, the
    shop compare panel's "Magic Atk"/"Magic Def", the "Image" button). Fine as they are, or worth more engine work?
  - The readings marked "?" in `gfx/credits.tsv` (52 rows, mostly staff names) are guesses.
  - No person has listened to `v7_tako.pmf`: its three subtitles rest on speech recognition and a model that takes sound
    (`docs/re/graphics.md`, Voices); "Huh?" at 11.7 s is a child off screen, which one is not certain.
