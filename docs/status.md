# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Text extraction is next. Phases 0-3 passed on 2026-12-28.
- **Done:** repo wired; phase 1 recon in `docs/re/`; phase 2 debug tool (`docs/re/debug.md`): cold-boot warps to 276
  fields, menus, a battle, movies (staff roll, epilogue), string viewer (`tools/debug/textview.py`).
- **Build:** `python -X utf8 tools/build.py --identity` rebuilt both SHIP copies and CELF files, reinserted
  the encrypted EBOOT and matched all 1,611,497,472 bytes (SHA-1 `0f785df517a9ac4a9fd48cec7a8d829eeed2707e`).
  The ISO in `build/` is still Japanese. PPSSPP reached the title menu (`work/qa/smoke/final.png`).
- **Next:** extract the 710 message tables, investigate non-text rows and fixed-size records, and cover the
  item table in SHIP and both CELF preloads. Test roundtrips and coverage against the original (`docs/re/text.md`).
- **Later:** names and terms from the PS2 English release (D2) before phase 6. Phase 5: font not located
  (`docs/re/text.md`); the game already draws ASCII, half width, and the intro box wraps by itself and shows three
  lines. Four truncated SHIP entries are preserved unchanged (`docs/re/archives.md`). Test a resized entry in-game.
- **Debug-tool gaps** (close in phase 8 if a screen needs them): shops and NPC talk, story events past the first
  room, only one battle, no save editor (so no edited-save cases or stress saves yet).
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Non-blocking: keyboard input in the windowed emulator (`tools/ppsspp/`) is
  unverified, because testing it takes over the screen. Press Space (Start) on the title once.
