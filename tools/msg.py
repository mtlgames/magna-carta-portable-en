"""String tables (raw SMPF entries holding dialogue and messages). Layout: docs/re/text.md.

u32 count, count * (u32 id, u32 offset, u32 length), u32 pool size, pool of Shift-JIS strings.
"""
import struct


def parse(data):
    """[(id, bytes)] or None when `data` is not a string table."""
    if len(data) < 8:
        return None
    count = struct.unpack_from("<I", data)[0]
    head = 4 + 12 * count
    if not count or head + 4 > len(data):
        return None
    size = struct.unpack_from("<I", data, head)[0]
    if head + 4 + size != len(data):
        return None
    pool, out = data[head + 4 :], []
    for i in range(count):
        ident, offset, length = struct.unpack_from("<III", data, 4 + 12 * i)
        if offset + length > size:
            return None
        out.append((ident, pool[offset : offset + length]))
    return out


def build(strings):
    """The inverse of parse() for a pool laid out in record order."""
    records, pool = b"", b""
    for ident, text in strings:
        records += struct.pack("<III", ident, len(pool), len(text))
        pool += text
    return struct.pack("<I", len(strings)) + records + struct.pack("<I", len(pool)) + pool
