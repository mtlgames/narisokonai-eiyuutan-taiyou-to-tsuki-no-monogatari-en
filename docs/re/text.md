# Text: encoding, scripts, tables

Verified unless marked **guess**. Addresses are RAM addresses in the decrypted EBOOT (`pyeboot.decrypt`; one LOAD
segment, vaddr 0x08804018 at file offset 0x1018, so file offset = address - 0x08803000; not relocatable).

## Encoding

Shift-JIS (cp932) with 1-byte ASCII and half-width kana (the engine's character length rule, 0x08816358).
Keep the Irem PGF font and the game's spacing. A 46-character ASCII ruler fills a dialogue line at 8 px per
character. The smaller menus advance by 7 px. No replacement font or variable-width patch is needed.
The punctuation test uses fullwidth versions of % * \ ^ ~ to get past the script parser.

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
  and nickname prefixes. The token patterns are based on observed syntax. Some expansion widths are estimates.

## Event scripts: `sol00.scr`..`sol05.scr`, `niko.scr`, `niko0000.scr`..`niko0049.scr`

Uncompressed. `u24 count`, `count` x `u24 offset` (from the end of the offset table), then the events (reader
0x0882402C). Several ids may share one offset. An event is a stream of little-endian u16:

- `0xFEFE`, text, `0xFEFE`: one line of a box (or one choice). Nothing inside is read as an opcode.
- `0x8080`..`0x81B5`: an opcode. Its argument size in bytes comes from a 310-entry s16 table that the game reads from
  `sol00.bin` offset 336903 into 0x0982534C (checked against a RAM dump). Size -2 (opcodes 0x80A1-0x80A3): u16 values
  up to the next opcode. `0x8149`/`0x814A` open and close a block, `0x814D` splits it; the skipper (0x08824120) walks
  them structurally. Separately, 0x8135 and 0x813A carry a forward u24 at opcode +3, and 0x8136 at +4.
  The offset is relative to the first byte of the u24. Targets can cross event boundaries. Rebuild the targets
  from the original token positions after resizing all events. Fixing only the index sent the marker game
  down the wrong branch after hero select. Compare dispatches with python -X utf8 tools/debug/dispatch.py ISO.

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
(`tools/textfields.py` SECTIONS). The insertion writer in `tools/insert.py` relocates the 16 section links
and 250 nested links following one-byte IDs in six sections. Follow the chain to find the opcode table.
`tools/sol.py` is the phase 3 identity writer and does not relocate these links.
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

The engine adds the ellipsis at 0x088F7220 to some choice previews even with short labels.
In sol04 event 2029 the first three options gain the marker 1B and the fourth stays plain.
Rulers of 16, 20 and 22 letters show the same suffix. A 26-letter label plus the suffix reaches
the trim and 27 letters trigger truncation. Allow 25. The comparison and append at 0x08837C64
use two bytes plus NUL. Write ... in English for this ID and the encoder emits the CP932 glyph.

## Additional coverage audit

`python -X utf8 tools/text_audit.py --assets` searches before masking any ranges. Four consecutive kana
or any of 213 distinct nonblank names and places gave no extra hits in the scripts or sol00.bin.
The twelve EBOOT hits are overlapping byte patterns in 16-bit tables near 0x08925C20, 0x08925DB0 and
0x089485A0. A separate sweep of 2,064 unpacked graphics and data blocks found 625 runs of five or more
kana, all in GIM/GMO data, and one name inside a model source path (`basha09.pak.gz` entry 0, byte 136526).
These scans cannot establish what draws at runtime. Continue to check graphics, strings assembled by
code and hidden pointers in the translated build.

## Insertion limits

- The game allocates the buffers at startup. Increase both the aligned heap allocations and the read
  limits at 0x08807584. The table goes from 0x91000 to 0x9A000 bytes and the event buffer from 0xEB000
  to 0x140000. Marker sol05.scr occupies 1,031,470 bytes, exceeding the old limit. Niko uses its own
  0x40000-byte allocation. A separate 16-bit item index limits the whole dictionary to under 64 KiB.
- Leave room for NUL in the fixed records. Names allow 25 bytes, items and their help 59 each, messages
  69 and quest fields 63. The scrolling comment copier at 0x0889DC7C works in pairs. Pad odd text with
  a space and keep the encoded line including the prefix within 78 bytes for the 80-byte staging area.
- The Latin OSK accepts ten characters. Both UTF-16 buffers use 11 units in the spare tails of two
  1024-byte error buffers. Keep the CP932 result within 12 bytes. The tour accepts [4E]Danish and
  shows the result on the shop card.
- The writer divides pooled EBOOT strings at their live suffix addresses. Translate both together.
  The prefix at 0x08941820 has just three bytes before the suffix and NUL. Where natural English needs
  more space, trace and move the affected references before accepting the translation.

## Measuring a build

Run `python -X utf8 tools/marker.py` to make build/markers.iso and the per-group base-36 ID key in
`work/qa/marker/index.tsv`. Very short slots show only the last digits. Of 41,225 entries, 40,759
get markers. The rest are 266 blanks, 170 control-only entries, 19 data entries and 11 numeric glyphs.
Rows following opcode 0x8081 are indexed in `tbl/speakers.txt` (refresh with --index).
The normal build takes only English from script/ and retains the original bytes for untouched rows.

Run `python -X utf8 tools/jp_scan.py build/markers.iso` to repeat the post-build jp_left scan.
All 57 scripts scanned clean. Eight EBOOT hits span little-endian table entries. The sol00.bin hit
falls inside the repeating byte tuples of the record originally at 256229. The scan exempts those
offsets only while the surrounding bytes match the verified disc. Check UTF-8 fields separately.

The check cold-boots to the selected NewGame item and runs the measurement routes in tools/debug/measure.py.
It reuses shots only when the disc, routes and shot hashes match. Use --tour for fresh captures.
The routes use debugger writes for populated quest flags, a timeline record, a travel target, the monster
help selector and the comment queue. The firmware preview uses synthetic details in a disposable slot
copied from a fresh system save. It checks the layout only. Verify real save and load in playtests.

`docs/boxes.tsv` gives pixel spans, screenshots and limits in ASCII advances. For px entries the
project lint converts the span to half cells, expands controls and checks each view. The firmware font
is proportional. Treat its limits and generic %s expansions as estimates to verify during English QA.
Some marker labels deliberately overrun to expose the boundary. The width gate reads the catalogue
export, including the English present, separately from those stress strings.

## Free space

The ISO may grow (`iso9660.patch` moves a file that no longer fits). In the EBOOT, strings are patched inside their
slots or repointed to a new area added to the segment; all pointers are absolute (no relocation records).

## Speakers and message units (phase 6)

`tools/voices.py` walks each original script as one stream (blocks 0x8149/0x814A balance only over the whole file) and writes
`tbl/voices.tsv` (row id, speaker). Opcodes it follows: 0x8125 portrait [id, kind]: kind 1 = NPC table (`id + 0x100`), else a hero;
0x80F8 hero portrait; 0x80F2 case / 0x80F3 else on the current leader; 0x80A1/0x80A7 calls; 0x8081 name plate. A label stays until
the next portrait or plate, so lines after a plate can still be wrong: docs/story/*.md lists the known ones.

`tools/units.py` joins the rows of one box into a message (24,016 units for 41,225 rows); batches, checks and reviews work on
units. Prefix codes (`%S.. *1 %r #6633CC,1,2, %L..`) and the end code (`\E \K`) are stripped and put back. English is wrapped to
3 rows of 46; rows beyond the original's count sit in the last row's `en` after a newline, and `tools/scr.py` turns
each into an FEFE row. Tested in game (warp, 2026-12-29): one row grown to three, a row with only `\E`, a blank row, a colour span
over two rows (closed and reopened, since the colour resets per row), %PN names, and the symbols listed in `batches.SYMBOLS`.
