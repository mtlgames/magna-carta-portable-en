# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check. Phase 6 passed on 2026-12-28.
- **Text:** all 13,885 rows are English in `script/`. codex reviewed every batch (`work/review/`) and all 21 chapters in
  story order (`work/qa/story/`); every correction, Minor ones too, is applied, so `docs/polish.md` is empty.
  The chapters were read twice; the corrections of the second read (about 200 lines) were not read again.
- **Build:** `python -X utf8 tools/build.py` writes the English text into the ISO (`tools/insert.py`), patches the EBOOT's
  24-character line break (`tools/eboot.py`) and wraps in pixels (`tools/fit.py`). It does **not** insert graphics yet.
  Title smoke passed on the first English build. The camp screens and the intro dialogue looked right in `work/qa/en1/`.
- **Graphics:** English versions of every surveyed texture, disc image and movie are made, not inserted. How to rebuild
  and insert them: "Redraws" in `docs/re/graphics.md`. `python -X utf8 tools/graphics.py check` proves they are there.
- **Next (phase 7):**
  1. Insert the graphics in `tools/build.py`: textures into every copy, three disc images, movies (same size, in place).
  2. Move the clip of the style name in the battle HUD from 87 to 93 px or more: Gekisho Shinzan, Yakumo Dengeki, Ranka Shoretsu.
  3. Camp screen: stat labels touch their bars; see if the bars or labels can move, then use fuller words (D11).
  4. `PARAM.SFO` title; `romdiff`/allowed-range check for the ISO; identity build again after the `build.py` changes.
  5. `python -X utf8 tools/marker.py check` against a fresh marker ISO: groups `character.npc`, `camp.friendship` and
     `camp.element` are new in `docs/boxes.tsv`.
- **Check in phase 8:** where `camp.friendship` is drawn; the joined text pieces of 1240, 1249 and 1255 (spaces);
  prices in front of 682@1832 and 682@7680; "Yes  No" against the cursor (1238@5732); 2788@3392 says L2/R2 as the
  Japanese does; element codes at 25 px on the badges; the title screen's redrawn feathers.
- **Debug:** `docs/re/debug.md`. `tools/debug/marker_tour.py` has the routes for stores, monster book, dojo and real combat.
  The 1861 `battle` scene only proves field rest mode; use `work/qa/marker/combat.ppst` for the command list.
  Story events past the first room, bosses and a save editor remain open.
- **Open risks:** several sample tables and the first gallery field have no confirmed caller and share the measured
  widget limits. Coverage is by layout, not a playthrough. Speaker tags for some scenes are guesses from the text.
- **Waiting on the user:** nothing blocking. Non-blocking: the staff roll has names whose reading is a guess (火曜飛
  Kayohi, 鈴木力 Chikara Suzuki, 大山英恵 Hanae Oyama, 後藤昌史 Masafumi Goto, 家原正樹 Masaki Iehara, 金坂吉久 Yoshihisa
  Kanesaka, 戸北宗寛 Munehiro Tokita, 小松里賀 Rika Komatsu, 師岡輝幸 Teruyuki Morooka); correct any you know in
  `gfx/crawls.tsv`. Also keyboard input in the windowed emulator (`tools/ppsspp/`) is
  unverified, because testing it takes over the screen. Press Space (Start) on the title once.
