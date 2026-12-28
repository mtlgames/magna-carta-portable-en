"""The marker inventory, reserved codes and font metrics must survive growth."""
import re
import sys

import pytest

sys.path.insert(0, "tools")

import font  # noqa: E402
import marker  # noqa: E402


def test_unique_tags_and_fixed_bounds():
    tags = set()
    for i, (key, row) in enumerate(marker.rows()):
        value = marker.probe(i, row)
        assert value.startswith(marker.tag(i, row))
        assert value.isascii() and len(value) <= row.get("max", 65535)
        for token in (r"%\d*[ds]", r"\$D\d\d"):
            assert re.findall(token, value) == re.findall(token, row["jp"])
        tags.add(marker.tag(i, row))
    assert len(tags) == 13885
    with pytest.raises(ValueError):
        marker.tag(36**3)


def test_font_table_and_calibration():
    fake = (font.HEADER + b"\x50\xdd\x2d" + bytes(font.GLYPHS * font.STRIDE) + b"\x64\x70"
            + bytes([5]) * font.GLYPHS)
    widths = font.widths(fake)
    assert font.pixels("Just a test", widths) == 55
    with pytest.raises(ValueError):
        font.widths(fake[:-1])
    with pytest.raises(ValueError):
        font.widths(fake + fake)
    widths.update({"0": 7, "i": 3, "f": 4})
    for limit in range(40, 450):
        assert font.pixels(font.fill("[TAG]", limit, widths), widths) == limit


def test_group_coverage_and_display_text():
    groups = {marker.group(k, row) for k, row in marker.rows()}
    assert set(marker.limits()) == groups
    assert marker.drawn("[09]A$D12$nB") == r"A\nB"
    assert marker.fits(r"WW\nW", (20, 2, 2), {"W": 10})
    assert not marker.fits(r"WW\nW", (20, 1, 2), {"W": 10})
    assert not marker.fits("iii", (20, 1, 2), {"i": 3})
    assert not marker.fits("WW", (19, 1, 2), {"W": 10})


def test_save_expansion():
    widths = {chr(i): 6 for i in range(32, 127)}
    widths.update({"0": 7, "i": 3, "f": 4, "r": 5})
    limits = marker.limits()
    text = marker.expand("save.summary", "%s %02d:%02d:%02d %d", limits, widths)
    name, tail = text.rsplit(" 999", 1)
    assert font.pixels(name, widths) == limits["location"][0]
    assert tail == ":59:59 2147483647"


def test_map_button_operands_stay_inside_bytecode(monkeypatch):
    tb = marker.textbank
    monkeypatch.setitem(tb.MAP_OFFSETS, "sample", 1)
    tail = b"\0\x1e\0\0\x80\xbf"
    blob = b"\x1f" + b"abcd" + tail + bytes(25) + b"\x1f" + b"abcdef" + tail
    key = tb.MAP_BUTTONS
    original = tb.map_buttons(blob, "sample")
    pair = tb.rebuild(key, original, {"99999@0": b"Yes", "99999@5": b"No"})
    result = tb.rebuild_bundle(blob, {key: pair}, "sample")
    assert result == b"\x1fYes " + tail + bytes(25) + b"\x1f  No  " + tail
    assert tb.map_buttons(result, "sample") == pair
    with pytest.raises(ValueError):
        tb.rebuild(key, original, {"99999@0": b"Never"})
    with pytest.raises(ValueError):
        tb.map_buttons(blob[:-1], "sample")
