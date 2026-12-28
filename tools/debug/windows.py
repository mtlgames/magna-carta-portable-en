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
INFO = ["right"] * 4 + ["circle"]
CAMP_ROUTES = {
    "monster": INFO + ["down"] * 3 + ["circle"],
    "profile": INFO + ["circle"],
    "charm": INFO + ["down", "down", "circle", "circle"],
    "styles": ["right"] * 3 + ["circle", "circle"],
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


def scripts(methods, key_file="key.tsv"):
    """Arguments follow each loaded function's parameter properties, in child order."""
    def call(method, args=b""):
        return b"\x1c" + struct.pack("<I", methods[method]) + args + b"\x16"

    def string(s):
        return b"\x1f" + s.encode("ascii") + b"\0"

    scripts = {name: call(method, args) for name, (method, args) in WINDOWS.items()}
    codes = {}
    for line in (marker.OUT / key_file).read_text(encoding="utf-8").splitlines():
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
    scripts.update(dict.fromkeys(CAMP_ROUTES, b""))
    scripts["flight"] = scripts["world"] + call("WorldMapRun", b"\x25\x2c\x07\x2c\x08")
    scripts["fortune"] = call("ShowDivinationWindow", string(codes["682@12"]))
    for label, ids in {"travel": ("11012@12", "11012@272", "11012@532"),
                       "destination": ("2381@1312",), "road": ("9962@12",),
                       "battle_notice": ("2788@2872",), "shop_prompt": ("1239@3392",),
                       "save_system": ("1240@32512",), "fragment": ("460@12", "1255@6772")}.items():
        scripts[label] = call("ShowMessageBox", string(" ".join(codes[i] for i in ids)))
    for group, who, source in [("npc", -1, "npc"), ("conversation", 0, "conversation"),
                               ("advice", 1, "advice"), ("gift", 1, "gift"),
                               ("friendship", 0, "friendship"), ("quiz", 0, "2381@12"),
                               ("hint", -1, "hint"), ("gift_sample", 0, "2380@532"),
                               ("reading", -1, "682@5992"),
                               ("pages", -1, "order"), ("portrait_pages", 0, "conversation")]:
        line = codes[source][:24] + "$n" + "W" * 24
        if group.endswith("pages"):
            line += "$nThree$nFour$nFive$nSix$nSeven$nLast"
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


def world_help(ram, write):
    """Reveal the hidden help strip in MrtsFieldMapWindow.BeforePaint."""
    pattern = (rb"\x0f\x48....\x19\x48....\x05\0\0\x48....\x0f\x47(....)"
               rb"\x19\x19\x48....\x05\0\x04\x48....\x05\0\x04\x48...."
               rb"\x19\x47\1\x07\0\0\x1c....\x28\x16\x07\xb5\0")
    match, = re.finditer(pattern, ram, re.S)
    write(RAM + match.end() - 5, b"\x27")


def tour(windows, state, stress=False):
    out = marker.OUT / ("stress/windows" if stress else "windows")
    iso = marker.STRESS if stress else build.OUTPUT
    run = psp.Run(psp.find_emu(None), str(iso), str(out), state=state, extra=warp.GPU)
    timer = threading.Timer(3600, run.p.kill)
    timer.start()
    try:
        run.ws.s.settimeout(300)
        if state is None:
            warp.poke(run, 15, "field")
            for frame, keys in [(900, set()), (906, {"triangle"}), (1106, set())]:
                run.press(keys)
                run.run_to(frame)
            state = str(out / "base.ppst")
            run.save_state(state)
        ram = run.ws.mem(RAM, RAM_SIZE)
        func, methods = functions(ram)
        probes = scripts(methods, "stress.tsv" if stress else "key.tsv")
        probes["smith"] = orders(ram, methods) + probes["smith"]
        probes["upgrade"] = probes["smith"]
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

            if window == "flight":
                world_help(ram, write)
            if window in CAMP_ROUTES:
                if window == "monster":
                    monster(ram, write)
            elif len(code) <= 23:
                write(struct.unpack_from("<I", ram, func + 56 - RAM)[0], code)
            else:
                write(address, code)
                write(func + 56, struct.pack("<II", address, len(code)))
            steps = [(6, "cross"), (126, ""), (132, "triangle"), (255, "")]
            if window in CAMP_ROUTES:
                frame = steps[-1][0]
                for button in CAMP_ROUTES[window]:
                    steps.extend([(frame + 6, button), (frame + 90, "")])
                    frame += 90
                steps.append((frame + 160, ""))
            for frame, key in steps:
                run.press({key} if key else set())
                run.run_to(frame)
            run.shot(window + ".png")
            run.save_state(str(out / (window + ".ppst")))
            if stress and window in ("smith", "upgrade", "camp"):
                route = {"smith": ["down", "down", "circle"], "upgrade": ["down", "circle"],
                         "camp": ["down"]}[window]
                for n, key in enumerate(route):
                    run.press({key})
                    run.run_to(261 + n * 120)
                    run.press(set())
                    run.run_to(375 + n * 120)
                run.shot(window + "_detail.png")
            if window == "flight":
                run.press({"circle"})
                run.run_to(261)
                run.press(set())
                run.run_to(400)
                run.shot("flight_confirm.png")
            if window.endswith("pages"):
                for page in range(1, 7):
                    run.press({"circle"})
                    run.run_to(steps[-1][0] + (page - 1) * 150 + 6)
                    run.press(set())
                    run.run_to(steps[-1][0] + page * 150)
                    run.shot(f"{window}{page}.png")
    finally:
        timer.cancel()
        run.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("windows", nargs="*")
    source = ap.add_mutually_exclusive_group()
    source.add_argument("--state", help="marker state with the camp menu open")
    source.add_argument("--cold", action="store_true", help="open camp from boot before probing")
    ap.add_argument("--stress", action="store_true", help="use the filled disc and its camp state")
    args = ap.parse_args()
    base = marker.OUT / "stress" if args.stress else BOOT
    state = marker.ROOT / args.state if args.state else base / "camp.ppst"
    tour(args.windows or list(WINDOWS), None if args.cold else str(state), args.stress)
