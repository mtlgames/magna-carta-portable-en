Magna Carta Portable - English Fan Translation v{VERSION}
========================================================

Unofficial English fan translation of Magna Carta Portable (PSP, ULJS-00042,
Banpresto / Softmax, 2006). No pre-patched ROMs or ISOs are distributed.

Translation status
------------------
- Dialogue, story events, town & NPC talk: Translated (all 13,885 text rows)
- Menus, items, skills, styles, compendiums, system messages: Translated
- Title screen, logos, HUD tabs, element/badge icons, dojo signs, XMB art: Translated
- Voiced cutscenes, opening crawl, epilogue crawl, staff roll (.PMF): Translated
  (23 voiced movies subtitled in English; English crawls and staff roll;
  opening theme song 181818 remains unsubtitled as in the original)
- Name entry: Not applicable (game has no player name entry)
- Voices & songs: Original Japanese audio

Required base ISO
-----------------
Magna Carta Portable (Japan) [ULJS-00042, disc v1.03]
Redump: http://redump.org/discs/quicksearch/ULJS-00042/
  Base ISO:    {BASE}
               MD5 91f4baca1f78eaf01e88d92a0437bc07
  Patched ISO: {PATCHED}

How to patch
------------
Use xdelta3 (https://github.com/jmacd/xdelta) or Delta Patcher:

  xdelta3 -d -s "Magna Carta Portable.iso" MagnaCartaPortable_EN_v{VERSION}.xdelta magna-carta-portable_en.iso

Cold boot note
--------------
Always start the patched ISO from a cold boot (or an in-game save). Do not load
savestates created on the original Japanese ISO or an earlier version of this patch.

Testing & known issues
----------------------
- Tested in PPSSPP only (PPSSPP headless QA fork qa-4 with clean PSP-1000
  hardware defaults, no cheats or texture packs). Real PSP / PS Vita (Adrenaline)
  hardware has not been tested yet; EBOOT.BIN is re-signed (~PSP).
- Battle HUD cosmetic clip: the three longest style names (Gekisho Shinzan,
  Yakumo Dengeki, Ranka Shoretsu) lose part of their final letter at the battle
  HUD panel edge (x253). Full names appear everywhere else.
- Compact abbreviations in fixed-width UI cells: P.Atk, P.Def, M.Atk, M.Def,
  HP, Cha., Wpn., Arm., Acc., Config, E/W Yason-Roven, N./S. Astine Marsh,
  ATK, DEF, pc., 4th: Six-Head Dragon, 5th: Dragon Phoenix, Tenkei Shin'en Arts,
  and element/stat badges (CEL, ICE, FIR, LTN, WND, WTR, MTN, ERT, ATK, DEF,
  SPD, RATE, ART, BODY, STATE, ELEM).

Credits & disclosure
--------------------
- Source & bug reports: https://github.com/mtlgames/magna-carta-portable-en
- Official English names/terms referenced from Magna Carta: Tears of Blood (PS2,
  Atlus); all dialogue and UI text translated fresh from the Japanese PSP script.
- Redrawn graphics and subtitles use Liberation Sans, Liberation Serif (OFL 1.1)
  and Liberation Sans Narrow (GPL v2 with font exception). In-game text uses the
  game's original NormalFont.
- Made with extensive AI assistance (Claude by Anthropic, OpenAI Codex, and
  Google Gemini). Corrections and bug reports are welcome.

Magna Carta Portable is (c) Softmax / Banpresto. This is an unofficial fan
translation with no affiliation with the rights holders.
