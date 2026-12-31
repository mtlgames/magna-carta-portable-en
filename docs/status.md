# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release. Phase 8 passed on 2026-12-31; phase 7 on 2026-12-29; phase 6 on 2026-12-28.
- **Text:** all 13,885 rows are English in `script/`. Every batch (`work/review/`) and all 21 chapters in story order
  (`work/qa/story/`) passed review; `docs/polish.md` has nothing open; declined batch findings are recorded in
  `docs/batch-declined.tsv`.
- **After any edit of dialogue, `docs/scenes.tsv` or `docs/synopsis.md`:** `tools/review.py recheck`, then `verdicts`.
  After an edit of a line with a batch finding: `tools/review.py settle`. Phase 6's check (`tools/check.py translated`)
  fails until then (`tools/review.py gate` compares the text each review read with today's).
- **Build:** `python -X utf8 tools/build.py` writes the English text (`tools/insert.py`), EBOOT 24-character line-break
  patch (`tools/eboot.py`), pixel wrap (`tools/fit.py`), redrawn textures/images/movies (`tools/gfx_insert.py`), and
  `PARAM.SFO` title into `build/magna-carta-portable_en.iso` (SHA-1 `07b78d81c36fffec032007cebc2d22ecc01b752c`,
  1,614,151,680 bytes). `python -X utf8 tools/check.py qa` (phase 8) runs lint, unit tests, disc writes, graphics, box
  widths, polish, title smoke boot (5.0s, exit 0), `inkbox.py`, `textcover.py`, and `qa_gate.py check`.
- **Phase 8 QA results:**
  - Visual QA: 53/53 contact sheets (`work/qa/manifest.tsv` / `work/qa/verdicts`, EN|JP pairs against
    `work/qa/tour_jp/sheets`, reviewed by `claude:claude-sonnet-5-6` with `docs/visual-qa-brief.md`) passed with 0 open
    issues and `0 scenes to re-tour`.
  - Stress saves (`tools/stress_saves.py` -> `work/saves/stress_widest`, `9,999,999 Sid` + 10 widest items from
    `boxes.py --widest`) cold-booted via `--sav` and passed 6 zoomed sheets (`16_stress_saves_01..05`, `16_stress_zoom`).
  - Choice and centred boxes: 6/6 passed `inkbox.py` (`tools/inkbox_check.py`).
  - Text coverage: `textcover.py` exits 0 (`157/13,885` strings logged across 12 runs in `work/qa/cover/`; `13,728` waived
    in `docs/text_unshown.tsv` because PPSSPP has no Lua read hook, while all 92/92 text groups are width-verified by
    `boxes.py`).
  - Fixed in phase 8: PMF mid-playback freezes in Sony's `MPEG.PRX` at `x264 -> Sony GOP` boundaries (SEI NAL type 6
    stripped after the first replaced GOP in `tools/pmf.py`, all 26 surveyed `.PMF` movies verified playing cleanly);
    multi-texture `.utx` forward-order pairing and embedded `.Emi`/`.usx` scanning in `tools/utx.py` (125 texture copies
    patched across `SHIP`/`SHIP1`); 3 newly found Japanese textures redrawn (`00752_134917` `Standard/Combo/Counter`,
    `00765_68225` `logo_part2`, `29087_101203` `PSP_title_02`); `00752_3781` `Justina` palette, `01008_1503` `W` glyph
    (`WND`/`WTR`), `01002_1481` tab outline dilation, and `13195_1497` Ryusei Dojo clear box; text fixes in
    `1238@14052` (char-14 break), `953@168114` (`Southern Ice Crystal`), and `1249@3132` (char-8 dojo fee insertion).
  - Phase 8 checklist verified: `camp.friendship` confirmed in `CELFGM` (Inn Gift/Chat with 2+ party members, within
    57 px); joined messages (`1255@3132`+`3392`, `1249@5992`+`6252`, `1255@5732`+`7292`, `1255@7552`+`7812`+`8072`) and
    Fortune prices (`682@1832`, `682@7680`) verified; `1238@5732` (`Yes  No`) verified against cursor; `2788@3392`
    (`L2/R2`) confirmed unused PS2 leftover; element codes (`01008_1503`) and title feathers (`29142_4927`) verified
    zoomed.
- **Open bug (cosmetic):** in the battle HUD Gekisho Shinzan, Yakumo Dengeki and Ranka Shoretsu lose part of the last
  letter; the panel cuts at x253 and the label's code was not found (D27).
- **Next (phase 9):** write `tools/release.py` (from `$SKILL/scripts/assets/release.py`), commit 4 page screenshots in
  `docs/screenshots/`, run `jp_left.py` and `patchaudit.py`, agent playtest every chapter on the release candidate and
  resolve/rule every report line in `docs/bugs.md`, fill README hashes/placeholders, and run
  `python -X utf8 tools/release.py --version 1.0` (stop at verified release zip; never run `gh release create`).
- **Debug:** `docs/re/debug.md`. `tools/qa_tour.py` runs submenus, UnrealScript window probes, all 8 dojo fields, real
  combat, intro/dialogue samples, all 26 surveyed `.PMF` movies, and ISO-extracted texture sheets.
- **Open risks:** `textcover.py` directly proves 157/13,885 strings in-emulator because PPSSPP lacks Lua read hooks; the
  remaining 13,728 are covered by layout (`boxes.py` across all 92 groups) rather than a full playthrough. Story events
  past the first room and bosses will be exercised in phase 9's chapter playtest. Speaker tags marked `?` remain
  best-effort guesses until seen with portraits in playthroughs.
- **Waiting on the user:** nothing blocking. Non-blocking: the staff roll has names whose reading is a guess (火曜飛
  Kayohi, 鈴木力 Chikara Suzuki, 大山英恵 Hanae Oyama, 後藤昌史 Masafumi Goto, 家原正樹 Masaki Iehara, 金坂吉久 Yoshihisa
  Kanesaka, 戸北宗寛 Munehiro Tokita, 小松里賀 Rika Komatsu, 師岡輝幸 Teruyuki Morooka); correct any you know in
  `gfx/crawls.tsv`. Also keyboard input in the windowed emulator (`tools/ppsspp/`) is
  unverified, because testing it takes over the screen. Press Space (Start) on the title once.
