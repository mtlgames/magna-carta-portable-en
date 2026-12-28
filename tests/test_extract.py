"""Small fixtures for the extraction gate. tools/extract.py check tests the original disc."""
import json
import struct
import sys
from collections import Counter

import pytest

sys.path.insert(0, "tools")

import extract  # noqa: E402
import msg  # noqa: E402
import textbank as tb  # noqa: E402


def test_message_ids_whitespace_controls_and_resize():
    pool = msg.build([(7, "　…$n$D04\t ".encode("cp932")), (2, b""), (9, b"end")])
    rows = extract.inventory(123, pool, "en", Counter())
    assert [r["id"] for r in rows] == ["123:7", "123:2", "123:9"]
    assert rows[0]["jp"] == "　…$n$D04[09] "
    assert rows[1]["status"] == "data"
    assert msg.parse(tb.rebuild(123, pool, {"123:7": b"new"})) == [(7, b"new"), (2, b""), (9, b"end")]


def test_alias_and_duplicate_pointers_are_rejected():
    pool = bytearray(msg.build([(3, b"x"), (4, b"x")]))
    struct.pack_into("<I", pool, 20, 0)
    with pytest.raises(ValueError, match="alias"):
        list(tb.fields(pool))
    with pytest.raises(ValueError, match="duplicate"):
        list(tb.fields(msg.build([(3, b"x"), (3, b"y")])))


def test_variant_and_korean_are_lossless():
    value = bytes.fromhex("fbf2") + "雲志流".encode("cp932")
    row = extract.inventory(2459, msg.build([(0, value)]), "en", Counter())[0]
    assert row["jp"] == "[FB][F2]雲志流" and "靑雲志流" in row["notes"]
    korean = msg.build([(0, "있잖아".encode("cp949"))])
    assert extract.inventory(356, korean, "en", Counter())[0]["jp"] == "있잖아"


def test_fixed_padding_sibling_and_bundle():
    table = struct.pack("<III", 1, 25, 41) + b"X" + bytes(254) + b"\xff" * 72 + b"Y" + bytes(254) + bytes(8)
    assert len(table) == 602
    edited = tb.rebuild(953, table, {"953@12": b"Z" * 254})
    assert edited[12:267] == b"Z" * 254 + b"\0" and edited[267:] == table[267:]
    with pytest.raises(ValueError, match="at most"):
        tb.rebuild(953, table, {"953@12": b"Z" * 255})
    with pytest.raises(ValueError, match="padding"):
        tb.rebuild(953, table[:14] + b"X" + table[15:], {})
    header = struct.pack("<128sI", rb"..\Item\00000953.itm", len(table))
    bundle = b"prefix" + header + table + b"suffix"
    assert tb.rebuild_bundle(bundle, {953: edited}) == b"prefix" + header + edited + b"suffix"


def test_unmapped_run():
    with pytest.raises(ValueError, match="uncovered"):
        extract.inventory(123, b"\0" * 12 + "カリンツ".encode("cp932"), "en", Counter())


def test_script_integrity_and_target_preservation(tmp_path):
    rows = extract.inventory(7, msg.build([(0, "犬".encode("cp932"))]), "en", Counter())
    path = tmp_path / "00007.json"
    path.write_text(json.dumps([dict(rows[0], en="Dog", status="done")]), encoding="utf-8")
    assert extract.verify_rows(path, rows, "en") == {"7:0": "犬".encode("cp932")}
    for damaged in ([], [dict(rows[0], jp="猫")], [dict(rows[0], offset=4)]):
        path.write_text(json.dumps(damaged), encoding="utf-8")
        with pytest.raises(ValueError):
            extract.verify_rows(path, rows, "en")
