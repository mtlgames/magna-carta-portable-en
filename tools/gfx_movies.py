"""gfx_movies.py: English subtitles in place of the burned-in Japanese ones of the event movies.

    python -X utf8 tools/gfx_movies.py [MOVIE ...]     # -> work/gfx/out/movies/<name>.PMF (+ check sheets in work/tmp/gfx_movies)
    python -X utf8 tools/gfx_movies.py --check [MOVIE ...]     # draw again, encode nothing: test the movies that are there

gfx/movies.tsv: movie, first frame, last frame+1, speaker, Japanese, English ("/" = line break).
"""
import csv
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import pmf

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "work/disc/PSP_GAME/USRDIR/MOVIE"
OUT = ROOT / "work/gfx/out/movies"
CHECK = ROOT / "work/tmp/gfx_movies"
W, H, Y0 = 480, 272, 180
FONT = ImageFont.truetype(str(ROOT / "fonts/LiberationSans-Bold.ttf"), 19)     # at least 1/15 of the frame height
LEAST = 30     # frames an English line stays up (1 s), even where the Japanese one is shorter
pmf.ThreadPoolExecutor = lambda n: ThreadPoolExecutor(4)     # CPU cap: 4 encoders + this process
_x264 = pmf._x264
# some originals leave 45 bytes for a near-still frame: a 3-byte start code on tiny frames buys the byte x264 overshoots by
pmf._x264 = lambda frames, qps: [a[1:] if len(a) < 64 and a.startswith(b"\x00\x00\x00\x01") else a for a in _x264(frames, qps)]


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-threads", "1", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def gray(f):
    return cv2.cvtColor(f[Y0:], cv2.COLOR_RGB2GRAY)


def glyphs(f):
    """Thin, bright, near-neutral strokes in the subtitle area."""
    c = f[Y0:]
    top = cv2.morphologyEx(gray(f), cv2.MORPH_TOPHAT, np.ones((7, 7), np.uint8))
    m = (top > 40) & (gray(f) > 130) & (c.max(2).astype(int) - c.min(2) < 75)
    m[:, :36] = m[:, 465:] = False
    return m


def text_mask(frames, a, b, japanese):
    """Pixels of the Japanese text, full frame size. The original sets it left-aligned at x 44, about 13 px a character,
    lines 27 px apart: find where those boxes sit, then take what stays bright inside them (moving background averages out)."""
    ids = np.unique(np.linspace(a + 4, b - 5, 40).astype(int))
    vote = np.mean([glyphs(frames[i]) for i in ids], axis=0)
    high = np.median([g - cv2.blur(g, (9, 9)) for g in (gray(frames[i]).astype(np.float32) for i in ids)], axis=0)
    score = np.where(vote > 0.35, np.clip(high, 0, 60), 0)
    widths = [int(13.4 * len(line)) + 10 for line in japanese.split("/")]

    def boxes(top, step):
        return [(slice(top + k * step, top + k * step + 16), slice(40, min(44 + w, 466))) for k, w in enumerate(widths)]

    fits = [(top, step) for step in (26, 27, 28) for top in range(0, H - Y0 - 14 - step * (len(widths) - 1))]
    best = max(fits, key=lambda f: sum(score[box].sum() for box in boxes(*f)))
    inside = np.zeros(score.shape, bool)
    for box in boxes(*best):
        inside[box] = True
    full = np.zeros((H, W), np.uint8)
    white = np.median([cv2.blur(gray(frames[i]), (15, 15)) for i in ids], axis=0) > 236    # faint strokes: take it all
    full[Y0:] = inside & ((vote > 0.3) | (high > 10) | white)
    return full


def fades(frames, a, b, mask):
    """Opacity of the original line in each frame of the cue."""
    m = mask[Y0:]
    k = np.ones((3, 3), np.uint8)
    ring = (cv2.dilate(m, k, iterations=3) > 0) & (cv2.dilate(m, k) == 0)

    def strength(i):
        g = gray(frames[i]).astype(np.float32)
        h = g - cv2.blur(g, (9, 9))
        return h[m > 0].mean() - h[ring].mean()

    plateau = np.median([strength(i) for i in np.linspace(a + 6, b - 7, 15).astype(int)])
    alpha = np.ones(b - a)
    edge = min(6, (b - a) // 2)
    head = np.clip([strength(a + i) / plateau for i in range(edge)], 0.15, 1)
    tail = np.clip([strength(b - 1 - i) / plateau for i in range(edge)], 0.15, 1)
    alpha[:edge] = np.maximum.accumulate(head)
    alpha[-edge:] = np.minimum(alpha[-edge:], np.maximum.accumulate(tail)[::-1])
    return alpha


def grain(f, hole, filled):
    """filled plus the fine texture of the nearest untouched pixels above or below, so the patch is not a smooth smear."""
    fine = np.clip(f.astype(np.float32) - cv2.GaussianBlur(f, (0, 0), 2), -14, 14)     # grain, not other edges
    near = cv2.dilate(hole, np.ones((5, 5), np.uint8)) > 0     # its own fine detail is still the lettering's edge
    out, todo = filled.astype(np.float32), hole > 0
    for dy in (14, -14, 20, -20, 28, -28, 40, -40, 56, -56):
        ok = todo & ~np.roll(near, dy, axis=0)
        out[ok] += np.roll(fine, dy, axis=0)[ok]
        todo &= ~ok
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def erase(frames, i, hole, clean):
    """Frame i without the Japanese: pixels of a nearby subtitle-free frame of the same still shot, else inpainted."""
    f = frames[i]
    ring = (cv2.dilate(hole, np.ones((9, 9), np.uint8)) > 0) & (hole == 0)
    here = f[ring].astype(np.int16)
    best = min(((np.abs(frames[j][ring] - here).mean(), abs(i - j), j) for j in clean if abs(i - j) <= 60), default=None)
    if best and best[0] < 3.5:
        out = f.copy()
        out[hole > 0] = frames[best[2]][hole > 0]
        return out
    return grain(f, hole, cv2.inpaint(f, hole, 3, cv2.INPAINT_TELEA))


def lettering(text):
    """(colour, alpha) layer: white, 2 px dark outline, soft shadow, centred, last baseline y=255."""
    lines = text.split("/")
    ink = Image.new("RGBA", (W, H))
    shade = Image.new("L", (W, H))
    for k, line in enumerate(lines):
        y = 255 - 23 * (len(lines) - 1 - k)
        ImageDraw.Draw(shade).text((W // 2 + 1, y + 2), line, font=FONT, anchor="ms", fill=170, stroke_width=2, stroke_fill=170)
        ImageDraw.Draw(ink).text((W // 2, y), line, font=FONT, anchor="ms", fill=(250, 246, 240, 255), stroke_width=2,
                                 stroke_fill=(24, 16, 12, 255))
    layer = Image.new("RGBA", (W, H))
    layer.putalpha(shade.filter(ImageFilter.GaussianBlur(1.5)))
    layer.alpha_composite(ink)
    px = np.asarray(layer).astype(np.float32)
    return px[..., :3], px[..., 3:] / 255


def orphans(data, busy):
    """Keyframes without their own SPS/PPS that follow a re-encoded group: they would decode with x264's parameters, so
    their group has to be encoded again too."""
    aus = pmf.access_units(pmf.es(data))
    keys = [i for i, au in enumerate(aus) if pmf.is_key(au)] + [len(aus)]
    extra, redone = set(), False
    for a, b in zip(keys, keys[1:]):
        own = any(t == 7 for _, t in pmf.nals(aus[a]))
        hit = any(a <= i < b for i in busy)
        if redone and not own and not hit:
            extra.add(a)
            hit = True
        redone = hit or (redone and not own)
    return extra


def span(c):
    """First frame, end of the Japanese line, end of the English one."""
    a, b = int(c["first"]), int(c["end"])
    return a, b, max(b, a + LEAST)


def problems(cues):
    """Cues that break the subtitle rules: two lines, 456 px, and a longer stay must not run into the next cue."""
    for c, later in zip(cues, cues[1:] + [None]):
        lines = c["english"].split("/")
        where = f"{c['movie']} {c['first']}"
        if len(lines) > 2:
            yield f"{where}: {len(lines)} lines"
        yield from (f"{where}: {FONT.getlength(x):.0f} px: {x}" for x in lines if FONT.getlength(x) > 456)
        if later and later["movie"] == c["movie"] and span(c)[2] > int(later["first"]):
            yield f"{where}: runs into the cue at {later['first']}"


def build(name, cues, encode=True):
    data = (SRC / f"{name}.PMF").read_bytes()
    frames = decode(SRC / f"{name}.PMF")
    assert max(span(c)[2] for c in cues) <= len(frames), f"{name}: a cue ends after the movie"
    new = frames.copy()
    busy = {i for c in cues for i in range(span(c)[0], span(c)[2])}
    clean = [i for i in range(len(frames)) if i not in busy]
    for c in cues:
        a, b, end = span(c)
        mask = text_mask(frames, a, b, c["japanese"])
        assert mask.sum() > 60, f"{name} {a}: no Japanese found"
        hole = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
        rgb, al = lettering(c["english"])
        alpha = fades(frames, a, b, mask)
        alpha = np.insert(alpha, (b - a) // 2, np.ones(end - b))     # a longer stay keeps the fades at its two ends
        for i, fade in zip(range(a, end), alpha):
            base = (erase(frames, i, hole, clean) if i < b else frames[i]).astype(np.float32)
            # a picture the original holds still must stay still, or its tiny frames cannot store the difference
            still = i > a and cv2.absdiff(frames[i], frames[i - 1]).mean() < 0.5
            new[i] = new[i - 1] if still else np.rint(base + (rgb - base) * al * fade).astype(np.uint8)
    out = OUT / f"{name}.PMF"
    if encode:
        out.write_bytes(pmf.replace(data, new, busy | orphans(data, busy)))
    check(name, cues, frames, new, out, len(data))
    out.with_suffix(".txt").write_text(pmf.stamp(cues, FONT.size), encoding="utf-8", newline="\n")


def shown(got, new, frames, c):
    """How many frames of the encoded movie show the cue: a small frame can hold the picture before it back for a while."""
    a, _, end = span(c)
    ink = lettering(c["english"])[1][Y0:, :, 0] > 0.9
    near = [np.abs(got[i][Y0:][ink].astype(int) - new[i][Y0:][ink]).mean() for i in range(a, end)]
    return sum(x < 25 for x in near)


def check(name, cues, frames, new, out, size):
    """Same size and frame count, decodes without errors, every line up for a second; a before/after sheet of every
    subtitle's middle frame."""
    got = decode(out)
    assert out.stat().st_size == size and len(got) == len(frames), f"{name}: size or frame count changed"
    up = {c["first"]: (shown(got, new, frames, c), span(c)[2] - span(c)[0]) for c in cues}
    print(name, "frames shown of planned:", *(f"{a}:{n}/{of}" for a, (n, of) in up.items()))
    assert all(n >= LEAST - 6 for n, _ in up.values()), f"{name}: a line is hardly shown"     # 6: its fades
    step = H - Y0 + 4
    sheet = Image.new("RGB", (W * 2 + 6, step * len(cues)), (255, 0, 0))
    for k, c in enumerate(cues):
        i = (int(c["first"]) + int(c["end"])) // 2
        for x, src in ((0, frames), (W + 6, got)):
            sheet.paste(Image.fromarray(src[i][Y0:]), (x, k * step))
        ImageDraw.Draw(sheet).text((W + 420, k * step + 2), f"{name} {i}", fill=(0, 255, 0))
    sheet.save(CHECK / f"{name}.png")
    print(name, len(cues), "cues,", len(got), "frames ok", flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    CHECK.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "gfx/movies.tsv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    if bad := list(problems(rows)):     # before hours of encoding
        sys.exit("\n".join(bad))
    encode = "--check" not in sys.argv
    for name in [a for a in sys.argv[1:] if a != "--check"] or sorted({r["movie"] for r in rows}):
        build(name, [r for r in rows if r["movie"] == name], encode)


if __name__ == "__main__":
    main()
