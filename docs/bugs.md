# Playtest bugs

## 2027-01-01 - reported by the user (ROM 16304684, v1.0 patch)

- [x] (fixed in 693ab9fa: `tools/pmf.py` keeps each movie's own sequence header, timing and IDR frames; all five edited movies play to the end in the PPSSPP app, `tools/movieplay.py`) The New Game movie is cut short: PPSSPP 2.0.2 ended it at the first re-encoded GOP (frame 303 of 1308), because x264's sequence header differs from the original's. `v7_tako` was cut the same way; `v7_op_w`, `v7_title` and `end_roll` had the same fault. The headless QA build plays such movies on, so QA missed it

## 2026-12-31 - ch1_danish (ROM fff15d5d09bb, evidence `work/playtest/ch1_danish-bugs`)

- [x] (fixed in 16304684: shortened `tables:0532CD`/`0532D7` to `Front`/`Back`, verified clear of portrait icon and slot highlight in-game) step 0029 - text - Tactics > Formation menu - "Front Row" is overlapped and partially covered by the first party slot's character icon (hiding "ow"), and "Back Row" overlaps the slot highlight - "Front Row" / "Back Row"
- [x] (fixed in 16304684: patched `0x08837CA8` via `tools/engine.py` `choice_ellipsis` to match ASCII `..` `0x2E2E` instead of Shift-JIS `…`, verified zero double ellipsis in-game) step 0012-0013 - text - Dialogue choice box (Lilyavan arrival) - Choice labels truncated right after an ellipsis display double mismatched ellipses (baseline `...`, a space, then a centered `…`) - "On this journey... …", "I'm getting nervous... …", "Excuse me... …"
- [x] (waived: original JP game design — Status displays each hero's unique `%NS6`/`%NS7` trait names such as `Courage`/`Fate` for Danish and `Nerve`/`Luck` for Cornet, while Equipment displays the generic `精神力`/`運` `Spirit`/`Luck`) step 0027 - wording - Inventory > Equipment stat panel - Stat labels say "Spirit" and "Luck", inconsistent with "Courage" and "Fate" on the Player Select (step 0002) and Status (step 0029) screens - "Spirit 9", "Luck 10"

## 2026-12-31 - ch1_cornet (ROM fff15d5d09bb, evidence `work/playtest/ch1_cornet-bugs`)

- [x] (fixed in 16304684: `tools/engine.py` `choice_ellipsis` at `0x08837CA8` suppresses trailing `…` on all choices ending in `...`) step 0010 - text - choice menu (arrival at Lilyavan gate, `0010_s00.png` tile 9 / `_frames/0010/f00540.png`) - double ellipsis (ASCII `...` immediately followed by centered three-dot continuation marker `⋯`, producing six dots in two styles) on 4th choice - "I'm getting nervous...⋯"
- [x] (fixed in 16304684: `tools/engine.py` `choice_ellipsis` at `0x08837CA8` suppresses trailing `…` on all choices ending in `...`) step 0014 - text - choice menu (saying goodbye to Kindly Driver, `0014_s00.png` tile 4 / `_frames/0014/f00360.png`) - double ellipsis (ASCII `...` immediately followed by centered three-dot continuation marker `⋯`, producing six dots in two styles) on 2nd and 3rd choices - "We'll never meet again...⋯", "Sniff... Thank you...⋯"

## 2026-12-31 - ch2_fire (ROM fff15d5d09bb, evidence `work/playtest/ch2_fire-bugs`)

- [x] (waived: warp-only artifact — `warp.py` replaces the RAM script buffer without changing the mounted map's `sol00.scr` ID so `0x80A1` preview/jump resolved `sol00` events; `sol01:542`/`545` verified intact in script bytes, and the trailing `…` on non-ellipsis choices is the engine's own `0x088F7220` continuation marker) step 0004 - wording - sol01:924 Panini letter choice (`0004_s00.png` frames 500–600, `0004_s01.png` frame 650) - dialogue box under speaker plate "This letter is..." displays "Rejected!" while the three choice options are "(This is embarrassing...)", "(Panini wrote this?)...", and "(S-such a moving letter!)..."; selecting option 1 also skips the echo line "(This is embarrassing just to read...)" and jumps straight to Spirit's next line (note: choice options 2 and 3 also display trailing ellipses outside their closing parentheses while option 1 places its ellipsis inside; needs check against original JP to confirm whether "Rejected!" is a bad prompt/buffer string or warp-state artifact) - "This letter is..." / "Rejected!" / "(Panini wrote this?)..."
- [x] (fixed in 16304684: kept `sol00:09D9B3` as leading space and placed `Obtained the %P1World Tree fruit%P0.\E` on `sol00:09D9B8`, verified single centered line in-game) step 0001 - wording - sol01:1277 item obtained box (`ev1277/0001_s01.png` frames 750–800) - unnecessary manual line break splits the compound term "World Tree fruit" across two lines even though the entire 30-character sentence fits comfortably on one line - "Obtained the World\nTree fruit."

## 2026-12-31 - ch3_water (ROM fff15d5d09bb, evidence `work/playtest/ch3_water-bugs`)

- (no issues reported)

## 2026-12-31 - ch4_wind (ROM fff15d5d09bb, evidence `work/playtest/ch4_wind-bugs`)

- (no issues reported)

## 2026-12-31 - ch5_valda (ROM fff15d5d09bb, evidence `work/playtest/ch5_valda-bugs`)

- (no issues reported)

## 2026-12-31 - ch6_blessings (ROM fff15d5d09bb, evidence `work/playtest/ch6_blessings-bugs`)

- (no issues reported)
