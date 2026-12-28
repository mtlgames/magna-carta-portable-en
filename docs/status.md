# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Ready for translation. Phase 5 passed on 2026-12-28.
- **Done:** repo wired; phase 1 recon in `docs/re/`; phase 2 debug tool (`docs/re/debug.md`): cold-boot warps to 276
  fields, menus, a battle, movies (staff roll, epilogue), string viewer (`tools/debug/textview.py`).
- **Build:** `python -X utf8 tools/build.py --identity` rebuilt both SHIP copies and CELF files, reinserted
  the encrypted EBOOT and matched all 1,611,497,472 bytes (SHA-1 `0f785df517a9ac4a9fd48cec7a8d829eeed2707e`).
  Identity was rechecked separately. The current ISO in `build/` is the **marker test**, not playable English.
  SHA-1 `9ea8f6a2676e14af9614102a031ad1d6a6df0264`. Title smoke passed in 426.0 s including the slot wait
  (`work/qa/marker/smoke/final.png`).
- **Extraction:** `python -X utf8 tools/extract.py check` passed against the original ISO. 992 JSON files in
  `script/` hold 8,027 messages and 6,798 filled fixed slots. 13,885 rows await translation. See `docs/re/text.md`
  for 940 preserved rows, encoding exceptions, the 18 embedded tables and two inline world-map buttons in
  both CELF preloads. The buttons form virtual table 99999.
- **Markers:** `python -X utf8 tools/build.py --marker` and `python -X utf8 tools/marker.py verify`.
  All 13,885 tags in 982 changed tables read back, including 65532 and both CELFs. NormalFont advances
  agree with 94 measured printable characters. Intro wraps after 24 characters. See [marker notes](re/marker.md)
  for the routes, glyph restrictions and local proof shots. Tests and extraction pass.
  `python -X utf8 tools/marker.py check` passed with all 92 groups and zero box problems. The combined
  tour reached 10/10 boot scenes and the gallery, shops, map, dojo and battle. The stress tour reached
  7/7 cold scenes. The final submenu retest showed all five bio rows and four monster rows, the map
  legend and both inline buttons, plus space before upgrade counts. See `work/qa/marker/stress/windows/`.
- **Next:** Source official PS2 names and terms (D2), prepare batches and glossary, and wire the phase 6
  review, story and graphics checks. Use `work/qa/marker/key.tsv` to map tags and `docs/boxes.tsv` for
  per-screen budgets. Apply `marker.DISPLAY_BYTES` too. The intro paged in threes. Other messages have
  the conservative two-row limit. Verify long lines and additional choice callers in context.
- **Debug:** `tools/debug/marker_tour.py` includes new routes for stores, monster book, dojo and real combat.
  The old 1861 `battle` scene only proved field rest mode. Use `work/qa/marker/combat.ppst` for the command list.
  Story events past the first room, bosses and a save editor remain open.
- **Open risks:** oversized diagnostic tags clip in the style HUD, unit suffix and map key legend. Use
  the tighter budgets for English. Several sample tables and the first gallery field have no confirmed
  caller and share the corresponding measured widget limits. Coverage is by layout, not a playthrough.
- **Waiting on the user:** nothing blocking. Non-blocking: keyboard input in the windowed emulator (`tools/ppsspp/`) is
  unverified, because testing it takes over the screen. Press Space (Start) on the title once.
