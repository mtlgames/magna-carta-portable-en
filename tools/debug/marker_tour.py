"""Generate phase 5 proof shots from the marker ISO. Run in the background."""
import argparse
import shutil
import subprocess
import sys

import dojo
import measure
import scenes
import windows
from measure import BOOT, build, marker, warp

OUT = marker.OUT
SCENES = "dialogue,camp_items,camp,camp_style,camp_info,camp_config,camp_save,battle,camp_equip,camp_formation"


def run(*args):
    subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=build.ROOT, check=True)


def play(name, route, field=1717, mode="field", start=None, every=60):
    final, here = warp.warp(str(build.OUTPUT), str(OUT / name), field, mode=mode, route=route,
                            state=str(OUT / start) if start else None, shot_every=every,
                            state_out=str(OUT / (name + ".ppst")), timeout=3600)
    if here != field:
        raise ValueError(f"{final}: expected field {field}, arrived at {here}")


def boot():
    run("tools/skill.py", "emu.py", build.OUTPUT, "--out", OUT / "smoke", "--route",
        "tools/routes/boot.txt", "--smoke", "--timeout", 3600)
    run("tools/debug/scenes.py", "--iso", build.OUTPUT, "--out", BOOT, "--only", SCENES)


def gallery():
    route = next(r[2] for r in scenes.load("tools/debug/scenes.tsv") if r[0] == "gallery_list")
    play("gallery", route + ";6 circle;300 -;6 triangle;240 -", 583, "title", every=120)


def field():
    play("dojo", "900 -;12 lup+lleft;20 lup;6 circle;60 -;12 lleft;6 circle;60 -;"
                 "18 lup;6 circle;180 -;6 circle;180 -;6 circle;140 -")
    play("talk", "9 lup+lleft;10 lup;6 circle;180 -;6 circle;125 -;6 circle;140 -;"
                 "6 circle;135 -;6 circle;140 -;6 circle;140 -;6 circle;140 -", start="dojo.ppst")
    play("training", "6 down;90 -;6 circle;200 -" + ";6 circle;120 -" * 4, start="talk.ppst")


def battle():
    dojo.main()
    play("combat", "30 -;6 triangle;60 -;6 square;80 -;6 triangle;70 -;6 triangle;50 -;"
                   "6 triangle;60 -;6 triangle;60 -;6 triangle;60 -;6 square;90 -;6 start;90 -",
         start="practice/step6.ppst", every=30)
    measure.capture("combat")


def menus():
    windows.tour(["fortune", "shop", "smith", "camp", "monster", "prompt", "notice", "choices",
                  "npc", "conversation", "advice", "gift", "friendship"], str(BOOT / "camp.ppst"))
    run("tools/debug/measure.py", *measure.SUBMENUS)


def extra():
    windows.tour(["flight", "travel", "road", "destination", "hint", "reading", "quiz",
                  "battle_notice", "shop_prompt", "save_system", "fragment", "gift_sample",
                  "pages", "portrait_pages"], str(BOOT / "camp.ppst"))


def saves():
    memstick = OUT / "save/memstick"
    shutil.copytree(BOOT / "saves/camp_save", memstick / "PSP/SAVEDATA", dirs_exist_ok=True)
    run = warp.psp.Run(warp.psp.find_emu(None), str(build.OUTPUT), str(OUT / "save"),
                       state=str(BOOT / "camp.ppst"), extra=warp.GPU,
                       memstick=str(memstick))
    try:
        run.ws.s.settimeout(300)
        for frame, key in [(6, "start"), (230, ""), (236, "triangle"), (370, "")]:
            run.press({key} if key else set())
            run.run_to(frame)
            if not key:
                run.shot(f"slot{frame}.png")
    finally:
        run.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    steps = {"boot": boot, "probes": lambda: run("tools/debug/measure.py"), "menus": menus,
             "gallery": gallery, "field": field, "battle": battle, "extra": extra, "saves": saves}
    parser.add_argument("steps", nargs="*", help="in order: " + ", ".join(steps))
    chosen = parser.parse_args().steps or steps
    marker.verify(build.OUTPUT, marker.tables())
    for step in chosen:
        print(step, flush=True)
        steps[step]()
