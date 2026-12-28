# Marker build and screen measurements

## Reproduce from the repo root

Run emulator jobs in the background. Finish one before rebuilding the same ISO.

    python -X utf8 tools/build.py --marker
    python -X utf8 tools/marker.py verify
    python -X utf8 tools/debug/marker_tour.py boot probes menus gallery field battle
    python -X utf8 tools/marker.py check

All paths below are under `work/qa/marker/`. The tour accepts individual steps. Each step was exercised
during discovery. The combined driver still needs a complete rerun. A step that loads states requires the
same build as the step that made them. `boot` runs the 3600 s smoke and generates the cold states.
`probes` and `menus` require `boot`. `battle` needs `field`. The shots are local, like the scene states.

The marker disc is a diagnostic. `key.tsv` maps the bracketed base-36 tag to source ID, layout and text.
Numbers are assigned in sorted file and row order across all 13,883 pending fields. Rebuild this key
after changing assignments. Literal ASCII, test data and placeholders remain as extracted.
The marker writer retains printf arguments and carries delay codes at the end of the sample.
`verify` reads the disc back, checks every marked table against its expected bytes and compares
the raw duplicates, 65532 item member and CELF members. It checks both font tables too.

`check` performs the same verification and exports `text.tsv` and `widths.tsv` for the skill's
`boxes.py`. All pending rows participate, including tables without a confirmed caller.
`docs/boxes.tsv` has the standard five fields followed by visible lines and maximum characters
per line (0 for pixel-only). `tools/marker.py:group` splits shared tables by field.
The current budgets describe the tested layouts. Unassigned UI rows get separate groups and fail
the gate. Additional runtime variants, variable expansion and paging still need work before translation.

`python -X utf8 tools/marker.py stress` writes and verifies a separate `stress.iso` with filled
samples for known layouts. Regenerate its states with `python -X utf8 tools/debug/scenes.py --iso
work/qa/marker/stress.iso --out work/qa/marker/stress --only camp,camp_items,camp_equip,camp_style,camp_info,camp_config,dialogue`.
The first pass through these seven screens filled the help strip, config and info buttons, equipment
slots, camp headings and a three-line intro. Limits have since changed, especially item and style.
Redo the stress tour with final limits. The short unit marker in stress is 1Ui for [19U].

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
lines of 24 digits and `stress/dialogue.png` includes 24 Ws. Instructor table 11463 uses two
visible lines of 24. The dialogue viewer tests a 240-byte input but only proves the first screen.
Don't use that to infer a total length or paging rule. Separate the other message tables by caller.
An article that needs several pages must be tested through its final line.

## Additional routes and findings

- `tools/debug/windows.py` finds loaded Unreal functions by owner, name and signature, then calls
  existing field window methods on Triangle instead of reopening camp. Changes live only in the
  emulator. Each probe reloads the camp state. The smith needs CreateOrderData and order group 1.
  Use `measure.py smith` after `windows.py smith`. The order body appears at the bottom and the
  targets at the right. The next dialog after accepting is a cancellation prompt, not the hint.
- `windows.py monster` takes the discovered branch of the list builder so both the monster name
  and description are visible. `proof/charm_detail.png` uses normal controls.
- `windows.py npc conversation advice gift friendship` tests the game's SetChatText with the
  corresponding markers, with and without a portrait. `prompt` and `choices` use ShowMessageBox
  and ShowListBox. These prove the layouts. Which rows actually reach each one still needs tracing.
  Loading the inn with only one party member left gift and chat inactive.
- The original `battle` route only exercises the field HUD. `marker_tour.py field battle` walks up
  to the instructor in 1717 and uses the dojo to get real combat. The naked ShowGymWindows call
  in field 15 had no dojo data. Practice needs money and a previous grade token. `dojo.py` finds
  MrtsDataManager using the initial balance and PartyData back-reference. Money at +840 hex,
  inventory pointer +844, gym record +330, required items +34c, grade +364. For this instructor
  set 500000 Sid and substitute item 542 in slot 0 in RAM. No edited save or disc code.
  `practice/step6.ppst` is in the fight. `combat.ppst` has Triangle commands. The style name
  starting at x166 spills past x253. Keep the shorter HUD limit even though camp allows 144 px.
- The Japanese camp tabs, sort label and elemental icons on marker screens are texture text already
  in the graphics survey. Location markers are from 1643. Gallery thumbnails and full screen both
  displayed the second caption (29090@279), leaving the first field's use unresolved.
- Candidate disused UI tables 2380, 2382, 2459, 2789 and 2792 lack the literal .tui paths present
  for the other eleven keys in the ELF. The visible character, style and skill names tested so far
  came from 460, 468 and 466. Check computed loads before marking any legacy rows as data.
