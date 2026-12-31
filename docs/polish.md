# Polish

Small things to settle in phase 7 (its gate wants every box ticked). The story pass adds its Minor findings here.

## Labels cut short by their field (D4: no abbreviations, engine first)

- [x] Equipment slot labels: Weapon, Shield and Trinket, drawn condensed (tools/condense.py, docs/re/engine.md).
- [x] Stat labels: Magic Attack, Magic Defense. The shop's compare panel (tables:0535B7 0535C8) is too narrow even condensed and keeps "Magic Atk"/"Magic Def" (docs/long-text.tsv, owner question).
- [x] Menu tabs and headings: Arrow of Light, Team Skill, Set Orders, Register Orders.
- [x] Image button (tables:0533C6): keeps "Image"; "Switch Image" runs under the next button's icon (docs/long-text.tsv, owner question).
- [x] Item name (tables:04F077): "Camilla-sama's Autograph".
- [x] EBOOT labels in 3-byte slots: moved and their references patched.
- [x] EBOOT short labels: Team Skill, Leader Skill, Call Allies, Unsolved, Not Learned.

## Strings the code copies at a fixed length

- [x] Each inline copy now copies to the string's NUL (tools/engine.py COPIES), including the paths that jump into another string's copy (quest states, Leader Skill).

## To see in the game

- [x] sol03:0B08A0 stray % ("%%P0"): not drawn (tools/debug/show.py).
- [x] eboot:088F3610 stray % ("%v%"): not drawn, the box reads "The system data is corrupt.".
- [x] Field buttons (1636_0): Talk and Examine seen in the village, the circle icon clear of the labels. 1648_0 messages: the original sheet's rows are on the 14-pixel pitch the redraw uses.
- [x] tex01.pak.gz grown by the uncompressed textures: loads (the field buttons above come from it).

## Story pass, Minor findings

- [x] sol00:02D5D2 - rejected: the Japanese says アルフレッドさん, so "Alfred-san" stays.
- [x] sol00:02DBDE - rejected: same.
- [x] sol00:05435C - one highlighted span: "A leader carries a heavy duty! If the leader dies in battle, the adventure is over!" (the control codes must match the source).
- [x] sol00:05C6C1 - "The client, a temple guard, is waiting outside the guild in Liuresia."
- [x] sol00:0039CB - "talk to the moon priest" (both findings).
- [x] sol00:003A89 - already "with the hero".
- [x] sol00:003E2E - already names her as fire priestess.
- [x] sol00:086994 - kept "Thanks a lot."; the Japanese names nobody.
- [x] sol00:03D081 - rejected: the Japanese plate changes too (子供, not 少年).
- [x] sol00:0BE6BB - already "I wanna know everything!".
- [x] sol04:09B7E8 - "%PN09-sama, I fell..".
- [x] sol02:0B85D0 - "We must go after Folia!".
- [x] sol02:0B866A - the same.
- [x] sol04:0ADF54 - "Nice, %PN05-chan!".
- [x] sol04:0AE34C - "Yes! %PN06-chan's...".
- [x] sol04:0BC36D - the blood is named as their food.
- [x] sol05:0B3221 - reworded, opening with its choice's words.
- [x] sol05:0B6C8E - "my junior partner".
- [x] sol04:0C4EC8 - reworded as a greeting.
- [x] sol05:0D5BAA - already conversational.
- [x] sol03:0986CD - "Stay still and we'd never have met!".
- [x] sol03:0A749E - "the World Tree fruit".
- [x] sol05:0CD325 - six times.
- [x] `eboot:088F63E4` `eboot:088F63EC` `eboot:088F65E4` `eboot:088F65F0` - already Cat-Loving and Dog-Loving.
- [x] `eboot:089401A4` - already "Wind Priest's Double".
- [x] `eboot:08943784` - "Never relax!" (16 cells; the full wording is in docs/long-text.tsv).
- [x] `tables:04639B` - "Legend knight's sacred relic".
- [x] `tables:09000D` - "For an old friend's daughter...".
- [x] `plate:世界樹の実…` - "World Tree fruit...".
- [x] niko:000932 niko:000C54 - rejected: the Japanese rows hold a literal <リーダー名> placeholder; the per-name files already say the name.
- [x] niko:00BFFF - "live on forever".

## Phase 7 rechecks, Minor findings

- [x] 05435C 06A28C 0B85D0 0B866A 0BC36D 0C4EC8 09B7E8: applied, reworded where the suggestion was too long.
- [x] Youthful nicknames, the bestiary run-on, "Never grow lax!", "Need %s more" and "Set Orders": applied.
- [x] `niko:006552` "Not good enough!" and `eboot:088F6578` "*Cat-Eyed": applied.
- [x] `eboot:08941A64`, `eboot:08941820` / `0894182C` share storage with a suffix: `insert.py` moves a parent that outgrows its
  part and leaves the suffix in its own slot (`tools/audit.py` checks the references). Phase 8 sees the four labels in game.
- [x] `tables:04F077` - verified in game (`stress_inventory`): "Camilla-sama's Autograph" fits condensed cleanly before the quantity and keeps `-sama` per D1.
- [x] Phase 9 ch32 recheck build checks (`eboot:08941A64`/`08941A6C`, `08944520`/`08944530`, `08941820`/`08941824`, `0894182C`/`08941830`): already verified by `tools/insert.py` suffix relocation + `tools/audit.py` + `tools/phase7.py` `romdiff.py --writes` (0 problems).
