# Story reviewer brief - Narisokonai Eiyuutan

You read one chapter of a JP->English fan translation straight through, the way a player meets it, judging what per-batch review
(single lines, +-2 context) can't see. Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file: `>> id | speaker | JP` / `EN` in script order. Read ALL of it before judging, in passes, until its last line `## END - N entries`; state N.
  The script holds the same scene once per hero and an NPC's lines once per story stage, so neighbouring rows are often alternatives, not a conversation.
- `docs/synopsis.md` (plot, reveals), `docs/style-reference.md` (voices), `glossary.md` (rulings at the top), `docs/story/` notes for the file.

## Judge, across the whole chapter
- Continuity: setups, callbacks and references back are kept; who knows what stays coherent; no later reveal given away; quiz and puzzle wording matches.
- Voice: each character sounds like the same person all chapter and matches the style reference. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline and its wording.
- Accuracy only where a line breaks one of the above.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each on one line: `id - JP gist - problem - suggested EN` (the complete message, one paragraph, no start or end codes, inner codes copied, ASCII plus ♪ ☆ ★ → ％).
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
