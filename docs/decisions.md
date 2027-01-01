# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1 to D9 are the owner's standing answers for every project, given with the run's instructions on 2026-12-29.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-29 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). |
| D2 | 2026-12-29 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-29 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-29 | Abbreviations | engine work first (default), abbreviate | The skill's default: full names and terms, engine work before shortening. |
| D5 | 2026-12-29 | Graphics text left in Japanese | none (default), list | None: translate titles, menus, banners and cards. The Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-29 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint. |
| D7 | 2026-12-29 | Saves, memory cards or savestates the user has | - | None: build the debug tool as usual. |
| D8 | 2026-12-29 | Review agent for independent reviews | claude, codex, opencode, antigravity | Replaced by D13. codex, through the skill's `review_agent.py` (the harness's setting). |
| D10 | 2026-12-29 | Debug tool without a save editor (controller's call, per D6) | save editor + edited saves; RAM injection | Injection: every screen is reached from a cold boot by rewriting the script interpreter's buffer, saves are encrypted system save data, and stress inventories come from injected item instructions. The phase 2 `--sav-cases` clause has no saves to check. |
| D9 | 2026-12-29 | Publishing | - | Commit and push to main each phase; never run `gh release create` or change the repo's visibility. The run ends at a built and verified release zip. |
| D11 | 2026-12-29 | Texts whose full wording is longer than their field (controller's call, per D4 and D6) | shorten for good; hold phase 6 for engine work | Short wording for now, the full one listed in `docs/long-text.tsv` (162 rows on 2026-12-31; `tools/longtext.py check` keeps it current) and `docs/polish.md`: phase 7 widens fields and moves strings, then sets the full wording. What is still short after that goes to the owner before release. |
| D12 | 2026-12-29 | Schneider's comments (controller's call, per D6) | normal speech; keep the emoticons | Kept: the silent swordsman thinks in emoticons, as in the Japanese, with all-lowercase text. |
| D13 | 2026-12-31 | Review agent for independent reviews | - | `antigravity:gemini-4-neon-high`, through the skill's `review_agent.py` (the harness's setting; `AGENT` in `tools/review.py`). |
| D14 | 2026-12-31 | How the story pass reads the script (controller's call, per D6, after the phase 6 review) | parts of a file by length; play order | Play order: `docs/story/order.tsv` lists the scenes, `tools/chapters.py` follows the events from there and labels what leads to each and which lines are alternatives. |
| D15 | 2026-12-31 | A line wider than its box (controller's call, per D4 and D11) | abbreviate; widen each window; condense the letters | Condense: the engine draws that line at 21..30/32 of its width (`docs/re/engine.md`). Dialogue, choices and names are never condensed. What still doesn't fit even condensed goes to the owner (`docs/long-text.tsv`). |
| D16 | 2026-12-31 | Review agent for independent reviews (the harness's setting) | - | Replaces D13: `claude:claude-sonnet-5-6`, through the skill's `review_agent.py` (`AGENT` in `tools/review.py`). |
| D17 | 2026-12-31 | `patchaudit.py` `--max-carry` above default 16 MB (controller's call, per D3, D5, D6) | leave movies Japanese; raise `MAX_CARRY_MB` to 36 | Raise `MAX_CARRY_MB` to 36 in `tools/release.py`: `patchaudit.py` finds 0.0 MB verbatim original data and 34.0 MB carried across the 5 in-place GOP-edited English movies (`end_roll.pmf` 17.2 MB per D3, 3 opening narration movies 7.9 MB per D5, `v7_tako.pmf` subtitles 1.1 MB), re-signed `~PSP` `EBOOT.BIN` (1.3 MB), and translated scripts/textures (~6.5 MB). |
| D18 | 2027-01-01 | Publishing v1.0 | keep the repo private | The user asked to publish v1.0 and chose to make the repo public. Replaces D9 for this release; later releases and visibility changes still need the user. |
