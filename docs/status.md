# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine and markers boot. Width gate in progress, 68 of 86 groups have shot rows (2026-12-28).
- **Done:** repo wired; phase 1 recon in `docs/re/`; phase 2 debug tool (`docs/re/debug.md`): cold-boot warps to 276
  fields, menus, a battle, movies (staff roll, epilogue), string viewer (`tools/debug/textview.py`).
- **Build:** `python -X utf8 tools/build.py --identity` rebuilt both SHIP copies and CELF files, reinserted
  the encrypted EBOOT and matched all 1,611,497,472 bytes (SHA-1 `0f785df517a9ac4a9fd48cec7a8d829eeed2707e`).
  Identity was rechecked separately. The current ISO in `build/` is the **marker test**, not playable English.
  SHA-1 `81dc42e0bc3cd430ead69ccadaadeba0a735f430`. Title smoke passed in 17.6 s (`work/qa/marker/smoke/final.png`).
- **Extraction:** `python -X utf8 tools/extract.py check` passed against the original ISO. 991 JSON files in
  `script/` hold 8,027 messages and 6,796 filled fixed slots. 13,883 rows await translation. See `docs/re/text.md`
  for 940 preserved rows, encoding exceptions and the 18 tables embedded in both CELF preloads.
- **Markers:** `python -X utf8 tools/build.py --marker` and `python -X utf8 tools/marker.py verify`.
  All 13,883 tags in 981 changed tables read back, including 65532 and both CELFs. NormalFont advances
  agree with 94 measured printable characters. Intro wraps after 24 characters. See [marker notes](re/marker.md)
  for the routes, glyph restrictions and local proof shots. Tests and extraction pass.
- **Next:** `python -X utf8 tools/marker.py check` exits 1. The remaining 18 groups include mixed UI
  fields (split them by actual layout), save summary, travel, location detail, hint and possibly unused
  tables. Check the missing .tui callers and first gallery field. Trace the two- versus three-line message
  paths and paging before treating the current budgets as final. Use `work/qa/marker/key.tsv` to map tags.
  Re-run the combined tour and final stress probes after revising limits. Do not dispatch translators yet.
- **Later:** names and terms from the PS2 English release (D2) before phase 6.
- **Debug:** `tools/debug/marker_tour.py` includes new routes for stores, monster book, dojo and real combat.
  The old 1861 `battle` scene only proved field rest mode. Use `work/qa/marker/combat.ppst` for the command list.
  Story events past the first room, bosses and a save editor remain open.
- **Open bugs:** marker overflow in style HUD and smith quantity suffix. Verify final text at these widths.
- **Waiting on the user:** nothing blocking. Non-blocking: keyboard input in the windowed emulator (`tools/ppsspp/`) is
  unverified, because testing it takes over the screen. Press Space (Start) on the title once.
