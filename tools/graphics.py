"""graphics.py: is every picture and movie of the survey (docs/re/graphics.md) redrawn in English?

    python -X utf8 tools/graphics.py check

Rebuild what it misses: tools/gfx_textures.py, tools/gfx_movies.py, tools/gfx_crawls.py. It proves that each file is
there, has the original's size, differs from it, and only inside the boxes of gfx/textures.tsv; and that the subtitles
keep their size and time rules. How the picture looks is for the sheets and the phase 8 tour."""
import csv
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import gfx_movies
import pmf

ROOT = Path(__file__).resolve().parents[1]
DISC = ROOT / "work/disc/PSP_GAME"
UTX = ROOT / "work/gfx/utx"
TEXTURES = ROOT / "gfx/out/textures"
FILMS = ROOT / "work/gfx/out"


def table(name):
    with open(ROOT / "gfx" / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def names(name):
    return sorted({r["movie"] for r in table(name)})


def boxes(rows, name):
    """The rectangles that may change in a picture, or None where the whole face is redrawn (badges, tiles, glow)."""
    if name.startswith("65533_68662"):  # the dimmed copy of the HUD atlas has no rows of its own
        name = "01002_1481_256x128"
    mine = [r for r in rows if name.startswith(r["file"])]
    if not mine or any(not re.fullmatch(r"\d+(,\d+){3}", r["box"] or "") or r["style"] == "glow" for r in mine):
        return None
    return [tuple(map(int, r["box"].split(","))) for r in mine]


def outside(src, new, allowed):
    """How many pixels differ outside the allowed boxes."""
    differ = np.any(np.array(src.convert("RGBA")) != np.array(new.convert("RGBA")), axis=2)
    for x0, y0, x1, y1 in allowed:
        differ[y0:y1, x0:x1] = False
    return int(differ.sum())


def surveyed(text):
    """Movie names in the survey's movie table; 180291-180296 is a range."""
    out = set()
    for row in re.findall(r"(?m)^\| (?:Subtitles|Staff roll)[^|]*\|([^|]*)\|", text):
        for a, b in re.findall(r"(\d{6,7})(?:-(\d{6,7}))?", row):
            out |= {str(n) for n in range(int(a), int(b or a) + 1)}
    return out


def problems():
    lines = (ROOT / "gfx/surveyed.txt").read_text(encoding="utf-8").splitlines()
    wanted = [x for x in lines if x and x[0] != "#"]
    rows = table("textures.tsv")
    for key in sorted({r["file"] for r in rows}):
        if not any(name.startswith(key) for name in wanted):
            yield f"{key}: in gfx/textures.tsv, not in gfx/surveyed.txt"
    for name in wanted:
        if name.endswith(".PNG"):  # a disc image; the others are textures
            src, new = DISC / name, TEXTURES / "PSP_GAME" / name
        else:
            src, new = UTX / f"{name}.png", TEXTURES / f"{name}.png"
        if not new.exists():
            yield f"{name}: not redrawn"
        elif not src.exists():
            yield f"{name}: original not unpacked (tools/utx.py)"
        elif Image.open(src).size != Image.open(new).size:
            yield f"{name}: size changed"
        elif Image.open(src).convert("RGBA").tobytes() == Image.open(new).convert("RGBA").tobytes():
            yield f"{name}: same as the original"
        elif (allowed := boxes(rows, name)) and (n := outside(Image.open(src), Image.open(new), allowed)):
            yield f"{name}: {n} pixels changed outside its boxes"
    yield from (f"movie {x}" for x in gfx_movies.problems(table("movies.tsv")))
    done = {name: folder for t, folder in (("movies.tsv", "movies"), ("crawls.tsv", "crawls")) for name in names(t)}
    for name in sorted(surveyed((ROOT / "docs/re/graphics.md").read_text(encoding="utf-8")) - done.keys()):
        yield f"movie {name}: in the survey, no English in gfx/"
    for name, folder in done.items():
        rows = [r for r in table(f"{folder}.tsv") if r["movie"] == name]
        made = pmf.stamp(rows, *[gfx_movies.FONT.size] * (folder == "movies"))
        src, new = DISC / f"USRDIR/MOVIE/{name}.PMF", FILMS / folder / f"{name}.PMF"
        if not new.exists():
            yield f"movie {name}: not redrawn"
        elif src.stat().st_size != new.stat().st_size:
            yield f"movie {name}: size changed"
        elif src.read_bytes() == new.read_bytes():
            yield f"movie {name}: same as the original"
        elif not (note := new.with_suffix(".txt")).exists() or note.read_text(encoding="utf-8") != made:
            yield f"movie {name}: made from other lines than gfx/{folder}.tsv has now"


if __name__ == "__main__":
    if sys.argv[1:] != ["check"]:
        sys.exit(__doc__)
    bad = list(problems())
    print("\n".join(bad) or "every surveyed picture and movie is redrawn")
    sys.exit(1 if bad else 0)
