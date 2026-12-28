"""Replay the field 1717 instructor with practice prerequisites in volatile RAM only."""
import base64
import re
import struct
import threading

from measure import build, marker, psp, warp
from textview import RAM, RAM_SIZE


def party(ram):
    """Find DataManager via the original money, inventory and PartyData back-reference."""
    candidates = []
    for m in re.finditer(rb"\xf4\x01\0\0....\x0a\0\0\0\x0a\0\0\0", ram, re.S):
        manager = m.start() - 0x840
        if manager < 0 or manager % 16:
            continue
        link = struct.unpack_from("<I", ram, manager + 0x378)[0] - RAM
        if 0 <= link < len(ram) - 44 and struct.unpack_from("<I", ram, link + 40)[0] == RAM + manager:
            candidates.append(manager)
    manager, = candidates
    return manager


def main():
    out = marker.OUT / "practice"
    run = psp.Run(psp.find_emu(None), str(build.OUTPUT), str(out),
                  state=str(marker.OUT / "dojo.ppst"), extra=warp.GPU)
    timer = threading.Timer(360, run.p.kill)
    timer.start()
    try:
        run.ws.s.settimeout(300)
        run.press(set())
        run.run_to(1)
        ram = run.ws.mem(RAM, RAM_SIZE)
        dm = party(ram)

        def write(address, data):
            run.ws.call("memory.write", address=address, base64=base64.b64encode(data).decode())

        write(RAM + dm + 0x840, struct.pack("<I", 500000))
        frame = 1
        for n, keys in [(9, {"lup", "lleft"}), (10, {"lup"}), (6, {"circle"}), (180, set())]:
            warp.press(run, keys)
            frame += n
            run.run_to(frame)
        data = run.ws.mem(RAM + dm + 0x330, 72)
        print("Gym data:", struct.unpack("<18i", data), flush=True)
        ids = struct.unpack_from("<5i", data, 28)
        grade = struct.unpack_from("<i", data, 52)[0]
        if grade != 1 or ids[0] != 542:
            raise ValueError("expected the second instructor in 1717")
        inventory = struct.unpack_from("<I", ram, dm + 0x844)[0]
        if not RAM <= inventory <= RAM + RAM_SIZE - 80:
            raise ValueError("bad item pointer")
        write(inventory, struct.pack("<II", ids[0], 1))
        for i, button in enumerate(["circle"] * 8 + ["square", "triangle"]):
            warp.press(run, {button})
            run.run_to(frame + 6)
            warp.press(run, set())
            frame += 160
            run.run_to(frame)
            run.shot(f"f{frame:06}.png")
            if i in (0, 2, 6):
                run.save_state(str(out / f"step{i}.ppst"))
    finally:
        timer.cancel()
        run.close()


if __name__ == "__main__":
    main()
