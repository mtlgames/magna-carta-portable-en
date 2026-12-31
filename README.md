# Magna Carta Portable English translation

Unofficial English fan translation of **Magna Carta Portable** (マグナカルタ ポータブル, PSP, ULJS-00042, Banpresto /
Softmax, 2006): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own unmodified dump of the Japanese UMD.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue, story events, town & NPC talk | Translated (all 13,885 text rows; 0 Japanese rows left in the build) |
| Menus, items, skills, styles, compendiums, system messages | Translated (EBOOT 24-char auto-wrap patched to 96; pixel-balanced wrapping) |
| Title screen, logos, HUD tabs, element/badge icons, dojo signs, XMB images | Translated (all surveyed textures, `PARAM.SFO`, `ICON0.PNG`, `PIC1.PNG`) |
| Voiced cutscenes, opening crawl, epilogue crawl, staff roll (`.PMF`) | Translated (English subtitles on all 23 voiced movies; English crawls & credits; opening song `181818` stays unsubtitled like the original) |
| Name entry | Not applicable (this game has no player name entry) |
| Voices & songs | Original Japanese audio kept |

### Base ROM (required)

Apply the xdelta3 patch to an unmodified dump of **Magna Carta Portable (Japan)** (`ULJS-00042`, disc version 1.03,
[Redump](http://redump.org/discs/quicksearch/ULJS-00042/)):

- **Size:** `1,611,497,472` bytes
- **CRC32:** `6F522326`
- **MD5:** `91f4baca1f78eaf01e88d92a0437bc07`
- **SHA-1:** `0f785df517a9ac4a9fd48cec7a8d829eeed2707e`

### Testing & known issues

- **Tested in PPSSPP only** (PPSSPP headless QA fork `qa-4` with clean PSP-1000 hardware defaults, no cheats or texture
  packs). Real PSP / PS Vita (Adrenaline) hardware has not been tested yet; the patched `EBOOT.BIN` is properly re-signed
  (`~PSP`).
- **Cold boot:** always start the patched ISO from a cold boot (or an in-game save). Do not load savestates taken on the
  original Japanese ISO or an older build.
- **Known issues / accepted compromises:**
  - In the battle HUD only, the three longest style names (`Gekisho Shinzan`, `Yakumo Dengeki`, `Ranka Shoretsu`) lose
    part of their final letter at the panel edge (`x253`). Full names are shown everywhere else (camp, styles, descriptions).
  - Compact abbreviations are used in a few fixed-width UI cells where the full words cannot fit: camp stats (`P.Atk`,
    `P.Def`, `M.Atk`, `M.Def`, `HP`, `Cha.`), equip slots (`Wpn.`, `Arm.`, `Acc.`), camp tab (`Config`), map exits
    (`E/W Yason-Roven`), location list (`N./S. Astine Marsh`), smith labels (`ATK`, `DEF`, `pc.`), technique cells
    (`4th: Six-Head Dragon`, `5th: Dragon Phoenix`, `Tenkei Shin'en Arts`), and element/stat badges (`CEL`, `ICE`, `FIR`,
    `LTN`, `WND`, `WTR`, `MTN`, `ERT`, `ATK`, `DEF`, `SPD`, `RATE`, `ART`, `BODY`, `STATE`, `ELEM`).
  - See [Issues](../../issues) for any player-reported bugs.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `gfx/` | Source tables and layouts for redrawn textures, subtitles, crawls and credits. |
| `tools/` | Python build chain: extract, insert, wrap, graphics/movie rebuild, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used for redrawn textures/subtitles and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/magna-carta-portable-en
cd magna-carta-portable-en
# copy your dump to: rom/Magna Carta Portable.iso
#   (1,611,497,472 bytes, CRC32 6F522326, SHA-1 0f785df517a9ac4a9fd48cec7a8d829eeed2707e; see rom.sha1)
python -X utf8 tools/build.py                          # -> build/magna-carta-portable_en.iso
python -X utf8 tools/check.py                          # tests + text lint
```

## Credits

- **Official English terminology reference:** *Magna Carta: Tears of Blood* (PS2, Atlus) used for established character
  and place names; all dialogue and UI text in this patch are newly translated from the Japanese PSP script.
- **Fonts:** In-game text uses the game's original `NormalFont`. Redrawn textures, movie subtitles and crawls use
  Liberation Sans, Liberation Serif (OFL 1.1) and Liberation Sans Narrow (GPL v2 with font exception); see `docs/fonts.md`.
- **AI assistance:** The translation and tooling were made with extensive AI assistance (Claude by Anthropic, OpenAI Codex,
  and Google Gemini). Corrections are very welcome.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Banpresto's and Softmax's and is included only so
the translation can be checked against it. Magna Carta Portable is (c) Softmax / Banpresto; this project is not affiliated with them.
Unofficial fan translation — do not share pre-patched ROMs or ISOs.
