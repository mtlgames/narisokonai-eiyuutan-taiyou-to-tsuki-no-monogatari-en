# Debug tool: warps, scene library, string viewer

All verified by `tools/debug/regen.py` (cold boot, proof per scene) unless marked.

## Commands
- Any event: `python -X utf8 tools/debug/warp.py sol02 500 --pages 12` (shots in `work/qa/warp`).
- Every scene: `python -X utf8 tools/debug/regen.py` (phase 2's check; proof shots in `work/states/*.png`).
  A new screen or a bug report's place = a new row in `tools/debug/scenes.tsv`.
- Any line in the game's own box: `python -X utf8 tools/debug/show.py sol01:0x31260 --iso build/narisokonai_en.iso`
  (`--file IDS.txt`, `--text "..."`); `OUT/shown.tsv` maps each shot to its id.
- Which events use an opcode: `python -X utf8 tools/debug/cover.py 818a`; which handler it runs:
  `python -X utf8 tools/opcodes.py 818a`. Disassembly: `tools/mips.py`.

## How the warp works
`0x08A3EEF0` holds the script buffer (a whole `.scr` file, 0xEB000 bytes), `0x097DC8F8` the start of its event data and
`0x097D941C` the interpreter's position from there. At a dialogue box (after a new game), `warp.py` writes the target
file over the buffer and sets both words; the next instruction read is the event's first. Game state (party, flags,
map) is that of a fresh game, so an event that expects a map draws on black, and one gated on flags may end at once.

## Menus and proofs
Field menu: triangle; 道具 (アイテム, 装備品, 貴重品), 魔法, 戦術, スキル, ステータス, ブック (メモ, クエスト, 年表), システム
(ロード, オプション, タイトル; no save there). Square: message log. A menu or movie scene is proven by the address of the
function that draws it, caught with a breakpoint while the route plays (stable across translation; an EBOOT patch that
moves code would not be: re-run the check). Found by breaking on every function per screen.

## Screen kinds behind opcodes
`0x818A` movie (`u8 id`, `u8`): 0 title, 1 dragon, 2 movie_01, 3 end_roll, 4 fin, 5 tensei, 6 tako, 7 op_m, 8 op_w.
`0x8092` gives an item (`u16` id, `u8`): the stress-inventory route for phase 8. `0x8081` makes the next line the
speaker's name; `0x81A2` waits for a button.

## No save editor, no save states
- The headless PPSSPP fails to load states of this game, so every scene is a cold boot (10-40 s).
- Saves are system save data (encrypted by the firmware call) and every screen is reachable without one; state for
  stress tests is set by injecting instructions (`Game.inject`) instead of editing saves.
