"""Put the redrawn textures, disc pictures and movies into the build (used by build.py; docs/re/graphics.md).

Needs work/gfx (tools/utx.py, gfx_textures.py, gfx_movies.py, gfx_crawls.py).
"""
import csv
import hashlib
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

import graphics
import smpf
import utx

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "gfx/out/textures"
INDEX = ROOT / "work/gfx/utx/index.tsv"
HEADER = 0x84  # name[0x80] + u32 before the package body


def swizzle(pixels, w, h):
    """Inverse of utx.unswizzle."""
    if w < 16 or h < 8:
        return pixels
    out = bytearray()
    for by in range(0, h, 8):
        for bx in range(0, w, 16):
            for y in range(by, by + 8):
                out += pixels[y * w + bx : y * w + bx + 16]
    return bytes(out)


def indices(png, w, h, palette, pixels):
    """Stored (swizzled) 8bpp pixels for the English picture; unchanged pixels keep their index."""
    old = np.array(utx.image(w, h, palette, pixels))
    new = np.array(Image.open(png).convert("RGBA"))
    linear = np.frombuffer(utx.unswizzle(pixels, w, h), np.uint8).reshape(h, w).copy()
    changed = np.any(old != new, axis=2)
    pal = np.frombuffer(palette or bytes(x for i in range(256) for x in (i, i, i, 255)), np.uint8).reshape(256, 4)
    lookup = {tuple(c): i for i, c in reversed(list(enumerate(pal.tolist())))}
    linear[changed] = [lookup[tuple(c)] for c in new[changed].tolist()]  # KeyError: colour not in the palette
    return swizzle(linear.tobytes(), w, h)


def textures():
    """{SHIP entry index: [index.tsv row]} for every copy of a redrawn texture."""
    missing = list(graphics.problems())
    if missing:
        raise ValueError("graphics are not ready: " + "; ".join(missing[:5]))
    done = {p.stem for p in OUT.glob("*.png")}
    out = defaultdict(list)
    with INDEX.open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row["png"] in done:
                out[int(row["i"])].append(row)  # ValueError: a redraw in a preload file, not handled
    lost = done - {r["png"] for rows in out.values() for r in rows}
    if lost:
        raise ValueError(f"redraws without a source texture: {sorted(lost)}")
    return out


def patch_package(data, rows):
    """A SHIP package entry with its textures replaced."""
    raw = bytearray(smpf.inflate(data))
    found = {t[0]: t for t in utx.textures(bytes(raw[HEADER:]))}
    for row in rows:
        offset, w, h, palette, pixels = found[int(row["offset"])]
        if hashlib.md5(pixels + (palette or b"")).hexdigest()[:10] != row["md5"]:
            raise ValueError(f"{row['png']}: package {row['key']} does not hold the indexed texture")
        raw[HEADER + offset : HEADER + offset + w * h] = indices(OUT / f"{row['png']}.png", w, h, palette, pixels)
    return smpf.deflate(bytes(raw))


def disc_files(files):
    """{disc path: bytes} for the redrawn disc pictures and movies. files: {path: (offset, size)} of the original."""
    out = {"/" + p.relative_to(OUT).as_posix(): p.read_bytes() for p in (OUT / "PSP_GAME").rglob("*.PNG")}
    for p in sorted((ROOT / "work/gfx/out").glob("*/*.PMF")):
        path = f"/PSP_GAME/USRDIR/MOVIE/{p.name}"
        out[path] = p.read_bytes()
        if len(out[path]) != files[path][1]:
            raise ValueError(f"{p.name}: a movie must keep its size")
    return out
