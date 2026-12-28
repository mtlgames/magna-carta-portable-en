"""Rebuild Magna Carta Portable from the verified UMD. Phase 3 applies no edits."""
import argparse
import hashlib
from collections import Counter
from pathlib import Path

import check_rom
import iso9660
import msg
import smpf

ROOT = Path(__file__).resolve().parents[1]
ISO = ROOT / "rom/Magna Carta Portable.iso"
OUTPUT = ROOT / "build/magna-carta-portable_en.iso"
SHIP = "/PSP_GAME/USRDIR/SHIP.PPS"
SHIP1 = "/PSP_GAME/USRDIR/SHIP1.PPS"
PRELOADS = ("/PSP_GAME/USRDIR/CELFGM.LIX", "/PSP_GAME/USRDIR/CELFID.LIX")
EBOOT = "/PSP_GAME/SYSDIR/EBOOT.BIN"
# The final zlib stream runs beyond the entry on the original disc (index -> key).
TRUNCATED = {25: 81, 192: 700, 318: 1120, 7694: 14720}


def rebuild_ship(f, base):
    counts = Counter()

    def rebuild_entry(i, key, data):
        if i in TRUNCATED:
            if key != TRUNCATED[i]:
                raise ValueError(f"unexpected key {key} at truncated entry {i}")
            counts["truncated"] += 1
            return data
        if data[8:10] == b"\x78\x01":
            counts["packages"] += 1
            return smpf.deflate(smpf.inflate(data))
        strings = msg.parse(data)
        if strings is not None:
            counts["tables"] += 1
            return msg.build(strings)
        counts["raw"] += 1
        return data

    archive = smpf.repack(f, base, rebuild_entry)
    if counts != dict(packages=6139, tables=710, truncated=4, raw=2665):
        raise ValueError(f"unexpected SHIP inventory: {counts}")
    print(f"SHIP and SHIP1: {sum(counts.values())} entries each, {dict(counts)}", flush=True)
    return archive


def build(output):
    check_rom.check()
    with ISO.open("rb") as f:
        files = {path: (lba * 2048, size) for path, lba, size, _ in iso9660.listing(f)}

        def read(path):
            offset, size = files[path]
            f.seek(offset)
            return f.read(size)

        # Both SHIP paths contain the same archive. The whole-image comparison tests both copies.
        ship = rebuild_ship(f, files[SHIP][0])
        replacements = {SHIP: ship, SHIP1: ship, EBOOT: read(EBOOT)}
        for path in PRELOADS:
            replacements[path] = smpf.deflate(smpf.inflate(read(path)))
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
    parser.add_argument("--identity", action="store_true", help="rebuild without edits and compare with the dump")
    args = parser.parse_args()
    build(OUTPUT)
    if args.identity:
        verify_identity(ISO, OUTPUT)
