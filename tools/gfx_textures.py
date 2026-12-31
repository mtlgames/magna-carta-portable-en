"""English versions of the textures and disc images that carry Japanese text.

    python -X utf8 tools/gfx_textures.py      # reads gfx/textures.tsv, writes gfx/out/textures/

Needs work/gfx/utx (tools/utx.py) and work/disc. Palette textures are written with only colours
of their own source (so at most 256), and pixels outside the redrawn areas are untouched.
"""
import collections
import csv
import pathlib

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
UTX = ROOT / 'work/gfx/utx'
DISC = ROOT / 'work/disc/PSP_GAME'
OUT = ROOT / 'gfx/out/textures'
NARROW = 'LiberationSansNarrow-Bold.ttf'
SERIF = 'LiberationSerif-Bold.ttf'

# 1-bit lettering for the HUD cells (9 px cap height, rows 9-10 are descenders)
PIXEL = {
    'P': '###. #..# #..# ###. #... #... #... #... #...',
    'I': '### .#. .#. .#. .#. .#. .#. .#. ###',
    'E': '#### #... #... #... ###. #... #... #... ####',
    'S': '.##. #..# #... #... .##. ...# ...# #..# .##.',
    'C': '.##. #..# #... #... #... #... #... #..# .##.',
    'D': '###. #..# #..# #..# #..# #..# #..# #..# ###.',
    'M': '#...# ##.## #.#.# #.#.# #...# #...# #...# #...# #...#',
    'A': '.##. #..# #..# #..# #### #..# #..# #..# #..#',
    'X': '#...# #...# .#.#. .#.#. ..#.. .#.#. .#.#. #...# #...#',
    'a': '.... .... .##. ...# ...# .### #..# #..# .###',
    'b': '#... #... ###. #..# #..# #..# #..# #..# ###.',
    'd': '...# ...# .### #..# #..# #..# #..# #..# .###',
    'e': '.... .... .##. #..# #..# #### #... #... .###',
    'f': '.## #.. #.. ### #.. #.. #.. #.. #..',
    'g': '.... .... .### #..# #..# #..# #..# #..# .### ...# .##.',
    'i': '# . # # # # # # #',
    'l': '# # # # # # # # #',
    'm': '..... ..... ##.#. #.#.# #.#.# #.#.# #.#.# #.#.# #.#.#',
    'n': '.... .... ###. #..# #..# #..# #..# #..# #..#',
    'o': '.... .... .##. #..# #..# #..# #..# #..# .##.',
    'p': '.... .... ###. #..# #..# #..# #..# #..# ###. #... #...',
    'q': '.... .... .### #..# #..# #..# #..# #..# .### ...# ...#',
    'r': '... ... #.# ##. #.. #.. #.. #.. #..',
    's': '.... .... .### #... #... .##. ...# ...# ###.',
    't': '.#. .#. ### .#. .#. .#. .#. .#. .##',
    'u': '.... .... #..# #..# #..# #..# #..# #..# .###',
    'y': '.... .... #..# #..# #..# #..# #..# #..# .### ...# .##.',
}
# 4x6 capitals for the PSP menu icon
TINY = {
    'P': '###. #..# ###. #... #... #...', 'O': '.##. #..# #..# #..# #..# .##.',
    'R': '###. #..# ###. ##.. #.#. #..#', 'T': '### .#. .#. .#. .#. .#.',
    'A': '.##. #..# #..# #### #..# #..#', 'B': '###. #..# ###. #..# #..# ###.',
    'L': '#... #... #... #... #... ####', 'E': '#### #... ###. #... #... ####',
}
# element cells: 6x14 capitals with 2 px strokes, three to a 25 px cell
BOLD = {
    'C': ['.####.', 2, '##..##', 2, '##....', 6, '##..##', 2, '.####.', 2],
    'D': ['####..', 2, '##.##.', 2, '##..##', 6, '##.##.', 2, '####..', 2],
    'E': ['######', 2, '##....', 4, '#####.', 2, '##....', 4, '######', 2],
    'F': ['######', 2, '##....', 4, '#####.', 2, '##....', 6],
    'I': ['######', 2, '..##..', 10, '######', 2],
    'L': ['##....', 12, '######', 2],
    'M': ['##...##', 2, '###.###', 2, '#######', 2, '##.#.##', 3, '##...##', 5],
    'N': ['##..##', 3, '###.##', 3, '######', 2, '##.###', 3, '##..##', 3],
    'R': ['#####.', 2, '##..##', 4, '#####.', 2, '####..', 2, '##.##.', 2, '##..##', 2],
    'T': ['######', 2, '..##..', 12],
    'W': ['##...##', 5, '##.#.##', 3, '###.###', 2, '.##.##.', 4],
}
BOLD = {k: ' '.join(' '.join([v[i]] * v[i + 1]) for i in range(0, len(v), 2)) for k, v in BOLD.items()}
# badge lettering per colour family: (reference badge, body, rim, outline)
STYLES = {
    'blue': ('04019', (14, 46, 138), (232, 244, 255), (10, 36, 112)),
    'green': ('04028', (0, 112, 58), (226, 250, 232), (0, 76, 28)),
    'stone': ('04041', (232, 230, 214), (128, 128, 118), (40, 40, 36)),
    'red': ('04052', (250, 202, 206), (255, 244, 244), (118, 8, 20)),
    'darkgreen': ('04427', (234, 244, 212), (78, 146, 58), (8, 62, 8)),
    'coral': ('04440', (208, 52, 24), (255, 236, 222), (170, 44, 18)),
    'light': ('04448', (52, 52, 48), (236, 236, 224), (22, 22, 20)),
    'purple': ('04484', (228, 228, 250), (140, 138, 190), (54, 48, 96)),
}


def src(key):
    """Source stem for a key or a full stem."""
    found = sorted(UTX.glob(f'{key}*.png'))
    assert len(found) == 1, (key, found)
    return found[0]


def load(path):
    return np.array(Image.open(path).convert('RGBA'))


def to_palette(new, orig):
    """Map changed pixels to the nearest colour of the source texture."""
    pal = np.unique(orig.reshape(-1, 4), axis=0).astype(int)
    out = new.copy()
    changed = np.any(new != orig, axis=2)
    cols, inverse = np.unique(new[changed], axis=0, return_inverse=True)
    near = np.array([pal[((pal - c) ** 2 * (2, 4, 3, 8)).sum(1).argmin()] for c in cols.astype(int)])
    out[changed] = near[inverse.ravel()]
    return out


def save(array, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(array).save(path)


def font(name, size):
    return ImageFont.truetype(str(ROOT / 'fonts' / name), size)


def text_mask(text, name, width, height, stretch=1.0):
    """Anti-aliased coverage of `text`, cap height `height`, at most `width` wide."""
    f = font(name, 200)
    box = f.getbbox(text)
    cap = f.getbbox('H')
    im = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0)
    ImageDraw.Draw(im).text((-box[0], -box[1]), text, font=f, fill=255)
    scale = height / (cap[3] - cap[1])
    w = min(width, round(im.width * scale * stretch))
    h = max(1, round(im.height * scale))
    return np.array(im.resize((w, h), Image.LANCZOS), np.float32) / 255


def place(mask, size, cx, cy):
    canvas = np.zeros(size, np.float32)
    h, w = mask.shape
    y, x = int(round(cy - h / 2)), int(round(cx - w / 2))
    canvas[y:y + h, x:x + w] = mask
    return canvas


def blend(img, alpha, colour):
    a = np.clip(alpha, 0, 1)[..., None]
    img[..., :3] = img[..., :3] * (1 - a) + np.array(colour, np.float32) * a


def disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


# ---------------------------------------------------------------- badges

def frame_region():
    y, x = np.mgrid[:256, :256] - 128
    d = abs(x) + abs(y)
    return (d > 76) & (d < 96) & (abs(x) < 70) & (abs(y) < 70)


def family_of(img, refs):
    ring = frame_region()
    return min(refs, key=lambda k: np.abs(img[ring, :3].astype(int) - refs[k][ring, :3]).mean())


def clean_disc(images, body):
    """Glyph-free badge centre: per pixel, the member that best matches the radial (ring) profile."""
    stack = np.stack([i[..., :3].astype(np.float32) for i in images])
    y, x = np.mgrid[:256, :256] - 128
    r = np.hypot(x, y).astype(int)
    profile = np.zeros((182, 3), np.float32)
    for k in range(int(r.max()) + 1):
        profile[k] = np.median(stack[:, r == k].reshape(-1, 3), axis=0)
    profile[:30] = np.median(stack[:, (r >= 30) & (r < 46)].reshape(-1, 3), axis=0)
    # The disc is near-symmetric, so turned and mirrored copies fill spots every glyph covers;
    # they carry a penalty because the lighting on the rings is not symmetric.
    centre = stack[:, 1:, 1:]  # 255x255, so turns pivot on the badge centre (128, 128)
    turned = [np.rot90(c, k, (1, 2)) for c in (centre, centre[:, :, ::-1]) for k in range(4)]
    stack = np.concatenate([np.pad(t, ((0, 0), (1, 0), (1, 0), (0, 0))) for t in turned])
    penalty = np.repeat([0] + [18] * 7, len(images))
    # also avoid pixels in the glyph's own colour, where enough copies are clear of it
    err = np.stack([cv2.blur(np.abs(s - profile[r]).sum(2) + 1.5 * np.maximum(0, 170 - np.abs(s - body).sum(2)),
                             (5, 5)) + p for s, p in zip(stack, penalty)])
    return np.take_along_axis(stack, err.argmin(0)[None, ..., None], 0)[0]


def carve(bg, word, style, seed):
    """256x256 RGB float: `word` bevelled on the clean disc, light from the top left."""
    _, body, rim, outline = style
    img = bg.copy()
    m = place(text_mask(word, NARROW, 102, 46, 1.2), (256, 256), 128, 128)
    hard = (m * 255).astype(np.uint8)
    shadow = np.roll(cv2.dilate(hard, disk(4)), (3, 3), (0, 1)).astype(np.float32) / 255
    blend(img, shadow * 0.35, (0, 0, 0))
    blend(img, cv2.dilate(hard, disk(5)) / 255.0, outline)
    blend(img, cv2.dilate(hard, disk(3)) / 255.0, rim)
    blend(img, cv2.dilate(hard, disk(1)) / 255.0, outline)
    noise = cv2.GaussianBlur(np.random.default_rng(seed).normal(0, 1, (256, 256)).astype(np.float32), (0, 0), 1.5)
    face = np.clip(np.array(body, np.float32) + noise[..., None] * 24, 0, 255)
    img[..., :3] = img * (1 - m[..., None]) + face * m[..., None]
    blend(img, (m - np.roll(m, (2, 2), (0, 1))) * 0.6, (255, 255, 255))
    blend(img, (m - np.roll(m, (-2, -2), (0, 1))) * 0.5, (0, 0, 0))
    return img


def round_alpha(size, radius):
    y, x = np.mgrid[:size, :size] - (size - 1) / 2
    return np.clip(radius - np.hypot(x, y) + 0.5, 0, 1)[..., None]


def badges(rows):
    singles = {r['file']: load(src(r['file'])) for r in rows['badge']}
    refs = {name: load(src(s[0])) for name, s in STYLES.items()}
    family = {k: family_of(v, refs) for k, v in singles.items()}
    clean = {f: clean_disc([singles[k] for k in singles if family[k] == f], STYLES[f][1]) for f in STYLES}

    def draw(fam, word):
        return carve(clean[fam], word, STYLES[fam], list(STYLES).index(fam))

    for r in rows['badge']:
        orig = singles[r['file']]
        fam = family[r['file']]
        word = draw(fam, r['en'])
        alpha = np.zeros((256, 256, 1), np.float32)
        alpha[..., 0] = place(round_alpha(124, 61.5)[..., 0], (256, 256), 128, 128)
        new = orig.copy()
        new[..., :3] = np.rint(orig[..., :3] * (1 - alpha) + word * alpha)
        save(to_palette(new, orig), OUT / src(r['file']).name)

    for r in rows['sheet']:
        orig = load(src(r['file']))
        new = orig.copy()
        for i, word in enumerate(r['en'].split()):
            px, py = 34 + 69 * (i % 3), 34 + 69 * (i // 3)  # badge centre in the sheet
            disc = cv2.resize(draw(r['style'], word)[66:190, 66:190], (40, 40), interpolation=cv2.INTER_AREA)
            alpha = round_alpha(40, 19.5)
            area = new[py - 20:py + 20, px - 20:px + 20, :3]
            area[:] = np.rint(area * (1 - alpha) + disc * alpha)
        save(to_palette(new, orig), OUT / src(r['file']).name)


def tiles(rows):
    """Stone tiles whose glyph is turned 45 degrees (the game draws them as diamonds)."""
    for r in rows['tile']:
        orig = load(src(r['file']))
        new = orig.copy()
        crops = [orig[1 + 49 * j:48 + 49 * j, 1 + 49 * i:48 + 49 * i].copy() for j in range(2) for i in range(5)]
        stack = np.stack([c[..., :3] for c in crops]).astype(np.float32)
        y, x = np.mgrid[:47, :47] - 23
        rad = np.hypot(x, y).astype(int)
        profile = np.zeros((40, 3), np.float32)
        for k in range(int(rad.max()) + 1):
            profile[k] = np.median(stack[:, rad == k].reshape(-1, 3), axis=0)
        profile[:10] = np.median(stack[:, (rad >= 10) & (rad < 16)].reshape(-1, 3), axis=0)
        err = np.abs(stack - profile[rad]).sum(3)
        bg = np.take_along_axis(stack, err.argmin(0)[None, ..., None], 0)[0]
        for i, word in enumerate(r['en'].split()):
            m = text_mask(word, NARROW, 30 * 4, 14 * 4, 1.25)
            big = Image.fromarray((place(m, (188, 188), 94, 94) * 255).astype(np.uint8))
            m = np.array(big.rotate(-45, Image.BICUBIC).resize((47, 47), Image.LANCZOS), np.float32) / 255
            img = bg.copy()
            hard = (m * 255).astype(np.uint8)
            blend(img, cv2.dilate(hard, disk(1)) / 255.0 * 0.85, (240, 240, 224))
            blend(img, m, (28, 28, 24))
            alpha = round_alpha(47, 19.5)
            yy, xx = 1 + 49 * (i // 5), 1 + 49 * (i % 5)
            area = new[yy:yy + 47, xx:xx + 47, :3]
            area[:] = np.rint(area * (1 - alpha) + img * alpha)
        save(to_palette(new, orig), OUT / src(r['file']).name)


# ---------------------------------------------------------------- HUD, elements, banner

def bitmap(text, font_rows):
    glyphs = [font_rows[c].split() for c in text]
    height = max(len(g) for g in glyphs)
    cols = []
    for i, g in enumerate(glyphs):
        a = np.array([[ch == '#' for ch in row] for row in g] + [[False] * len(g[0])] * (height - len(g)))
        # the pixel t has room on both sides: without the gap "Details" fits its 29 px cell and "Standard" fits 40 px
        cols += [a] if text[i:i + 2] in ('et', 'ta', 'St') else [a, np.zeros((height, 1), bool)]
    return np.concatenate(cols[:-1], axis=1)


def hud(rows):
    orig = load(src('01002_1481_256x128'))
    new = orig.copy()
    for r in rows['hud']:
        x0, y0, x1, y1 = box(r)
        cell = orig[y0:y1, x0:x1]
        common = [c for c, _ in collections.Counter(map(tuple, cell.reshape(-1, 4))).most_common()
                  if sum(c[:3]) > 60]
        fill = max(common[:4], key=lambda c: sum(int(v) for v in c[:3]))
        rest = [c for c in common if sum(abs(int(a) - int(b)) for a, b in zip(c, fill)) > 90]
        m = bitmap(r['en'], PIXEL)
        rings = 2 if r['en'] not in ('Sort', 'MAX') else 1
        h, w = m.shape
        pad = np.zeros((h + 2 * rings, w + 2 * rings), np.uint8)
        pad[rings:rings + h, rings:rings + w] = m
        assert pad.shape[0] <= y1 - y0 and pad.shape[1] <= x1 - x0, (r['en'], pad.shape, x1 - x0, y1 - y0)
        area = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        area[..., 3] = 255
        oy, ox = (area.shape[0] - pad.shape[0]) // 2, (area.shape[1] - pad.shape[1]) // 2
        view = area[oy:oy + pad.shape[0], ox:ox + pad.shape[1]]
        square = np.ones((3, 3), np.uint8)
        cross = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)
        if rings == 2:
            inner, *_, outer = sorted(rest[:3], key=lambda c: sum(int(v) for v in c[:3]))
            view[cv2.dilate(cv2.dilate(pad, square), cross) > 0] = outer
        else:
            inner = rest[0]
        view[cv2.dilate(pad, square) > 0] = inner
        view[pad > 0] = fill
        new[y0:y1, x0:x1] = area
    save(new, OUT / src('01002_1481_256x128').name)


def elements(rows):
    path = src('01008_1503')
    orig = load(path)
    new = orig.copy()
    new[158:187, 0:200] = (0, 0, 0, 255)
    for i, r in enumerate(rows['element']):
        m = bitmap(r['en'], BOLD)
        hard = np.zeros((29, 25), np.uint8)
        hard[7:21, 2:2 + m.shape[1]] = m
        area = new[158:187, 25 * i:25 * i + 25]
        area[cv2.dilate(hard, np.ones((3, 3), np.uint8)) > 0] = (244, 249, 251, 255)
        ys = np.nonzero(hard)[0]
        for y in range(ys.min(), ys.max() + 1):
            # dark lettering, lighter at the top, like the original glyphs
            v = int(110 - 100 * (y - ys.min()) / (ys.max() - ys.min()))
            area[y][hard[y] > 0] = (v, v, v, 255)
    save(to_palette(new, orig), OUT / path.name)


def banner(rows):
    for r in rows['banner']:
        path = src(r['file'])
        orig = load(path)
        x0, y0, x1, y1 = box(r)
        new = orig.copy()
        new[y0:y1, x0:x1] = (0, 0, 0, 255)
        h, w = y1 - y0, x1 - x0
        mask = text_mask(r['en'], 'LiberationSans-Bold.ttf', w - 6, 15, 1.2)
        m = np.zeros((h, w), np.float32)
        m[2:2 + mask.shape[0], 3:3 + mask.shape[1]] = mask[:h - 2]
        img = new[y0:y1, x0:x1].astype(np.float32)
        blend(img, cv2.dilate((m > 0.3).astype(np.uint8), disk(1)), (40, 40, 44))
        ramp = np.linspace(0, 1, h)[:, None, None]
        face = np.array((245, 245, 248)) * (1 - ramp) + np.array((190, 192, 198)) * ramp
        img[..., :3] = img[..., :3] * (1 - m[..., None]) + face * m[..., None]
        new[y0:y1, x0:x1] = np.rint(img)
        save(to_palette(new, orig), OUT / path.name)


def battle_modes(rows):
    """Redraw 修羅/羅刹/夜叉 on 00752_134917 (battle_part1) as Standard/Combo/Counter (D12)."""
    if not rows['mode_oval'] and not rows['mode_plain']:
        return
    path = src('00752_134917')
    orig = load(path)
    new = orig.copy()
    square = np.ones((3, 3), np.uint8)
    for r in rows['mode_oval']:
        x0, y0, x1, y1 = box(r)
        cell = orig[y0:y1, x0:x1].copy()
        rgb = cell[..., :3]
        # Erase the kanji (bright neutral white + its 1 px black outline) inside the coloured tilted oval
        # and inpaint smoothly from the surrounding concentric oval rings.
        lum = rgb.mean(axis=2)
        sat = rgb.max(axis=2).astype(int) - rgb.min(axis=2).astype(int)
        kanji = (lum > 180) & (sat < 40)
        # Include 1 px black outline adjacent to white kanji strokes, keeping outside-oval black untouched
        in_oval = cv2.morphologyEx((rgb.max(axis=2) > 25).astype(np.uint8), cv2.MORPH_CLOSE, disk(4)) > 0
        erase_mask = ((kanji | ((cv2.dilate(kanji.astype(np.uint8), square) > 0) & (lum < 35))) & in_oval).astype(np.uint8) * 255
        clean = cv2.inpaint(np.ascontiguousarray(rgb), erase_mask, 3, cv2.INPAINT_TELEA)
        cell[..., :3] = clean
        # Draw crisp 1-bit pixel lettering (white with 1 px black outline), centred in the oval
        m = bitmap(r['en'], PIXEL)
        h, w = m.shape
        pad = np.zeros((h + 2, w + 2), np.uint8)
        pad[1:1 + h, 1:1 + w] = m
        assert pad.shape[0] <= y1 - y0 and pad.shape[1] <= x1 - x0, (r['en'], pad.shape, x1 - x0, y1 - y0)
        oy = (y1 - y0 - pad.shape[0]) // 2
        ox = (x1 - x0 - pad.shape[1]) // 2
        view = cell[oy:oy + pad.shape[0], ox:ox + pad.shape[1]]
        view[cv2.dilate(pad, square) > 0] = (0, 0, 0, 255)
        view[pad > 0] = (255, 255, 255, 255)
        new[y0:y1, x0:x1] = cell
    for r in rows['mode_plain']:
        x0, y0, x1, y1 = box(r)
        area = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        area[..., 3] = 255
        m = bitmap(r['en'], PIXEL)
        h, w = m.shape
        assert h <= y1 - y0 and w <= x1 - x0, (r['en'], (h, w), (y1 - y0, x1 - x0))
        oy = (y1 - y0 - h) // 2
        ox = (x1 - x0 - w) // 2
        area[oy:oy + h, ox:ox + w][m > 0] = (255, 255, 255, 255)
        new[y0:y1, x0:x1] = area
    save(to_palette(new, orig), OUT / path.name)


# ---------------------------------------------------------------- dojo signs and logo

def refill(rgb, rect, top, bottom, seed):
    """Rebuild a board under its lettering from the clean rows above and below.

    Patches keep their columns, so wood grain stays vertical; column colours run from the top
    strip's to the bottom strip's.
    """
    x0, y0, x1, y1 = rect
    h, w, size = y1 - y0, x1 - x0, 8
    strips = [rgb[top:y0, x0:x1], rgb[y1:bottom, x0:x1]]
    means = [s.mean(axis=0) for s in strips]
    flat = [s - m for s, m in zip(strips, means)]
    rng = np.random.default_rng(seed)
    total = np.zeros((h + 2 * size, w, 3))
    energy = np.zeros((h + 2 * size, w, 1))
    window = np.outer(np.hanning(size + 2)[1:-1], np.ones(size))[..., None]
    for y in range(0, h + size, size // 2):
        for x in range(0, w, size):
            source = flat[int(rng.random() < y / h)]
            sy = rng.integers(0, len(source) - size + 1)
            piece = source[sy:sy + size, x:x + size]
            win = window[:, :piece.shape[1]]
            total[y:y + size, x:x + size] += piece * win
            energy[y:y + size, x:x + size] += win ** 2
    detail = (total / np.sqrt(np.maximum(energy, 1e-6)))[size // 2:h + size // 2]
    ramp = np.linspace(0, 1, h)[:, None, None]
    fill = means[0] * (1 - ramp) + means[1] * ramp + detail
    # feather into the original at the sides
    edge = np.minimum(np.arange(w) + 1, w - np.arange(w))
    alpha = np.clip(edge / 3, 0, 1)[None, :, None]
    return np.clip(rgb[y0:y1, x0:x1] * (1 - alpha) + fill * alpha, 0, 255).astype(np.float32)


def dojo(rows):
    for n, r in enumerate(rows['dojo']):
        path = src(r['file'])
        orig = load(path)
        x0, y0, x1, y1 = box(r)
        area = orig[y0:y1, x0:x1, :3].astype(np.float32)
        h, w = area.shape[:2]
        new = orig.copy()
        glow = r['style'] == 'glow'
        if glow:
            new[..., :3] = 0
            y0, y1, x0, x1 = 0, orig.shape[0], 8, 120
            h, w = y1 - y0, x1 - x0
            board = np.zeros((h, w, 3), np.float32)
        elif r['style'] == 'ink':
            # rough rock: no clean rows to copy, so inpaint just the dark strokes and re-grain
            rgb = np.ascontiguousarray(orig[..., :3])
            lum = rgb.mean(axis=2)
            mask = np.zeros(lum.shape, np.uint8)
            mask[y0:y1, x0:x1] = lum[y0:y1, x0:x1] < 80
            mask = cv2.dilate(mask, disk(2))
            board = cv2.inpaint(rgb, mask, 4, cv2.INPAINT_TELEA)[y0:y1, x0:x1].astype(np.float32)
            noise = np.random.default_rng(n).normal(0, 1, (h, w)).astype(np.float32)
            board += (cv2.GaussianBlur(noise, (0, 0), 0.8) * 34 * (mask[y0:y1, x0:x1] > 0))[..., None]
            board = np.clip(board, 0, 255)
        else:
            top, bottom = map(int, r['style'].split(','))
            board = refill(orig[..., :3].astype(np.float32), (x0, y0, x1, y1), top, bottom, n)
        length = h - 16
        mask = text_mask(r['en'], SERIF, length * 4, min(w - 10, 21 if not glow else 40) * 4, 1.3)
        big = place(mask, ((w) * 4, h * 4), h * 2, w * 2)
        m = np.array(Image.fromarray((big * 255).astype(np.uint8)).rotate(-90, expand=True)
                     .resize((w, h), Image.LANCZOS), np.float32) / 255
        img = board
        hard = (m * 255).astype(np.uint8)
        if glow:
            blend(img, cv2.GaussianBlur(cv2.dilate(hard, disk(5)), (0, 0), 2) / 255.0, (0, 90, 200))
            blend(img, cv2.dilate(hard, disk(2)) / 255.0, (60, 170, 255))
            blend(img, m, (255, 255, 255))
        else:
            body = tuple(int(v) for v in r['colour'].split(','))
            light = sum(body) > 250  # pale lettering casts a dark shadow, black ink a light lower lip
            blend(img, np.roll(m, (1, 1), (0, 1)) * (0.8 if light else 0.45), (20, 15, 10) if light else (255, 235, 200))
            if light:
                blend(img, np.roll(m, (-1, -1), (0, 1)) * 0.3, (255, 250, 235))
            blend(img, cv2.dilate(hard, np.ones((2, 2), np.uint8)) / 255.0, body)
        new[y0:y1, x0:x1, :3] = np.rint(img)
        save(to_palette(new, orig), OUT / path.name)


def erase(rgb, x0, y0, x1, y1, threshold, grow):
    """Inpaint the small lettering inside the box: pixels darker than the surroundings."""
    lum = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    drop = cv2.medianBlur(lum, 11).astype(int) - lum
    mask = np.zeros(lum.shape, np.uint8)
    mask[y0:y1, x0:x1] = drop[y0:y1, x0:x1] > threshold
    mask = cv2.dilate(mask, disk(grow))
    mask[:y0], mask[y1:], mask[:, :x0], mask[:, x1:] = 0, 0, 0, 0  # nothing outside the box changes
    # hide the logo letters just below while filling, so their dark edges don't bleed upwards
    below = np.zeros_like(mask)
    below[y0 - 3:y1 + 8, x0 - 3:x1 + 3] = drop[y0 - 3:y1 + 8, x0 - 3:x1 + 3] > 4
    filled = cv2.inpaint(rgb, mask | cv2.dilate(below, disk(1)), 4, cv2.INPAINT_TELEA)
    return np.where(mask[..., None] > 0, filled, rgb)


# The feathers and the swirl that run behind the title's katakana line, traced on 29142_4927:
# outline, then the clean patches of the same feather its colours come from (on 29142, on PIC1).
FEATHERS = [
    # lower left feather
    ([(32.5, 83), (38, 83), (46, 84.5), (55, 86.5), (62, 89), (70, 92.5), (78, 96), (84, 99), (86, 103),
      (66, 103), (60, 100.5), (55, 99), (49, 97.5), (45, 96), (41, 91.5), (36, 86.5)],
     (78, 74, 86, 85), (389, 198, 395, 204)),  # its own clean part is too thin: same colours as next
    # upper left feather, narrowing to its root
    ([(69, 70), (96, 70), (90, 76), (87, 82), (86.3, 90), (87, 103), (80.5, 103), (80, 95), (77.5, 89),
      (74.5, 82), (72, 76)],
     (78, 74, 86, 85), (389, 198, 395, 204)),
    # ring of the swirl around its white eye
    ([(107, 83), (101, 82), (96, 83.5), (92.5, 86.5), (90.5, 91), (90.5, 96), (92, 103), (95, 103),
      (93.5, 96), (93.5, 92), (95, 88.5), (98, 86), (102, 85), (107, 86)],
     (96, 80, 108, 84), (400, 202, 410, 205)),
    # long lower right feather
    ([(106, 79), (115, 80), (125, 82), (133, 83.5), (140, 86.5), (145, 89), (150, 91.5), (156, 94.5), (162, 98),
      (167, 101), (158, 101), (150, 99), (142, 96.5), (135, 94.5), (130, 92), (124, 89), (117, 86),
      (108, 84)],
     (110, 80, 140, 86), (410, 205, 418, 206)),
    # its stem, curving down beside the swirl
    ([(107, 84), (114, 85), (116.5, 90), (117.5, 96), (118, 103), (112.5, 103), (112.5, 96), (111, 90)],
     (111, 87, 115, 100), (410, 205, 418, 206)),
]


def redraw_feathers(orig, rect, pic):
    """Rebuild the strip `rect` as flat background plus the feathers, with no inpainting.

    `pic` marks PIC1, the same logo at 0.63x over art, where the feathers have white outlines.
    """
    x0, y0, x1, y1 = rect
    rgb = orig[..., :3].astype(np.float32)
    rng = np.random.default_rng(0)
    img = rgb.copy()
    if pic:
        for y in range(y0, y1):
            img[y, x0:x1] = np.median(rgb[y, 452:459], axis=0)
            left = rgb[y, 362:x0]  # the character's dress, left of the logo's gap
            img[y, x0:377] = left[rng.integers(0, len(left), 377 - x0)]
    else:
        img[y0:y1, x0:x1] = 255
    for outline, sample, pic_sample in FEATHERS:
        points = np.array(outline, np.float32)
        if pic:
            points = (points - (33, 83)) * (0.632, 0.625) + (363, 204.5)
        a0, b0, a1, b1 = pic_sample if pic else sample
        colours = rgb[b0:b1, a0:a1].reshape(-1, 3)
        colours = colours[colours.min(axis=1) < (225 if pic else 180)]  # leave the white around the feather out

        def cover(thickness):
            big = np.zeros((rgb.shape[0] * 8, rgb.shape[1] * 8), np.uint8)
            pts = [np.rint(points * 8).astype(np.int32)]
            cv2.fillPoly(big, pts, 255)
            if thickness:
                cv2.polylines(big, pts, True, 255, thickness)
            return cv2.resize(big, rgb.shape[1::-1], interpolation=cv2.INTER_AREA)[..., None] / 255.0

        if pic:
            edge = cover(14)
            img = img * (1 - edge) + 253 * edge
        face = cover(0)
        img = img * (1 - face) + colours[rng.integers(0, len(colours), img.shape[:2])] * face
    out = orig[..., :3].copy()
    out[y0:y1, x0:x1] = np.rint(img[y0:y1, x0:x1])
    return out


def logo(rows):
    for r in rows['logo']:
        texture = r['file'][0].isdigit()
        path = src(r['file']) if texture else DISC / r['file']
        orig = load(path)
        if r['style'] == 'feathers':
            rgb = redraw_feathers(orig, box(r), not texture)
        elif r['style'] == 'white':
            rgb = orig[..., :3].copy()
            x0, y0, x1, y1 = box(r)
            rgb[y0:y1, x0:x1] = 255
        else:
            threshold, grow = map(int, r['style'].split(','))
            rgb = erase(np.ascontiguousarray(orig[..., :3]), *box(r), threshold, grow)
        if r['en']:  # the XMB icon has no "PORTABLE" of its own
            m = bitmap(r['en'], TINY).astype(np.uint8)
            x0, y0, x1, y1 = box(r)
            big = np.zeros(rgb.shape[:2], np.uint8)
            h, w = m.shape
            big[y0 + 1:y0 + 1 + h, x1 - w - 1:x1 - 1] = m
            img = rgb.astype(np.float32)
            blend(img, cv2.dilate(big, np.ones((3, 3), np.uint8)) * 0.9, (255, 253, 248))
            blend(img, big, tuple(int(v) for v in r['colour'].split(',')))
            rgb = np.rint(img).astype(np.uint8)
        new = orig.copy()
        new[..., :3] = rgb
        if texture:
            save(to_palette(new, orig), OUT / path.name)
        else:
            (OUT / 'PSP_GAME' / r['file']).parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(rgb).save(OUT / 'PSP_GAME' / r['file'], optimize=True)


def box(row):
    return tuple(int(v) for v in row['box'].split(','))


def main():
    rows = collections.defaultdict(list)
    with open(ROOT / 'gfx/textures.tsv', encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
            rows[row['kind']].append(row)
    for step in (hud, elements, banner, battle_modes, badges, tiles, dojo, logo):
        step(rows)
    written = list(OUT.rglob('*.[pP][nN][gG]'))
    for p in written:
        source = UTX / p.name if p.parent == OUT else DISC / p.relative_to(OUT / 'PSP_GAME')
        a, b = Image.open(p), Image.open(source)
        assert a.size == b.size, p
        if p.parent == OUT:
            assert len(a.convert('RGBA').getcolors(1 << 17)) <= 256, p
    print(len(written), 'files in', OUT)


if __name__ == '__main__':
    main()
