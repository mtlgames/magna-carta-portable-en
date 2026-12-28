"""Line and page breaks for the English. script/ holds each entry as written: running text, `$n` for a wanted line
break, `$n$n` for a wanted page break. layout() wraps it to the box's pixel width; the paged windows show three rows,
then wait for circle (docs/re/text.md, Line breaks)."""
import re

import font

PAGED = {"message", "field.dialogue", "npc", "conversation", "advice", "friendship", "gift", "gift.sample",
         "quiz.question", "order", "hint", "fortune.reading"}
CODE = re.compile(r"\$D\d\d|\[09\]")
WIDE = dict.fromkeys("○×△□♪", 12)  # full-width signs of the game's font that the English keeps
ROWS = 3


def pixels(text, widths):
    return font.pixels(CODE.sub("", text), widths | WIDE)


def wrap(text, limit, widths):
    """Greedy lines within limit pixels. Word by word, so a word wider than the box stays whole and fails the check."""
    out, line = [], ""
    for word in text.split(" "):
        trial = f"{line} {word}" if line else word
        if line and pixels(trial, widths) > limit:
            out.append(line)
            trial = word
        line = trial
    return out + [line]


def balanced(text, limit, widths):
    """The same number of lines as greedy, as even as possible: no orphaned last word."""
    lines = wrap(text, limit, widths)
    if len(lines) < 2 or max(pixels(x, widths) for x in lines) > limit:
        return lines
    low, high = 1, limit
    while low < high:
        mid = (low + high) // 2
        got = wrap(text, mid, widths)
        if len(got) > len(lines) or any(pixels(x, widths) > mid for x in got):
            low = mid + 1
        else:
            high = mid
    return wrap(text, high, widths)


def pages(group, en, budget, widths):
    """[[line, ..], ..]: the rows of each window of a paged box, or one list for a fixed box."""
    limit = budget[0]
    out = []
    for page in en.split("$n$n") if group in PAGED else [en]:
        lines = [x for part in page.split("$n") for x in balanced(part, limit, widths)]
        out += [lines[i:i + ROWS] for i in range(0, len(lines), ROWS)] if group in PAGED else [lines]
    return out


def layout(group, en, budget, widths):
    """English as the game stores it, lines joined by $n."""
    if "%" in en or budget[1] == 1:
        return en
    *full, last = pages(group, en, budget, widths)
    # A short page is filled with blank rows so that the next one starts on a fresh window.
    return "$n".join([x for p in full for x in p + [""] * (ROWS - len(p))] + last)
