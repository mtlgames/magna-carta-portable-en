# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. v1.0 published 2027-01-01 (D29): repo public, tag `v1.0` at `e6f346a`,
  https://github.com/mtlgames/magna-carta-portable-en/releases/tag/v1.0. All phases 0-9 passed (`docs/status.json`).
- **Cleaned after the release** (`clean.py --yes`, 15.2 GB): `build/`, `work/disc`, `work/gfx`, `work/playtest`,
  `work/tmp`, `tools/ppsspp`, `tools/xdelta3` and most of `work/qa` are gone. Before the next build: unpack the disc
  (`iso9660.py x`), fetch the tools (`fetch_emu.py`), rebuild textures, movies and crawls (`docs/re/graphics.md`), then
  build. Until `build/` is back with SHA-1 `8f64fa66...`, `qa_gate.py` calls all 53 visual sheets stale.
- **Text:** all 13,885 rows are English in `script/`. Every batch (`work/review/`) and all 21 chapters in story order
  (`work/qa/story/`) passed review; `docs/polish.md` and `docs/bugs.md` have nothing open; declined batch findings are
  recorded in `docs/batch-declined.tsv`.
- **After any edit of dialogue, `docs/scenes.tsv` or `docs/synopsis.md`:** `tools/review.py recheck`, then `verdicts`.
  After an edit of a line with a batch finding: `tools/review.py settle`. Phase 6's check (`tools/check.py translated`)
  fails until then (`tools/review.py gate` compares the text each review read with today's).
- **Build:** `python -X utf8 tools/build.py` writes the English text (`tools/insert.py`), EBOOT 24-character line-break
  patch (`tools/eboot.py`), pixel wrap (`tools/fit.py`), redrawn textures/images/movies (`tools/gfx_insert.py`), and
  `PARAM.SFO` title into `build/magna-carta-portable_en.iso` (1,614,151,680 bytes, CRC32 `C69EF2E4`, SHA-1
  `8f64fa6625e0b672a31a74787cb311908d2f9fe0`). Smoke boot passes (`11.1s` for 1,206 frames, exit 0).
- **Release (`v1.0`):** `python -X utf8 tools/release.py --version 1.0 --force` exited 0:
  - Patch: `release/MagnaCartaPortable_EN_v1.0.xdelta` (92,799,743 bytes, CRC32 `B179D0A6`, SHA-1
    `a37b8416b79447aa35864de41e5d4aaa0dcc96d7`); re-applied to a clean original ISO and byte-verified against
    `build/magna-carta-portable_en.iso`.
  - Release zip: `release/MagnaCartaPortable_EN_v1.0.zip` (92,803,229 bytes, CRC32 `16765091`, SHA-1
    `8ee651dba22a1b58b638c7ca6cc371a39d587dd9`, containing `MagnaCartaPortable_EN_v1.0.xdelta` + `README.txt`).
  - `patchaudit.py`: 0 MB verbatim original data, signed `~PSP` EBOOT, 88.0 MB carried across the 26 re-encoded
    subtitled/crawl `.PMF` movies (D3/D5/D18) + 5.3 MB re-signed `EBOOT.BIN` (`MAX_CARRY_MB = 96`, D28).
  - `tools/jp_check.py`: 0 Japanese runs across decrypted `EBOOT.ELF`, inflated `CELFGM.LIX`/`CELFID.LIX`, `SHIP[65532]`,
    `PARAM.SFO`, and all 3,380 built tables.
  - `tools/release_verify.py`: signed `~PSP` EBOOT differs only at the 7 line-break instructions (no debug code),
    `isocheck.py`, `graphics.py check`, `inkbox_check.py`, and `review.py gate` all passed.
  - Page screenshots: 4 native 480x272 screenshots committed in `docs/screenshots/` (`01-title.png`, `02-dialogue.png`,
    `03-battle.png`, `04-menu.png`).
  - Visual QA: 53/53 contact sheets (`work/qa/manifest.tsv`, 0 stale, `0 scenes to re-tour`) and 21/21 story chapters
    (`work/qa/story/manifest.tsv`, 0 stale) passed with 2-pass `vqa.py` (`claude:claude-sonnet-5-6`) on all changed sheets.
- **Phase 9 agent playtest (150 turns across 4 sessions on the release candidate):**
  - `pt_opening` (40 steps, cold-boot New Game -> intro flashback -> opening crawl -> Calintz's room -> HQ -> Camp/Save ->
    Eonis conversation & party join): caught right-side portrait overflow in `field.dialogue` (380 px -> 290 px in
    `docs/boxes.tsv`) and missing `'s ` in `1255@6252`/`1255@6512` (`"CalintzParty: Eonis joined."` ->
    `"Calintz's party: Eonis joined."`, added to `tests/test_joined.py`).
  - `pt_menus` (40 steps, cold-boot with stress save -> Gallery -> Load Game -> all 6 Camp tabs, all 4 Details subscreens,
    Config, Save): 0 issues.
  - `pt_combat` (35 steps, active Trinity Circle combat + Battle Command menu + Ryusei Dojo): caught masked-palette index-0
    transparent outline bug on `00752_134917` (`battle_part1` `Standard`/`Combo`/`Counter` badges); fixed in
    `tools/gfx_textures.py` using opaque palette index 31 `(2, 2, 6)` + `LiberationSansNarrow-Bold`.
  - `pt_lester` / `pt_emon` (35 steps, East Notia, North Notia, Mt. Ranca, Chi Lantern interaction & Talisman selection):
    0 issues.
  - Also refined `1970:9` (diary header wrap at 290 px, rechecked by `claude:claude-sonnet-5-6` and settled). All 5 issues
    filed in `docs/bugs.md` were fixed, cold-boot re-verified (`work/playtest/pt_verify_eonis`, `battle_styles.png`), and
    ticked.
- **Open bug (cosmetic, accepted D27):** in the battle HUD only, `Gekisho Shinzan`, `Yakumo Dengeki`, and `Ranka Shoretsu`
  lose part of the last letter at x253. Documented in `README.md` and `docs/release-readme.md`.
- **Debug:** `docs/re/debug.md`. `tools/qa_tour.py` runs submenus, UnrealScript window probes, all 8 dojo fields, real
  combat, intro/dialogue samples, all 26 surveyed `.PMF` movies, and ISO-extracted texture sheets.
- **Open risks:** `textcover.py` directly proves 157/13,885 strings in-emulator because PPSSPP lacks Lua read hooks; the
  remaining 13,728 are covered by layout (`boxes.py` across all 95 groups). Tested in PPSSPP only (real PSP / PS Vita
  Adrenaline hardware not yet tested).
- **Waiting on the user:** nothing blocking. Non-blocking:
  1. Review D28 (`MAX_CARRY_MB = 96` in `tools/release.py` for the 88.0 MB of 26 re-encoded subtitled/crawl PMFs + 5.3 MB
     re-signed EBOOT; 0 MB verbatim original data). v1.0 shipped with it.
  2. Boot the patched ISO on real PSP / Vita (Adrenaline) hardware if available, and test keyboard input once in the
     windowed emulator.
  3. Staff roll names whose reading is a guess (火曜飛 Kayohi, 鈴木力 Chikara Suzuki, 大山英恵 Hanae Oyama, 後藤昌史
     Masafumi Goto, 家原正樹 Masaki Iehara, 金坂吉久 Yoshihisa Kanesaka, 戸北宗寛 Munehiro Tokita, 小松里賀 Rika Komatsu,
     師岡輝幸 Teruyuki Morooka): correct any you know in `gfx/crawls.tsv`.
