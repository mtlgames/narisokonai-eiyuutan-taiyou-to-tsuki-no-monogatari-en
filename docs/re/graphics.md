# Graphics text survey

Static sweep of every picture on the disc (`tools/survey.py`: 830 unique GIMs, including model textures, plus the
loose BMP/PNG files; 11 movies as one frame every 2 s), read by two review agents on 2026-12-29. A marker-build tour
(phase 5) can still add rows. `hya*.dat` are location thumbnails with no text; the EBOOT holds no pictures.

**Action** follows D3 (credits in English) and D5 (translate everything; keep the Japanese logo only if the game has
no official English version, and none was found).

## Textures (`key` = `work/gim/<key>.gim`; source = pak entry)

| key | source | text | action |
|---|---|---|---|
| 1636_0 | tex01_000 | field action buttons: はなす, しらべる, おりる, のぼる, はしご | done: `tools/gfx.py`, `gfx/textures.tsv` |
| 1647_0 | tex01_011 | system messages: install data, memory stick, suspend, save/load interrupted | done: `tools/gfx.py`, `gfx/textures.tsv` |
| 1648_0 | tex01_012 | system messages: no memory stick, install errors | done: `tools/gfx.py`, `gfx/textures.tsv` |
| 027_0 | tex01_005, batef2_001 | title logo (なりそこない英雄譚, 太陽と月の物語) | keep (logo, D5) |
| 1646_0 | tex01_010 | title logo in pieces | keep (logo, D5) |
| 1666_0, 1667_0 | tex02_015, tex02_016 | title screen halves, logo | keep (logo, D5) |

Already English, checked and left alone: 029_0 (damage popups), 1649_0 (HP/MP/Lv HUD), 1652_0 (copyright),
1658_0 (LIFE/GOAL/START), 1661_0-1662_0 (irem logo), 1664_0 (timer), 1665_0 (title menu).

## Disc art

| file | text | action |
|---|---|---|
| `ICON0.PNG`, `PIC1.PNG`, `umd/pic1.png` | logo | keep (logo, D5) |
| `umd/icon_game.png` | logo + ゲームデータ | done: `tools/gfx.py` |
| `umd/icon_inst.png` | logo + インストールデータ | done: `tools/gfx.py` |
| `umd/icon_sys.png` | logo + システムデータ | done: `tools/gfx.py` |

## Movies (`umd/*.pmf`)

| file | text | action |
|---|---|---|
| `v7_op_m`, `v7_op_w`, `v7_title` | scrolling opening narration burned in, 世界樹に支えられた世界“クラウグラウン”... then the logo | English narration (re-encode the video); check by ear whether it is also voiced |
| `end_roll` | cast cards and staff roll, about 280 s | English credits (D3) |
| `fin`, `movie_01`, `v7_dragon`, `v7_tako`, `v7_tensei`, `ICON1` | no Japanese on the sampled frames | none; check voices for subtitles |

## Not Japanese (decorative pseudo-script, left alone)

World map 1637_0/1638_0 place marks; posters and signs in model textures 841_0, 874_0, 1052_0, 1055_0, 1076_0, 1095_0.
None reads as kana or kanji at 3x.
