"""The built disc differs from the original only where the build is meant to write (romdiff for this UMD).

    python -X utf8 tools/isocheck.py    # after tools/build.py
"""
import sys

import build
import gfx_insert
import insert
import iso9660
import smpf


def files(path):
    with path.open("rb") as f:
        return {p: (lba * 2048, size) for p, lba, size, _ in iso9660.listing(f)}


def same(a, b, x, y):
    (ax, size), (bx, other) = x, y
    if size != other:
        return False
    a.seek(ax)
    b.seek(bx)
    while size:
        n = min(size, 8 << 20)
        if a.read(n) != b.read(n):
            return False
        size -= n
    return True


def problems():
    old, new = files(build.ISO), files(build.OUTPUT)
    if old.keys() != new.keys():
        yield f"the file list changed: {sorted(old.keys() ^ new.keys())}"
        return
    allowed = {build.SHIP, build.SHIP1, build.EBOOT, build.PARAM, *build.PRELOADS, *gfx_insert.disc_files(old)}
    tables, textures = insert.tables(), gfx_insert.textures()
    with build.ISO.open("rb") as a, build.OUTPUT.open("rb") as b:
        for path in old:
            changed = not same(a, b, old[path], new[path])
            if changed and path not in allowed:
                yield f"{path} changed"
            if not changed and path in allowed:
                yield f"{path} is the original"
        before, after = smpf.directory(a, old[build.SHIP][0]), smpf.directory(b, new[build.SHIP][0])
        if [e[0] for e in before] != [e[0] for e in after]:
            yield "SHIP keys changed"
            return
        for i, ((key, sector, size), (_, sector2, size2)) in enumerate(zip(before, after)):
            if key in tables or key == 65532 or i in textures:
                continue
            if not same(a, b, (old[build.SHIP][0] + sector * 2048, size), (new[build.SHIP][0] + sector2 * 2048, size2)):
                yield f"SHIP entry {i} (key {key}) changed"
        with build.OUTPUT.open("rb") as c:
            if not same(b, c, new[build.SHIP], new[build.SHIP1]):
                yield "SHIP1 differs from SHIP"


if __name__ == "__main__":
    bad = list(problems())
    print("\n".join(bad[:20]) or "only the intended files and SHIP entries changed")
    sys.exit(1 if bad else 0)
