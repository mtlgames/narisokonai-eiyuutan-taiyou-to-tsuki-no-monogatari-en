# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release: complete (phases 0 to 9 passed; v1.0 published on GitHub 2027-01-01). `python -X utf8 tools/release.py --version 1.0 --force` re-runs the full release chain (~1m40s: build,
  tests/lint/boxes, smoke, `jp_scan.py`, 30-sheet visual-QA & 32-chapter story-pass gates, 4 page screenshots,
  `textcover.py`, `docs/polish.md` & `docs/bugs.md`, README placeholders, `tools/debug_off.py`, xdelta3 patch, clean
  re-apply byte-exact comparison, `patchaudit.py`, and zip).
- **Phase 9 Release (passed):**
  - **Release artifact:** `release/Narisokonai_Eiyuutan_EN_v1.0.zip` (`Narisokonai_Eiyuutan_EN_v1.0.xdelta` + `README.md`),
    xdelta3 patch `28.6 MB`, re-applied to a clean dump and verified byte-identical to `build/narisokonai_en.iso`
    (`718,430,208` bytes, CRC32 `FDF8A9AD`, SHA-1 `693ab9fa01e1271e1ba544b318496b62944c477e`).
  - **Patch audit (`patchaudit.py`):** 0.0 MB verbatim original data, signed `~PSP` `EBOOT.BIN`, 34.0 MB carried
    (within `MAX_CARRY_MB = 36` per D17: 17.2 MB `end_roll.pmf` English credits, 7.9 MB 3 opening narration movies,
    1.1 MB `v7_tako.pmf` subtitles, 1.3 MB re-signed `EBOOT.BIN`, ~6.5 MB scripts/textures).
  - **Agent playtests (`tools/playtest.py`, `docs/playtester-brief.md`, `docs/bugs.md`):** 7 turn-by-turn sessions
    covering every chapter (`ch1_danish` cold boot + OSK + all field menus + battle, `ch1_cornet` cold boot + Dahliadil,
    `ch2_fire` `sol01`, `ch3_water` `sol02`, `ch4_wind` `sol03`, `ch5_valda` `sol04`, `ch6_blessings` `sol05` + final
    boss + ending/credits). Fixed all 3 real playtest bugs and waived 2 non-bugs in `docs/bugs.md`:
    - Choice preview double ellipsis (`... …`) fixed at `0x08837CA8` (`tools/engine.py` `choice_ellipsis`: match ASCII
      `..` `0x2E2E` instead of Shift-JIS `…`).
    - Tactics > Formation overlap fixed (`tables:0532CD`/`0532D7` `Front Row`/`Back Row` -> `Front`/`Back`), verified
      clear of portrait icon and highlight in-game.
    - Single-line `Obtained the World Tree fruit.` (`sol00:09D9B3`/`09D9B8`), verified centered on one line in-game.
  - **Post-fix verification:** `tools/phase7.py` passed, Chapter 32 story recheck (`claude:claude-sonnet-5-6`) passed,
    full 30-scene cold-boot tour re-run on build `16304684` (`30/30 ok`, `qa_gate.py scope` = `0 scenes to re-tour`,
    `vqa.py --passes 2` on changed sheets, `inkbox_check.py` `9/9 ok`), and 4 project-page screenshots committed in
    `docs/screenshots/` (`01-title.png`, `02-dialogue.png`, `03-play.png`, `04-menu.png`).
  - **READMEs:** filled `README.md` (repo) and `docs/release/README.md` (zip template) with translation status table,
    exact base/patched hashes, PPSSPP-only testing & cold-boot notes, known issues, font credits, and AI disclosure.
- **Done:** phases 0–9 all passed (`docs/status.json`).
- **2027-01-01, v1.0 rebuilt and published (D18):** the first v1.0 zip (build `16304684`, never published) had movies that
  PPSSPP cut short; see the top of `docs/bugs.md`. The published build is `693ab9fa`. Only the 5 movies differ between the
  two, so the tour was waived (`work/qa/manifest.tsv.waive`) and the movies were played to their end in the PPSSPP app.
- **Next:** player reports (GitHub issues); optional hardware check on PSP/Vita (Adrenaline).
- **Open bugs:** none (`docs/bugs.md` and `docs/polish.md` fully ticked).
- **Waiting on the user:** nothing blocking.
  - `MAX_CARRY_MB` raised from 16 to 36 in `tools/release.py` (D17) for the 34.0 MB of legitimate translation content
    (0.0 MB verbatim original; 26.2 MB is the 5 in-place GOP-edited English movies per D3/D5).
  - Still shortened, even condensed: 27 rows in `docs/long-text.tsv` (save titles, a few battle lines and Spirit comments,
    the shop compare panel's "Magic Atk"/"Magic Def", the "Image" button). Fine as they are, or worth more engine work?
  - The readings marked "?" in `gfx/credits.tsv` (52 rows, mostly staff names) are guesses.
  - No person has listened to `v7_tako.pmf`: its three subtitles rest on speech recognition and a model that takes sound
    (`docs/re/graphics.md`, Voices); "Huh?" at 11.7 s is a child off screen, which one is not certain.
  - Tested in PPSSPP only; please boot the patched ISO (`build/narisokonai_en.iso`) on real PSP or Vita (Adrenaline)
    hardware if available.
