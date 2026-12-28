# Translator brief - Narisokonai Eiyuutan: Taiyou to Tsuki no Monogatari (PSP, 2008)

You translate part of the Japanese script into English for a fan patch: a light fantasy RPG full of jokes, with ten heroes who each
say the same scene in their own voice. Work only on the batches named in your dispatch, one at a time in the order given, each to a
passing check before the next. Do all translation yourself, by reading and writing; no subagents, no machine translation, no script that
writes prose. Read files over ~4 KB in parts (Read with offset/limit, or `sed -n`); a whole read of a big file comes back cut.
Don't edit anything under `tools/`, `script/`, `docs/` or `glossary.md`, and don't commit.

## Read first
1. `docs/style-reference.md`: voices and example pairs. Match them.
2. `docs/synopsis.md`: plot, who is who, and the reveals you must not give away.
3. `glossary.md` down to the generated item table (rulings, names, places, terms: binding), then `build/terms_<batch>.txt` for each batch.
4. For script batches (events, `dlg@...`): the parts of `docs/story/<file>.md` named in your dispatch: scenes, jokes, **wrong speaker labels**.
   Where notes and glossary differ in spelling, the glossary wins.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`
- form is `dlg@<event>`, `choice@<event>`, `plate` (a name plate over the box), or a table's name (`help`, `message`, `battle_comment`...).
- One row is one whole message. ` / ` in the Japanese marks its line breaks: ignore them, translate the message as one utterance.
- limit `3x46` = 3 rows of 46 characters: about 120 characters of English. `25` = one row of 25. The tool wraps your text itself.
- The speaker column is worked out from portraits and can be wrong (see the story notes). `Danish/Bread` = the line is shown for whichever of them
  applies, so word it for all of them. `narration` can be an NPC. Go by the voice in the Japanese.
- A choice at the end of a batch may have its spoken line at the start of the next batch file (and the other way round): look there and word both alike.
- Neighbouring rows of the same event are often the same line for ten heroes: give each its own voice, same content.

## Output: `work/tl/<batch>.out.tsv`, written with your Write tool (no heredoc, no script)
`id<TAB>English`, every input id once, same order, one line each.
- The message as one paragraph on one line. Write ` / ` only where a break must fall (lists, signs, verse). No `\n`.
- Leave out codes at the very start (`%S..`, `*1`, `%r`, `#6633CC,1,2,`, `%L...`) and at the very end (`\E`, `\K`): the tool puts them back.
  Codes inside the text must all be copied: `%PN00`-`%PN12` (names), `%P1` / `%P0`... (colour on and off, around the same word), `%NT..`, `%d`, `%s`, `%K`...
- ASCII only, straight quotes, `...`, `--`; also allowed ♪ ☆ ★ → ← ↑ ↓ and ％. Never `~`, `*`, `\`, `^` or a plain `%` as text. For 〜 stretch the word ("Sooo") or use a dash.

## Validate
`python -X utf8 tools/batches.py check <batch> </dev/null` from the repo root; fix every reported id until it prints OK. Test one line with
`python -X utf8 tools/batches.py fit "text" --id <id> </dev/null`. Correct lines with the Edit tool (`sed -i` is blocked). A `glossary:` complaint: use the term, or if the Japanese only looks like the term, reword so
both hold; if that would be wrong English, report it as UNSURE.

## Style
- Faithful: keep the information and the order of ideas, adapt idiom, add nothing, skip nothing. Jokes and puns must land in English; no translator notes.
- Keep the speaker audible: Japanese register (じゃ, ぜ, わよ, っス, です) becomes English diction. A line any hero could have said is a mistake.
- Choices (25 characters) are the hero's own words and mostly the opening of the line spoken next (often in the next event): word both alike. Never abbreviate. A choice must
  say what the player is about to do or claim ("Fight the Dark Demon King", not "The Dark Demon King!"). It may shorten a glossary term the spoken line has
  in full ("The fruit can wait").
- A name variable can hold any name: no a/an before it, no plural, no "he/she" for %PN10 (either leader), %PN12, or an unknown culprit. The leader can be a
  man or a woman even when the Japanese says 兄ちゃん: pick words that suit both, unless the scene is for one hero only.
- `%PN10さん` -> `%PN10-san`; 様 -> -sama, くん -> -kun, ちゃん -> -chan, 殿 -> -dono on names. Titles: see the glossary's style rules.
- Original typos (docs/story lists some): translate what was meant. Repeated Japanese lines get the same English.
- Puzzle and quiz text (directions, colours, passwords, quantities) must be exact and use the same words everywhere.
- Full terms, no abbreviations. If a line can't fit without losing meaning, cut filler, never facts; if it still won't, keep the meaning and report `LONG:`.

## Report (reply with only this)
Files and entry counts, one line; then lines `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`. Nothing else.
