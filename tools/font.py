"""NormalFont in the PSP MrtsEngine package. The CELF header uses logical package sizes."""
import struct

HEADER = struct.pack("<4I", 7204, 13, 13, 4)
GLYPHS = 7204
STRIDE = 13 * 4


def widths(blob):
    """Return advances for printable ASCII. The raw table also includes game-specific aliases."""
    if blob.count(HEADER) != 1:
        raise ValueError("expected one NormalFont in the preload")
    start = blob.index(HEADER) + len(HEADER)
    end = start + 3 + GLYPHS * STRIDE
    if blob[start:start + 3] != b"\x50\xdd\x2d" or blob[end:end + 2] != b"\x64\x70":
        raise ValueError("unexpected NormalFont array lengths")
    table = blob[end + 2:end + 2 + GLYPHS]
    if len(table) != GLYPHS or not all(0 < w <= 15 for w in table[32:127]):
        raise ValueError("bad NormalFont advances")
    return {chr(i): table[i] for i in range(32, 127)}


def advances(bundles):
    gm, title = (widths(bundles[name]) for name in ("CELFGM.LIX", "CELFID.LIX"))
    if gm != title:
        raise ValueError("title and field fonts disagree")
    return gm


def pixels(text, widths):
    return sum(widths[c] for c in text)


def fill(tag, limit, widths):
    """Keep the probe readable and land a visible stroke in the last cell."""
    if pixels(tag, widths) > limit - 6:
        tag = tag.strip("[]")
    line = tag
    for c in " The quick brown fox jumps over the lazy dog." * 3:
        if pixels(line + c, widths) > limit - 10:
            break
        line += c
    gap = limit - pixels(line, widths)
    if gap == 5 and widths["r"] == 5:
        return line + "r"
    for n in range(gap // 7, -1, -1):
        for m in range((gap - 7 * n) // 4, -1, -1):
            rem = gap - 7 * n - 4 * m
            if not rem % 3:
                return line + "0" * n + "f" * m + "i" * (rem // 3)
    raise ValueError(f"{tag} cannot fill {limit}px")
