"""Create and tour Phase 8 stress saves (widest items, max money, full party, Inn friendship).

    python -X utf8 tools/stress_saves.py --iso build/magna-carta-portable_en.iso --states work/qa/en_states --out work/qa/stress --save-dir work/saves/stress_widest
"""
import argparse
import base64
import shutil
import struct
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(1, str(ROOT / "tools/debug"))

import dojo as dojo_mod  # noqa: E402
import textview  # noqa: E402
import warp  # noqa: E402
import windows as win_mod  # noqa: E402
from warp import psp  # noqa: E402

RAM = textview.RAM
RAM_SIZE = textview.RAM_SIZE

# Top 10 widest items from boxes.py --widest (953): mixes 99 and 1 quantities
WIDEST_ITEMS = [
    (461, 99),  # Mountain: Inverse World (135 px)
    (441, 1),   # Mountain: Sorrow Chain (135 px)
    (468, 99),  # Earth: Impossible Order (130 px)
    (420, 99),  # Southern River Crystal (130 px)
    (370, 1),   # Silver-Rimmed Glasses (130 px)
    (512, 99),  # Yakumo Dengeki Scroll (129 px)
    (475, 99),  # Ice: Fear of Corruption (129 px)
    (377, 1),   # Book of Constellations (128 px)
    (43, 1),    # Cherry Blossom Sword (128 px)
    (127, 1),   # Final True Fuget Blade (127 px)
]


def make_stress_save(iso, camp_state, save_dir, tmp_dir):
    """Poke max money, widest items and full party into RAM, then save in-game via camp Start."""
    shutil.rmtree(tmp_dir, ignore_errors=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    memstick = tmp_dir / "memstick"
    run = psp.Run(psp.find_emu(None), str(iso), str(tmp_dir), state=str(camp_state),
                  extra=warp.GPU, memstick=str(memstick))
    timer = threading.Timer(600, run.p.kill)
    timer.start()
    try:
        run.ws.s.settimeout(300)
        run.press(set())
        run.run_to(1)
        ram = run.ws.mem(RAM, RAM_SIZE)
        dm = dojo_mod.party(ram)
        inv_ptr, inv_cnt, _ = struct.unpack_from("<III", ram, dm + 0x844)
        pdata = struct.unpack_from("<I", ram, dm + 0x378)[0]

        def write(addr, data):
            run.ws.call("memory.write", address=addr, base64=base64.b64encode(data).decode())

        # Max money (9,999,999 Sid) and widest items in all 10 existing inventory slots (mix of 99 and 1)
        write(RAM + dm + 0x840, struct.pack("<I", 9999999))
        for k, (iid, qty) in enumerate(WIDEST_ITEMS[:inv_cnt]):
            write(inv_ptr + 8 * k, struct.pack("<II", iid, qty))

        # Save in-game via camp Start -> Circle so the game writes a valid encrypted/checksummed PSP save
        run.press({"start"})
        run.run_to(7)
        run.press(set())
        run.run_to(220)
        run.press({"circle"})
        run.run_to(226)
        run.press(set())
        run.run_to(700)
        run.shot("saved.png")
    finally:
        timer.cancel()
        run.close()

    written = memstick / "PSP/SAVEDATA"
    if not written.is_dir() or not list(written.iterdir()):
        raise RuntimeError("stress save was not written by the game")
    shutil.rmtree(save_dir, ignore_errors=True)
    shutil.copytree(written, save_dir)
    print(f"Wrote real in-game stress save to {save_dir}", flush=True)


def tour_stress_save(iso, save_dir, out_dir):
    """Cold-boot the ISO with --sav stress_widest, load from Title -> Load Game, and tour menus."""
    out_dir.mkdir(parents=True, exist_ok=True)
    # 1. Cold boot title -> Load Game -> slot -> load into field 15
    load_route = "900 -;6 start;600 -;6 down;60 -;6 circle;500 -"
    tmp = out_dir / "_load"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True, exist_ok=True)
    memstick = tmp / "memstick"
    psp.seed_saves(str(memstick), str(save_dir))
    run = psp.Run(psp.find_emu(None), str(iso), str(tmp), memstick=str(memstick), extra=warp.GPU)
    timer = threading.Timer(1200, run.p.kill)
    timer.start()
    try:
        run.ws.s.settimeout(300)
        steps = warp.parse_route(load_route)
        total = sum(n for n, _ in steps)
        for f, _, keys in psp.plan(steps, total, set()):
            run.run_to(f)
            warp.press(run, keys)
        run.run_to(total)
        shutil.copyfile(run.shot("load_slot.png"), out_dir / "stress_load_slot.png")

        # Confirm load (circle -> wait -> circle -> wait for field 15)
        for btn, wait in [("circle", 200), ("circle", 900)]:
            run.press({btn})
            run.run_to(total + 6)
            run.press(set())
            total += wait
            run.run_to(total)
        here = struct.unpack("<I", run.ws.mem(warp.FIELD_ADDR, 4))[0]
        if here != 15:
            raise RuntimeError(f"stress save failed to load into field 15 (got {here})")
        shutil.copyfile(run.shot("field_loaded.png"), out_dir / "stress_field.png")

        # Open Camp menu
        run.press({"triangle"})
        run.run_to(total + 6)
        run.press(set())
        total += 200
        run.run_to(total)
        shutil.copyfile(run.shot("camp.png"), out_dir / "stress_camp.png")
        camp_st = str((out_dir / "stress_camp.ppst").resolve())
        run.save_state(camp_st)

        # Tour Camp Formation, Items, Equip, Styles, Details/Status from stress_camp.ppst
        def from_camp(name, buttons):
            run.ws.call("game.state.load", path=camp_st, wait=True)
            run.base = run.ws.call("cpu.status")["us"]
            run.keys = None
            f = 0
            for b in buttons:
                run.press({b})
                run.run_to(f + 6)
                run.press(set())
                f += 66
                run.run_to(f)
            run.run_to(f + 120)
            shutil.copyfile(run.shot(name + ".png"), out_dir / f"stress_{name}.png")

        from_camp("formation", ["circle"])
        from_camp("items", ["right", "circle"])
        from_camp("equip", ["right", "right", "circle", "circle"])
        from_camp("styles", ["right", "right", "right", "circle", "circle"])
        from_camp("status", ["right", "right", "right", "right", "circle", "circle"])

        # Open Inn menu (ShowCampWindow) with full party active -> check Gift / Talk (camp.friendship!)
        run.ws.call("game.state.load", path=camp_st, wait=True)
        run.base = run.ws.call("cpu.status")["us"]
        run.keys = None
        ram = run.ws.mem(RAM, RAM_SIZE)
        func, methods = win_mod.functions(ram)
        code = b"\x1c" + struct.pack("<I", methods["ShowCampWindow"]) + b"\x16\x04\x0b"
        run.ws.call("memory.write", address=struct.unpack_from("<I", ram, func + 56 - RAM)[0],
                    base64=base64.b64encode(code).decode())
        for f, k in [(6, "cross"), (126, ""), (132, "triangle"), (260, "")]:
            run.press({k} if k else set())
            run.run_to(f)
        shutil.copyfile(run.shot("inn.png"), out_dir / "stress_inn.png")
        inn_st = str((out_dir / "stress_inn.ppst").resolve())
        run.save_state(inn_st)

        # Navigate Inn -> Gift (down, circle) and Inn -> Talk (down, down, circle)
        for name, btns in [("inn_gift", ["down", "circle"]), ("inn_talk", ["down", "down", "circle"])]:
            run.ws.call("game.state.load", path=inn_st, wait=True)
            run.base = run.ws.call("cpu.status")["us"]
            run.keys = None
            f = 0
            for b in btns:
                run.press({b})
                run.run_to(f + 6)
                run.press(set())
                f += 66
                run.run_to(f)
            run.run_to(f + 120)
            shutil.copyfile(run.shot(name + ".png"), out_dir / f"stress_{name}.png")
    finally:
        timer.cancel()
        run.close()
        shutil.rmtree(tmp, ignore_errors=True)


def make_sheets(out_dir, sheets_dir):
    sheets_dir.mkdir(parents=True, exist_ok=True)
    full = [out_dir / f"stress_{n}.png" for n in
            ["load_slot", "camp", "formation", "items", "equip", "styles", "status", "inn", "inn_gift", "inn_talk"]]
    full = [str(p) for p in full if p.exists()]
    for k in range(0, len(full), 2):
        chunk = full[k:k + 2]
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "sheet.py",
                        *chunk, "--max", str(len(chunk)), "--cols", "1", "--zoom", "2",
                        "--out", str(sheets_dir / f"16_stress_saves_{k // 2 + 1:02d}.png")], cwd=ROOT, check=True)
    # Zoomed crops of name/number fields (Load slot summary, Camp money/names, Items widest names/qty, Status bio)
    zoom_items = [
        (out_dir / "stress_load_slot.png", "150,15,320,120", "z_load.png"),
        (out_dir / "stress_camp.png", "0,55,250,185", "z_camp.png"),
        (out_dir / "stress_items.png", "240,65,240,175", "z_items.png"),
        (out_dir / "stress_status.png", "250,130,220,130", "z_status.png"),
    ]
    zpaths = []
    for src, crop, name in zoom_items:
        if src.exists():
            dst = out_dir / name
            subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "sheet.py",
                            str(src), "--crop", crop, "--zoom", "2", "--out", str(dst)],
                           cwd=ROOT, check=True)
            zpaths.append(str(dst))
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "sheet.py",
                    *zpaths, "--max", str(len(zpaths)), "--cols", "2", "--div", "1",
                    "--out", str(sheets_dir / "16_stress_zoom.png")], cwd=ROOT, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--iso", required=True)
    ap.add_argument("--states", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--save-dir", required=True)
    ap.add_argument("--sheets-dir", required=True)
    a = ap.parse_args()
    iso, states, out = Path(a.iso).resolve(), Path(a.states).resolve(), Path(a.out).resolve()
    save_dir, sheets_dir = Path(a.save_dir).resolve(), Path(a.sheets_dir).resolve()
    make_stress_save(iso, states / "camp.ppst", save_dir, out / "_make")
    tour_stress_save(iso, save_dir, out)
    make_sheets(out, sheets_dir)
    print("STRESS DONE:", out, flush=True)


if __name__ == "__main__":
    main()
