# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check: not started (phases 0 to 6 passed; phase 6 again on 2026-12-31 after its review: story read
  in play order, 32 of 32 chapters ok). Every line is in English, reviewed and read
  through as a story; textures, save icons and movies are redrawn. `python -X utf8 tools/phase6.py` re-checks all of it (~30 s; needs the
  local `work/` and `gfx/out/`). The English text and graphics haven't been looked at in the game yet.
- **Done:** repo wired; recon (`tools/recon_check.py`, `docs/re/`); debug tool (`docs/re/debug.md`): warp to any event
  (`tools/debug/warp.py`), 48 scenes regenerated with proofs (`tools/debug/regen.py`), string viewer (`tools/debug/show.py`).
  Identity build, extraction (41,225 rows) and marker build passed (`tools/identity.py`, `tools/extract.py check`,
  `tools/marker.py`).
- **Text:** 41,225 rows join into 24,016 units (`tools/units.py`: a message is translated whole, the tool wraps it into the game's
  rows). Batches b001-b122 in `work/tl/` are merged into `script/`. Fix a line with an id<TAB>English file and
  `tools/batches.py fix FILE --since none`; then `tools/echo.py` (a spoken line opens with its choice's words).
- **Reviews (agent: D13):** `tools/review.py`: batch reports in `work/review/`, waived findings with reasons in
  `docs/review-waived.tsv`. Story pass in `work/qa/story/`: 32 chapters in play order, made by `tools/chapters.py` from
  `docs/story/order.tsv` (scenes) and `tbl/flow.tsv` (which event leads where, and when a line shows; made by `tools/flow.py`). After any
  script edit run `tools/chapters.py`, `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`, then
  `tools/review.py recheck CHAPTER` for each stale chapter. `work/qa/story/old/` keeps the first pass, which read the files in storage order.
- **Graphics:** textures and save icons by `tools/gfx.py`, movies by `tools/movies.py` (a full encode takes about 15 minutes; the output
  in `gfx/out/` is not in git). `tools/build.py` doesn't read either yet.
- **Next:** phase 7. Put `gfx.files()` and `movies.files()` into the build; widen fields and move EBOOT strings for the full wordings in
  `docs/long-text.tsv` (D4, D11); patch the fixed-length string copies and settle every box in `docs/polish.md`.
- **Watch for:** EBOOT suffixes share storage. Check the item dictionary against its 16-bit index. The firmware preview uses a synthetic
  slot. Test actual saves, variable expansions, populated magic and skill lists, and all graphics in the English build.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Nice to have: the readings marked "?" in `gfx/credits.tsv` (52 rows, mostly staff names) are
  guesses. No person has listened to `v7_tako.pmf`: its three subtitles rest on speech recognition and a model that takes sound
  (`docs/re/graphics.md`, Voices); "Huh?" at 11.7 s is a child off screen, which one is not certain.
