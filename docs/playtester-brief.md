# Playtester brief - Narisokonai Eiyuutan: Taiyou to Tsuki no Monogatari (PSP)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. Always call `python -X utf8 tools/playtest.py SESSION --stop` when you finish so PPSSPP closes.

## Inputs (in your dispatch)
- Build ISO (`build/narisokonai_en.iso`), a session dir of your own (`work/playtest/<name>`), a `--start` point
  (already booted for you, or start it with `--start`), and a goal.
- Turn budget (default 50 calls). Stop at the goal or the budget, whichever comes first.
- `glossary.md` for binding names and terms; `docs/visual-qa-brief.md` for standing non-bugs (e.g. intentionally kept
  Japanese title logo, condensed long labels, Schneider's lowercase emoticons, honorifics `-san/-sama/-chan/-kun`).

## The loop (using `tools/playtest.py`, since PPSSPP FontLib rejects savestate loads on this game)
```
python -X utf8 tools/playtest.py SESSION circle                                # press Circle, wait 60 frames
python -X utf8 tools/playtest.py SESSION "right*45"                            # hold right 45 frames (walk)
python -X utf8 tools/playtest.py SESSION circle circle circle --gap 150 --every 60  # cutscene pages + contact sheet
python -X utf8 tools/playtest.py SESSION --wait 180                            # just wait 180 frames
python -X utf8 tools/playtest.py SESSION --back 2                              # undo 2 steps (wrong choice, stuck)
python -X utf8 tools/playtest.py SESSION --stop                                # close PPSSPP when done!
```
Each call prints one PNG path (and contact sheet paths first when `--every` is used). Read that PNG with `read_file`,
then decide the next press. Never read a PNG in the same turn as the command that makes it.

## PSP Controls for this game
- **Confirm / Advance dialogue / Talk / Examine**: `circle` (Japanese PSP convention!)
- **Cancel / Back / Close menu**: `cross`
- **Field menu**: `triangle` (Items, Magic, Tactics, Skills, Status, Book [Memo/Quests/Timeline], System [Load/Options/Title])
- **Message backlog**: `square`
- **Move / Select**: `up`, `down`, `left`, `right` (or analog `aup`, `adown`, `aleft`, `aright`)
- **Skip FMV / Confirm OSK name entry**: `start`
- **Switch pages / tabs**: `ltrigger`, `rtrigger`
- **Typed text**: if a box is still filling, call again with `--wait 90` or `circle --wait 120`. In cutscenes, use
  `circle circle circle --gap 160 --every 50` so every page is captured on a contact sheet; read every sheet!
- **Choices**: when a choice menu appears, read all options carefully, pick one, and check that the character's spoken
  reply matches the option you chose.

## Watch for (each shot)
- Japanese left on screen (outside the intentionally kept title logo);
- Garbage or missing glyphs; text clipped by or spilling out of its box; text overlapping icons/numbers/labels;
- Broken line breaks: a word split mid-line, a page ending mid-sentence, an empty box where text belongs;
- English that reads wrong: typos, wrong character/place name (check `glossary.md`), a menu label that lies or doesn't
  match what the option does, a choice whose spoken echo doesn't match the selected choice, broken `%PN` or name tokens
  after name entry;
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Standing non-bugs (do NOT file as issues)
- The Japanese game title logo (`なりそこない英雄譚～太陽と月の物語～`) on the title screen, opening movie end, and save icon.
- Condensed (narrower) lettering on long UI labels, item/quest names, stat labels, month names, and nicknames.
- `Magic Atk` / `Magic Def` in the shop comparison panel and the `Image` button label (tracked in `docs/long-text.tsv`).
- Schneider's comments in all-lowercase with emoticons.
- Japanese honorifics (`-san`, `-sama`, `-chan`, `-kun`) on Western-order names.
- A black background behind a warped event scene (warped events start without the surrounding field map loaded; focus on
  dialogue, choices, speaker plates, names, menus, and flow).

## Report
### Route
What you reached, steps used, last step number.
### Issues
Most severe first, one checklist line each:
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`
Cite the step whose shot shows it (`step 0038-0050` for a range). Severity: `blocker` (freeze, can't progress),
`text` (Japanese, overflow, garbage, wrong name, overlap), `wording` (reads badly, misleading, choice mismatch).
If zero issues were found, write `None.` under `### Issues`.
### Notes
Controls, choices tested, and screens seen.
