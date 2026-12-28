# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build are next. Phases 0-4 passed on 2026-12-28.
- **Done:** repo wired; phase 1 recon in `docs/re/`; phase 2 debug tool (`docs/re/debug.md`): cold-boot warps to 276
  fields, menus, a battle, movies (staff roll, epilogue), string viewer (`tools/debug/textview.py`).
- **Build:** `python -X utf8 tools/build.py --identity` rebuilt both SHIP copies and CELF files, reinserted
  the encrypted EBOOT and matched all 1,611,497,472 bytes (SHA-1 `0f785df517a9ac4a9fd48cec7a8d829eeed2707e`).
  The ISO in `build/` is still Japanese. PPSSPP reached the title menu (`work/qa/smoke/final.png`).
- **Extraction:** `python -X utf8 tools/extract.py check` passed against the original ISO. 991 JSON files in
  `script/` hold 8,027 messages and 6,796 filled fixed slots. 13,883 rows await translation. See `docs/re/text.md`
  for 940 preserved rows, encoding exceptions and the 18 tables embedded in both CELF preloads.
- **Next:** wire `tools/textbank.py` into the marker build, including bundle 65532 and both CELFs. Keep the
  identity path intact. Test a resized entry, locate the font, verify which fields display and measure every
  box group on cold boot for the width gate. The game already draws half-width ASCII and wraps the intro box
  over three lines. The four truncated SHIP entries stay unchanged (`docs/re/archives.md`).
- **Later:** names and terms from the PS2 English release (D2) before phase 6.
- **Debug-tool gaps** (close in phase 8 if a screen needs them): shops and NPC talk, story events past the first
  room, only one battle, no save editor (so no edited-save cases or stress saves yet).
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Non-blocking: keyboard input in the windowed emulator (`tools/ppsspp/`) is
  unverified, because testing it takes over the screen. Press Space (Start) on the title once.
