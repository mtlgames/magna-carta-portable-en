# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check. Phase 6 passed on 2026-12-28, and again after each
  of its two failed reviews was fixed.
- **Text:** all 13,885 rows are English in `script/`. codex reviewed every batch (`work/review/`) and all 21 chapters in
  story order (`work/qa/story/`). The third read (corrected speaker tags) gave 155 corrections; codex then rechecked
  every edited chapter and says ok to all 21 on today's text. `docs/polish.md` has nothing open.
  After the second phase review every batch finding is applied, or reworded and judged settled by codex (D24); those
  kept as they were have a reason in `docs/batch-declined.tsv`.
- **After any edit of dialogue, `docs/scenes.tsv` or `docs/synopsis.md`:** `tools/review.py recheck`, then `verdicts`.
  After an edit of a line with a batch finding: `tools/review.py settle`. Phase 6's check fails until then
  (`tools/review.py gate` compares the text each review read with today's).
- **Build:** `python -X utf8 tools/build.py` writes the English text into the ISO (`tools/insert.py`), patches the EBOOT's
  24-character line break (`tools/eboot.py`) and wraps in pixels (`tools/fit.py`). It does **not** insert graphics yet.
  Title smoke passed on the first English build. The camp screens and the intro dialogue looked right in `work/qa/en1/`.
  The ISO was not built again after the corrections of the phase 6 review.
- **Graphics:** English versions of every surveyed texture, disc image and movie are made, not inserted. How to rebuild
  and insert them: "Redraws" in `docs/re/graphics.md`. `python -X utf8 tools/graphics.py check` proves they are there
  and made from the lines the tables hold now. Subtitles are 19 px, each up for a second or more (D19).
- **Next (phase 7):**
  1. Insert the graphics in `tools/build.py`: textures into every copy, three disc images, movies (same size, in place).
  2. Move the clip of the style name in the battle HUD from 87 to 93 px or more: Gekisho Shinzan, Yakumo Dengeki, Ranka Shoretsu.
  3. Camp screen: stat labels touch their bars; see if the bars or labels can move, then use fuller words (D11).
  4. `PARAM.SFO` title; `romdiff`/allowed-range check for the ISO; identity build again after the `build.py` changes.
  5. `python -X utf8 tools/marker.py check` against a fresh marker ISO: groups `character.npc`, `camp.friendship` and
     `camp.element` are new in `docs/boxes.tsv`.
- **Check in phase 8:** where `camp.friendship` is drawn; the money-loss and dojo style messages (1255@3132, 1249@5992: no
  caller found, so their joins are inferred; the other joined messages are read from the bytecode, "Joined messages" in
  `docs/re/text.md`);
  prices in front of 682@1832 and 682@7680; "Yes  No" against the cursor (1238@5732); 2788@3392 says L2/R2 as the
  Japanese does; element codes at 25 px on the badges; the title screen's redrawn feathers.
- **Debug:** `docs/re/debug.md`. `tools/debug/marker_tour.py` has the routes for stores, monster book, dojo and real combat.
  The 1861 `battle` scene only proves field rest mode; use `work/qa/marker/combat.ppst` for the command list.
  Story events past the first room, bosses and a save editor remain open.
- **Open risks:** several sample tables and the first gallery field have no confirmed caller and share the measured
  widget limits. Coverage is by layout, not a playthrough. Speaker tags are guesses from the text (`?` marks the
  doubtful ones; 5628:1 Justina and 1989:1 Eonis among them); phase 8's shots with portraits can confirm them.
- **Waiting on the user:** nothing blocking. Non-blocking: the staff roll has names whose reading is a guess (火曜飛
  Kayohi, 鈴木力 Chikara Suzuki, 大山英恵 Hanae Oyama, 後藤昌史 Masafumi Goto, 家原正樹 Masaki Iehara, 金坂吉久 Yoshihisa
  Kanesaka, 戸北宗寛 Munehiro Tokita, 小松里賀 Rika Komatsu, 師岡輝幸 Teruyuki Morooka); correct any you know in
  `gfx/crawls.tsv`. Also keyboard input in the windowed emulator (`tools/ppsspp/`) is
  unverified, because testing it takes over the screen. Press Space (Start) on the title once.
