"""Rebuild Magna Carta Portable from the verified UMD."""
import argparse
import hashlib
import sys
from collections import Counter
from pathlib import Path

import check_rom
import eboot
import gfx_insert
import iso9660
import msg
import smpf
import textbank
from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
import sfo

ROOT = Path(__file__).resolve().parents[1]
ISO = ROOT / "rom/Magna Carta Portable.iso"
OUTPUT = ROOT / "build/magna-carta-portable_en.iso"
MARKER = ROOT / "work/qa/marker/marker.iso"
SHIP = "/PSP_GAME/USRDIR/SHIP.PPS"
SHIP1 = "/PSP_GAME/USRDIR/SHIP1.PPS"
PRELOADS = ("/PSP_GAME/USRDIR/CELFGM.LIX", "/PSP_GAME/USRDIR/CELFID.LIX")
EBOOT = "/PSP_GAME/SYSDIR/EBOOT.BIN"
PARAM = "/PSP_GAME/PARAM.SFO"
# The final zlib stream runs beyond the entry on the original disc (index -> key).
TRUNCATED = {25: 81, 192: 700, 318: 1120, 7694: 14720}


def rebuild_ship(f, base, tables=None, textures=None):
    counts = Counter()
    textures = textures or {}

    def rebuild_entry(i, key, data):
        if i in TRUNCATED:
            if key != TRUNCATED[i]:
                raise ValueError(f"unexpected key {key} at truncated entry {i}")
            counts["truncated"] += 1
            return data
        if data[8:10] == b"\x78\x01":
            counts["packages"] += 1
            if i in textures:
                counts["textures"] += len(textures[i])
                if key == 65532:
                    raise ValueError("a redrawn texture shares the text bundle")
                return gfx_insert.patch_package(data, textures[i])
            if tables is not None:
                if key == 65532:
                    return smpf.deflate(textbank.rebuild_bundle(smpf.inflate(data), tables))
                return data
            return smpf.deflate(smpf.inflate(data))
        if tables is not None and key in tables:
            counts["tables" if msg.parse(data) is not None else "raw"] += 1
            return tables[key]
        strings = msg.parse(data)
        if strings is not None:
            counts["tables"] += 1
            return msg.build(strings)
        counts["raw"] += 1
        return data

    archive = smpf.repack(f, base, rebuild_entry)
    want = dict(packages=6139, tables=710, truncated=4, raw=2665)
    if textures:
        want["textures"] = sum(map(len, textures.values()))
    if counts != want:
        raise ValueError(f"unexpected SHIP inventory: {counts}")
    print(f"SHIP and SHIP1: {sum(counts.values())} entries each, {dict(counts)}", flush=True)
    return archive


def build(output, tables=None, gfx=False):
    check_rom.check()
    with ISO.open("rb") as f:
        files = {path: (lba * 2048, size) for path, lba, size, _ in iso9660.listing(f)}

        def read(path):
            offset, size = files[path]
            f.seek(offset)
            return f.read(size)

        # Both SHIP paths contain the same archive. The whole-image comparison tests both copies.
        ship = rebuild_ship(f, files[SHIP][0], tables, gfx_insert.textures() if gfx else None)
        replacements = {SHIP: ship, SHIP1: ship,
                        EBOOT: read(EBOOT) if tables is None else eboot.patch(read(EBOOT))}
        for path in PRELOADS:
            blob = smpf.inflate(read(path))
            if tables is not None:
                blob = textbank.rebuild_bundle(blob, tables, Path(path).name)
            replacements[path] = smpf.deflate(blob)
        if gfx:
            replacements.update(gfx_insert.disc_files(files))
            replacements[PARAM] = sfo.set_str(read(PARAM), "TITLE", "Magna Carta Portable")
    output.parent.mkdir(parents=True, exist_ok=True)
    iso9660.patch(ISO, output, replacements)
    print(f"Built {output}", flush=True)


def verify_identity(original, rebuilt):
    """Compare every byte including directory records, sector padding and the end of the disc."""
    sha1 = hashlib.sha1()
    offset = 0
    with original.open("rb") as src, rebuilt.open("rb") as dst:
        while True:
            a, b = src.read(8 << 20), dst.read(8 << 20)
            if a != b:
                first = next((i for i, pair in enumerate(zip(a, b)) if pair[0] != pair[1]), min(len(a), len(b)))
                raise ValueError(f"identity failed at disc offset {offset + first:#x}")
            if not b:
                break
            sha1.update(b)
            offset += len(b)
    print(f"Byte-identical: {offset:,} bytes, SHA-1 {sha1.hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--identity", action="store_true", help="rebuild without edits and compare with the dump")
    modes.add_argument("--marker", action="store_true", help="insert box probes and export the marker key")
    args = parser.parse_args()
    if args.marker:
        import marker
        build(MARKER, marker.tables())
    elif args.identity:
        build(OUTPUT)
        verify_identity(ISO, OUTPUT)
    else:
        import insert
        build(OUTPUT, insert.tables(), gfx=True)
