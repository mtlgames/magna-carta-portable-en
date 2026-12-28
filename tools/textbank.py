"""Text layouts for ULJS-00042. Offsets are relative to the uncompressed table, never the ISO."""
import re
import struct
from dataclasses import dataclass
from functools import cache

import msg
from tbl import Table

# (second u32, record stride) -> (offset in record, field size including NUL, role).
# The second u32 alone is ambiguous, e.g. 14 also occurs on 60-byte binary rows.
LAYOUTS = {
    (2, 260): [(4, 128, "ui"), (132, 128, "ui_detail")],
    (25, 594): [(4, 255, "item"), (331, 255, "item_detail")],
    (12, 560): [(8, 80, "targets"), (88, 240, "order"), (328, 200, "hint")],
    (23, 822): [(8 + 74 * i, 70, "gift") for i in range(11)],
    (4, 2052): [(4 + 512 * i, 512, "friendship") for i in range(4)],
    (14, 564): [(4, 256, "dojo"), (308, 256, "dojo_detail")],
    (5, 526): [(8, 255, "index"), (271, 255, "index_detail")],
    (9, 548): [(32, 512, "advice")],
    (11, 299): [(4, 255, "character")],
    (7, 192): [(4, 40, "ability"), (64, 128, "ability_detail")],
    (22, 251): [(4, 100, "style"), (184, 67, "style_detail")],
    (11, 132): [(4, 25, "location"), (45, 87, "location_detail")],
}
KOREAN = {218, 356, 358, 443}
CELF_ONLY = {460, 466, 468, 1643}
# The two inline StringConst operands in MrtsFieldMapWindow.WorldMapRun.
# A virtual table concatenates just their NUL-terminated payloads, never the opcodes.
MAP_BUTTONS = 99999
MAP_OFFSETS = {"CELFGM.LIX": 2784686, "CELFID.LIX": 2828496}


def map_buttons(blob, name):
    first = MAP_OFFSETS[name]
    second = first + 36
    for pos, size in ((first, 4), (second, 6)):
        if (blob[pos - 1:pos] != b"\x1f" or b"\0" in blob[pos:pos+size]
                or blob[pos+size:pos+size+6] != b"\0\x1e\0\0\x80\xbf"):
            raise ValueError("unexpected WorldMapRun button operand")
    return blob[first:first+5] + blob[second:second+7]


CELF_SHARED = {682, 953, 1238, 1239, 1240, 1249, 1255, 2381, 2788, 3591, 6460, 6461, 9962, 11012}
MEMBER = re.compile(rb"\.\.\\\w+\\(\d{8})\.\w{3}\x00")


def members(blob):
    """Yield (key, start, end) of text tables inside a CELF or SHIP 65532 bundle."""
    for m in MEMBER.finditer(blob):
        key = int(m[1])
        if key in CELF_ONLY or key in CELF_SHARED:
            start = m.start() + 132
            end = start + struct.unpack_from("<I", blob, start - 4)[0]
            if end > len(blob):
                raise ValueError(f"short member {key} at {start}")
            yield key, start, end


@cache
def codec(encoding):
    """Build a Thingy table from canonical single/double byte mappings. Controls stay [XX]."""
    if encoding == "raw":
        return Table([])
    lines = []
    for i in range(32, 0x10000):
        b = i.to_bytes(1 if i < 256 else 2, "big")
        try:
            ch = b.decode(encoding)
        except UnicodeDecodeError:
            continue
        if len(ch) == 1 and ch.isprintable() and ch.encode(encoding) == b:
            lines.append(f"{b.hex()}={ch}")
        elif ch == "\u3000":
            lines.append(f"{b.hex()}={ch}")
    return Table(lines)


@dataclass(frozen=True)
class Field:
    offset: int
    size: int
    role: str
    # Only variable-length message tables have pointer records.
    ident: int | None = None

    def label(self, key):
        return f"{key}:{self.ident}" if self.ident is not None else f"{key}@{self.offset}"

    def read(self, data):
        value = data[self.offset:self.offset + self.size]
        if len(value) != self.size:
            raise ValueError(f"short field at {self.offset}")
        if self.ident is not None:
            return value
        value, nul, tail = value.partition(b"\0")
        if not nul or any(tail):
            raise ValueError(f"missing NUL or nonzero padding at {self.offset}")
        return value

    def pack(self, value):
        if self.ident is not None:
            return value
        if b"\0" in value or len(value) >= self.size:
            raise ValueError(f"expected at most {self.size - 1} non-NUL bytes at {self.offset}")
        return value.ljust(self.size, b"\0")


def fields(data, key=None):
    """All fields in file order, including empty slots. Non-text entries yield nothing."""
    if key == MAP_BUTTONS:
        yield Field(0, 5, "map.answer")
        yield Field(5, 7, "map.answer")
        return
    strings = msg.parse(data)
    if strings is not None:
        if len(dict(strings)) != len(strings) or msg.build(strings) != data:
            raise ValueError("duplicate id, alias, gap or out-of-order message pool")
        start = 8 + 12 * len(strings)
        for ident, value in strings:
            yield Field(start, len(value), "message", ident)
            start += len(value)
        return
    if len(data) < 8:
        return
    count, tag = struct.unpack_from("<II", data)
    if (count, tag, len(data)) == (31, 1, 12328):
        # Four groups of 512-byte slots. Two intervening groups are entirely empty on this disc.
        for base, n in ((20, 10), (5144, 5), (7708, 4), (9756, 5)):
            for i in range(n):
                yield Field(base + 512 * i, 512, "npc")
    elif len(data) == 12 + tag * 532 and struct.unpack_from("<I", data, 8)[0] == 5:
        for i in range(tag):
            yield Field(28 + 532 * i, 512, "conversation")
    elif count and (len(data) - 8) % count == 0:
        stride = (len(data) - 8) // count
        layout = LAYOUTS.get((tag, stride))
        if layout:
            for i in range(count):
                for off, size, role in layout:
                    yield Field(8 + stride * i + off, size, role)


def rebuild(key, data, values):
    """Rebuild a text table from id -> encoded bytes. An unspecified field keeps its original."""
    strings = []
    out = bytearray(data)
    for field in fields(data, key):
        label = field.label(key)
        value = values.get(label, field.read(data))
        if field.ident is not None:
            strings.append((field.ident, value))
        else:
            if key == MAP_BUTTONS:
                # The VM reads to the first NUL. Padding after it would execute as instructions.
                value = value.center(field.size - 1, b" ")
            out[field.offset:field.offset + field.size] = field.pack(value)
    return msg.build(strings) if strings else bytes(out)


def rebuild_bundle(blob, tables, name=None):
    """Patch every embedded copy without changing unrelated members or their offsets."""
    out = bytearray(blob)
    for key, start, end in members(blob):
        table = tables[key]
        if len(table) != end - start:
            raise ValueError(f"member {key} changed size")
        out[start:end] = table
    if name in MAP_OFFSETS and MAP_BUTTONS in tables:
        map_buttons(blob, name)
        first = MAP_OFFSETS[name]
        pair = tables[MAP_BUTTONS]
        out[first:first+5] = pair[:5]
        out[first+36:first+43] = pair[5:]
        if len(out) != len(blob) or map_buttons(out, name) != pair:
            raise ValueError("invalid WorldMapRun button sizes")
    return bytes(out)
