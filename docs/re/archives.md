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
  (`../Textures/00000008.utx`), u32, then the file. The u32 is not the inflated length; meaning unknown.
- MUSIC entries are raw RIFF/WAVE (ATRAC3).
- `SHIP.PPS` = `SHIP1.PPS` byte for byte: write both. EBOOT names both paths.
- Entries 25, 192, 318: the last chunk runs past the stored length, so it cannot be inflated. Map 81, emitter 700
  and one more. **Unexplained**; copy them unchanged.

## CELFGM.LIX / CELFID.LIX - verified by inflating

The same chunk format over the whole file (52 / 53 chunks). Inflated: preload set (ini files, `Core.u` ..
`MrtsGame.u`, a mesh, texture 14366, `Item/00000953.itm`, maps). **The item file is a second copy of SHIP entry
9515**: translate both.

## Space

No fixed free space is needed: rewrite the archive and its table, and `iso9660.patch` appends a file that grew
to the end of the image. **Guess** until a resized entry boots (phase 3/5): that the EBOOT keeps no sector numbers of
its own.

## Other disc files

- `SYSDIR/EBOOT.BIN` encrypted `~PSP`; `pyeboot.decrypt(src, out)` gives the ELF (`work/unpacked/EBOOT.ELF`).
  **verified**. `BOOT.BIN` is zeros. The ELF holds no Japanese strings (Shift-JIS and UTF-8 scan).
- Engine: Unreal Engine 2 (package version 118, licensee 14; maps 11).
