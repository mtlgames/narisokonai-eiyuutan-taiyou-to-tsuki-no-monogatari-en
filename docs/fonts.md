# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

These are used only to draw pictures (the build adds no font). The game's own font is on the disc: `irem_font.pgf`.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/FiraSansCondensed-Medium.ttf` | Fira Sans 4.203, Mozilla Foundation and Telefonica, Google Fonts | SIL OFL 1.1 (`fonts/FiraSans-OFL.txt`) | Yes, as rendered pixels | System messages (textures 1647_0, 1648_0; `tools/gfx.py`) | None, only rendered |
| `fonts/MPLUSRounded1c-Black.ttf` | github.com/google/fonts `ofl/mplusrounded1c`; licence text from github.com/coz-m/MPLUS_FONTS | SIL OFL 1.1 (`fonts/MPLUSRounded1c-OFL.txt`) | Yes, as rendered pixels | Save-data icon subtitles (`tools/gfx.py`) | None, only rendered |
| 7 px letters in `tools/gfx.py` (`GLYPHS`) | Drawn for this project | Project's own | Yes | Field action buttons (texture 1636_0) | - |
| `fonts/FiraSansCondensed-MediumItalic.ttf` | Fira Sans 4.203, github.com/google/fonts `ofl/firasanscondensed` | SIL OFL 1.1 (`fonts/FiraSans-OFL.txt`) | Yes, as rendered pixels | "Cast" and the staff roll of `end_roll.pmf` (`tools/movie_credits.py`; its cast cards use FiraSansCondensed-Medium above) | None, only rendered |
| `fonts/Nunito-wght.ttf` | Nunito 3.602, github.com/google/fonts `ofl/nunito` | SIL OFL 1.1 (`fonts/Nunito-OFL.txt`) | Yes, as rendered pixels | Narration of `v7_op_m`, `v7_op_w` and `v7_title.pmf` (`tools/movie_narration.py`, weight 800, drawn 80% wide), subtitles of `v7_tako.pmf` (`tools/movie_subtitles.py`, weight 800, 90% wide) | None, only rendered |
