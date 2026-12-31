# Playtester brief - Magna Carta Portable

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own, and a goal ("play until the first battle ends"). Optional:
  `--sav` (a stage save; preferred, it survives rebuilds) or `--state` to start near the scene. A savestate from an
  older build can show stale or garbled text: when the first screens of a `--state` start look wrong, say so
  instead of filing them.
- Turn budget (default 80 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom ROM --wait 900          # once: cold boot, step 0000
python -X utf8 tools/skill.py play.py SESSION circle                        # press circle, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION "aup*45"                      # hold analog stick up 45 frames (walk)
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 200 --every 60    # cutscene: sheets
python -X utf8 tools/skill.py play.py SESSION --back 2                      # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it. Buttons for PSP: `cross circle square triangle ltrigger rtrigger start select up down left right aup adown aleft aright`.
- One to four presses per call. Batch presses only on a screen you understand (the 3rd item in a known menu); on a
  new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60`. A press while text types often completes
  the page instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: batch `circle` presses with a `--gap` long enough for a page to type out, plus
  `--every` so no page goes unread (sheets of 12 frames each; read all of them). Size the batch to end inside the
  scene: extra presses run on into the next menu and pick its default. Every page must be read in some shot; when
  one fell between shots, `--back 1` and replay with a smaller `--every`.
- Walking: hold an analog direction (`aup`, `adown`, `aleft`, `aright`, or diagonals like `aup+aleft`) with `*FRAMES`
  and measure the speed on the first walk, then size later walks from it. The D-pad does not walk on the field.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `start`, then `--back` and take another
  path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (Magna Carta Portable, PSP)
- **Controls:**
  - `circle` = Confirm / Talk / Advance dialogue / Attack in battle
  - `cross` = Cancel / Back
  - `triangle` = Open Camp menu on field
  - `square` = Toggle Battle/Rest mode on field; open Battle Command menu (`Change Style` / `Use Item` / `Flee`) in combat
  - `start` = Skip opening movie / Open Save screen from Camp menu
  - `up`/`down`/`left`/`right` = Menu cursor navigation
  - `aup`/`adown`/`aleft`/`aright` = Walk on the field (left analog stick; D-pad does not move the character)
  - `ltrigger`/`rtrigger` = Page up/down in item/ability/gallery lists; camera rotate on field
- **Title screen:** Press `start` during the opening movie/logos to reach the title menu (`NEW GAME`, `LOAD GAME`, `GALLERY`).
- **Battle:** Active-time Trinity Circle combat. Press `circle` to initiate attack, then match the on-screen button prompts (`circle`/`cross`) as the ring marker passes each symbol. Press `square` to open the battle menu (`Change Style`, `Use Item`, `Flee`).
- **Known accepted rulings (not bugs):**
  - Opening song (`181818`) has no subtitles (matches the original, D18).
  - Compact abbreviations in tight cells: `P.Atk`, `P.Def`, `M.Atk`, `M.Def`, `HP`, `Cha.`, `Wpn.`, `Arm.`, `Acc.`, `Config`, `E/W Yason-Roven`, `N./S. Astine Marsh`, `ATK`, `DEF`, `pc.`, `4th: Six-Head Dragon`, `5th: Dragon Phoenix`, `Tenkei Shin'en Arts`.
  - Element/badge codes: `CEL`, `ICE`, `FIR`, `LTN`, `WND`, `WTR`, `MTN`, `ERT`, `ATK`, `DEF`, `SPD`, `RATE`, `ART`, `BODY`, `STATE`, `ELEM`.
  - Known cosmetic battle-HUD clip (D27): in the battle HUD only, `Gekisho Shinzan`, `Yakumo Dengeki`, and `Ranka Shoretsu` clip part of their final letter at x253.
  - Decorative engraved runes on 3D stone backgrounds and UI frames are original non-Japanese art.
  - PSP firmware save/load dialogs use the system font in English.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.<state>`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned (which button confirms, how to end a turn), for the next playtester.
