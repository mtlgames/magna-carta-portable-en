# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| this file | first look at the disc (phase 0), prior work | partly guessed |
| archives.md | SMPF, CELF, EBOOT, free space | verified |
| text.md | encoding, string tables, other text | verified |
| marker.md | marker ISO, proportional font, menu probes and widths | verified subset, phase 5 open |
| textures.md | Unreal texture layout | verified |
| graphics.md | graphics and movie text survey | survey done |
| debug.md | warps, string viewer, what they can't reach | verified |

Prior work: two web searches (2026-12-28) found no fan patch and no English PSP release.

## First look (phase 0)

ULJS-00042, disc version 1.03, firmware 2.60, ISO 1,611,497,472 bytes. Layout checks: `tests/test_iso_layout.py`.
All paths below are in `PSP_GAME/USRDIR` unless they start with `SYSDIR`.

- `SYSDIR/BOOT.BIN` is all zeros, `SYSDIR/EBOOT.BIN` is encrypted (`~PSP`, module name `softma...`). **verified**
- `SHIP.PPS` and `SHIP1.PPS` (309,938,176 bytes each) are byte-identical: any edit goes into both. **verified**
- `SHIP.PPS`, `SHIP1.PPS`, `MUSIC.PPS` start with `SMPF`, then a u32 count (9518 in SHIP, 4348 in MUSIC).
  The sorted u16 key list starts at 0x800. **verified** in [archives.md](archives.md).
- `CELFGM.LIX`, `CELFID.LIX` contain level-1 zlib chunks with two u32 sizes each. **verified** by the identity build.
- Engine: Unreal. `PSX2GAME.INI` and `PSX2USER.INI` are plain-text Unreal inis (packages `.u`, `.unr`, `.utx`; classes
  `MrtsGame.MrtsGameInfo`, `MrtsEngine.MrtsRootWindow`). The files are on the disc (**verified**); that the game reads
  them is a **guess**.
- Debug-tool leads (phase 2), all **guess** until a scratch ISO boots with them changed: `PSPCMDLINE.TXT` holds
  `-ell?fieldid=583,gamemode=title -mll -dll -includedata -nolcdlog` (a field warp?), `CONSOLECOMMAND.TXT` is empty (console
  commands at boot?), `PSX2GAME.INI` has `bMustGameClear`, `bMustGameOver`, `bAI` and similar switches.
- `MOVIE/*.PMF`: 44 movies to survey for text and voice; `ICON1.PMF`, `ICON0.PNG`, `PIC1.PNG`, `GR_ICON0.PNG` too.
- Boot: Banpresto logo at frame 180, opening movie by 720; Start at 900 leads to the title menu (already English:
  NEW GAME / LOAD GAME / GALLERY, with a small katakana line in the logo). New Game opens on an in-engine scene with
  white subtitles, no box, by frame 2340 (`work/qa/boot`). **verified**
