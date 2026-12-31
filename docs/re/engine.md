# EBOOT patches for English (tools/engine.py, tools/insert.py)

Addresses are load addresses: file offset + 0x08803000. `work/eboot.elf` is the decrypted EBOOT; `tools/mips.py dis` and
`xref` read it. All patch code sits in CAVES: GU/GUM library functions that no jump, branch, data word or lui pair points into.

## Condensed text
A byte 0x10..0x1E in a string is a marker: what follows is drawn at that many 32nds of its width (0x10: normal). It is
neither drawn nor advanced over. `tools/condense.py` adds it per line, only where a line is wider than its box, and never in
dialogue, choices, names or save data. Never below 21/32. A nickname's marker goes after its "*": the game reads byte 0.
A field the game follows with more text ends with 0x10, and so does a slot label before `%iM` draws the item's name.

Two places walk strings and both are patched:
- String drawer 0x08805108 (glyph-cache indices): marker check at 0x08805200, advances at 0x088051BC and 0x0880526C,
  reset at 0x0880527C, glyph width at 0x088050DC (blit 0x0880507C, text scale global 0x08A3EF28).
- Text layout 0x0881E660: it draws menus one character at a time, so the scale has to outlast a drawer call. Entry and exit
  save and restore it (0x0881E718, 0x0881E84C), 0x0881E79C reads the marker, 0x0881E7D4 scales the advance.

## Parser traps
- After `%F1` the parser reads "P.." and "S.." as codes of its own: `insert.encode` puts a 0x10 between them.
- A trailing space in a format string ("%s %02d ") parts it from what follows: the script keeps it, `batches.py lint` asks
  for every leading or trailing blank of the Japanese (waivers: `docs/blank-waived.tsv`).

## Inline string copies (engine.COPIES)
The compiler copied short strings with the Japanese length built in (lwl/lwr/lbu). Each site is replaced by a jump to a
strcpy. Every listed site is hooked, grown or not: some paths jump into another string's copy tail (quest states into
"Cleared", "Leader Skill" into "Call Allies"), which would copy the wrong text. `tails` to check when adding a site: any
jump into the code between a site's string load and the site has to be a hooked site too. The battle-log copy of
"Team Skill" (`0x088B0EC0`) copies an uncondensed copy so it renders at full width in the 58-cell battle log.

`tools/audit.py` follows every reference to a longer string and fails on a read that reaches no hook.

## Moved strings and nickname format
`tbl/reloc.tsv` (`tools/engine.py refs`) lists each string's pointer words and addiu instructions. A string longer than its
slot moves to a cave, or, when a lui/addiu pair reaches it (same high half needed), into the slots of neighbouring strings
that only pointer words reach, which move to caves instead. Month names are read from a pointer table (0x08822FA0..).
`nickname_space` points the two nickname `sprintf` sites (`0x08836064` and `0x08837744`, formerly sharing `%s%s` at
`0x088F67FC`) at `"%s %s"` in a cave so English nicknames have a space before/after the NPC name.

## Not patched
Fields whose full wording still doesn't fit are listed in `docs/long-text.tsv`.
