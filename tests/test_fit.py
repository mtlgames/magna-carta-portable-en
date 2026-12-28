import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import fit  # noqa: E402

WIDTHS = {chr(c): 5 for c in range(32, 127)}  # 6 px a letter, less the last gap or not: only relative widths matter
BOX = (120, 3, 0)


def rows(text):
    return text.split("$n")


def test_lines_fit_and_keep_every_word():
    text = "The quick brown fox jumps over the lazy dog and then it goes home to sleep for a very long time indeed"
    out = rows(fit.layout("npc", text, BOX, WIDTHS))
    assert max(fit.pixels(x, WIDTHS) for x in out) <= 120
    assert " ".join(x for x in out if x).split() == text.split()


def test_page_break_starts_a_fresh_window():
    assert rows(fit.layout("npc", "One.$n$nTwo.", BOX, WIDTHS)) == ["One.", "", "", "Two."]


def test_fixed_box_keeps_its_blank_line():
    assert rows(fit.layout("dojo_detail", "One.$n$nTwo.", BOX, WIDTHS)) == ["One.", "", "Two."]


def test_formats_and_single_rows_stay_as_written():
    assert fit.layout("npc", "%d Sid" + " word" * 30, BOX, WIDTHS) == "%d Sid" + " word" * 30
    assert fit.layout("item", "A long item name that never wraps", (60, 1, 0), WIDTHS).count("$n") == 0


def test_no_orphaned_last_word():
    out = rows(fit.layout("npc", "aaaa bbbb cccc dddd eeee ffff", BOX, WIDTHS))
    assert len(out) == 1 or fit.pixels(out[-1], WIDTHS) > 40
