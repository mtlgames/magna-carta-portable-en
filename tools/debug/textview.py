"""String viewer: show any string in the game's own dialogue box and shoot it (docs/re/debug.md).

    python -X utf8 tools/debug/textview.py 1944:3 1944:4 [--all TABLE] [--text "any text$nline 2"]
                                           [--iso ISO] [--state work/states/dialogue.ppst] [--out work/qa/textview]

Ids are TABLE:ID (SHIP key : string id). The state is the `dialogue` scene (scenes.tsv): intro, line 1944:2 on screen.
Per string: load the state, point the next line's string object (1944:3) at the wanted bytes, press circle, shoot.
Writes OUT/<table>_<id>.png and OUT/shown.tsv (table, id, text as drawn).
"""
import argparse
import base64
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import warp  # noqa: E402  (puts the skill's scripts on the path)
from warp import psp  # noqa: E402
import iso9660  # noqa: E402
import msg  # noqa: E402
import smpf  # noqa: E402

NEXT_LINE = (1944, 3)  # the line that follows the one on screen in the `dialogue` state
RAM = 0x08800000
RAM_SIZE = 0x01800000


class Tables:
    """String tables of the SHIP.PPS inside an ISO."""

    def __init__(self, iso):
        self.f = open(iso, "rb")
        lba = next(lba for path, lba, _, _ in iso9660.listing(self.f) if path.endswith("/USRDIR/SHIP.PPS"))
        self.base = lba * 2048
        self.entries = {k: (s, n) for k, s, n in smpf.directory(self.f, self.base)}
        self.cache = {}

    def get(self, table):
        """{id: bytes}"""
        if table not in self.cache:
            sector, stored = self.entries[table]
            self.f.seek(self.base + sector * 2048)
            rows = msg.parse(self.f.read(stored))
            if rows is None:
                raise ValueError("%d is not a string table" % table)
            self.cache[table] = dict(rows)
        return self.cache[table]


def find_string_object(ram, text):
    """Offset in `ram` of the {pointer, length+1, capacity} triple that owns `text`."""
    at = ram.find(text + b"\0")
    while at >= 0:
        ref = ram.find(struct.pack("<II", RAM + at, len(text) + 1))
        if ref >= 0:
            return ref
        at = ram.find(text + b"\0", at + 1)
    raise RuntimeError("line %r is not loaded: is the state the dialogue scene of this build?" % text[:20])


def show(run, state, anchor, items, out):
    """items: [(name, bytes)]; one screenshot each."""
    ws = run.ws

    def write(address, data):
        ws.call("memory.write", address=address, base64=base64.b64encode(data).decode())

    for i, (name, text) in enumerate(items):
        ws.call("game.state.load", path=os.path.abspath(state), wait=True)
        run.base = ws.call("cpu.status")["us"]
        if not i:  # Same state, same addresses for the whole batch.
            ram = ws.mem(RAM, RAM_SIZE)
            ref = find_string_object(ram, anchor)
            scratch = ram.find(bytes(0x10000), 0x00A00000)
            if scratch < 0:
                raise RuntimeError("no free scratch memory in this state")
        data = text + b"\0"
        if len(data) > 0xff00:
            raise ValueError("viewer input exceeds the scratch region")
        write(RAM + scratch + 0x100, data)
        write(RAM + ref, struct.pack("<III", RAM + scratch + 0x100, len(data), len(data)))
        run.keys = None
        run.press({"circle"})
        run.run_to(6)
        run.press(set())
        run.run_to(156)
        run.shot(name + ".png")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--all", type=int, help="every string of this table")
    ap.add_argument("--text", help="show this text instead of a stored string")
    ap.add_argument("--iso", default="rom/Magna Carta Portable.iso")
    ap.add_argument("--state", default="work/states/dialogue.ppst")
    ap.add_argument("--out", default="work/qa/textview")
    a = ap.parse_args()
    tables = Tables(a.iso)
    items = []
    for ident in a.ids:
        table, string = (int(x) for x in ident.split(":"))
        items.append(("%d_%d" % (table, string), tables.get(table)[string]))
    if a.all is not None:
        items += [("%d_%d" % (a.all, i), text) for i, text in tables.get(a.all).items()]
    if a.text:
        items.append(("text", a.text.encode("cp932")))
    if not items:
        ap.error("nothing to show")
    anchor = tables.get(NEXT_LINE[0])[NEXT_LINE[1]]
    os.makedirs(a.out, exist_ok=True)
    run = psp.Run(psp.find_emu(None), a.iso, a.out, state=a.state, extra=warp.GPU,
                  memstick=os.path.abspath(os.path.join(a.out, "memstick")))
    try:
        run.ws.s.settimeout(300)
        show(run, a.state, anchor, items, a.out)
    finally:
        run.close()
    with open(os.path.join(a.out, "shown.tsv"), "w", encoding="utf-8") as f:
        for name, text in items:
            f.write("%s\t%s\n" % (name.replace("_", "\t"), text.decode("cp932", "replace").replace("\n", "\\n")))
    print("%d shown in %s" % (len(items), a.out))


if __name__ == "__main__":
    main()
