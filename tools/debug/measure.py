"""Capture text probes and submenus from fresh marker states under work/qa/marker/boot."""
import argparse
import sys

import textview
import warp
from warp import psp

import build
import marker

BOOT = marker.OUT / "boot"
SHOTS = marker.OUT / "proof"
ROUTES = {
    "camp_info": {
        "status": "circle",
        "map": "down circle",
        "charm": "down down circle",
        "charm_detail": "down down circle circle",
        "monster": "down down down circle",
    },
    "camp_style": {"styles": "circle", "style_detail": "circle circle", "skill": "circle triangle"},
    "camp_items": {"use": "circle", "sort": "square", "next": "rtrigger"},
    "camp_equip": {"equip": "circle", "weapons": "circle circle", "armor": "circle down circle"},
    "camp_config": {"speed": "down down"},
    "combat": {"battle_styles": "circle", "battle_items": "down circle", "flee": "down down circle",
               "battle_use": "down circle circle"},
}
SUBMENUS = {
    "shop": {"buy": "circle", "sell": "down circle", "price": "circle circle"},
    "smith": {"order": "down down circle", "order_detail": "down down circle circle",
              "smith_help": "down", "order_page": "down down circle circle circle",
              "order_confirm": "down down circle circle circle circle",
              "order_accept": "down down circle circle circle circle circle",
              "order_end": "down down circle circle circle circle circle circle",
              "order_hint": "down down circle circle circle circle circle circle circle",
              "upgrade": "down circle", "smith_buy": "circle"},
    "fortune": {"fortune_read": "circle", "purify": "down circle", "combine": "down down circle"},
    "inn": {"gift": "down circle", "talk": "down down circle", "sleep": "down down down circle",
            "give": "down circle circle", "converse": "down down circle circle"},
}


def samples():
    # The advance between the vertical strokes includes a space on either side.
    chars = bytes(c for c in range(32, 127) if c != 36)
    for start in range(0, len(chars), 15):
        lines = [b"| " + b" | ".join(bytes([c]) for c in chars[n:n + 5]) + b" |"
                 for n in range(start, min(start + 15, len(chars)), 5)]
        yield "ascii%d" % (start // 15), b"$n".join(lines)


def measure():
    """Find the game's trademark glyph (0x7c) and subtract its advance and two spaces."""
    from PIL import Image

    def marks(name, row):
        with Image.open(SHOTS / (name + ".png")) as image:
            strip = "".join("#" if min(image.getpixel((x, 202 + 20 * row))[:3]) > 200 else "."
                            for x in range(image.width))
            return [x for x in range(len(strip)) if strip.startswith("#####.#...#", x)]

    points = marks("spacing", 0)
    bar = points[1] - points[0]
    space = points[2] - points[1] - bar
    widths = {}
    for name, data in samples():
        for i, line in enumerate(data.split(b"$n")):
            points = marks(name, i)
            for ch in line[2::4]:
                width = points[1] - points[0] - bar - 2 * space
                if ch == ord("|"):
                    points.pop(0)
                    width = bar
                points.pop(0)
                if not 1 <= width <= 16:
                    raise ValueError((name, ch, width))
                widths[chr(ch)] = width
            if len(points) != 1:
                raise ValueError((name, line, points))
    if widths[" "] != space or len(widths) != 94:
        raise ValueError("bad calibration")
    return widths


def glyphs(run, state):
    tables = textview.Tables(build.OUTPUT)
    try:
        anchor = tables.get(1944)[3]
    finally:
        tables.f.close()
    items = [
        *samples(),
        ("dollar", b"Price $5.00$nDollar $$ sign$nEnd"),
        ("spacing", b"|| |  |   |    |$niiiiiiiiiiWWWWWWWWWW$n012345678901234567890123"),
        ("ruler", b"1234567890" * 24),
        ("width", b"iiiiiiiiiiWWWWWWWWWW          abcdefghij$n" + b"M" * 70 + b"$nLast"),
        ("pages", b"First$nSecond$nThird$nFourth$nFifth$nSixth"),
    ]
    textview.show(run, state, anchor, items, SHOTS)
    run.press({"circle"})
    run.run_to(162)
    run.press(set())
    run.run_to(312)
    run.shot("more.png")
    for i in range(1, 5):
        run.press({"circle"})
        run.run_to(318 + (i - 1) * 195)
        run.press(set())
        run.run_to(312 + i * 195)
        run.shot(f"more{i}.png")


def state_for(scene):
    if scene == "combat":
        return marker.OUT / "combat.ppst"
    if scene in SUBMENUS:
        return marker.OUT / "windows" / (("camp" if scene == "inn" else scene) + ".ppst")
    return BOOT / (scene + ".ppst")


def capture(*scenes):
    """Reload the same build's states in one process, sharing one emulator slot."""
    run = psp.Run(psp.find_emu(None), str(build.OUTPUT), str(SHOTS), state=str(state_for(scenes[0])),
                  extra=warp.GPU, memstick=str(marker.OUT / ("ms_" + scenes[0])))
    try:
        run.ws.s.settimeout(300)
        for scene in scenes:
            print(scene, flush=True)
            state = state_for(scene)
            if scene == "dialogue":
                glyphs(run, state)
                continue
            for name, route in (ROUTES | SUBMENUS)[scene].items():
                run.ws.call("game.state.load", path=str(state), wait=True)
                run.base = run.ws.call("cpu.status")["us"]
                run.keys = None
                frame = 0
                for button in route.split():
                    run.press({button})
                    run.run_to(frame + 6)
                    run.press(set())
                    frame += 66
                    run.run_to(frame)
                run.run_to(frame + 90)
                run.shot(name + ".png")
    finally:
        run.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--widths", action="store_true")
    parser.add_argument("scenes", nargs="*")
    args = parser.parse_args()
    if args.widths:
        for ch, width in measure().items():
            print(ch, width, sep="\t")
        sys.exit(0)
    SHOTS.mkdir(parents=True, exist_ok=True)
    capture(*(args.scenes or ["dialogue", *[s for s in ROUTES if s != "combat"]]))
