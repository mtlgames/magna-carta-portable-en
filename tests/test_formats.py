import struct
import sys
import zlib

sys.path.insert(0, "tools")

import msg  # noqa: E402
import smpf  # noqa: E402


def test_string_table_roundtrip():
    strings = [(0, "あ$n".encode("cp932")), (7, b"")]
    data = msg.build(strings)
    assert msg.parse(data) == strings
    assert msg.parse(data + b"\0") is None


def test_inflate_chunks():
    blob = b""
    for part in (b"abc", b"de"):
        packed = zlib.compress(part)
        blob += struct.pack("<II", len(part), len(packed)) + packed
    assert smpf.inflate(blob) == b"abcde"
