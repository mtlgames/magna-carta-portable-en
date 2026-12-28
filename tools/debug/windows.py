"""Probe more field windows in a running marker build via MrtsFieldSentinelWindow."""
import argparse
import base64
import re
import struct
import threading

from measure import BOOT, build, marker, psp, warp
from textview import RAM, RAM_SIZE

PRICE = b"\x1e" + struct.pack("<f", 1.0)
STRINGS = b"\x1fQA\0\x1f\0"
WINDOWS = {
    "camp": ("ShowCampWindow", b""),
    "fortune": ("ShowDivinationWindow", b"\x1fQA\0"),
    "shop": ("ShowStoreWindow", b"\x25" + STRINGS + PRICE + b"\x25"),
    "smith": ("ShowBSWindow", STRINGS + PRICE + b"\x25\x26\x25"),
    "world": ("ShowMapWindows", b""),
}


def functions(ram):
    """Find the loaded script owner and its UFunctions, not the base class's empty stubs."""
    def word(addr):
        return struct.unpack_from("<I", ram, addr - RAM)[0]

    def refs(addr):
        return (RAM + m.start() for m in re.finditer(re.escape(struct.pack("<I", addr)), ram))

    def one(seq):
        result, = seq
        return result

    signature = rb"\x19\x48....\x06\0\0\x1c....\x16\x1b....\x16\x04\x0b"
    name = b"ShowFieldMenuWindow\0"
    ident = word(RAM + ram.index(name) - 8) & 0xffff
    func = one(p - 32 for p in refs(ident) if p % 16 == 0 and word(p + 28) == 23
               and re.fullmatch(signature, ram[word(p + 24)-RAM:word(p + 24)-RAM+23], re.S))
    names = one(p - 4 * ident for p in refs(RAM + ram.index(name) - 8) if p % 4 == 0 and
                word(p + 4) > RAM and word(p + 4) < RAM + len(ram))
    owner, cls = word(func + 24), word(func + 36)
    result = {}
    for p in refs(owner):
        if p % 16 != 8 or word(p + 12) != cls:
            continue
        start = word(names + 4 * (word(p + 8) & 0xffff)) + 8 - RAM
        result[ram[start:start + 80].split(b"\0")[0].decode("ascii")] = p - 24
    order = b"CreateOrderData\0"
    oid = word(RAM + ram.rindex(order) - 8) & 0xffff
    result["CreateOrderData"] = one(p - 32 for p in refs(oid) if p % 16 == 0 and
                                    word(p + 40) == 0x20401 and word(p + 44) == 0xffff0000)
    return func, result


def scripts(methods):
    """Arguments follow each loaded function's parameter properties, in child order."""
    def call(method, args=b""):
        return b"\x1c" + struct.pack("<I", methods[method]) + args + b"\x16"

    def string(s):
        return b"\x1f" + s.encode("ascii") + b"\0"

    scripts = {name: call(method, args) for name, (method, args) in WINDOWS.items()}
    codes = {}
    for line in (marker.OUT / "key.tsv").read_text(encoding="utf-8").splitlines():
        tag, label, group, text = line.split("\t")
        codes.setdefault(group, text.rstrip())
        codes[label] = text.rstrip()
    scripts["prompt"] = (call("ShowMessageBox", string(codes["1255@2872"]))
                         + call("AddButton", string(codes["1255@272"]))
                         + call("AddButton", string(codes["1255@532"])))
    scripts["notice"] = call("ShowMessageBox", string("[Test]" + "0123456789" * 5))
    scripts["choices"] = (call("ShowListBox") + call("AddAnswer", string(codes["2381@272"]))
                          + call("AddAnswer", string(codes["2382@12"])))
    scripts["chatbox"] = call("ShowChatMessageBox", string(codes["gift"]))
    scripts["monster"] = b""  # original menu, see tour()
    for group, who in [("npc", -1), ("conversation", 0), ("advice", 1),
                       ("gift", 1), ("friendship", 0), ("quiz.ui", 0), ("road.ui", -1)]:
        line = codes[group][:24] + "$n" + "W" * 24
        args = b"\x1d" + struct.pack("<i", who) + string(line) + PRICE * 2 + b"\x27\x28"
        scripts[group] = (call("SetChatMode", b"\x25")
                          + call("ShowChatWindow") + call("SetChatText", args))
    return scripts


def orders(ram, methods):
    """Load 2106 as the blacksmith NPC does before ShowBSWindow reads OrderDataList."""
    addr, length = struct.unpack_from("<II", ram, methods["ShowBSWindow"] + 56 - RAM)
    body = ram[addr - RAM:addr - RAM + length]
    context = re.search(rb"\x19\x19\x48....\x05\x00\x04\x48....\x19\x00\x04\x1c", body, re.S)
    if not context:
        raise ValueError("missing DataManager context")
    return context[0][:-4] + b"\x06\0\0\x1c" + struct.pack("<I", methods["CreateOrderData"]) + b"\x16"


def monster(ram, write):
    """Take the revealed branch instead of adding '? ? ? ?' to the monster list."""
    pattern = rb"\x07\x6f\0\x2d\x47....\x1b....\x36.{27,40}\x1f\? \? \? \?\0\x1f-1\0"
    match, = re.finditer(pattern, ram, re.S)
    # The placeholder branch is at 0x6f, relative to the start of this UFunction.
    target = match.start() + 9
    start = match.end() - 13 - 5 - 0x6f
    if ram[start:start + 2] != b"\x0f\x47" or ram[target] != 0x1b:
        raise ValueError("unexpected monster list function")
    write(RAM + match.start(), struct.pack("<BH", 6, target - start))


def tour(windows, state):
    out = marker.OUT / "windows"
    run = psp.Run(psp.find_emu(None), str(build.OUTPUT), str(out), state=state, extra=warp.GPU)
    timer = threading.Timer(400, run.p.kill)
    timer.start()
    try:
        run.ws.s.settimeout(300)
        ram = run.ws.mem(RAM, RAM_SIZE)
        func, methods = functions(ram)
        probes = scripts(methods)
        probes["smith"] = orders(ram, methods) + probes["smith"]
        # Borrow a different, unused script body until the next reload of the camp state.
        temp = methods["ShowChatResult"]
        address, size = struct.unpack_from("<II", ram, temp + 56 - RAM)
        for window in windows:
            print(window, flush=True)
            code = probes[window] + b"\x04\x0b"
            if len(code) > size or not RAM <= address < RAM + RAM_SIZE - size:
                raise ValueError("script exceeds temporary storage")
            run.ws.call("game.state.load", path=state, wait=True)
            run.base = run.ws.call("cpu.status")["us"]
            run.keys = None
            def write(addr, data):
                run.ws.call("memory.write", address=addr, base64=base64.b64encode(data).decode())

            if window == "monster":
                monster(ram, write)
            elif len(code) <= 23:
                write(struct.unpack_from("<I", ram, func + 56 - RAM)[0], code)
            else:
                write(address, code)
                write(func + 56, struct.pack("<II", address, len(code)))
            steps = [(6, "cross"), (126, ""), (132, "triangle"), (255, "")]
            if window == "monster":
                frame = steps[-1][0]
                for button in ["right"] * 4 + ["circle"] + ["down"] * 3 + ["circle"]:
                    steps.extend([(frame + 6, button), (frame + 90, "")])
                    frame += 90
                steps.append((frame + 160, ""))
            for frame, key in steps:
                run.press({key} if key else set())
                run.run_to(frame)
            run.shot(window + ".png")
            run.save_state(str(out / (window + ".ppst")))
    finally:
        timer.cancel()
        run.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("windows", nargs="*")
    ap.add_argument("--state", default=str(BOOT / "camp.ppst"), help="marker state with the camp menu open")
    args = ap.parse_args()
    tour(args.windows or list(WINDOWS), str(marker.ROOT / args.state))
