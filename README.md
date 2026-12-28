# Narisokonai Eiyuutan: Taiyou to Tsuki no Monogatari English translation

Unofficial English fan translation of **Narisokonai Eiyuutan: Taiyou to Tsuki no Monogatari** (なりそこない英雄譚
～太陽と月の物語～, PSP, Irem): the source text and tools that build the patch.

**Work in progress:** there is no patch to download yet. Progress is in `docs/status.md`.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Not started |
| Menus, items, skills, system messages | Not started |
| Title screen, logos, graphics with text | Not started |
| Name entry | Not started |
| Songs, voiced lines, credits roll | Not started |

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ISO

Needs Python 3.12+ and your own dump of the Japanese game (UMD ULJS00177, version 1.03).

```sh
git clone https://github.com/mtlgames/narisokonai-eiyuutan-taiyou-to-tsuki-no-monogatari-en
cd narisokonai-eiyuutan-taiyou-to-tsuki-no-monogatari-en
# copy your dump to: rom/Narisokonai Eiyuutan - Taiyou to Tsuki no Monogatari.iso
#   (707,919,872 bytes, SHA-1 164ff21b00b460062ca3254a5a204c29ad9014d0; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/narisokonai_en.iso
python -m pip install pytest pyeboot==0.3.0           # for the checks
python -X utf8 tools/identity.py                       # compare an unedited repack with the dump
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Irem's and is included only so the
translation can be checked against it. Narisokonai Eiyuutan is (c) 2008 Irem Software Engineering Inc.; this project is
not affiliated with them. Do not share patched ISOs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
