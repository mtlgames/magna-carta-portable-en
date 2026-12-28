"""gfx_crawls.py: redraw the three scrolling movies (opening crawl, epilogue crawl, staff roll) in English.

    python -X utf8 tools/gfx_crawls.py [MOVIE ...] [--frames]

Text comes from gfx/crawls.tsv (y = line centre in scroll coordinates: screen y = y - speed * frame; x = c<centre> or
l<left edge>). Output work/gfx/out/crawls/<movie>.PMF, same size as the source. --frames: write only sample PNGs.
"""
import csv
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import pmf

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "work/disc/PSP_GAME/USRDIR/MOVIE"
OUT = ROOT / "work/gfx/out/crawls"
W, H = 480, 272

# Measured from the originals: scroll speed (px/frame, constant) and the edge fade (screen y, opacity).
MOVIES = {
    "180101": (0.475500, [(4, 0), (8, .05), (16, .17), (24, .35), (32, .61), (40, .69), (48, .76), (56, .84), (64, .9), (72, .95),
                          (100, 1), (196, 1), (208, .94), (220, .83), (232, .69), (240, .6), (248, .32), (256, .16), (264, .05), (270, 0)]),
    "991804": (0.629668, [(14, 0), (20, .2), (28, .53), (36, .87), (48, .96), (56, 1), (232, 1), (236, .89), (240, .75),
                          (244, .56), (248, .37), (252, .21), (256, .08), (260, 0)]),
    "189992": (0.408889, [(2, 0), (8, .11), (16, .28), (24, .51), (32, .8), (40, .89), (52, .94), (60, 1), (224, 1), (228, .93),
                          (236, .86), (244, .67), (252, .4), (260, .2), (268, .05), (272, 0)]),
}
STYLE = {  # (movie or kind): size, colour
    "180101": (13, (232, 232, 232)),
    "991804": (13, (232, 210, 188)),
    "heading": (12, (222, 200, 160)),
    "job": (11, (205, 138, 80)),
    "name": (10, (228, 228, 228)),
}


def rows(movie):
    with open(ROOT / "gfx/crawls.tsv", encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE) if r["movie"] == movie]


def decode(path):
    info = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries",
                           "stream=nb_read_packets", "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    frames = np.empty((int(info.stdout.strip().strip(",")), H, W, 3), np.uint8)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    for f in frames:
        assert p.stdout.readinto(memoryview(f).cast("B")) == f.size, "short decode"
    assert not p.stdout.read(1) and p.wait() == 0, "frame count mismatch"
    return frames


def layers(movie, table, height):
    """(premultiplied RGB, coverage) of the English in scroll coordinates."""
    rgb, cov = np.zeros((height, W, 3), np.float32), np.zeros((height, W), np.float32)
    for r in table:
        size, colour = STYLE[movie if movie in STYLE else r["kind"]]
        font = ImageFont.truetype(str(ROOT / "fonts/LiberationSans-Regular.ttf"), size)
        mode, x, y = r["x"][0], int(r["x"][1:]), float(r["y"])
        width = font.getlength(r["English"])
        left = x - width / 2 if mode == "c" else x
        limit = 210 if r["kind"] == "job" else 200 if r["x"] == "l275" else 470
        assert width <= limit and left >= 0 and left + width <= W, f"too wide ({width:.0f} px): {r['English']}"
        im = Image.new("L", (W, height))
        ImageDraw.Draw(im).text((round(left), round(y + size * .36)), r["English"], font=font, fill=255, anchor="ls")
        a = np.asarray(im, np.float32) / 255
        rgb += a[..., None] * colour
        cov += a
    return np.minimum(rgb, 255), np.minimum(cov, 1)


def japanese_mask(frames, v, height):
    """Scroll-coordinate mask of the opening's white text: median white top-hat over the frames that show each row."""
    tall = np.zeros((height, W), np.uint8)
    for y0 in range(0, height, 32):
        y1 = min(height, y0 + 32)
        ii = [i for i in range(len(frames)) if y0 - v * i >= 38 and y1 - v * i <= 232]
        if not ii:
            continue
        stack = [cv2.warpAffine(cv2.morphologyEx(frames[i].min(axis=2), cv2.MORPH_TOPHAT, np.ones((5, 5), np.uint8)),
                                np.float32([[1, 0, 0], [0, 1, v * i - y0]]), (W, y1 - y0)) for i in ii[::max(1, len(ii) // 9)]]
        tall[y0:y1] = np.median(np.stack(stack), axis=0)
    return cv2.dilate((tall > 22).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))


def clean_opening(frames, masks):
    """Frames without the Japanese. Covered pixels come from frames 24 and 40 before and after, where the text has
    moved on, aligned to the camera move; what none of them shows is inpainted."""
    filled = {i: cv2.inpaint(frames[i], m, 3, cv2.INPAINT_TELEA) for i, m in masks.items()}
    grey = [cv2.cvtColor(filled.get(i, f), cv2.COLOR_RGB2GRAY) for i, f in enumerate(frames)]
    stop = (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 30, 1e-4)
    clear = np.zeros((H, W), np.uint8)

    def one(i):
        m = masks[i]
        sources = []
        for j in (i - 24, i + 24, i - 40, i + 40):
            if not 0 <= j < len(frames):
                continue
            try:
                _, warp = cv2.findTransformECC(grey[i], grey[j], np.eye(2, 3, dtype=np.float32), cv2.MOTION_AFFINE, stop, None, 3)
            except cv2.error:   # a flat or black picture: nothing to align
                continue
            flags = cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP
            src = cv2.warpAffine(frames[j], warp, (W, H), flags=flags, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
            hidden = cv2.warpAffine(masks.get(j, clear), warp, (W, H), flags=flags, borderValue=1) > 0
            seen = ~hidden & (m == 0)
            # flames flicker and the picture fades: carry the local brightness difference around each hole into it
            weight = seen.astype(np.float32)
            diff = (frames[i].astype(np.float32) - src) * weight[..., None]
            src = np.clip(src + cv2.GaussianBlur(diff, (0, 0), 4) / (cv2.GaussianBlur(weight, (0, 0), 4) + 1e-3)[..., None], 0, 255)
            src[hidden] = np.nan
            sources.append(src)
        out = filled[i].copy()
        if sources:
            stack = np.stack(sources)[:, m > 0]
            found = ~np.isnan(stack[..., 0]).all(axis=0)
            pixels = out[m > 0]
            pixels[found] = np.nanmedian(stack[:, found], axis=0) + .5
            out[m > 0] = pixels
        return out

    with ThreadPoolExecutor(5) as pool:
        return dict(zip(masks, pool.map(one, masks)))


def render(movie, frames):
    """Draws into frames in place; returns the set of changed frame numbers."""
    v, fade = MOVIES[movie]
    table = rows(movie)
    height = int(max(float(r["y"]) for r in table)) + H + 20
    rgb, cov = layers(movie, table, height)
    alpha = np.interp(np.arange(H), *zip(*fade)).astype(np.float32)[:, None]
    erase = None
    if movie == "180101":
        erase = japanese_mask(frames, v, height)
        bands = np.zeros((height, 1), np.uint8)   # still bright background detail is not text: keep the text lines only
        for r in table:
            bands[round(float(r["y"]) - 9):round(float(r["y"]) + 10)] = 1
        erase *= bands
    elif movie == "189992":   # only the Japanese lines are blanked; the Latin names keep their original pixels
        erase = np.zeros((height, W), np.uint8)
        for r in table:
            y, half = float(r["y"]), 7 if r["kind"] == "heading" else 5
            x0, x1 = {"c240": (50, 430), "c163": (40, 266), "l275": (268, 478)}[r["x"]]
            erase[round(y - half):round(y + half) + 1, x0:x1] = 1
    last = max(float(r["y"]) for r in table)
    def shift(layer, i, **kw):
        return cv2.warpAffine(layer, np.float32([[1, 0, 0], [0, 1, -v * i]]), (W, H), **kw)

    def mask_of(i):
        m = shift(erase, i, flags=cv2.INTER_NEAREST)
        m[alpha[:, 0] == 0] = 0
        return m

    todo = range(min(len(frames), int((last + 12) / v) + 1))
    cleaned = {}
    if movie == "180101":
        cleaned = clean_opening(frames, {i: m for i in todo if (m := mask_of(i)).any()})
    changed = set()
    for i in todo:
        frame = frames[i]
        a = shift(cov, i) * alpha
        t = shift(rgb, i) * alpha[..., None]
        m = mask_of(i) if erase is not None else None
        if not (a.max() > .02 or (m is not None and m.any())):
            continue
        if movie == "180101":
            base = cleaned.get(i, frame)
        elif movie == "991804":
            base = np.zeros_like(frame)
        else:
            base = frame.copy()
            base[m > 0] = 0
        out = np.clip(base * (1 - a[..., None]) + t + .5, 0, 255).astype(np.uint8)
        if not np.array_equal(out, frame):
            frame[:] = out
            changed.add(i)
    return changed


def build(movie, preview):
    src = SRC / f"{movie}.PMF"
    frames = decode(src)
    changed = render(movie, frames)
    print(f"{movie}: {len(changed)}/{len(frames)} frames changed ({min(changed)}..{max(changed)})")
    OUT.mkdir(parents=True, exist_ok=True)
    if preview:
        for i in range(150, len(frames), len(frames) // 12):
            Image.fromarray(frames[i]).save(OUT / f"{movie}_{i:05d}.png")
        return
    data = src.read_bytes()
    out = pmf.replace(data, frames, changed)
    assert len(out) == len(data)
    path = OUT / f"{movie}.PMF"
    path.write_bytes(out)
    got = decode(path)   # decodes with the same frame count, and no frame may stray far from what was drawn
    err = [float(np.mean((got[i].astype(np.float32) - frames[i]) ** 2)) for i in range(len(frames))]
    worst = int(np.argmax(err))
    psnr = 10 * np.log10(255 ** 2 / max(err[worst], 1e-9))
    print(f"{movie}: wrote {path}, worst frame {worst} PSNR {psnr:.1f} dB")
    assert psnr > 26, "a frame did not fit its size"
    path.with_suffix(".txt").write_text(pmf.stamp(rows(movie)), encoding="utf-8", newline="\n")


def main():
    pmf.ThreadPoolExecutor = lambda n: ThreadPoolExecutor(5)   # at most 5 encoders at once
    preview = "--frames" in sys.argv
    for movie in [a for a in sys.argv[1:] if a != "--frames"] or list(MOVIES):
        build(movie, preview)


if __name__ == "__main__":
    main()