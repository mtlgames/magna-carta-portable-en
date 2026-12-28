"""Fast writer checks. The full disc test is python -X utf8 tools/build.py --identity."""
import io
import struct
import sys

import pytest

sys.path.insert(0, "tools")

import build  # noqa: E402
import smpf  # noqa: E402


def test_repack_preserves_physical_order_and_relocates_later_entries():
    sector = 2048
    archive = bytearray(5 * sector)
    struct.pack_into("<4sI", archive, 0, b"SMPF", 2)
    struct.pack_into("<HH", archive, sector, 10, 20)
    struct.pack_into("<IIII", archive, 2 * sector, 4, 1, 3, 2)
    archive[3 * sector : 3 * sector + 2] = b"AB"
    archive[4 * sector] = 67
    source = io.BytesIO(b"prefix" + archive)
    assert smpf.repack(source, 6, lambda i, key, blob: blob) == archive

    def grow(i, key, data):
        assert (key, data) == [(10, b"C"), (20, b"AB")][i]
        return data * 1025 if key == 20 else data

    larger = smpf.repack(source, 6, grow)
    assert smpf.directory(io.BytesIO(larger)) == [(10, 5, 1), (20, 3, 2050)]
    assert larger[3 * sector :] == b"AB" * 1025 + bytes(2046) + b"C" + bytes(2047)


@pytest.mark.parametrize("size", [1, 81920, 81921, 2 * 81920])
def test_chunk_boundaries(size):
    data = b"x" * size
    packed = smpf.deflate(data)
    first, stored = struct.unpack_from("<II", packed)
    assert first == min(size, 81920)
    if size > first:
        assert struct.unpack_from("<I", packed, 8 + stored)[0] == size - first
    assert smpf.inflate(packed) == data


@pytest.mark.parametrize("bad, offset", [(b"aXc", "0x1"), (b"ab", "0x2"), (b"abcd", "0x3")])
def test_identity_detects_changes(tmp_path, bad, offset):
    original, rebuilt = tmp_path / "src", tmp_path / "dst"
    original.write_bytes(b"abc")
    rebuilt.write_bytes(bad)
    with pytest.raises(ValueError, match=offset):
        build.verify_identity(original, rebuilt)
