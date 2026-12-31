# Narisokonai Eiyuutan: Taiyou to Tsuki no Monogatari - English Patch v{VERSION}

Unofficial English fan translation of **Narisokonai Eiyuutan: Taiyou to Tsuki no Monogatari** (なりそこない英雄譚
～太陽と月の物語～, PSP, 2008, Irem Software Engineering Inc.).

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Translated (all 6 story script files and 51 battle/party comment files) |
| Menus, items, skills, system messages | Translated (`EBOOT.BIN`, `sol00.bin`, `PARAM.SFO`) |
| Title screen, logos, graphics with text | Field buttons, system message sheets, and save-data icons translated; Japanese title logo kept (no official English logo exists) |
| Name entry | Translated (Latin OSK, up to 10 characters) |
| Songs, voiced lines, credits roll | Opening narration movies, voiced octopus cutscene subtitles, and ending cast & staff roll translated; ending song stays Japanese without lyrics |

## How to patch

Apply `Narisokonai_Eiyuutan_EN_v{VERSION}.xdelta` to an **unmodified** Japanese ISO dump using xdelta3 or Delta Patcher:

```sh
xdelta3 -d -s "Narisokonai Eiyuutan - Taiyou to Tsuki no Monogatari.iso" Narisokonai_Eiyuutan_EN_v{VERSION}.xdelta narisokonai_en.iso
```

- **Required base ISO (UMD ULJS00177, v1.03, MD5 `bf29e158973c5c08eaa49534ce5065ae`):**
  `{BASE}`
- **Expected patched ISO (v{VERSION}):**
  `{PATCHED}`

## Notes on playing

- **Tested in PPSSPP only** (PPSSPP v2.0.2 with default PSP-1000 hardware-like settings, signed `~PSP` `EBOOT.BIN`, no
  texture packs or cheats). Not yet tested on real PSP or PS Vita (Adrenaline) hardware.
- **Cold boot & install data:** Cold-boot the patched ISO and use in-game saves rather than savestates from the
  Japanese game or an older build. (PPSSPP cannot reload savestates for this game due to its `sceFont` user-font count
  check.) Delete or reinstall any prior Media Install data created from the Japanese ISO.

## Known issues

- The Japanese title logo (`なりそこない英雄譚～太陽と月の物語～`) is kept on the title screen, opening movie end, and
  save-data icons (no official English logo exists).
- 27 strings in tight fixed fields remain shortened even with condensed lettering (`Magic Atk`/`Magic Def` in the shop
  compare panel, the `Image` button on Status, and `Narisokonai Eiyuutan` in save-data headers).
- 52 staff/voice-actor name readings marked `?` in `gfx/credits.tsv` are best-effort romanizations.
- The three English subtitles in `v7_tako.pmf` were transcribed using speech recognition and audio-capable AI review;
  the off-screen `"Huh?"` line at 11.7 s has not yet been double-checked by a human listener.
- Equipment/shop comparison panels display the generic stat names `Spirit` and `Luck` while each character's Status
  screen shows character-specific trait names (e.g. `Courage`/`Fate` for Danish, `Nerve`/`Luck` for Cornet), matching
  the original Japanese game.

## Credits & Licence

- Project repository & bug reports: https://github.com/mtlgames/narisokonai-eiyuutan-taiyou-to-tsuki-no-monogatari-en
- Fonts (SIL OFL 1.1): Fira Sans Condensed, M PLUS Rounded 1c, Nunito.
- Made with extensive AI assistance (Claude by Anthropic and Gemini by Google). Corrections are welcome.
- Tools and English translation: MIT. Narisokonai Eiyuutan is (c) 2008 Irem Software Engineering Inc. This patch is
  unofficial and not affiliated with Irem. Do not distribute pre-patched ISOs.
