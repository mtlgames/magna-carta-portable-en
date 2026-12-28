# Graphics brief - Magna Carta Portable (PSP)

You redraw Japanese text drawn as pictures or burned into movies in English for a fan patch.
Work only on the group named in your dispatch. Do all the work yourself; do not dispatch subagents.
Tool output above ~4 KB is cut: print little, write long output to a file under `work/tmp/` and read it in parts.
Write Python with the file-write tool, never a shell heredoc. Run it with `python -X utf8`.

## Read first
1. Your group's section below.
2. `glossary.md` (names exactly as there), `docs/style-reference.md` (voices), `docs/re/graphics.md` (survey).
3. The skill folder is what `python tools/skill.py` prints: `references/graphics.md` sections "Edit and re-import",
   "Lettering", "When the text is a texture".
4. Fonts: only those under `fonts/` (Liberation family, OFL).

## You may write only
Your generator `tools/gfx_<group>.py`, its text table `gfx/<group>.tsv`, and images or movies under `gfx/out/<group>/`
(small PNGs) or `work/gfx/out/<group>/` (anything over 1 MB). Don't edit other tools, the build, `glossary.md` or
another group's files; don't run the build or an emulator; don't commit. The generator must rebuild every output from
the original disc files and the text table with one command, and be deterministic.
CPU: at most 5 processes at once (two other agents are working).

## Group `textures`
Sources `work/gfx/utx/*.png` (made by `tools/utx.py`; 8-bit palette textures, so an output has at most 256 RGBA
colours and the same size) and `work/disc/PSP_GAME/PIC1.PNG`, `ICON0.PNG`, `USRDIR/ICON0.PNG`, `USRDIR/GR_ICON0.PNG`.
Rows: the "Textures" and "Disc images" tables of `docs/re/graphics.md`. The key ranges need a look at every file: list
the exact stems you find in your table. Copies under different names get the same picture.
- HUD words: 編成 Party, 道具 Items, 装備 Equip, 流派 Styles, 情報 Details, 設定 Config, 整列 Sort, 完 (a "mastered"
  stamp) MAX. The game cuts fixed rectangles out of the atlas: stay inside each word's original cell.
- Elements in the icon atlas, one cell of about 25 px each: 天 CEL, 江 ICE, 火 FIR, 雷 LTN, 風 WND, 水 WTR, 山 MTN,
  地 ERT, in the same white lettering with dark outline (small condensed bold; keep each centred in its cell).
- ジャスティーナ -> Justina, in the lettering style of the banner. Other names of the same kind the same way.
- Talisman badges (diamonds): 攻 ATK, 防 DEF, 速 SPD, 率 RATE, 術 ART, 体 BODY, 態 STATE, 屬 ELEM. Rebuild the stone
  texture where the glyph was, then carve the word in the same bevel and light direction. Grey/locked, lit and sheet
  versions alike.
- Dojo signs: vertical boards; carve the dojo's glossary name without its last word, then "Dojo", as text turned 90
  degrees clockwise reading down, in the same black brush-cut look (Liberation Serif Bold is fine).
- Logo: replace the katakana line under "Magna Carta" with "PORTABLE" (or remove the katakana マグナカルタ where the Latin
  logo already says it). Same place, colour and glow.

## Group `movies`
The subtitled event movies `work/disc/PSP_GAME/USRDIR/MOVIE/*.PMF`: 180111 180115 180216 180217 180233 180291 180292 180293
180294 180295 180296 180328 180407 181207 181306 181307 181310 181406 1825381 991803. H.264 480x272, 29.97 fps, no B
frames. Also sample all the other movies not listed here or in group `crawls` at 1 frame per second and list any with
Japanese (add them).
- `gfx/movies.tsv`: movie, first frame, last frame+1, speaker, Japanese, English. Read the Japanese from frames at full
  size; find the exact first and last frame of each subtitle by the white mask changing (include fades). Most lines
  also exist in the script: grep the Japanese in `work/tmp/jp/*.txt` for wording and speakers.
- English: from the scene, in the speaker's voice, at most two lines of ~40 characters, readable in the time on
  screen (about 17 characters per second; condense if you must).
- Remove the Japanese: mask the white glyphs plus outline, grow the mask 2-3 px, `cv2.inpaint` (or fill from
  neighbouring frames when the shot is still); no flat boxes. Then draw the English white with a 2 px dark outline and
  soft shadow, centred at the bottom, last baseline about y=255, over the same frames as the original (same fades).
- Write the movie back with `tools/pmf.py` (`replace`): it keeps the container and re-encodes only changed keyframe
  groups, each frame no bigger than the original. Output `work/gfx/out/movies/<name>.PMF`, same byte size as the source.
- Check: decode each output with ffmpeg without errors, same frame count; look at a frame of every subtitle.

## Group `crawls`
180101 (opening crawl over pictures), 991804 (epilogue crawl on black), 189992 (staff roll on black, 332 s).
- Transcribe everything first into `gfx/crawls.tsv`: movie, order, kind (text, job, name, heading), Japanese, English.
  For a scrolling text, measure the speed, stitch the frames into one tall image, and read that.
- 180101: the text scrolls over pictures, so rebuild the clean picture from other frames (temporal median, or
  inpainting where the picture itself moves), then scroll the English at the same speed with the same fades at the top and
  bottom edge, starting and ending at the same times. The other two: redraw on black.
- Staff roll: job titles and headings in English, same colours and columns; Japanese people's names in Hepburn without
  macrons, given name first (best reading; list uncertain ones); names already in Latin letters stay as they are.
- Write back, output and check as in group `movies`.

## Check every picture
`sheet.py EN.png --compare JP.png --zoom 3 --out work/tmp/x.png` (in the skill's `scripts/`), and read it: every letter
readable, nothing left of the Japanese, nothing damaged beside it.

## Report (your final message)
Rows done, rows not done and why, uncertain names or readings, changes to shared code you need.
