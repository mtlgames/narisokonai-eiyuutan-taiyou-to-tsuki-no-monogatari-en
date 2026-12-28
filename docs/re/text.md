# Text: encoding, scripts, tables

Verified unless marked **guess**. Addresses are RAM addresses in the decrypted EBOOT (`pyeboot.decrypt`; one LOAD
segment, vaddr 0x08804018 at file offset 0x1018, so file offset = address - 0x08803000; not relocatable).

## Encoding

Shift-JIS (cp932) with 1-byte ASCII and half-width kana (the engine's character length rule, 0x08816358), so English
needs no new table: insert plain ASCII. **Guess** until the marker build: how wide an ASCII letter is drawn.

## Event scripts: `sol00.scr`..`sol05.scr`, `niko.scr`, `niko0000.scr`..`niko0049.scr`

Uncompressed. `u24 count`, `count` x `u24 offset` (from the end of the offset table), then the events (reader
0x0882402C). Several ids may share one offset. An event is a stream of little-endian u16:

- `0xFEFE`, text, `0xFEFE`: one line of a box (or one choice). Nothing inside is read as an opcode.
- `0x8080`..`0x81B5`: an opcode. Its argument size in bytes comes from a 310-entry s16 table that the game reads from
  `sol00.bin` offset 336903 into 0x0982534C (checked against a RAM dump). Size -2 (opcodes 0x80A1-0x80A3): u16 values
  up to the next opcode. `0x8149`/`0x814A` open and close a block, `0x814D` splits it; the skipper (0x08824120) walks
  them structurally, so **there are no byte offsets inside an event**: changing a line's length only moves later
  events, fixed up in the u24 table.

`tools/scr.py` parses all indexed events of all 57 files (`tools/recon_check.py`). In each of the six `sol`
scripts, 1,511 bytes precede the first indexed event after the offset table. This region has no `FE FE`
line delimiters. Its meaning is unverified. `scr.rebuild` preserves it, serializes every distinct event once
in physical order, then emits offsets in ID order, including aliases (`tools/identity.py`). Interpreter dispatch:
0x0882EBD0 (script base pointer at 0x097DC8F8, position at 0x097D941C).

## Codes inside lines

| code | meaning (from use; **guess** until seen in game) | count |
|---|---|---|
| `\E` / `\K` | end of message, wait / wait and continue | 40,976 / 8,245 |
| `%S` | start of a choice line | 9,216 |
| `%H1`..`%H9` | text colour, `%H9` back to normal | 15,112 |
| `%NT0`, `%N1`.. | a name (speaker or party member) | 12,456 |
| `%P0`, `%P1`, `%PN10`, `%P11000` | pause or parameter; not yet read in the code | 10,323 |
| `%G`, `%r`, `%C`, `%L...` | item name, record entry, others | under 500 each |

## Volume

222,468 lines, 32,894 unique, 484,618 characters of unique text. `sol00`-`sol05` share much of it (new lines per
file: 12,719 / 1,999 / 2,412 / 3,787 / 4,367 / 5,162); the `niko` files add 2,448 lines of their own.

## `sol00.bin` (names, items, skills, help text, tables)

One stream read in order by the loader 0x0883A1D0-0x0883DB3C (201 calls of the byte reader 0x0883A0D4), so strings
can change length if their length bytes follow. Strings are `u8 length` + Shift-JIS: a scan finds about 1,900
(1,795 unique). The first block has a u24 byte length including the length word (2,644), u16 count (224),
then that many length-prefixed names. `tools/sol.py` rebuilds this block and the opcode-size table at
the original offset 336903 and preserves intervening and trailing bytes. The remaining record layout
is phase 4 work. The argument table offset applies only to the original file once names change length.

## EBOOT strings

About 1,000 NUL-terminated Shift-JIS strings (menus, battle messages, prompts, nicknames), most in
0x088F0000-0x08950000, plus 11 UTF-8 strings for the system save dialog at 0x088F476C-0x088F4990. Codes seen: `%v`,
`%x`, `%z`, `%K` (line break), `%s`.

## Fixed limits found so far

- **Script buffers are nearly full.** `sol00.bin` loads into 0x91000 bytes (file: 590,314, 3,606 spare) and
  `solNN.scr` into 0xEB000 (largest: 956,243, 6,317 spare): loader 0x08807584. English is longer, so phase 5 must
  move both buffers to new `.bss` (grow the segment's memsz) and patch their references and size words.
- Names sit in fixed-width RAM records (26-byte stride seen in the interpreter). **Guess**: measure in phase 4-5.
- Font: `irem_font.pgf` through `libfont.prx`.

## Free space

The ISO may grow (`iso9660.patch` moves a file that no longer fits). In the EBOOT, strings are patched inside their
slots or repointed to a new area added to the segment; all pointers are absolute (no relocation records).
