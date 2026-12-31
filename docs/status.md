# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator: not started (phases 0 to 7 passed). `python -X utf8 tools/phase7.py` re-checks the build
  (~40 s; needs the local `work/` and `gfx/out/`), `tools/phase6.py` the text.
- **Phase 7 review:** its Critical and Important findings are fixed (nickname marker after "*", two unhooked copies, scale
  leaks, Japanese left in moved slots, box gate, strict lint, dropped blanks). Phase 7 now also runs `tools/audit.py`
  (hooks and references), `romdiff.py --writes` on the built EBOOT and `tools/jp_scan.py`. Left as Minor: stale rows in
  `docs/term-waived.tsv` and `docs/review-waived.tsv`, `engine.find_refs` scanning `addiu` only (the audit covers it).
  The second review's one finding (stat names narrowing the "%s rose by %d" sentences) is fixed: every condensed line
  now ends at full width, whatever its group (`tools/condense.py`).
- **To see in phase 8 too:** a "*" nickname before a name, "No Memory Stick" at save, a timeline date in a long month,
  "readied Team Skill!" in the battle log, the four Magic Attack/Attack/Defense labels, a "Magic Attack rose by" line in
  battle or at level up.
- **Done:** repo wired; recon (`tools/recon_check.py`, `docs/re/`); debug tool (`docs/re/debug.md`): warp to any event
  (`tools/debug/warp.py`), 48 scenes regenerated with proofs (`tools/debug/regen.py`), string viewer (`tools/debug/show.py`).
  Identity build, extraction (41,225 rows), marker build, translation and the build with text, graphics and movies.
- **Engine (phase 7):** condensed text for lines wider than their box, full copies of strings the code copied at a fixed
  length, moved strings (`docs/re/engine.md`, `tools/engine.py`, `tbl/reloc.tsv`). Seen in the game: menus, shop, status,
  options, battle commands, book, quests, timeline, field buttons.
- **Text:** 41,225 rows join into 24,016 units (`tools/units.py`). Fix a line with an id<TAB>English file and
  `tools/batches.py fix FILE --since none`; then `tools/echo.py` (a spoken line opens with its choice's words).
- **Reviews (agent: D13):** `tools/review.py`: batch reports in `work/review/`, waived findings in `docs/review-waived.tsv`.
  Story pass in `work/qa/story/`: 32 chapters in play order. After any script edit run `tools/chapters.py`,
  `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`, then `tools/review.py recheck CHAPTER`
  for each stale chapter.
- **Graphics:** textures and save icons by `tools/gfx.py`, movies by `tools/movies.py` (a full encode takes about 15 minutes;
  the output in `gfx/out/` is not in git). `tools/build.py` puts both in the ISO.
- **Next:** phase 8: routes through every scene kind with contact sheets and read-only visual-QA verdicts, stress saves
  (populated magic and skill lists, long names), an actual save and load, text coverage, agent playtests.
- **To see in phase 8:** "Leader Skill" in the battle menu (needs a leader with one), the quest states in the guild list,
  moved strings on bestiary, save and install screens, month names other than the first.
- **Watch for:** EBOOT suffixes share storage. Check the item dictionary against its 16-bit index. The firmware preview uses a
  synthetic slot.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking.
  - Still shortened, even condensed: 27 rows in `docs/long-text.tsv` (save titles, a few battle lines and Spirit comments, the
    shop compare panel's "Magic Atk"/"Magic Def", the "Image" button). Fine as they are, or worth more engine work?
  - The readings marked "?" in `gfx/credits.tsv` (52 rows, mostly staff names) are guesses.
  - No person has listened to `v7_tako.pmf`: its three subtitles rest on speech recognition and a model that takes sound
    (`docs/re/graphics.md`, Voices); "Huh?" at 11.7 s is a child off screen, which one is not certain.
