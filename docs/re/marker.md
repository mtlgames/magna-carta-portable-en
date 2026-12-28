# Marker build and screen measurements

## Reproduce from the repo root

Run emulator jobs in the background. Finish one before rebuilding the same ISO.

    python -X utf8 tools/build.py --marker
    python -X utf8 tools/marker.py verify
    python -X utf8 tools/debug/marker_tour.py boot extra saves probes menus gallery field battle
    python -X utf8 tools/marker.py check

All paths below are under `work/qa/marker/`. The tour accepts individual steps. A step that loads states requires the
same build as the step that made them. `boot` runs the 3600 s smoke and generates the cold states.
`extra`, `saves`, `probes` and `menus` require `boot`. `battle` needs `field`. The shots are local, like the scene states.

The marker disc is a diagnostic. `key.tsv` maps the bracketed base-36 tag to source ID, layout and text.
Numbers are assigned in sorted file and row order across 13,883 pending fields. The two inline
world-map buttons in [virtual table 99999](text.md) get compact [MY] and [MN] tags. Rebuild this key
after changing assignments. Literal ASCII, test data and placeholders remain as extracted.
The marker writer retains printf arguments and carries delay codes at the end of the sample.
`verify` reads the disc back, checks every marked table against its expected bytes and compares
the raw duplicates, 65532 item member and CELF members. It checks both font tables too.

`check` performs the same verification and exports `text.tsv` and `widths.tsv` for the skill's
`boxes.py`. All pending rows participate, including tables without a confirmed caller.
`docs/boxes.tsv` has the standard five fields followed by visible lines and maximum characters
per line (0 for pixel-only). `tools/marker.py:group` splits shared tables by field.
Mixed tables use zero-based row numbers in `WIDGETS`. The main text is at 12 + 260 times that number.
Secondary fields such as help text keep their separate budgets. Unassigned UI rows get separate groups
and fail the gate. Reused names take the narrower limit. A shot measures a widget, not every use of it.

`python -X utf8 tools/marker.py stress` writes and verifies a separate `stress.iso` with filled
samples for known layouts. Regenerate its states with `python -X utf8 tools/debug/scenes.py --iso
work/qa/marker/stress.iso --out work/qa/marker/stress --only camp,camp_items,camp_equip,camp_style,camp_info,camp_config,dialogue`.
Then run `python -X utf8 tools/debug/windows.py --stress --cold profile flight monster upgrade smith camp charm styles fortune prompt conversation`.
The cold option starts in field 15 and opens camp in the same slot as the submenu tests.
The short unit marker in stress is 1Ui for [19U]. Upgrade signs use the actual ASCII + and -.

Read the filled probes as well as the short ones. For instance, a 120 px material name in Upgrade
ran into the count. Use 106 px and allow for two digits. The stat change sign starts three pixels
too early for a 32 px stat label. The rightmost world-map legend starts at x455, leaving only 23 px
with a two-pixel margin. The longer map description lost its ending even though the pixels fit.
The monster book cut off the third line of a 90-byte sample. The status biography also lost part of
its third line and all later rows. `marker.DISPLAY_BYTES` adds a total length limit on top of line
count, pixel width and the native 24-character wrap. Treat these as tested safe lengths. To expand
them, first test a longer numbered sample and check the last row, even if the last baseline fits.

`saves` loads the new save into PPSSPP's slot picker. In `save/slot230.png`, TITLE is [1FC],
SAVEDATA_TITLE is [1FF] with a location, time and money, and SAVEDATA_DETAIL is [1FH] with
a character, level and HP. The same tags are present in the save's PARAM.SFO. Preserve printf
arguments in order. `marker.expand` uses full-width name samples and wide numeric values for
the width check. The firmware uses a different font. Check the final save again in PPSSPP.

## Font and wrapping (verified)

Use the disc's proportional NormalFont as-is. No new font is distributed. Both inflated preloads
contain a packed MrtsEngine.u. Its physical data omits much of the logical Unreal file including script
sources. Don't use unadjusted export offsets. Search for four little-endian words 7204, 13, 13, 4.
Compact count 374608, then 7204 glyphs with 13 four-byte rows each (two bits per pixel).
Compact count 7204, then one advance byte per glyph. In the original inflated CELFGM the glyph
array starts at 1337946 and advances at 1712556. In CELFID advances start at 1720782.

The 94 non-dollar printable ASCII advances match the in-game ruler. `python -X utf8
tools/debug/measure.py --widths` reads the top stroke of each trademark in `proof/ascii0..6.png`
and calibrates against `proof/spacing.png`. The trademark is byte 7C (15 px), space is 4 px,
i is 3 px, W is 10 px, digits are 7 px. Avoid pipe, backslash (yen) and literal dollar in English.
Dollar introduces commands. The price test in `proof/dollar.png` lost the rest of the text.
Preserve the original `$n` and `$Dnn` syntax where appropriate.

Intro 1944 wraps every 24 Latin characters regardless of width. `proof/ruler.png` shows three
lines of 24 digits and `stress/dialogue.png` includes 24 Ws. The six-line test stays on First through
Third after the first press (`proof/more.png`), advances to Fourth through Sixth (`proof/more1.png`)
and then changes to the next string. Instructor 11463:12 uses two visible lines of 24.
Other messages use the smaller chat budget until their caller is known. Use the list limit for
choices, including 11463:1,2,5,6. Flag additional choices during translation.

Rows in boxes.tsv describe one screen. The eight-line SetChatText probes with and without a portrait
reach Seven and Last in the two-row viewport before confirm. Timing and wait behaviour depend on the
caller. Keep the conservative single-screen lint until a longer translation is tested through its last
line. For long rows use the page size when wrapping and verify the actual pauses in context.

## Additional routes and findings

- `tools/debug/windows.py` finds loaded Unreal functions by owner, name and signature, then calls
  existing field window methods on Triangle instead of reopening camp. Changes live only in the
  emulator. Each probe reloads the camp state. The smith needs CreateOrderData and order group 1.
  Use `measure.py smith` after `windows.py smith`. The order body appears at the bottom and the
  targets at the right. The next dialog after accepting is a cancellation prompt. The order page's
  NotifyfromMessageBox branch for nMsgBox 5 passes QuestPlotText to SetChatText with speaker -1.
  `windows/hint.png` exercises that method with the hint marker.
- `windows.py monster` takes the discovered branch of the list builder so both the monster name
  and description are visible. `proof/charm_detail.png` uses normal controls.
- `windows.py npc conversation advice gift friendship` tests the game's SetChatText with the
  corresponding markers, with and without a portrait. `prompt` and `choices` use ShowMessageBox
  and ShowListBox. The extra probes use matching controls and tagged text from the key. They measure
  the available space even where a shop, road sign or other event has no known normal route.
  Loading the inn with only one party member left gift and chat inactive.
- The original `battle` route only exercises the field HUD. `marker_tour.py field battle` walks up
  to the instructor in 1717 and uses the dojo to get real combat. The naked ShowGymWindows call
  in field 15 had no dojo data. Practice needs money and a previous grade token. `dojo.py` finds
  MrtsDataManager using the initial balance and PartyData back-reference. Money at +840 hex,
  inventory pointer +844, gym record +330, required items +34c, grade +364. For this instructor
  set 500000 Sid and substitute item 542 in slot 0 in RAM. No edited save or disc code.
  `practice/step6.ppst` is in the fight. `combat.ppst` has Triangle commands. The style name
  starting at x166 spills past x253. Keep the shorter HUD limit even though camp allows 144 px.
- `windows.py flight` shows the world map and calls WorldMapRun with character 0 and nodes 7 and 8.
  The list stores Name as Caption and Description as HelpText. BeforePaint normally hides the help
  strip. Setting its visibility argument in RAM reveals [1N1] above the map. Circle shows the node,
  suffix [2OO] and the two inline buttons. Scanning the loaded UFunctions for Japanese StringConst
  operands found these two in MrtsFieldMapWindow.WorldMapRun. Both inflated CELFs contain the pair.
- The Japanese camp tabs, sort label and elemental icons on marker screens are texture text already
  in the graphics survey. Location markers are from 1643. Gallery thumbnails and full screen both
  displayed the second caption (29090@279). Keep the same caption budget on the first field.
- Candidate disused UI tables 2380, 2382, 2459, 2789 and 2792 lack the literal .tui paths present
  for the other eleven keys in the ELF. The visible character, style and skill names tested so far
  came from 460, 468 and 466. The loaded data manager has named lookup methods for map, pilot,
  sign, store, smith, gym, divination, field and battle text. No separate legacy name lookup was
  identified. Keep these real names and samples translatable under the equivalent UI limits.
