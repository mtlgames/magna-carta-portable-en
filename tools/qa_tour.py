"""Phase 8 QA tour for both English and Japanese ISOs.

    python -X utf8 tools/qa_tour.py --iso build/magna-carta-portable_en.iso --states work/qa/en_states --out work/qa/tour
    python -X utf8 tools/qa_tour.py --iso "rom/Magna Carta Portable.iso" --states work/qa/jp_states --out work/qa/tour_jp --jp

Runs submenus, UnrealScript window probes (with real strings from the ISO), dojo & real combat, story dialogue
(New Game intro + textview samples), all 26 surveyed movies from cold boot, and extracted-from-ISO graphics sheets.
Produces identical sheet IDs under OUT/sheets/ for EN and JP so vqa.py pairs every sheet side by side.
"""
import argparse
import base64
import concurrent.futures
import csv
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(1, str(ROOT / "tools/debug"))

import build  # noqa: E402
import dojo as dojo_mod  # noqa: E402
import extract  # noqa: E402
import fit  # noqa: E402
import font  # noqa: E402
import gfx_movies  # noqa: E402
import iso9660  # noqa: E402
import marker  # noqa: E402
import measure as measure_mod  # noqa: E402
import scenes as scenes_mod  # noqa: E402
import smpf  # noqa: E402
import textview  # noqa: E402
import utx  # noqa: E402
import warp  # noqa: E402
import windows as win_mod  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from skill import SKILL  # noqa: E402
from warp import psp  # noqa: E402

RAM = textview.RAM
RAM_SIZE = textview.RAM_SIZE
MOVIE_BASE_FRAME = 510  # calibrated on 180216: emu_frame = 510 + 2 * pmf_frame

# Representative story dialogue samples across chapters (early, mid, late, long multi-page, $Dnn, punctuation, speakers)
DIALOGUE_SAMPLES = [
    "1944:0", "1944:2", "1944:3", "1944:4", "1944:6", "1944:8",
    "1953:0", "1953:1", "1955:0", "1955:1", "1956:0", "1958:0",
    "1959:9", "1964:0", "1965:0", "1965:1", "1970:9", "1983:0",
    "1984:5", "1986:0", "1989:1", "1990:0", "2123:4", "2124:0",
    "2126:0", "2127:0", "2128:0", "5628:1",
]
DOJO_FIELDS = [
    ("dojo_1717_ryusei", 1717),
    ("dojo_1718_seiin", 1718),
    ("dojo_1719_ara", 1719),
    ("dojo_1720_tendo", 1720),
    ("dojo_11442_haja", 11442),
    ("dojo_11443_hakushu", 11443),
    ("dojo_11444_takon", 11444),
    ("dojo_11445_kokuun", 11445),
]
CRAWL_SAMPLES = {
    "180101": [1200, 2200, 3400, 4600],
    "991804": [1100, 1700, 2300],
    "189992": [1500, 4500, 7500, 10500, 13500, 16500],
}


def load_real_strings(use_jp=False):
    """Load real formatted English (or Japanese) strings keyed by row ID and by group."""
    raw, bundles = extract.originals()
    widths, budgets = font.advances(bundles), marker.limits()
    by_id, by_group = {}, {}
    for key, row in marker.rows():
        grp = marker.group(key, row)
        if use_jp:
            val = row["jp"]
        else:
            val = fit.layout(grp, row["en"], budgets[grp], widths)
        by_id[row["id"]] = val
        by_group.setdefault(grp, val)
    return by_id, by_group


def encode_u16_str(s):
    """UnrealScript StringConst payload (CP932 bytes, NUL-terminated)."""
    return b"\x1f" + s.encode("cp932", errors="replace") + b"\0"


def build_window_scripts(methods, by_id, by_group):
    """Same window probes as windows.py, populated with real EN/JP text from script/."""
    def call(method, args=b""):
        return b"\x1c" + struct.pack("<I", methods[method]) + args + b"\x16"

    def pick(k):
        return by_id.get(k, by_group.get(k, k))

    out = {name: call(method, args) for name, (method, args) in win_mod.WINDOWS.items()}
    out["prompt"] = (call("ShowMessageBox", encode_u16_str(pick("1255@2872")))
                     + call("AddButton", encode_u16_str(pick("1255@272")))
                     + call("AddButton", encode_u16_str(pick("1255@532"))))
    out["choices"] = (call("ShowListBox")
                      + call("AddAnswer", encode_u16_str(pick("2381@272")))
                      + call("AddAnswer", encode_u16_str(pick("2382@12"))))
    out.update(dict.fromkeys(win_mod.CAMP_ROUTES, b""))
    out["flight"] = out["world"] + call("WorldMapRun", b"\x25\x2c\x07\x2c\x08")
    out["fortune"] = call("ShowDivinationWindow", encode_u16_str(pick("682@12")))
    for label, ids in {
        "travel": ("11012@12", "11012@272", "11012@532"),
        "destination": ("2381@1312",),
        "road": ("9962@12",),
        "battle_notice": ("2788@2872",),
        "shop_prompt": ("1239@3392",),
        "save_system": ("1240@32512",),
    }.items():
        out[label] = call("ShowMessageBox", encode_u16_str(" ".join(pick(i) for i in ids)))
    out["fragment"] = call("ShowMessageBox", encode_u16_str(pick("460@12") + pick("1255@6772")))

    # Phase 8 checklist: joined messages & price prompts rendered in the game's real MessageBox!
    calintz = pick("460@12")
    fuget = pick("468@12")
    strength = pick("1240@39792")
    out["joined_money"] = call("ShowMessageBox", encode_u16_str(pick("1255@3132") + "100" + pick("1255@3392")))
    out["joined_dojo"] = call("ShowMessageBox", encode_u16_str(calintz + pick("1249@5992") + fuget + pick("1249@6252")))
    out["joined_field_style"] = call("ShowMessageBox", encode_u16_str(calintz + pick("1255@5732") + fuget + pick("1255@7292")))
    out["joined_stat"] = call("ShowMessageBox", encode_u16_str(calintz + pick("1255@7552") + strength + pick("1255@7812") + "5" + pick("1255@8072")))
    out["fortune_price1"] = call("ShowMessageBox", encode_u16_str("1000" + pick("682@1832")))
    out["fortune_price2"] = call("ShowMessageBox", encode_u16_str("1000" + pick("682@7680")))

    # Chat box probes (with and without portrait): pass -1.0 delay/wait so box stays open for the shot!
    wait_btn = b"\x1e" + struct.pack("<f", -1.0)
    for grp, who, source in [
        ("npc", -1, "npc"), ("conversation", 0, "conversation"),
        ("advice", 1, "advice"), ("gift", 1, "gift"),
        ("friendship", 0, "friendship"), ("quiz", 0, "2381@12"),
        ("hint", -1, "hint"), ("gift_sample", 0, "2380@532"),
        ("reading", -1, "682@5992"),
    ]:
        line = pick(source)
        args = b"\x1d" + struct.pack("<i", who) + encode_u16_str(line) + wait_btn * 2 + b"\x27\x28"
        out[grp] = call("SetChatMode", b"\x25") + call("ShowChatWindow") + call("SetChatText", args)
    return out


def step_submenus(iso, states, out):
    """Capture camp/gallery/save submenus from cold-boot states."""
    dst = out / "submenus"
    dst.mkdir(parents=True, exist_ok=True)
    # 1. Camp submenus via measure.ROUTES
    camp_scenes = ["camp_info", "camp_style", "camp_items", "camp_equip", "camp_config"]
    run = psp.Run(psp.find_emu(None), str(iso), str(dst), state=str(states / (camp_scenes[0] + ".ppst")),
                  extra=warp.GPU, memstick=str(out / "ms_submenus"))
    timer = threading.Timer(1800, run.p.kill)
    timer.start()
    try:
        run.ws.s.settimeout(300)
        for scene in camp_scenes:
            state = states / (scene + ".ppst")
            for name, route in measure_mod.ROUTES[scene].items():
                run.ws.call("game.state.load", path=str(state.resolve()), wait=True)
                run.base = run.ws.call("cpu.status")["us"]
                run.keys = None
                frame = 0
                for button in route.split():
                    run.press({button})
                    run.run_to(frame + 6)
                    run.press(set())
                    frame += 66
                    run.run_to(frame)
                run.run_to(frame + (260 if name == "charm_detail" else 120))
                run.shot(name + ".png")
        # Gallery viewer from gallery_list.ppst
        run.ws.call("game.state.load", path=str((states / "gallery_list.ppst").resolve()), wait=True)
        run.base = run.ws.call("cpu.status")["us"]
        run.keys = None
        run.press({"circle"})
        run.run_to(6)
        run.press(set())
        run.run_to(300)
        run.shot("gallery_view.png")
    finally:
        timer.cancel()
        run.close()

    # 2. PSP Save slot picker with camp_save seeded
    save_dir = out / "save_slot"
    save_dir.mkdir(parents=True, exist_ok=True)
    memstick = save_dir / "memstick"
    shutil.rmtree(memstick, ignore_errors=True)
    shutil.copytree(states / "saves/camp_save", memstick / "PSP/SAVEDATA", dirs_exist_ok=True)
    run = psp.Run(psp.find_emu(None), str(iso), str(save_dir), state=str((states / "camp.ppst").resolve()),
                  extra=warp.GPU, memstick=str(memstick))
    timer = threading.Timer(1200, run.p.kill)
    timer.start()
    try:
        run.ws.s.settimeout(300)
        for frame, key in [(6, "start"), (230, ""), (236, "triangle"), (370, "")]:
            run.press({key} if key else set())
            run.run_to(frame)
            if not key:
                run.shot(f"slot{frame}.png")
    finally:
        timer.cancel()
        run.close()


def step_windows(iso, states, out, use_jp):
    """Capture all field window probes + submenus (shop, smith, fortune, inn, flight, prompts, chats)."""
    dst = out / "windows"
    dst.mkdir(parents=True, exist_ok=True)
    by_id, by_group = load_real_strings(use_jp=use_jp)
    camp_state = str((states / "camp.ppst").resolve())
    win_list = [
        "shop", "smith", "fortune", "camp", "monster", "profile", "charm", "styles",
        "flight", "prompt", "choices", "travel", "destination", "road",
        "battle_notice", "shop_prompt", "save_system", "fragment",
        "joined_money", "joined_dojo", "joined_field_style", "joined_stat",
        "fortune_price1", "fortune_price2",
        "npc", "conversation", "advice", "gift", "friendship", "quiz", "hint", "gift_sample", "reading",
    ]
    run = psp.Run(psp.find_emu(None), str(iso), str(dst), state=camp_state, extra=warp.GPU,
                  memstick=str(out / "ms_windows"))
    timer = threading.Timer(3600, run.p.kill)
    timer.start()
    try:
        run.ws.s.settimeout(300)
        ram = run.ws.mem(RAM, RAM_SIZE)
        func, methods = win_mod.functions(ram)
        probes = build_window_scripts(methods, by_id, by_group)
        probes["smith"] = win_mod.orders(ram, methods) + probes["smith"]
        temp = methods["ShowChatResult"]
        address, size = struct.unpack_from("<II", ram, temp + 56 - RAM)

        for window in win_list:
            print("  window:", window, flush=True)
            code = probes[window] + b"\x04\x0b"
            if len(code) > size or not RAM <= address < RAM + RAM_SIZE - size:
                raise ValueError(f"{window}: script ({len(code)}B) exceeds temp storage ({size}B)")
            run.ws.call("game.state.load", path=camp_state, wait=True)
            run.base = run.ws.call("cpu.status")["us"]
            run.keys = None

            def write(addr, data):
                run.ws.call("memory.write", address=addr, base64=base64.b64encode(data).decode())

            if window == "flight":
                win_mod.world_help(ram, write)
            if window in win_mod.CAMP_ROUTES:
                if window == "monster":
                    win_mod.monster(ram, write)
            elif len(code) <= 23:
                write(struct.unpack_from("<I", ram, func + 56 - RAM)[0], code)
            else:
                write(address, code)
                write(func + 56, struct.pack("<II", address, len(code)))
            steps = [(6, "cross"), (126, ""), (132, "triangle"), (255, "")]
            if window in win_mod.CAMP_ROUTES:
                frame = steps[-1][0]
                for button in win_mod.CAMP_ROUTES[window]:
                    steps.extend([(frame + 6, button), (frame + 90, "")])
                    frame += 90
                steps.append((frame + 160, ""))
            for frame, key in steps:
                run.press({key} if key else set())
                run.run_to(frame)
            run.shot(window + ".png")
            if window in ("shop", "smith", "fortune", "camp"):
                run.save_state(str((dst / (window + ".ppst")).resolve()))
            if window == "flight":
                run.press({"circle"})
                run.run_to(261)
                run.press(set())
                run.run_to(400)
                run.shot("flight_confirm.png")

        # Submenus of shop, smith, fortune, inn
        sub_dst = out / "submenus"
        sub_dst.mkdir(parents=True, exist_ok=True)
        for scene, routes in measure_mod.SUBMENUS.items():
            st = dst / (("camp" if scene == "inn" else scene) + ".ppst")
            for name, route in routes.items():
                run.ws.call("game.state.load", path=str(st.resolve()), wait=True)
                run.base = run.ws.call("cpu.status")["us"]
                run.keys = None
                frame = 0
                for button in route.split():
                    run.press({button})
                    run.run_to(frame + 6)
                    run.press(set())
                    frame += 66
                    run.run_to(frame)
                run.run_to(frame + 120)
                shot_path = run.shot(f"sub_{name}.png")
                shutil.copyfile(shot_path, sub_dst / f"{name}.png")
    finally:
        timer.cancel()
        run.close()


def step_dojo_battle(iso, out, jobs=3):
    """Walk field 1717 dojo, trigger real combat via RAM prerequisites, capture battle submenus + all 8 dojo fields."""
    dst = out / "dojo_battle"
    dst.mkdir(parents=True, exist_ok=True)

    def play(name, route, field=1717, start=None, every=60):
        final, here = warp.warp(str(iso), str(dst / name), field, mode="field", route=route,
                                state=str((dst / start).resolve()) if start else None,
                                shot_every=every, state_out=str((dst / (name + ".ppst")).resolve()),
                                timeout=3600)
        if here != field:
            raise ValueError(f"{name}: expected field {field}, got {here}")

    play("dojo", "900 -;12 lup+lleft;20 lup;6 circle;60 -;12 lleft;6 circle;60 -;"
                 "18 lup;6 circle;180 -;6 circle;180 -;6 circle;140 -")
    play("talk", "9 lup+lleft;10 lup;6 circle;180 -;6 circle;125 -;6 circle;140 -;"
                 "6 circle;135 -;6 circle;140 -;6 circle;140 -;6 circle;140 -", start="dojo.ppst")
    play("training", "6 down;90 -;6 circle;200 -" + ";6 circle;120 -" * 4, start="talk.ppst")

    # Practice into real combat (same logic as tools/debug/dojo.py, parameterized by iso/out)
    prac = dst / "practice"
    prac.mkdir(parents=True, exist_ok=True)
    run = psp.Run(psp.find_emu(None), str(iso), str(prac), state=str((dst / "dojo.ppst").resolve()),
                  extra=warp.GPU, memstick=str(prac / "memstick"))
    timer = threading.Timer(1200, run.p.kill)
    timer.start()
    try:
        run.ws.s.settimeout(300)
        run.press(set())
        run.run_to(1)
        ram = run.ws.mem(RAM, RAM_SIZE)
        dm = dojo_mod.party(ram)

        def write(addr, data):
            run.ws.call("memory.write", address=addr, base64=base64.b64encode(data).decode())

        write(RAM + dm + 0x840, struct.pack("<I", 500000))
        frame = 1
        for n, keys in [(9, {"lup", "lleft"}), (10, {"lup"}), (6, {"circle"}), (180, set())]:
            warp.press(run, keys)
            frame += n
            run.run_to(frame)
        data = run.ws.mem(RAM + dm + 0x330, 72)
        ids = struct.unpack_from("<5i", data, 28)
        inventory = struct.unpack_from("<I", ram, dm + 0x844)[0]
        write(inventory, struct.pack("<II", ids[0], 1))
        for i, button in enumerate(["circle"] * 8 + ["square", "triangle"]):
            warp.press(run, {button})
            run.run_to(frame + 6)
            warp.press(run, set())
            frame += 160
            run.run_to(frame)
            run.shot(f"f{frame:06}.png")
            if i in (0, 2, 6):
                run.save_state(str((prac / f"step{i}.ppst").resolve()))
    finally:
        timer.cancel()
        run.close()

    play("combat", "30 -;6 triangle;60 -;6 square;80 -;6 triangle;70 -;6 triangle;50 -;"
                   "6 triangle;60 -;6 triangle;60 -;6 triangle;60 -;6 square;90 -;6 start;90 -",
         start="practice/step6.ppst", every=30)

    # Battle submenus from combat.ppst
    bsub = dst / "battle_sub"
    bsub.mkdir(parents=True, exist_ok=True)
    run = psp.Run(psp.find_emu(None), str(iso), str(bsub), state=str((dst / "combat.ppst").resolve()),
                  extra=warp.GPU, memstick=str(bsub / "memstick"))
    timer = threading.Timer(1200, run.p.kill)
    timer.start()
    try:
        run.ws.s.settimeout(300)
        for name, route in measure_mod.ROUTES["combat"].items():
            run.ws.call("game.state.load", path=str((dst / "combat.ppst").resolve()), wait=True)
            run.base = run.ws.call("cpu.status")["us"]
            run.keys = None
            frame = 0
            for button in route.split():
                run.press({button})
                run.run_to(frame + 6)
                run.press(set())
                frame += 66
                run.run_to(frame)
            run.run_to(frame + 120)
            run.shot(name + ".png")
    finally:
        timer.cancel()
        run.close()

    # Cold-boot shots of all 8 dojo fields
    dojo_fields_dir = out / "dojo_fields"
    dojo_fields_dir.mkdir(parents=True, exist_ok=True)

    def one_dojo(item):
        name, fid = item
        tmp = dojo_fields_dir / name
        final, here = warp.warp(str(iso), str(tmp), fid, mode="field", route="1200 -", timeout=3600)
        shutil.copyfile(final, dojo_fields_dir / f"{name}.png")
        shutil.rmtree(tmp, ignore_errors=True)
        return name, here

    with concurrent.futures.ThreadPoolExecutor(jobs) as ex:
        for name, here in ex.map(one_dojo, DOJO_FIELDS):
            print(f"  {name}: field {here}", flush=True)


def step_dialogue(iso, states, out):
    """Capture New Game intro sequence + representative story lines via textview."""
    dst = out / "dialogue"
    dst.mkdir(parents=True, exist_ok=True)

    # 1. Step through the intro cutscene from dialogue.ppst
    intro = dst / "intro"
    intro.mkdir(parents=True, exist_ok=True)
    run = psp.Run(psp.find_emu(None), str(iso), str(intro), state=str((states / "dialogue.ppst").resolve()),
                  extra=warp.GPU, memstick=str(intro / "memstick"))
    timer = threading.Timer(1200, run.p.kill)
    timer.start()
    try:
        run.ws.s.settimeout(300)
        run.press(set())
        run.run_to(10)
        run.shot("intro_00.png")
        frame = 10
        for step in range(1, 14):
            run.press({"circle"})
            run.run_to(frame + 6)
            run.press(set())
            frame += 220
            run.run_to(frame)
            run.shot(f"intro_{step:02d}.png")
    finally:
        timer.cancel()
        run.close()

    # 2. Textview samples across chapters
    tv_dir = dst / "samples"
    tv_dir.mkdir(parents=True, exist_ok=True)
    tables = textview.Tables(str(iso))
    try:
        anchor = tables.get(textview.NEXT_LINE[0])[textview.NEXT_LINE[1]]
        items = []
        for ident in DIALOGUE_SAMPLES:
            tbl, sid = (int(x) for x in ident.split(":"))
            items.append((f"{tbl}_{sid}", tables.get(tbl)[sid]))
    finally:
        tables.f.close()
    run = psp.Run(psp.find_emu(None), str(iso), str(tv_dir), state=str((states / "dialogue.ppst").resolve()),
                  extra=warp.GPU, memstick=str(tv_dir / "memstick"))
    timer = threading.Timer(1800, run.p.kill)
    timer.start()
    try:
        run.ws.s.settimeout(300)
        textview.show(run, str((states / "dialogue.ppst").resolve()), anchor, items, str(tv_dir))
    finally:
        timer.cancel()
        run.close()


def step_movies(iso, out, jobs=3):
    """Cold-boot all 26 surveyed movies in PPSSPP and shoot actual subtitle cues & crawl positions."""
    dst = out / "movies"
    dst.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "gfx/movies.tsv", encoding="utf-8", newline="") as f:
        sub_rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    by_movie = {}
    for r in sub_rows:
        by_movie.setdefault(r["movie"], []).append(r)

    tasks = []
    # 3 crawls
    for name, frames in CRAWL_SAMPLES.items():
        tasks.append((name, "crawl", frames))
    # 23 subtitled movies: pick up to 3 cues (first, middle, last) per movie
    for name, cues in sorted(by_movie.items()):
        picks = [cues[0]] if len(cues) == 1 else ([cues[0], cues[-1]] if len(cues) == 2 else [cues[0], cues[len(cues) // 2], cues[-1]])
        eframes = []
        for c in picks:
            a, b, end = gfx_movies.span(c)
            mid = (a + end) // 2
            eframes.append(MOVIE_BASE_FRAME + 2 * mid)
        tasks.append((name, "sub", sorted(set(eframes))))

    def one_movie(task):
        name, kind, eframes = task
        expected = [dst / f"{kind}_{name}_{k:02d}.png" for k in range(len(eframes))]
        if all(p.exists() for p in expected):
            return name, "cached"
        tmp = dst / f"_run_{name}"
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True, exist_ok=True)
        memstick = str((tmp / "memstick").resolve())
        max_f = max(eframes) + 20
        run = psp.Run(psp.find_emu(None), str(iso), str(tmp), memstick=memstick, extra=warp.GPU)
        watchdog = threading.Timer(1200, run.p.kill)
        watchdog.start()
        try:
            run.ws.s.settimeout(600)
            warp.poke_movie(run, str(iso), name)
            run.press(set())
            for k, ef in enumerate(eframes):
                run.run_to(ef)
                shot = run.shot(f"c{k:02d}.png")
                shutil.copyfile(shot, expected[k])
        finally:
            watchdog.cancel()
            run.close()
            shutil.rmtree(tmp, ignore_errors=True)
        return name, f"{len(eframes)} shots (max f{max_f})"

    with concurrent.futures.ThreadPoolExecutor(jobs) as ex:
        for name, info in ex.map(one_movie, tasks):
            print(f"  movie {name}: {info}", flush=True)


def extract_iso_textures(iso, out):
    """Extract every surveyed texture and disc image directly from the ISO being tested."""
    dst = out / "iso_gfx"
    dst.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "work/gfx/utx/index.tsv", encoding="utf-8") as f:
        idx_rows = list(csv.DictReader(f, delimiter="\t"))
    surveyed = [x for x in (ROOT / "gfx/surveyed.txt").read_text(encoding="utf-8").splitlines() if x and not x.startswith("#")]
    wanted_tex = {x for x in surveyed if not x.endswith(".PNG")}
    by_pkg = {}
    seen_png = set()
    for r in idx_rows:
        if r["png"] in wanted_tex and r["png"] not in seen_png:
            by_pkg.setdefault(int(r["i"]), []).append(r)
            seen_png.add(r["png"])

    with Path(iso).open("rb") as f:
        files = {p: (lba * 2048, size) for p, lba, size, _ in iso9660.listing(f)}
        # Disc PNGs
        for png_name in [x for x in surveyed if x.endswith(".PNG")]:
            off, sz = files["/PSP_GAME/" + png_name]
            f.seek(off)
            safe = png_name.replace("/", "_")
            (dst / safe).write_bytes(f.read(sz))
        # SHIP textures
        ship_base = files[build.SHIP][0]
        entries = smpf.directory(f, ship_base)
        for pkg_i, rows in by_pkg.items():
            _, sec, sz = entries[pkg_i]
            f.seek(ship_base + sec * 2048)
            raw = smpf.inflate(f.read(sz))
            found = {t[0]: t for t in utx.textures(bytes(raw[0x84:]))}
            for r in rows:
                off, w, h, pal, pix = found[int(r["offset"])]
                utx.image(w, h, pal, pix).save(dst / f"{r['png']}.png")
    return dst


def make_sheet(paths, out_png, cols=2, div=1, crop=None, zoom=1, labels=True):
    """Assemble contact sheet via skill's sheet.py."""
    paths = [str(p) for p in paths if Path(p).exists()]
    if not paths:
        raise RuntimeError(f"no images for {out_png}")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "sheet.py",
           *paths, "--max", str(len(paths)), "--cols", str(cols), "--div", str(div), "--zoom", str(zoom),
           "--out", str(out_png)]
    if crop:
        cmd += ["--crop", crop]
    if not labels:
        cmd += ["--no-labels"]
    subprocess.run(cmd, cwd=ROOT, check=True)


def make_labeled_grid(items, out_png, cols=4, cell_w=256, cell_h=256):
    """Make a crisp 1:1 grid of named textures (scaled cleanly to fit cell if smaller)."""
    rows = (len(items) + cols - 1) // cols
    pad = 16
    sheet = Image.new("RGB", (cols * (cell_w + 4) + 4, rows * (cell_h + pad + 4) + 4), (32, 32, 32))
    draw = ImageDraw.Draw(sheet)
    for k, (label, path) in enumerate(items):
        r, c = divmod(k, cols)
        x, y = 4 + c * (cell_w + 4), 4 + r * (cell_h + pad + 4)
        im = Image.open(path).convert("RGBA")
        bg = Image.new("RGBA", im.size, (24, 24, 32, 255))
        bg.alpha_composite(im)
        rgb = bg.convert("RGB")
        if rgb.width > cell_w or rgb.height > cell_h:
            rgb.thumbnail((cell_w, cell_h), Image.NEAREST)
        sheet.paste(rgb, (x + (cell_w - rgb.width) // 2, y + pad + (cell_h - rgb.height) // 2))
        draw.text((x + 2, y + 2), label, fill=(240, 240, 120))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png)


def step_sheets(iso, states, out):
    """Assemble all visual QA contact sheets into OUT/sheets/."""
    sh = out / "sheets"
    sh.mkdir(parents=True, exist_ok=True)
    sub = out / "submenus"
    win = out / "windows"
    db = out / "dojo_battle"
    dlg = out / "dialogue"
    mov = out / "movies"

    # 01 Boot, Title, Gallery, Load Game + zoomed title feathers
    make_sheet([states / "title.png", states / "gallery.png", states / "gallery_list.png",
                sub / "gallery_view.png", states / "load_game.png", out / "save_slot/slot230.png"],
               sh / "01_boot_title.png", cols=2, div=1)
    make_sheet([states / "title.png"], sh / "01_title_feathers.png", cols=1, crop="60,20,360,180", zoom=3)

    # 02 Camp main, formation, items + HUD tabs zoom
    make_sheet([states / "field.png", states / "camp.png", states / "camp_formation.png",
                states / "camp_items.png", sub / "use.png", sub / "sort.png", sub / "next.png",
                out / "save_slot/slot370.png"],
               sh / "02_camp_main.png", cols=2, div=1)
    make_sheet([states / "camp.png", states / "camp_items.png"], sh / "02_hud_tabs_zoom.png",
               cols=1, crop="0,0,480,75", zoom=2)

    # 03 Camp equip & style
    make_sheet([states / "camp_equip.png", sub / "equip.png", sub / "weapons.png", sub / "armor.png",
                states / "camp_style.png", sub / "styles.png", sub / "style_detail.png", sub / "skill.png"],
               sh / "03_camp_equip_style.png", cols=2, div=1)

    # 04 Camp info, monster, charm, config, save
    make_sheet([states / "camp_info.png", sub / "status.png", sub / "map.png", sub / "charm.png",
                sub / "charm_detail.png", win / "monster.png", states / "camp_config.png", states / "camp_save.png"],
               sh / "04_camp_info_config.png", cols=2, div=1)
    make_sheet([sub / "charm_detail.png", sub / "skill.png"], sh / "04_elements_charm_zoom.png",
               cols=1, crop="0,40,480,220", zoom=2)

    # 05 Shop & Fortune Teller
    make_sheet([win / "shop.png", sub / "buy.png", sub / "price.png", sub / "sell.png",
                win / "fortune.png", sub / "fortune_read.png", sub / "purify.png", sub / "combine.png"],
               sh / "05_shop_fortune.png", cols=2, div=1)

    # 06 Blacksmith + zoomed Yes/No cursor check
    make_sheet([win / "smith.png", sub / "smith_buy.png", sub / "upgrade.png", sub / "smith_help.png",
                sub / "order.png", sub / "order_detail.png", sub / "order_page.png", sub / "order_confirm.png"],
               sh / "06_smith_01.png", cols=2, div=1)
    make_sheet([sub / "order_accept.png", sub / "order_end.png", sub / "order_hint.png",
                win / "joined_money.png", win / "joined_dojo.png", win / "joined_field_style.png",
                win / "joined_stat.png", win / "fortune_price1.png"],
               sh / "06_smith_and_joined.png", cols=2, div=1)
    make_sheet([sub / "order_accept.png", win / "prompt.png", win / "flight_confirm.png"],
               sh / "06_yesno_zoom.png", cols=1, crop="110,95,260,120", zoom=3)

    # 07 Inn, World Map, Prompts & Choices
    make_sheet([win / "camp.png", sub / "gift.png", sub / "talk.png", sub / "sleep.png",
                win / "flight.png", win / "flight_confirm.png", win / "prompt.png", win / "choices.png"],
               sh / "07_inn_world_prompts.png", cols=2, div=1)
    make_sheet([win / "travel.png", win / "destination.png", win / "road.png", win / "battle_notice.png",
                win / "shop_prompt.png", win / "save_system.png", win / "fragment.png", win / "fortune_price2.png"],
               sh / "07_more_prompts.png", cols=2, crop="0,95,480,90", zoom=2)

    # 08 Dojo & Real Battle + zoomed Battle HUD (2 tiles per sheet at zoom=2 for crisp glyph legibility!)
    dojo_battle_shots = [
        db / "dojo/final.png", db / "talk/f000540.png",
        db / "training/final.png", db / "practice/f000526.png",
        states / "battle.png", db / "combat/final.png",
        db / "battle_sub/battle_styles.png", db / "battle_sub/battle_items.png",
    ]
    for k in range(0, len(dojo_battle_shots), 2):
        make_sheet(dojo_battle_shots[k:k + 2], sh / f"08_dojo_battle_{k // 2 + 1:02d}.png", cols=1, zoom=2)
    make_sheet([db / "battle_sub/battle_use.png", db / "battle_sub/flee.png"],
               sh / "08_battle_extra.png", cols=1, zoom=2)
    make_sheet([db / "combat/final.png", states / "battle.png"],
               sh / "08_battle_hud_zoom.png", cols=1, crop="0,0,480,140", zoom=2)

    # 09 Story Dialogue Intro (cropped text box at zoom 2!)
    intro_shots = sorted((dlg / "intro").glob("intro_*.png"))
    make_sheet(intro_shots[:8], sh / "09_dialogue_intro_01.png", cols=2, crop="0,180,480,92", zoom=2)
    make_sheet(intro_shots[8:], sh / "09_dialogue_intro_02.png", cols=2, crop="0,180,480,92", zoom=2)

    # 10 Chatbox probes (top-of-screen chat window y=0..105, cropped at zoom 2!)
    chat_shots = [win / f"{n}.png" for n in ["npc", "conversation", "advice", "gift", "friendship", "quiz", "hint", "gift_sample", "reading"]]
    make_sheet(chat_shots[:6], sh / "10_chatboxes_01.png", cols=2, crop="0,0,480,105", zoom=2)
    make_sheet(chat_shots[6:], sh / "10_chatboxes_02.png", cols=2, crop="0,0,480,105", zoom=2)

    # 11 Story Dialogue Samples (textview, cropped text box at zoom 2!)
    tv_shots = [dlg / "samples" / f"{x.replace(':', '_')}.png" for x in DIALOGUE_SAMPLES]
    for k in range(0, len(tv_shots), 8):
        make_sheet(tv_shots[k:k + 8], sh / f"11_dialogue_samples_{k // 8 + 1:02d}.png",
                   cols=2, crop="0,180,480,92", zoom=2)

    # 12 Movies: Scrolling Crawls (full frames, div 1)
    crawl_shots = sorted(mov.glob("crawl_*.png"))
    for k in range(0, len(crawl_shots), 6):
        make_sheet(crawl_shots[k:k + 6], sh / f"12_movies_crawls_{k // 6 + 1:02d}.png", cols=2, div=1)

    # 13 Movies: All 23 Subtitled Movies (cropped subtitle band at zoom 2!)
    sub_shots = sorted(mov.glob("sub_*.png"))
    for k in range(0, len(sub_shots), 10):
        make_sheet(sub_shots[k:k + 10], sh / f"13_movies_subs_{k // 10 + 1:02d}.png",
                   cols=2, crop="0,180,480,92", zoom=2)

    # 14 All 8 Dojo Fields cold-boot shots
    dojo_field_shots = [out / "dojo_fields" / f"{name}.png" for name, _ in DOJO_FIELDS]
    make_sheet(dojo_field_shots, sh / "14_dojo_fields.png", cols=2, div=1)

    # 15 Extracted-from-ISO graphics sheets (proves every surveyed texture & disc PNG inside the built ISO!)
    gfx_dir = extract_iso_textures(iso, out)
    # 15a: Disc images + zoomed HUD & stone tile strips (crisp at sheet scale!)
    hud_crop = gfx_dir / "_hud_zoom.png"
    tiles_crop = gfx_dir / "_tiles_zoom.png"
    make_sheet([gfx_dir / "01002_1481_256x128.png"], hud_crop, cols=1, crop="0,58,230,70", zoom=3)
    make_sheet([gfx_dir / "03006_1481_256x256.png"], tiles_crop, cols=1, crop="0,0,248,100", zoom=2)
    key_items_1 = [
        ("ICON0.PNG", gfx_dir / "ICON0.PNG"),
        ("USRDIR_ICON0.PNG", gfx_dir / "USRDIR_ICON0.PNG"),
        ("PIC1.PNG", gfx_dir / "PIC1.PNG"),
        ("01002_HUD_3x", hud_crop),
        ("03006_tiles_2x", tiles_crop),
    ]
    key_items_2 = [
        ("00752_Justina", gfx_dir / "00752_3781_256x256.png"),
        ("00752_modes", gfx_dir / "00752_134917_256x256.png"),
        ("29142_logo", gfx_dir / "29142_4927_256x256.png"),
        ("29087_logo_gs", gfx_dir / "29087_101203_256x256.png"),
        ("00765_logo2", gfx_dir / "00765_68225_256x256.png"),
    ]
    make_labeled_grid(key_items_1, sh / "15_gfx_disc_hud_01.png", cols=2, cell_w=520, cell_h=280)
    make_labeled_grid(key_items_2, sh / "15_gfx_disc_hud_02.png", cols=3, cell_w=256, cell_h=256)
    make_sheet([gfx_dir / "01008_1503_256x256.png"], sh / "15_gfx_elements_zoom.png",
               cols=1, crop="0,154,200,36", zoom=4)

    # 15b: All 9 Dojo sign textures
    dojo_tex = sorted(p for p in gfx_dir.glob("*.png")
                      if any(p.name.startswith(k) for k in ("04677", "05050", "05060", "08137", "13194", "13195", "13198", "13208", "13214")))
    make_labeled_grid([(p.stem[:10], p) for p in dojo_tex], sh / "15_gfx_dojo_signs.png", cols=3, cell_w=256, cell_h=256)

    # 15c: All 8 3x3 Talisman sheets (2 zoomed sheets of 4 so BODY/STATE/ELEM are crystal clear!)
    sheet_tex = sorted(p for p in gfx_dir.glob("0452*_*.png")) + sorted(p for p in gfx_dir.glob("0453*_*.png"))
    for k in range(0, len(sheet_tex), 4):
        make_sheet(sheet_tex[k:k + 4], sh / f"15_gfx_talisman_sheets_{k // 4 + 1:02d}.png", cols=2, zoom=2)

    # 15d: All 78 Individual Talisman badges (split into 3 crisp sheets of 28)
    badge_tex = sorted(p for p in gfx_dir.glob("*.png")
                       if (p.name.startswith("040") or p.name.startswith("044") or p.name.startswith("168") or p.name.startswith("169")))
    for k in range(0, len(badge_tex), 28):
        chunk = badge_tex[k:k + 28]
        make_labeled_grid([(p.stem[:5], p) for p in chunk], sh / f"15_gfx_badges_{k // 28 + 1:02d}.png",
                          cols=7, cell_w=160, cell_h=160)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--iso", required=True)
    ap.add_argument("--states", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--jp", action="store_true", help="use Japanese strings for window probes")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--steps", nargs="*",
                    default=["submenus", "windows", "dojo_battle", "dialogue", "movies", "sheets"])
    a = ap.parse_args()
    iso, states, out = Path(a.iso).resolve(), Path(a.states).resolve(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    print(f"Touring ISO: {iso} -> {out} (steps: {', '.join(a.steps)})", flush=True)
    for step in a.steps:
        print(f"=== {step} ===", flush=True)
        if step == "submenus":
            step_submenus(iso, states, out)
        elif step == "windows":
            step_windows(iso, states, out, a.jp)
        elif step == "dojo_battle":
            step_dojo_battle(iso, out, jobs=a.jobs)
        elif step == "dialogue":
            step_dialogue(iso, states, out)
        elif step == "movies":
            step_movies(iso, out, jobs=a.jobs)
        elif step == "sheets":
            step_sheets(iso, states, out)
        else:
            ap.error(f"unknown step: {step}")
    print("DONE:", out, flush=True)


if __name__ == "__main__":
    main()
