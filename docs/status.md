# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build, not started (phases 0-2 done 2026-12-28). No build yet.
- **Done:** repo wired; phase 1 recon in `docs/re/`; phase 2 debug tool (`docs/re/debug.md`): cold-boot warps to 276
  fields, menus, a battle, movies (staff roll, epilogue), string viewer (`tools/debug/textview.py`).
- **Next:** phase 3, `tools/build.py`: unpack and repack SHIP (both copies), CELF and the EBOOT unchanged, output
  byte-identical (`iso9660.patch`).
- **Later:** names and terms from the PS2 English release (D2) before phase 6. Phase 5: font not located
  (`docs/re/text.md`); the game already draws ASCII, half width, and the intro box wraps by itself and shows three
  lines. Three SMPF entries unexplained (`docs/re/archives.md`).
- **Debug-tool gaps** (close in phase 8 if a screen needs them): shops and NPC talk, story events past the first
  room, only one battle, no save editor (so no edited-save cases or stress saves yet).
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Non-blocking: keyboard input in the windowed emulator (`tools/ppsspp/`) is
  unverified, because testing it takes over the screen. Press Space (Start) on the title once.
