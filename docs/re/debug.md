# Debug tool (phase 2)

PPSSPP headless, driven from Python (`tools/debug/`). PPSSPP stops at the entry point, so RAM is rewritten before the
game reads it: no patched disc, works on any build (`--iso`). Addresses below are from the original EBOOT: a build that
moves `.bss` or these strings must update them. Rendering is Vulkan: software rendering ran at about 8 fps with
eight emulators on the machine, and the long intro timed out.

## Commands

    python -X utf8 tools/debug/scenes.py                         # every scene in scenes.tsv: states, shots, sheet
    python -X utf8 tools/debug/scenes.py tools/debug/fields.tsv --out work/qa/fields     # all 276 fields (~1.5 h)
    python -X utf8 tools/debug/warp.py ISO --field 1680 --out work/qa/w --route-str "900 -;120 lup;30 -" --shot-every 60
    python -X utf8 tools/debug/textview.py 1944:6 --all 1944     # strings in the game's own dialogue box

Routes are psp.py's (`FRAMES KEYS`, 60 Hz), plus `lup ldown lleft lright` for the analog stick (the d-pad does not
move the character). Triangle: camp menu; in it Start: save; circle: OK. Square in battle: command menu.

## How each thing is reached

| Target | How |
|---|---|
| Any field map | boot command line in RAM, `-ell?fieldid=N,gamemode=field` (N = SHIP key of `Field/N.fld`) |
| Proof of arrival | u32 at `0x08BFCDEC` is the current field id |
| Movie (staff roll `189992`, epilogue `991804`, any `MOVIE/*.PMF`) | mode `movie:NAME`: the movie path format string becomes a raw-sector path, so the opening plays NAME |
| Menus, save | triangle in a field; the save written by `camp_save` is what `load_game` loads |
| Battle | walk in field 1861 until a monster is met (scene `battle`); `gamemode=battle` crashes (no battle data) |
| Story dialogue | New Game from the title (scene `dialogue`, field 7678) |

## String viewer

The line on screen is pre-rendered, so the viewer swaps the *next* line's string object (heap
`{pointer, length, capacity}` of table 1944 id 3) before pressing circle. Any length, ASCII included. Seen: the box
wraps by itself, shows three lines and drops the rest; `$n` breaks a line.

## Not covered

- Shops, NPC talk, and story events after the first room (field flags stay empty after a warp, so fields play no
  events; New Game plus circle presses reaches Calintz's room, field 13461).
- Only one battle; no boss or gym battle.
- No save editor: saves are encrypted by the firmware dialog (`EncryptSave = False` would give plain ones,
  platform-psp.md). Build it if phase 8 needs stress saves.
- 25 of 301 fields fail a plain warp (flat frame, crash, or they move on to another field); `fields.tsv` lists the
  276 that work.
