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
| `v7_op_m`, `v7_op_w`, `v7_title` | scrolling opening narration burned in, 世界樹に支えられた世界“クラウグラウン”... then the logo | done: `tools/movies.py`, `gfx/movies.tsv`; logo kept (D5) |
| `end_roll` | cast cards and staff roll, about 280 s | done: `tools/movies.py`, `gfx/credits.tsv` (D3; `?` in its last column marks a guessed reading of a name) |
| `v7_tako` | no Japanese on the sampled frames, **but voiced** and without subtitles in the original | done: `tools/movies.py`, `gfx/subtitles.tsv`: three English subtitles (below) |
| `fin`, `movie_01`, `v7_dragon`, `v7_tensei`, `ICON1` | no Japanese on the sampled frames | none: no speech found (below) |

Voices (speech recognition and spectrograms of every movie's sound on 2026-12-29; `tools/pmf_audio.py` writes a movie's sound as
a WAV). On 2026-12-31 a model that takes sound (`antigravity:gemini-4-neon-high`) listened to `v7_tako` twice, the second time also to
slowed-down cuts, and the frames were looked at beside it. No person has listened to any of them:

| file | speech | subtitles |
|---|---|---|
| `v7_op_m`, `v7_op_w`, `v7_title` | a narrator reads the five lines, 10.8-31 s; the sound is the same in all three | the lines on screen are the subtitles |
| `v7_tako` | 5.2-7.4 s Cornet, 見つけたわよ！　そこの悪ガキ二人！ (as in `sol00:0AFB3F`, "Found you, you two brats!"); 8.0-10.1 s the children, a scream and 見つかった！ (close to `sol00:0AFAFB`, "Waaah! They found us...!"); 11.7-12.2 s ありゃ？, puzzled and rising (both listens and two recognisers): the voice of one of the children, off screen, which of the two is not certain; the picture shows Cornet with her mouth shut, tilting her head, the tentacle behind her | these three lines, `gfx/subtitles.tsv`; "Huh?" stays until 13.0 s to be readable |
| `v7_tako`, no words | 14.7-15.0 s perhaps a faint ん？ (one listen of two; Cornet has turned to look at the sea); 16.1 and 25.1 s no voice, an impact and its roar; 31.4-31.8 s a strained wordless cry, about くっ, as Cornet lands on her head in front of the children | none: no words |
| `end_roll` | the ending theme is sung, about 18-246 s | the original shows no lyrics; none needed |
| `movie_01`, `v7_dragon`, `v7_tensei` | none found (music and effects) | none |
| `fin` | silent | none |
| `ICON1` | has no sound track | none |

## Not Japanese (decorative pseudo-script, left alone)

World map 1637_0/1638_0 place marks; posters and signs in model textures 841_0, 874_0, 1052_0, 1055_0, 1076_0, 1095_0.
None reads as kana or kanji at 3x.
