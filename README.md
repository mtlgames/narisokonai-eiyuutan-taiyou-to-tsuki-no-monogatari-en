# Narisokonai Eiyuutan: Taiyou to Tsuki no Monogatari English translation

Unofficial English fan translation of **Narisokonai Eiyuutan: Taiyou to Tsuki no Monogatari** (なりそこない英雄譚
～太陽と月の物語～, PSP, 2008, Irem Software Engineering Inc.).

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching an in-game
save folder (from `PSP/SAVEDATA`) and a screenshot helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Translated (all 6 story script files and 51 battle/party comment files; 32-chapter play-order story pass complete) |
| Menus, items, skills, system messages | Translated (`EBOOT.BIN`, `sol00.bin`, and `PARAM.SFO`; condensed proportional rendering for long UI labels) |
| Title screen, logos, graphics with text | Translated (`1636_0` field action buttons, `1647_0`/`1648_0` system message sheets, and save-data icon subtitles); Japanese game title logo intentionally kept (no official English logo exists) |
| Name entry | Translated (PSP firmware OSK switched to Latin alphabet, up to 10 characters) |
| Songs, voiced lines, credits roll | Opening narration movies (`v7_op_m`, `v7_op_w`, `v7_title`), voiced octopus cutscene (`v7_tako`, English subtitles), and ending cast & staff roll (`end_roll`) translated; ending song audio stays Japanese without lyrics (matching the original) |

## Base ISO and patching

Apply the `.xdelta` patch from the release zip to your own **unmodified** Japanese dump using
[xdelta3](https://github.com/jmacd/xdelta) or [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher):

- **Game:** Narisokonai Eiyuutan - Taiyou to Tsuki no Monogatari (Japan, UMD `ULJS00177`, v1.03)
- **File size:** `707,919,872` bytes
- **CRC32:** `33D1F040`
- **MD5:** `bf29e158973c5c08eaa49534ce5065ae`
- **SHA-1:** `164ff21b00b460062ca3254a5a204c29ad9014d0`
- **Patched ISO (v1.0):** `718,430,208` bytes, CRC32 `FDF8A9AD`, SHA-1 `693ab9fa01e1271e1ba544b318496b62944c477e`

```sh
xdelta3 -d -s "Narisokonai Eiyuutan - Taiyou to Tsuki no Monogatari.iso" Narisokonai_Eiyuutan_EN_v1.0.xdelta narisokonai_en.iso
```

## Notes on playing

- **Emulator compatibility:** **Tested in PPSSPP only** (PPSSPP v2.0.2 and headless QA builds with default PSP-1000
  hardware-like settings, signed `~PSP` `EBOOT.BIN`, no texture packs or cheats). Not yet tested on real PSP or
  PS Vita (Adrenaline) hardware; reports from real hardware are welcome.
- **Cold boot & install data:** Always cold-boot the patched ISO and use in-game saves rather than savestates from the
  Japanese game or an older patch build. (PPSSPP also cannot reload savestates for this title due to its `sceFont`
  user-font count check.) If you previously created Media Install data from the Japanese ISO, delete or reinstall it so
  the game does not load old Japanese assets from the Memory Stick.

## Known issues

- The Japanese game title logo (`なりそこない英雄譚～太陽と月の物語～`) is intentionally kept on the title screen,
  opening movie end, and save-data icons because no official English logo exists.
- 27 strings in tight fixed fields remain slightly shortened even with condensed lettering (`docs/long-text.tsv`),
  including `Magic Atk`/`Magic Def` in the shop's comparison panel, the `Image` button on Status, and
  `Narisokonai Eiyuutan` in firmware save-data headers.
- 52 staff and voice-actor name readings marked `?` in `gfx/credits.tsv` are best-effort romanizations.
- The three English subtitles in `v7_tako.pmf` were transcribed with speech recognition and audio-capable AI review;
  the off-screen `"Huh?"` line at 11.7 s has not yet been double-checked by a human listener.
- Equipment/shop comparison panels use the generic stat names `Spirit` and `Luck` while each character's Status screen
  shows that character's personalized trait names (e.g. `Courage`/`Fate` for Danish, `Nerve`/`Luck` for Cornet),
  matching the original Japanese game.

## Build your own patched ISO

Needs Python 3.12+ and your own dump of the Japanese game (UMD `ULJS00177`, version 1.03).

```sh
git clone https://github.com/mtlgames/narisokonai-eiyuutan-taiyou-to-tsuki-no-monogatari-en
cd narisokonai-eiyuutan-taiyou-to-tsuki-no-monogatari-en
# copy your dump to: rom/Narisokonai Eiyuutan - Taiyou to Tsuki no Monogatari.iso
#   (707,919,872 bytes, SHA-1 164ff21b00b460062ca3254a5a204c29ad9014d0; the build refuses any other dump, see rom.sha1)
python -m pip install pytest pyeboot==0.3.0 Pillow numpy
python -X utf8 tools/movies.py build                   # builds the 5 edited PMF movies into gfx/out/
python -X utf8 tools/build.py                          # -> build/narisokonai_en.iso
python -X utf8 tools/identity.py                       # compare an unedited repack with the dump
python -X utf8 tools/check.py                          # tests + text lint + box width gate
```

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `gfx/` | Redrawn texture/icon/movie specs, credits table, and subtitles. |
| `tools/` | Python build chain: extract, insert, graphics, movies, lint, QA, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences (SIL OFL 1.1). |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |

## Credits

- Fonts used to render translated textures, save icons, opening narration, subtitles, and credits (`docs/fonts.md`):
  **Fira Sans Condensed** (Mozilla Foundation / Telefonica, SIL OFL 1.1), **M PLUS Rounded 1c** (SIL OFL 1.1), and
  **Nunito** (SIL OFL 1.1).
- The translation was made with extensive AI assistance (Claude by Anthropic and Gemini by Google). Corrections are
  very welcome.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Irem's and is included only so the
translation can be checked against it. Narisokonai Eiyuutan: Taiyou to Tsuki no Monogatari is (c) 2008 Irem Software
Engineering Inc.; this project is unofficial and not affiliated with them. Do not share pre-patched ISOs.
