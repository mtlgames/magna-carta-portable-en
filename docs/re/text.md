# Text

## Encoding - verified

Shift-JIS (cp932). No custom table. Control codes in string tables: `$n` line break (8362 uses), `$D` (16 uses,
meaning not checked). `\x00` and one tab occur.

## String tables (dialogue, events, menus) - verified by roundtrip

Raw SHIP entries. `tools/msg.py` `parse`/`build`:

    u32 count; count x (u32 id, u32 offset, u32 length); u32 pool size; pool

Strings are not NUL terminated; offset is into the pool. **This is the whole pointer format**, local to each entry.
710 tables, keys 106-22862, 8027 strings (6855 unique); all 710 rebuild byte for byte. 26 strings in a few of
them (first: entry 31) are not Shift-JIS: exclude them at extract time (phase 4).

## Other text (formats to decode in phase 4)

- 274 other raw entries hold Japanese: fixed-size records. Commonest first u32 is 31 (148 entries); others 1, 3, 5,
  6, 27, 34, -1.
- `Item/00000953.itm` (SHIP entry 9515, key 65532, zlib; copy in the CELF files): u32 count 479, then records with
  NUL-padded name and description.
- UnrealScript packages, EBOOT: no Japanese found. UI labels are textures (graphics.md).

## Font - open (phase 5)

The EBOOT imports no sceFont/libfont, and no inline texture is a glyph page. `JIS2UCS.BIN` and the script names
`KatakanaFont`, `NormalFont1..3` are leads. Find the glyph source by dumping VRAM with dialogue on screen.
