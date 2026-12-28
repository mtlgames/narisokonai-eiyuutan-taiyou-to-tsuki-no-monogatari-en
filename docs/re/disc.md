# Disc layout and boot flow

First look from phase 0; phase 1 fills in the formats.

- **verified** (read from the image): plain ISO9660, 7,015 files, no CPK or other archive around them. Game files are
  loose in `/PSP_GAME/USRDIR/umd/`, voices in `umd/voice/NNNN.at3` (6,482 `.at3` on the disc in all).
- **verified** (PARAM.SFO): ULJS00177, DISC_VERSION 1.03, PSP_SYSTEM_VER 5.50, TITLE なりそこない英雄譚～太陽と月の物語～.
- **verified** (first bytes): `SYSDIR/EBOOT.BIN` is encrypted (`~PSP`, module name `SOL_MA...`); `SYSDIR/BOOT.BIN`
  starts with 16 zero bytes, so it is not a plain ELF to read instead.
- **verified** (opened in phase 1):
  - story text: `sol00.scr` to `sol05.scr`, `niko*.scr`; names and tables in `sol00.bin` ([text.md](text.md));
  - `data1.bin` to `data31.bin` are 1024x341 BMPs (dot patterns, no text); `hya00.dat` to `hya05.dat` are 16-bit
    location thumbnails;
  - graphics: `.pak.gz` hold the GIM textures and GMO models ([paks.md](paks.md), [graphics.md](graphics.md));
  - text font: `irem_font.pgf` (956,184 bytes) drawn through `libfont.prx`;
  - no earlier English patch found (web search, 2026-12-29).
- Some models are on the disc twice, plain and gzipped (`b12_01_btl_a.gmo` and `.gmo.gz`). Which copy the game reads is
  not known; an edit to a file with a twin needs both or a proof.

## Boot flow (verified, `tools/routes/boot.txt`, empty memory stick)

Irem logo, memory stick check, "no system data" (OK), "create system data?" (はい), "created" (OK), title, Start, title
menu: NewGame / Continue / Option / Install, already in English. These prompts are drawn in the game's own boxes.

NewGame opens the hero choice (デニッシュ or コルネ, with stats), then the name entry: up to 5 characters, kana page
first; its key legend offers "English Full-width" on L and R. The title logo is Japanese art, no English version seen.
