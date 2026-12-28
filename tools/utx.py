"""Textures stored inline in the PSP Unreal packages. Layout: docs/re/textures.md.

    python -X utf8 tools/utx.py work/gfx/utx     # one PNG per unique inline texture + index.tsv
"""
import hashlib
import os
import re
import struct
import sys

from PIL import Image

import smpf

SHIP = "work/disc/PSP_GAME/USRDIR/SHIP.PPS"


def compact(b, p):
    """Unreal compact index at p -> (value, next p)."""
    first = b[p]
    p += 1
    value = first & 0x3F
    if first & 0x40:
        shift = 6
        while True:
            x = b[p]
            p += 1
            value |= (x & 0x7F) << shift
            shift += 7
            if not x & 0x80:
                break
    return (-value if first & 0x80 else value), p


def encode(value):
    """A non-negative number as a compact index."""
    out = [value & 0x3F]
    value >>= 6
    if value:
        out[0] |= 0x40
        while value:
            out.append(value & 0x7F)
            value >>= 7
            if value:
                out[-1] |= 0x80
    return bytes(out)


def tables(b):
    """(names, [(class, name, size, offset)] exports) of a package stream."""
    name_count, name_off, export_count, _, import_count, _ = struct.unpack_from("<6I", b, 12)
    p, names = name_off, []
    for _ in range(name_count):
        n, p = compact(b, p)
        names.append(b[p : p + n - 1].decode("latin1"))
        p += n + 4
    imports = []
    for _ in range(import_count):
        _, p = compact(b, p)
        _, p = compact(b, p)
        name, p = compact(b, p + 4)
        imports.append(names[name])
    exports = []
    for _ in range(export_count):
        cls, p = compact(b, p)
        _, p = compact(b, p)
        name, p = compact(b, p + 4)
        size, p = compact(b, p + 4)
        offset = 0
        if size:
            offset, p = compact(b, p)
        exports.append((imports[-cls - 1] if cls < 0 else cls, names[name], size, offset))
    return names, exports


def textures(b):
    """[(data offset, width, height, palette bytes or None, pixels)] for 8bpp inline textures."""
    names, exports = tables(b)
    if "USize" not in names or "Palette" not in names:
        return []
    ranked = sorted((e[3], i) for i, e in enumerate(exports) if e[0] == "Palette")
    rank = {i: r for r, (_, i) in enumerate(ranked)}
    blobs = [m.end() for m in re.finditer(rb"\x00\x40\x04(?=.{1024})", b, re.S)]
    u, v = names.index("USize"), names.index("VSize")
    pal_prop = encode(names.index("Palette"))
    head = re.escape(encode(u) + b"\x22") + rb"(....)" + re.escape(encode(v) + b"\x22") + rb"(....)"
    out = []
    for m in re.finditer(head, b, re.S):
        w, h = struct.unpack("<I", m[1])[0], struct.unpack("<I", m[2])[0]
        p = m.end()
        while p + 6 < len(b) and b[p]:  # further int properties (UClamp, VClamp)
            _, q = compact(b, p)
            if b[q] != 0x22:
                break
            p = q + 5
        if p + 6 >= len(b) or b[p] or b[p + 1] != 1 or not 0 < w * h <= 1 << 20:
            continue
        count, q = compact(b, p + 2)
        if count != w * h or b[q + count : q + count + 8] != struct.pack("<II", w, h):
            continue
        palette = None
        # object property: info 0x05 (1-byte reference) or 0x15 (2-byte)
        at = max(b.rfind(pal_prop + info, max(0, m.start() - 80), m.start()) for info in (b"\x05", b"\x15"))
        if at >= 0:
            ref, _ = compact(b, at + len(pal_prop) + 1)
            r = rank.get(ref - 1)
            if r is not None and r < len(blobs):
                palette = b[blobs[r] : blobs[r] + 1024]
        out.append((q, w, h, palette, b[q : q + count]))
    return out


def unswizzle(pixels, w, h):
    """PSP swizzle: the image is stored as 16x8-byte blocks, row by row."""
    if w < 16 or h < 8:
        return pixels
    out, src = bytearray(len(pixels)), 0
    for by in range(0, h, 8):
        for bx in range(0, w, 16):
            for y in range(by, by + 8):
                out[y * w + bx : y * w + bx + 16] = pixels[src : src + 16]
                src += 16
    return bytes(out)


def image(w, h, palette, pixels):
    pixels = unswizzle(pixels, w, h)
    img = Image.frombytes("P", (w, h), pixels)
    if palette is None:
        palette = bytes(x for i in range(256) for x in (i, i, i, 255))
    img.putpalette(palette, "RGBA")
    return img.convert("RGBA")


CELF = ("work/disc/PSP_GAME/USRDIR/CELFGM.LIX", "work/disc/PSP_GAME/USRDIR/CELFID.LIX")


def packages(errors):
    """(source, key, package bytes) for every package in SHIP.PPS and the two preload files."""
    with open(SHIP, "rb") as f:
        for i, (key, sector, stored) in enumerate(smpf.directory(f)):
            f.seek(sector * 0x800)
            raw = f.read(stored)
            if len(raw) < 10 or raw[8] != 0x78:
                continue
            try:
                name, _, body = smpf.split(smpf.inflate(raw))
            except Exception as e:  # reported; a few entries are not complete streams
                errors.append((i, repr(e)))
                continue
            if name.lower().endswith(".utx"):
                yield str(i), key, body
    for path in CELF:
        with open(path, "rb") as f:
            data = smpf.inflate(f.read())
        starts = [m.start() for m in re.finditer(rb"\xc1\x83\x2a\x9e", data)] + [len(data)]
        for n, (a, z) in enumerate(zip(starts, starts[1:])):
            yield os.path.basename(path), n, data[a:z]


def main(out):
    os.makedirs(out, exist_ok=True)
    seen, rows, errors = {}, [], []
    for source, key, body in packages(errors):
        try:
            found = textures(body)
        except Exception as e:
            errors.append((source, key, repr(e)))
            continue
        for offset, w, h, palette, pixels in found:
            digest = hashlib.md5(pixels + (palette or b"")).hexdigest()[:10]
            if digest not in seen:
                seen[digest] = f"{key:05d}_{offset}_{w}x{h}"
                if not source.isdigit():
                    seen[digest] = f"{source[:-4]}_{seen[digest]}"
                image(w, h, palette, pixels).save(os.path.join(out, seen[digest] + ".png"))
            rows.append(f"{source}\t{key}\t{offset}\t{w}\t{h}\t{digest}\t{seen[digest]}\t{int(palette is not None)}")
    with open(os.path.join(out, "index.tsv"), "w", encoding="utf-8") as g:
        g.write("i\tkey\toffset\tw\th\tmd5\tpng\thas_palette\n" + "\n".join(rows) + "\n")
    print(len(rows), "textures,", len(seen), "unique, errors:", len(errors), errors[:5])


if __name__ == "__main__":
    main(sys.argv[1])
