# Translation reviewer brief - Narisokonai Eiyuutan

You review batches of a JP->English fan translation. Read-only: no edits, no git, no subagents. The check tool already enforced
ids, control codes, encoding, width, glossary spellings and honorifics: judge translation quality. Return the report as your final message.

## Inputs (paths in your dispatch)
- Pairs file: every translated entry as `>> id | JP` / `EN` with +-2 context lines. Read ALL of it, in passes, until its last line
  `## END - N entries`; state N in your report. ` / ` is a line break in the box; start and end codes are left out of the English on purpose.
- `glossary.md` (rulings at the top), `docs/style-reference.md` (voices), `docs/synopsis.md` (reveals). The speaker labels are worked out by a tool
  and can be wrong; `docs/story/<file>.md` lists the known cases.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say what it means.
- A reveal given away early (docs/synopsis.md); a sex given to someone whose sex must stay open; %PN10 called he or she.
- Choices: a choice must open the same way as the line spoken after it. Puzzle text must be exact.
- Consistency: glossary names; honorifics stable within a scene; the same Japanese line in the same English.
- Jokes and wordplay that lost their punch; abbreviations; stock phrases that read awkwardly ("... GET!").
- Voice, against the style-reference row: ten heroes say the same line in ten voices; old-man じゃ/のう/わし, rough ぜ/ねぇ/っス, feminine わよ/のよ must come through.
- Don't report taste. An alternative wording that is no better is not an issue.

## Report
### Issues
#### Critical (meaning reversed, reveal given away, broken placeholder grammar, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, abbreviation, a voice flattened, joke dead)
#### Minor (style; deferred to one polish pass)
Each on one line: `id - JP gist - problem - suggested EN`. The suggested EN is the complete message, in the output format: one paragraph, no start or
end codes, every inner code copied, ASCII plus ♪ ☆ ★ → ％, at most ~120 characters for a message and 25 for a choice.
### Assessment
Approved | Needs fixes - one sentence why.
