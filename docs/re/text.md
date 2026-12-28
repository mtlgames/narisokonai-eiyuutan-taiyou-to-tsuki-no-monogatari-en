# Text: encoding, scripts, tables

Verified unless marked **guess**. Addresses are RAM addresses in the decrypted EBOOT (`pyeboot.decrypt`; one LOAD
segment, vaddr 0x08804018 at file offset 0x1018, so file offset = address - 0x08803000; not relocatable).

## Encoding

Shift-JIS (cp932) with 1-byte ASCII and half-width kana (the engine's character length rule, 0x08816358). ASCII
draws in the dialogue viewer. Measure the width of each box during the marker build.

## Extraction and verification

`python -X utf8 tools/extract.py dump` creates missing JSON files only. `check` reads the ISO verified by
`rom.sha1`, reconstructs the catalogue, roundtrips each distinct byte string through `tbl.Table` and compares every
occurrence, including blanks, data and punctuation. Tables come from canonical CP932 codes and the UTF-8 alphabet
of the system fields. Newlines in the save format strings are escaped as `[0A]`. Only those four bytes needed escapes.
The dump has 41,225 rows in 37 files. Files with only repeated text contribute slots to earlier files.

- Script IDs and slots use the script stem and original opening FEFE offset in hex. The event is the first ID for
  the block. Each multi-line message shares a `dup` group. Identical groups share translations only as a whole,
  and niko comments are scoped by event. For an occurrence-specific edit, key the override by physical slot.
- `tables` and `sfo` IDs use the hex file offset of the first character. `eboot` uses the RAM address.
  `bytes` is the storage budget before the terminator or the length-byte limit, whichever applies. A 255 limit
  for names says nothing about the destination buffer. Measure display widths separately. Never change
  `kind: data` entries. Treat blank and control-only rows as structure when marking up the script.
- `tools/batches.py check` checks English present now. Strict `lint` enforces completeness after translation.
  Protect the case of codes, the `#6633CC,1,2,` prefix in battle comments, choice selectors like `%S~01`
  and nickname prefixes. The token patterns are based on observed syntax. Check their semantics in phase 5.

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
0x0882EBD0 (script base pointer at 0x097DC8F8, position at 0x097D941C). An independent delimiter scan
finds exactly two markers per line plus five pairs inside opcode operands (`tools/extract.py` EXTRA).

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

The mode selector is a2 at 0x0883A834. The loader seeks via **absolute** little-endian u24 links
(`tools/textfields.py` SECTIONS). Update every affected link when growing a section. Check nested offsets
before moving map data. `tools/sol.py` is the phase 3 identity writer and does not relocate these links.
`python -X utf8 tools/trace_sol.py --check` (optional Unicorn dependency) executes modes 11, 13 and 14
from the original ELF and compares the calls to byte reader 0x0883A0D4 with the parser. All 2,140 nonempty
fields agree in position and byte count. Seven more length bytes are zero. The parser keeps these slots too.

| Original offsets (decimal, end exclusive) | Layout and evidence |
|---|---|
| 0–2644 | u24 next, u16 count, 224 u8-length names. Mode 13 searches by index. |
| 2644–264731 | Numerical records, asset filenames and map data. Mode 12 reads 147 records of 74 bytes after the second header. |
| 264731–267456 | Mode 11 reads 80 places. Each has a 24-byte NUL-padded name and five u16s after the common u24 link and u16 count. |
| 267456–278417 | Section links and numeric tables. Mode 14 walks variable lists before the item dictionary. |
| 278417–336900 | 596 records, sparse u16 ID, two u8-length strings (name and help), 26 u16 attributes. RAM cache uses 60 bytes per field. Check the 16-bit relative index at 0x099232B8 if the dictionary grows past 64 KiB. |
| 336900–337554 | Zero link, 310 opcode sizes from 336903, ten bytes, count and five four-byte records. |
| 337554–343751 | u16 count, 451 u8-length messages. RAM stride 70. |
| 343751–584281 | Numeric lists, ending with 224 u16s. The mode 14 trace reads continuously through to EOF. |
| 584281–590314 | u8 count, 50 quests. Each has a byte ID, four u8-length strings (title and three details), two words and three bytes. String stride 64, quest stride 320. |

## EBOOT strings

785 entries. `tools/textfields.py` walks 22 NUL-terminated ranges, ten pairs of fixed trait labels, twelve
five-byte month labels and seven shared suffixes. The twelve UTF-8 strings at 0x088F476C–0x088F49EB include the
save preview format. The disc's own PARAM.SFO TITLE is a separate UTF-8 field (update its size including NUL).
Firmware updater metadata is outside the game.

**Relocation hazards.** `parent` marks shared storage. Give each suffix an independent home if needed.
0x088F61B8 is a printf format, 0x089404B8 is the interpreter's literal %K (0x08838A54), 0x08941824/30
are stat labels (pointer table 0x0894B4AC/B4), 0x08941A6C is a shorter XP message (0x0888E964),
0x08943514 is an ellipsis (0x088A6F58) and 0x08944530 is a command warning (0x088A86C0).
Some references are inline fixed-size copies. For example 0x08947180/84 point into the last words of two
install errors, copied in pieces at 0x088BA97C/0x088BAA84. Simply repointing the start will break these.
The `digits` strings go through a pointer array at 0x0894C4E4 and a separate minus sign at 0x0888FBAC.

## Additional coverage audit

`python -X utf8 tools/text_audit.py --assets` searches before masking any ranges. Four consecutive kana
or any of 213 distinct nonblank names and places gave no extra hits in the scripts or sol00.bin.
The twelve EBOOT hits are overlapping byte patterns in 16-bit tables near 0x08925C20, 0x08925DB0 and
0x089485A0. A separate sweep of 2,064 unpacked graphics and data blocks found 625 runs of five or more
kana, all in GIM/GMO data, and one name inside a model source path (`basha09.pak.gz` entry 0, byte 136526).
These scans cannot establish what draws at runtime. Graphics text, strings assembled by code, hidden
pointer forms and actual box widths still need the marker tour.

## Fixed limits found so far

- **Script buffers are nearly full.** `sol00.bin` loads into 0x91000 bytes (file: 590,314, 3,606 spare) and
  `solNN.scr` into 0xEB000 (largest: 956,243, 6,317 spare): loader 0x08807584. English is longer, so phase 5 must
  move both buffers to new `.bss` (grow the segment's memsz) and patch their references and size words.
- Names sit in fixed-width RAM records (26-byte stride seen in the interpreter). **Guess**: measure in phase 4-5.
- Font: `irem_font.pgf` through `libfont.prx`.

## Free space

The ISO may grow (`iso9660.patch` moves a file that no longer fits). In the EBOOT, strings are patched inside their
slots or repointed to a new area added to the segment; all pointers are absolute (no relocation records).
