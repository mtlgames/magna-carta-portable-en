import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools", "debug"))
import scenes  # noqa: E402
import warp  # noqa: E402


def test_command_line_fits_the_eboot_slot():
    line = warp.command_line(15, "field")
    assert line.rstrip(b"\0") == b"-ell?fieldid=15,gamemode=field -mll -dll"
    assert len(line) == warp.ROOM + 1
    with pytest.raises(ValueError):
        warp.command_line(1234567, "battle")


def test_scene_list_loads_and_rejects_duplicates(tmp_path):
    tsv = tmp_path / "s.tsv"
    tsv.write_text("# c\na\t15\t60 -\t\nb\t583\t\t15\ttitle\ta\n", encoding="utf-8")
    assert scenes.load(tsv) == [("a", 15, "60 -", 15, "field", ""), ("b", 583, "", 15, "title", "a")]
    for bad in ("a\t1\t\t\na\t2\t\t\n", "a\t1\t\t\t\tnone\n"):
        tsv.write_text(bad, encoding="utf-8")
        with pytest.raises(ValueError):
            scenes.load(tsv)


def test_stick_keys_parse_without_leaking_into_psp():
    assert warp.parse_route("5 lup+circle") == [(5, {"lup", "circle"})]
    assert "lup" not in warp.psp.BUTTONS


def test_repo_scene_list():
    rows = scenes.load(os.path.join(os.path.dirname(__file__), "..", "tools", "debug", "scenes.tsv"))
    assert rows
