# Story recheck brief - Narisokonai Eiyuutan

A story reviewer read this chapter and the script was corrected. You check the corrections, in the light of the first report. Read-only:
no edits, no git, no subagents. Return the report as your final message.

## Input (in your dispatch)
- The earlier Critical and Important findings.
- Limits: lines whose suggested wording is too long for the original field. The full wording is on record in `docs/long-text.tsv` for the
  engine work of the next phase, so the present line only has to be the best that fits. Judge it as that; report it only if you can
  give a better one within the limit (count the characters).
- Every line of the chapter that changed since, with two lines around it: `>> id | speaker | JP` / `now: EN` / `was: EN`. Lines without
  `was:` are context and unchanged.
  `=  id` is a line the script repeats from another place. `## SCENE`, `-- event N (after "option" in M)` and `-- when: ...` say what leads
  to the lines below them; lines under other options or conditions are alternatives. The lines before `-- event` are the options of a choice
  (25 cells each); the first line after it is the spoken line, which has three rows and opens with the option's words.
- `docs/synopsis.md` (plot, reveals), `docs/style-reference.md` (voices), `glossary.md` (binding terms).

## Judge
- Is each finding dealt with? A line may be fixed with other words than those proposed. A finding about a wrong speaker is dealt with when the
  label now names the right one; the name plate itself belongs to the original game.
- Battle comment speakers (niko files) are settled (`tools/voices.py`): the event whose lines are emoticons in katakana is
  Schneider, the one with the childish `～` `♪` drawl is Roll (%PN07), including her lines without a `～`. An earlier finding
  that swaps those two with each other or with Panini is dealt with; a label alone is a finding only if the Japanese of
  that very line contradicts it.
- Does a changed line break anything: meaning against the JP, the speaker's voice, the opening shared with its choice, the lines beside it?
- Leave alone what you would only word differently, and all lines that did not change.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (a finding still open, or a changed line that is wrong or out of voice)
#### Minor
Each on one line: `id - JP gist - problem - suggested EN` (the complete message, one paragraph, no start or end codes, inner codes copied, ASCII plus ♪ ☆ ★ → ％).
Write "None." under an empty heading.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
