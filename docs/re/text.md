# Text

## Phase 4 extraction

`python -X utf8 tools/extract.py dump` creates missing files only. Each `script/NNNNN.json` is a list in
table order, keyed by the five-digit file number. `python -X utf8 tools/extract.py check` verifies the
original ISO hash, decodes the tables again, checks the committed source fields, encodes each saved
`jp` string and compares the rebuilt tables and bundle contents byte for byte. It permits edits to
`en`, notes and box assignments. The original offset always points into the uncompressed table.

Verified totals including the phase 5 map operands are 992 populated tables, 14,825 rows and
715,070 string bytes excluding fixed padding.
Keep repeated lines separate by ID. The two occurrences of a line can have different speakers or boxes.
Translation is pending on 13,885 rows. The remaining 940 have `status: data`. These preserve ASCII
(including English, numbers, spaces and question-mark placeholders), empty messages and two test pools.
Check placeholders for visibility during marker QA. Japanese punctuation-only strings are included.

## Encoding and messages — verified by roundtrip

The game uses Windows Shift-JIS (CP932). `tools/textbank.py` builds the codec for `tools/tbl.py` from
canonical mappings. Leading and trailing blanks, including fullwidth spaces, are significant. Special cases

- `$n` is a line break (8,362 in messages, 3,138 in fixed fields). Preserve the 16 `$D` commands with
  their digits until their meaning is known. `1954:9` starts with a tab, stored as `[09]`.
- CP932 also encodes 靑 as `[FB][F2]` and 賴 as `[FB][AE]`. See the readable notes on `2459@6252`,
  `2459@6772` and `2789@30432`. Translate these letters as part of the name, without copying the escapes.
- Tables 356, 358 and 443 contain Korean dialogue (CP949). Use the same source codec for the entire
  table, including rows that coincidentally decode in CP932. Table 218 is a Korean field-event test
  padded with six NULs. The concatenated pool of 106 decodes as CP949 test text but some pointers split
  characters. Keep its ten original slices as raw hex escapes.

710 raw SHIP message tables, 8,027 records. Each has a little-endian u32 count, that many u32 triples
of ID, pool offset and length, then a u32 pool size and the pool itself. IDs such as `1944:6` use the
SHIP key and original ID, matching the debug viewer. Lengths are explicit. `msg.build` regenerates
all pointers and lengths in record order. All pools match exactly, with no aliases, gaps or interior targets.

## Fixed records — verified by layout, padding and roundtrip

11,345 slots, of which 6,798 are filled. Empty slots must be all zero and get no translation row.
This includes the entirety of the text fields in 3419 and 16863. Fixed IDs use key and decimal offset,
e.g. `953@12`. `max` is the field size minus one byte for the NUL. Treat it as a storage ceiling.
Pixel widths and which slots are actually drawn still need in-game checks.

Ordinary tables start with two little-endian u32s (count, tag). Match both tag and exact record stride.
Each pair in the last column is the offset from record start and the padded byte size.

| Content | Tag | Stride | Fields |
|---|---:|---:|---|
| UI, menus and short lines | 2 | 260 | 4/128, 132/128 |
| Items (953) | 25 | 594 | 4/255, 331/255 |
| Orders (2106) | 12 | 560 | 8/80, 88/240, 328/200 |
| Gift responses (3531) | 23 | 822 | 8/70, repeated 11 times at 74-byte intervals |
| Friendship | 4 | 2052 | 4/512, repeated four times |
| Dojo | 14 | 564 | 4/256, 308/256 |
| Compendium | 5 | 526 | 8/255, 271/255 |
| Advice | 9 | 548 | 32/512 |
| Characters (460) | 11 | 299 | 4/255 |
| Abilities (466) | 7 | 192 | 4/40, 64/128 |
| Styles (468) | 22 | 251 | 4/100, 184/67 |
| Locations (1643) | 11 | 132 | 4/25, 45/87 |

Conversation tables have three header words (group, count, 5), then 532-byte records with a 512-byte
field at +16. Another 148 tables start with (31, 1) and occupy 12,328 bytes each. Their NPC lines are
in 512-byte slots at absolute offsets 20 and 9756 (ten and five slots). Intervening zero ranges at 5144
and 7708 are checked as five and four blank slots respectively. Their purpose is unverified.

## Physical copies and coverage

Both SHIP archives have 3,375 raw entries each. The gate compares the directories and every raw entry,
checks for unclaimed Shift-JIS runs and ASCII words, and verifies SHIP key 65532 in both archives.
That bundle contains a second copy of 953. Both CELF files contain copies of 682, 953, 1238, 1239,
1240, 1249, 1255, 2381, 2788, 3591, 6460, 6461, 9962 and 11012, plus the four preload-only tables
460, 466, 468 and 1643. Each set must match the canonical source. Use `textbank.rebuild` for individual
tables and `textbank.rebuild_bundle` on inflated 65532 and both inflated CELFs.

Virtual table 99999 contains two inline StringConst operands in MrtsFieldMapWindow.WorldMapRun.
These have no SHIP key. Concatenate the two NUL-terminated payloads for extraction. The first begins at
2784686 in inflated CELFGM and 2828496 in CELFID. The second begins 36 bytes later. The preceding
opcode is 1F, the next instruction is a float constant -1. The operands take exactly four and six bytes
before the NUL. `textbank.rebuild` pads short translations with spaces inside the string, since the
VM would interpret any padding after the NUL as instructions. Always pass the preload basename
to `rebuild_bundle`. Both files are checked against the same virtual table.

The phase 4 survey also searched unpacked packages, available portions of truncated entries, preloads
and the decrypted ELF for kana runs, names from 2792 and embedded file paths. Name hits led to the item
and preload copies above. Binary image and mesh data also produce spurious kana runs. The ELF has file
paths. No additional script tables were identified there. The gate covers the identified tables, not
graphics, movie subtitles, code-generated labels or text in a still unknown encoding.

## Joined messages

The scripts join pieces with UnrealScript's `$` (bytecode 70), which adds no blank: every blank must be in the English.
`tests/test_joined.py` holds the joined messages. Read from the bytecode in `CELFGM.bin` and a RAM dump of the camp:

- Style learned in the field: name, 1255@5732, style, 1255@7292 (bytecode at 0x217F20 in `CELFGM.bin`).
- Stat raised: name, 1255@7552, stat, 1255@7812, number, 1255@8072 (14 copies from 0x218017).
- Save size: 1240@62152 is a line of its own; the next is the size, then 1240@62412 (0x2B3400-0x2B3600). The only size
  string in the EBOOT is "320 KB", without a blank at the end.
- No caller found for the money loss (1255@3132, 1255@3392) or the dojo style (1249@5992, 1249@6252): their joins are
  inferred from the Japanese. Check them in phase 8.

## Line breaks

**verified** in the running game (RAM-patched texts, then the stress ISO with the patched EBOOT).

- Every message window is `MrtsDynamicTextArea`. `AddText` calls native `execSetAutoNewLine` (vaddr 0x1D0B50, worker
  0x1CF05C), which inserted `$N` after 24 characters of any width. The constant sits at seven places;
  `tools/eboot.py` raises it from 24 to 96, so only our own `$n` breaks count.
- `$n` and `$N` start a row. When all three rows are full the engine inserts `$W$E` (wait for circle, erase): text of
  any length pages by itself. Callers pass delay and wait -1.0, which means wait for the button. Earlier probes passed
  0 or 1.0 and advanced by themselves: a test artefact.
- Codes: `$D`nn delay, `$I` interval, `$C` colour, `$W` wait, `$E` erase.
- `tools/fit.py` lays the English out: `$n` in `script/` is a wanted break, `$n$n` a wanted page break; it wraps to the
  box's pixels, evens out the rows and pads a short page to three rows. Text with `%` and one-row boxes stay as written.
- Fixed fields still have byte limits (`max`): conversation 511, gift 69, ui 127, order 239, hint 199.

## Font

The original NormalFont supports proportional ASCII. [Marker findings](marker.md) give the physical font
layout, glyph test, screen variants and restrictions on English punctuation.
