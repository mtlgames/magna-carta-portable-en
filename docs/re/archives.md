# Disc archives (SMPF)

Tool: `tools/smpf.py`. Paths are in `PSP_GAME/USRDIR`.

## SMPF (`SHIP.PPS`, `SHIP1.PPS`, `MUSIC.PPS`) - verified by unpacking

| Offset | Content |
|---|---|
| 0 | `SMPF`, u32 entry count (SHIP 9518, MUSIC 4348) |
| 0x800 | count x u16 key, ascending |
| next 0x800 boundary (SHIP 0x5800, MUSIC 0x3000) | count x (u32 start sector, u32 stored length), same order as the keys |
| after | entries, each starting on a sector |

- A SHIP entry is either **raw** (string tables and other records, see text.md) or **zlib chunks**: repeated
  (u32 size, u32 packed size, zlib stream), size 0x14000 except the last. Inflated: name[0x80]
  (`../Textures/00000008.utx`), u32, then the file. A bundle can contain multiple files. For the text
  members verified below the u32 gives that member's byte length. Do not assume this for textures or emitters.
- MUSIC entries are raw RIFF/WAVE (ATRAC3).
- `SHIP.PPS` = `SHIP1.PPS` byte for byte: write both. EBOOT names both paths.
- Entries 25, 192, 318 and 7694 are truncated on the disc. These are map 81 and emitters 700, 1120 and 14720.
  Their last zlib streams extend 7804, 8145, 2839 and 2842 bytes beyond the stored lengths respectively.
  The next sector already belongs to another entry. Preserve these four entries verbatim.

## CELFGM.LIX / CELFID.LIX - verified by inflating

The same chunk format over the whole file (52 / 53 chunks). Each inflated preload contains 18 text members
with a 132-byte header per member. Four are exclusive to the preloads and 14 are identical to raw SHIP
tables. See [text.md](text.md) for the keys. The 284,534-byte raw table at key 953 is also the first
member of SHIP entry 9515 (key 65532). Both SHIP archives contain the raw and bundled copies, for six
physical item copies including the preloads. Class data starts immediately after the bundled item member.
`tools/textbank.py` checks member lengths and rewrites only the named text members.

## Identity build (verified)

`python -X utf8 tools/build.py --identity` reads the verified ISO directly. SHIP's 9518 keys are sorted,
but the payloads are in a different order. Rebuild in ascending sector order starting at sector 49, zero-pad
to sector boundaries and write new sector/length pairs back in key order. All 6139 intact packages and both
CELF files recompress exactly with zlib level 1 and 0x14000-byte input chunks. The build also regenerates
710 message tables and preserves 2665 raw entries and the four truncated entries. It writes the result to both
SHIP paths, reinserts the encrypted EBOOT unchanged, then compares the entire output with the original ISO.

## Space

Rewrite the archive and its table. **Verified** on the phase 5 marker disc: SHIP shrank by 36 sectors.
9,503 entries moved within SHIP. Table 1944 moved from sector 2106 (566 bytes) to 2100 (548 bytes).
Its markers displayed during New Game. The outer LBAs did not move on that build.
`iso9660.patch` appends a file that outgrows its original allocation. Test that case separately on growth.

## Other disc files

- `SYSDIR/EBOOT.BIN` encrypted `~PSP`; `pyeboot.decrypt(src, out)` gives the ELF (`work/unpacked/EBOOT.ELF`).
  **verified**. `BOOT.BIN` is zeros. The ELF holds no Japanese strings (Shift-JIS and UTF-8 scan).
- Engine: Unreal Engine 2 (package version 118, licensee 14; maps 11).
