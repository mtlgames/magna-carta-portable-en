"""graphics.py: is every picture and movie of the survey (docs/re/graphics.md) redrawn in English?

    python -X utf8 tools/graphics.py check

Rebuild what it misses: tools/gfx_textures.py, tools/gfx_movies.py, tools/gfx_crawls.py. It proves that each file is
there, has the original's size and differs from it. How the picture looks is for the sheets and the phase 8 tour."""
import csv
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DISC = ROOT / "work/disc/PSP_GAME"
UTX = ROOT / "work/gfx/utx"
TEXTURES = ROOT / "gfx/out/textures"
FILMS = ROOT / "work/gfx/out"


def names(table):
    with open(ROOT / "gfx" / table, encoding="utf-8", newline="") as f:
        return sorted({r[0] for r in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE) if r[0] not in ("file", "movie")})


def surveyed(text):
    """Movie names in the survey's movie table; 180291-180296 is a range."""
    out = set()
    for row in re.findall(r"(?m)^\| (?:Subtitles|Staff roll)[^|]*\|([^|]*)\|", text):
        for a, b in re.findall(r"(\d{6,7})(?:-(\d{6,7}))?", row):
            out |= {str(n) for n in range(int(a), int(b or a) + 1)}
    return out


def problems():
    for name in names("textures.tsv"):
        if name.endswith(".PNG"):  # a disc image; the others are the start of a texture's file name
            src, new = DISC / name, TEXTURES / "PSP_GAME" / name
        else:
            new = next(TEXTURES.glob(f"{name}*.png"), TEXTURES / name)
            src = next(UTX.rglob(new.name), UTX / new.name)
        if not new.exists():
            yield f"{name}: not redrawn"
        elif not src.exists():
            yield f"{name}: original not unpacked (tools/utx.py)"
        elif Image.open(src).size != Image.open(new).size:
            yield f"{name}: size changed"
        elif Image.open(src).convert("RGBA").tobytes() == Image.open(new).convert("RGBA").tobytes():
            yield f"{name}: same as the original"
    done = {name: folder for table, folder in (("movies.tsv", "movies"), ("crawls.tsv", "crawls")) for name in names(table)}
    for name in sorted(surveyed((ROOT / "docs/re/graphics.md").read_text(encoding="utf-8")) - done.keys()):
        yield f"movie {name}: in the survey, no English in gfx/"
    for name, folder in done.items():
        src, new = DISC / f"USRDIR/MOVIE/{name}.PMF", FILMS / folder / f"{name}.PMF"
        if not new.exists():
            yield f"movie {name}: not redrawn"
        elif src.stat().st_size != new.stat().st_size:
            yield f"movie {name}: size changed"
        elif src.read_bytes() == new.read_bytes():
            yield f"movie {name}: same as the original"


if __name__ == "__main__":
    if sys.argv[1:] != ["check"]:
        sys.exit(__doc__)
    bad = list(problems())
    print("\n".join(bad) or "every surveyed picture and movie is redrawn")
    sys.exit(1 if bad else 0)
