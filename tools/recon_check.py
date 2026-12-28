"""Phase 1's done-when against the unpacked disc (work/disc): notes exist, archive and string tables read."""
import os
import sys

import msg
import smpf

SHIP = "work/disc/PSP_GAME/USRDIR/SHIP.PPS"


def main():
    for name in ("archives", "text", "textures", "graphics"):
        assert os.path.getsize(f"docs/re/{name}.md") > 500, name
    tables = strings = 0
    with open(SHIP, "rb") as f:
        entries = smpf.directory(f)
        assert len(entries) == 9518, len(entries)
        for _, sector, stored in entries:
            f.seek(sector * 0x800)
            data = f.read(stored)
            parsed = msg.parse(data)
            if parsed is None:
                continue
            assert msg.build(parsed) == data, f"sector {sector} does not roundtrip"
            tables += 1
            strings += len(parsed)
    assert (tables, strings) == (710, 8027), (tables, strings)
    print(f"ok: {len(entries)} entries, {tables} string tables, {strings} strings")


if __name__ == "__main__":
    sys.exit(main())
