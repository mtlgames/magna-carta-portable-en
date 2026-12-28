"""SMPF archives (SHIP.PPS, MUSIC.PPS). Layout: docs/re/archives.md.

    python -X utf8 tools/smpf.py work/disc/PSP_GAME/USRDIR/SHIP.PPS work/unpacked/ship
"""
import os
import struct
import sys
import zlib

SECTOR = 0x800
CHUNK = 0x14000


def table_offset(count):
    return SECTOR + (2 * count + SECTOR - 1) // SECTOR * SECTOR


def directory(f, base=0):
    """[(key, sector, stored_length)] in table order. `base`: the archive's offset in `f` (inside an ISO)."""
    f.seek(base)
    magic, count = struct.unpack("<4sI", f.read(8))
    if magic != b"SMPF":
        raise ValueError("not an SMPF archive")
    f.seek(base + 0x800)
    keys = struct.unpack("<%dH" % count, f.read(2 * count))
    table = table_offset(count)
    f.seek(base + table)
    raw = f.read(8 * count)
    return [(k, *struct.unpack_from("<II", raw, i * 8)) for i, k in enumerate(keys)]


def repack(f, base, transform):
    """Rebuild the index and body. transform(index, key, stored_bytes) returns new stored bytes."""
    entries = directory(f, base)
    count = len(entries)
    table = table_offset(count)
    out = bytearray(table + count * 8)
    struct.pack_into("<4sI", out, 0, b"SMPF", count)
    out.extend(bytes(-len(out) % SECTOR))
    # Keys stay in directory order, but sectors follow the physical order of the original.
    for i in sorted(range(count), key=lambda i: entries[i][1]):
        key, sector, stored = entries[i]
        f.seek(base + sector * SECTOR)
        data = f.read(stored)
        if len(data) != stored:
            raise ValueError(f"short read in SMPF entry {i}")
        data = transform(i, key, data)
        struct.pack_into("<H", out, SECTOR + i * 2, key)
        struct.pack_into("<II", out, table + i * 8, len(out) // SECTOR, len(data))
        out.extend(data)
        out.extend(bytes(-len(data) % SECTOR))
    return out


def deflate(data):
    """Encode a SHIP package or CELF preload as level-1 zlib chunks."""
    out = bytearray()
    for start in range(0, len(data), CHUNK):
        part = data[start : start + CHUNK]
        packed = zlib.compress(part, 1)
        out.extend(struct.pack("<II", len(part), len(packed)))
        out.extend(packed)
    return bytes(out)


def inflate(blob):
    """Chunks of (u32 size, u32 packed size, zlib stream) back to back."""
    out, pos = [], 0
    while pos < len(blob):
        size, packed = struct.unpack_from("<II", blob, pos)
        chunk = zlib.decompress(blob[pos + 8 : pos + 8 + packed])
        if len(chunk) != size:
            raise ValueError("bad chunk size")
        out.append(chunk)
        pos += 8 + packed
    return b"".join(out)


def split(data):
    """A SHIP entry is name[0x80] + u32 + package -> (name, u32, package)."""
    name = data[:0x80].split(b"\0")[0].decode("ascii")
    return name, struct.unpack_from("<I", data, 0x80)[0], data[0x84:]


def main(src, out):
    os.makedirs(out, exist_ok=True)
    with open(src, "rb") as f, open(os.path.join(out, "index.tsv"), "w", encoding="utf-8") as index:
        index.write("i\tkey\tsector\tstored\tname\tsize_field\tlength\n")
        for i, (key, sector, stored) in enumerate(directory(f)):
            f.seek(sector * 0x800)
            name, field, body = split(inflate(f.read(stored)))
            base = name.replace("\\", "/").split("/")[-1]
            with open(os.path.join(out, base), "wb") as g:
                g.write(body)
            index.write(f"{i}\t{key}\t{sector}\t{stored}\t{name}\t{field}\t{len(body)}\n")


if __name__ == "__main__":
    main(*sys.argv[1:3])
