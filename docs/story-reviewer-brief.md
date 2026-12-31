# Story reviewer brief - Narisokonai Eiyuutan

You read one chapter of a JP->English fan translation straight through, the way a player meets it, judging what per-batch review
(single lines, +-2 context) can't see. Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file, in play order. Read ALL of it before judging, in passes, until its last line `## END - N entries`; state N.
  - `## SCENE`: what happens now. Scenes that are alternatives (version A / B, one route per hero) say so.
  - `-- event 1472 (after "Sure!" in 27, 1471)`: an event, and what leads there: the option the player picked, or the event before.
    Events that follow different options of one choice are alternatives. So are the blocks of one scene per hero (Danish, Cornet,
    Peter ...): only the leader's block is shown.
  - `-- when: Peter leads`, `Pudding in the party`, `flag 33 up to 11` (story stage), `person 5006` (whom you talk to), `otherwise`:
    the lines below are shown only then. Lines under other conditions are alternatives, never an answer to each other.
    Lines of one person under different flags belong to different stages of the story.
  - `>> id | speaker | JP` / `EN`: a line to review.
  - `=  id | speaker | JP` / `EN`: a line the script shows here again (one text for all its places; several speakers may share
    it). Read it as part of the scene. Report it only if its English does not work here.
- `docs/synopsis.md` (plot, reveals), `docs/style-reference.md` (voices), `glossary.md` (rulings at the top), `docs/story/` notes for the file.

## Judge, across the whole chapter
- Continuity: setups, callbacks and references back are kept; who knows what stays coherent; no later reveal given away; quiz and puzzle
  wording matches. Follow each branch: a line must fit what leads to it and what comes after it.
- Voice: each character sounds like the same person all chapter and matches the style reference. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline and its wording.
- Accuracy only where a line breaks one of the above.
- Not a finding: a wording that is as good as yours, the order of scenes and lines, name plates, and texts cut short by a fixed field (their full wording
  is on record for the next phase). `%PN05` and the like are the names of the heroes.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each on one line: `id - JP gist - problem - suggested EN` (the complete message, one paragraph, no start or end codes, inner codes copied, ASCII plus ♪ ☆ ★ → ％).
Write "None." under an empty heading.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
