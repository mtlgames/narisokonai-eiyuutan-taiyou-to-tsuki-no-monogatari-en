# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

These are used only to draw pictures (the build adds no font). The game's own font is on the disc: `irem_font.pgf`.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/FiraSansCondensed-Medium.ttf` | Fira Sans 4.203, Mozilla Foundation and Telefonica, Google Fonts | SIL OFL 1.1 (`fonts/FiraSans-OFL.txt`) | Yes, as rendered pixels | System messages (textures 1647_0, 1648_0; `tools/gfx.py`) | None, only rendered |
| `fonts/MPLUSRounded1c-Black.ttf` | github.com/google/fonts `ofl/mplusrounded1c`; licence text from github.com/coz-m/MPLUS_FONTS | SIL OFL 1.1 (`fonts/MPLUSRounded1c-OFL.txt`) | Yes, as rendered pixels | Save-data icon subtitles (`tools/gfx.py`) | None, only rendered |
| 7 px letters in `tools/gfx.py` (`GLYPHS`) | Drawn for this project | Project's own | Yes | Field action buttons (texture 1636_0) | - |
