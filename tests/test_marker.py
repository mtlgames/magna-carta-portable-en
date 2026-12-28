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
        assert value.startswith(marker.tag(i))
        assert value.isascii() and len(value) <= row.get("max", 65535)
        for token in (r"%\d*[ds]", r"\$D\d\d"):
            assert re.findall(token, value) == re.findall(token, row["jp"])
        tags.add(marker.tag(i))
    assert len(tags) == 13883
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
    assert set(marker.limits()) <= groups
    assert marker.drawn("[09]A$D12$nB") == r"A\nB"
