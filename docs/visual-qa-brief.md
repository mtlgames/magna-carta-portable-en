# Visual-QA reviewer brief - Magna Carta Portable

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- decorative engraved runes/glyphs on 3D stone backgrounds and UI frames (present in the original as non-Japanese art);
- approved abbreviations in tight cells (D11, D20, D23, D25): camp stat labels `P.Atk`, `P.Def`, `M.Atk`, `M.Def`, `HP`, `Cha.`; equipment slot labels `Wpn.`, `Arm.`, `Acc.`; camp HUD tab `Config`; map exits `E/W Yason-Roven`; location list `N./S. Astine Marsh`; smith labels `ATK`, `DEF`, `pc.`; technique cells `4th: Six-Head Dragon`, `5th: Dragon Phoenix`, `Tenkei Shin'en Arts`; name plates `Tears of Blood`, `Elite Blast Worm`;
- approved element and badge codes (D17): `CEL`, `ICE`, `FIR`, `LTN`, `WND`, `WTR`, `MTN`, `ERT`; `ATK`, `DEF`, `SPD`, `RATE`, `ART`, `BODY`, `STATE`, `ELEM` (the battle-screen element ring downscales `01008_1503`'s 25 px element badges to ~13 px on screen; the element strip is verified at 4x zoom in `15_gfx_elements_zoom`);
- known accepted cosmetic clip (D27): in the battle HUD only, the three longest style names (`Gekisho Shinzan`, `Yakumo Dengeki`, `Ranka Shoretsu`) lose part of the final letter at x253;
- PSP firmware save/load system dialogs follow the console language (English in PPSSPP) and use the firmware font;
- opening movie song (`181818`) has no subtitles, matching the original (D18);
- subtle background inpainting texture/smearing in movies where burned-in Japanese subtitles were erased is expected when no Japanese strokes remain and the English subtitle is clean and legible;
- debug probe windows opened on an empty/fresh party may show placeholder/zero values matching the JP twin.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
