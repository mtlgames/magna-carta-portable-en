"""Cold boot straight into any field, map mode or battle (docs/re/debug.md).

    python -X utf8 tools/debug/warp.py ISO --field 15 [--mode field|battle|title] --out work/qa/warp
                                      [--route-str "900 -;6 circle;300 -"] [--shot-every 300] [--save-state F]

The game's command line is a string in the EBOOT ("-ell?fieldid=583,gamemode=title -mll -dll"). PPSSPP is stopped at
the entry point when it starts, so this rewrites the string in RAM before the game reads it: no patched disc.
"""
import argparse
import base64
import os
import shutil
import struct
import sys
import threading

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from skill import SKILL  # noqa: E402

sys.path.append(os.path.join(str(SKILL), "scripts"))
import iso9660  # noqa: E402
import psp  # noqa: E402

BOOT_LINE = b"-ell?fieldid=583,gamemode=title -mll -dll"
ROOM = 43  # the string's slot: 41 chars, its NUL and 2 bytes of alignment padding
GPU = ("--graphics=vulkan",)  # 5x faster than headless's software renderer on a busy machine; same shots
MODULE = (0x08800000, 0x00800000)
FIELD_ADDR = 0x08BFCDEC  # u32 in the module's bss: the field the game is in (the proof a warp arrived)


STICK = {"lup": (0, 1), "ldown": (0, -1), "lleft": (-1, 0), "lright": (1, 0)}  # route keys for the analog stick


def parse_route(text):
    """psp.parse_route, also allowing the STICK keys (the character walks with the stick, not the d-pad)."""
    psp.BUTTONS |= set(STICK)
    try:
        return psp.parse_route(text)
    finally:
        psp.BUTTONS -= set(STICK)


def press(run, keys):
    run.press(keys - set(STICK))
    x = sum(STICK[k][0] for k in keys & set(STICK))
    y = sum(STICK[k][1] for k in keys & set(STICK))
    run.ws.call("input.analog.send", x=x, y=y, stick="left")


def command_line(field, mode):
    line = b"-ell?fieldid=%d,gamemode=%s -mll -dll" % (field, mode.encode())
    if len(line) > ROOM:
        raise ValueError("command line too long: %r" % line)
    return line.ljust(ROOM + 1, b"\0")


def poke(run, field, mode):
    base, size = MODULE
    at = run.ws.mem(base, size).find(BOOT_LINE)
    if at < 0:
        raise RuntimeError("boot command line not found in RAM")
    data = base64.b64encode(command_line(field, mode)).decode()
    run.ws.call("memory.write", address=base + at, base64=data)


MOVIE_FMT = b"disc0:/PSP_GAME/USRDIR/MOVIE/%s.PMF"  # every movie path is built from this string


def poke_movie(run, iso, name):
    """Make the next movie the game opens (at boot: the opening) play MOVIE/<name>.PMF instead."""
    with open(iso, "rb") as f:
        lba, size = next((lba, n) for p, lba, n, _ in iso9660.listing(f) if p.endswith("/MOVIE/%s.PMF" % name))
    # PPSSPP's raw-sector path: short enough for the format string's slot, where a longer movie path is not
    path = b"disc0:/sce_lbn0x%x_size0x%x" % (lba, size)
    base, length = MODULE
    at = run.ws.mem(base, length).find(MOVIE_FMT)
    if at < 0 or len(path) > len(MOVIE_FMT):
        raise RuntimeError("cannot redirect the movie path")
    data = base64.b64encode(path.ljust(len(MOVIE_FMT) + 1, b"\0")).decode()
    run.ws.call("memory.write", address=base + at, base64=data)


def warp(iso, out, field, mode="field", route="", frames=None, shot_every=0, state_out=None, sav=None, timeout=None,
         state=None):
    """Run the warp; return (final screenshot, field id at the end). Raises on a crash or a flat last frame."""
    steps = parse_route(route)
    frames = frames or sum(n for n, _ in steps) or 1800
    shots = set(range(shot_every, frames + 1, shot_every)) if shot_every else set()
    timeout = timeout or 180 + frames // 10  # wall seconds; generous: other projects' emulators share the machine
    memstick = os.path.abspath(os.path.join(out, "memstick"))
    shutil.rmtree(memstick, ignore_errors=True)
    if sav:
        psp.seed_saves(memstick, sav)
    run = psp.Run(psp.find_emu(None), iso, out, state=state, memstick=memstick, extra=GPU)
    # A crashed game floods the debugger with log events, so the socket never times out: kill by wall clock.
    watchdog = threading.Timer(timeout, run.p.kill)
    watchdog.start()
    try:
        run.ws.s.settimeout(timeout)
        if mode.startswith("movie:"):
            poke_movie(run, iso, mode[6:])
        elif not state:
            poke(run, field, mode)
        for f, shoot, keys in psp.plan(steps, frames, shots):
            run.run_to(f)
            if shoot:
                run.shot("f%06d.png" % f)
            press(run, keys)
        final = run.shot("final.png")
        here = struct.unpack("<I", run.ws.mem(FIELD_ADDR, 4))[0]
        if state_out:
            run.save_state(state_out)
    finally:
        watchdog.cancel()
        run.close()
    if psp.blank(final):
        raise RuntimeError("flat final frame: " + final)
    return final, here


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("iso")
    ap.add_argument("--field", type=int, default=583)
    ap.add_argument("--mode", default="field")
    ap.add_argument("--out", required=True)
    ap.add_argument("--route-str", default="")
    ap.add_argument("--frames", type=int)
    ap.add_argument("--shot-every", type=int, default=0)
    ap.add_argument("--save-state")
    ap.add_argument("--sav")
    ap.add_argument("--state", help="continue from a state (no warp; --field and --mode are ignored)")
    a = ap.parse_args()
    print(warp(a.iso, a.out, a.field, a.mode, a.route_str, a.frames, a.shot_every, a.save_state, a.sav,
               state=a.state))


if __name__ == "__main__":
    main()
