"""Regenerate every debug scene from a cold boot (docs/re/debug.md). Exit 1 if any scene is missed.

    python -X utf8 tools/debug/scenes.py [tools/debug/scenes.tsv] [--iso ISO] [--out work/states] [--jobs 3]
                                         [--only NAME,..]

scenes.tsv: name, field, route (warp.py route: buttons and lup/ldown/lleft/lright), expect (field id at the end;
empty = the warped field), mode (empty = field), sav (name of a scene whose in-game save this one starts with).
Each scene writes OUT/<name>.ppst and OUT/<name>.png (the proof shot), and OUT/saves/<name> if the game saved;
OUT/sheet.png shows them all.
"""
import argparse
import concurrent.futures
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warp  # noqa: E402

ROM = "rom/Magna Carta Portable.iso"


def load(path):
    """[(name, field, route, expected field, mode, save-from scene)]"""
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip() or line.startswith("#"):
                continue
            name, field, route, expect, mode, sav = (line.rstrip("\n").split("\t") + [""] * 3)[:6]
            sav = "" if sav == "-" else sav  # "-" keeps the last column filled (editors drop trailing tabs)
            rows.append((name, int(field), route, int(expect or field), mode or "field", sav))
    names = [r[0] for r in rows]
    if len(set(names)) != len(names):
        raise ValueError("duplicate scene name in %s" % path)
    for r in rows:
        if r[5] and r[5] not in names:
            raise ValueError("%s: no scene %r to take a save from" % (r[0], r[5]))
    return rows


def run_one(row, iso, out):
    name, field, route, expect, mode, sav = row
    tmp = os.path.join(out, "run", name)
    try:
        final, here = warp.warp(iso, tmp, field, mode=mode, route=route, state_out=os.path.join(out, name + ".ppst"),
                                sav=os.path.join(out, "saves", sav) if sav else None)
        if here != expect:
            return name, "field %d, wanted %d" % (here, expect)
        shutil.copyfile(final, os.path.join(out, name + ".png"))
        written = os.path.join(tmp, "memstick", "PSP", "SAVEDATA")
        if not sav and os.path.isdir(written) and os.listdir(written):
            shutil.copytree(written, os.path.join(out, "saves", name), dirs_exist_ok=True)
        shutil.rmtree(tmp)
    except Exception as e:  # one failed scene must not hide the rest
        return name, "%s: %s" % (type(e).__name__, e)
    return name, ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tsv", nargs="?", default="tools/debug/scenes.tsv")
    ap.add_argument("--iso", default=ROM)
    ap.add_argument("--out", default="work/states")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--only", help="comma-separated scene names")
    a = ap.parse_args()
    rows = load(a.tsv)
    if a.only:
        wanted = set(a.only.split(","))
        rows = [r for r in rows if r[0] in wanted | {x[5] for x in rows if x[0] in wanted}]
    os.makedirs(a.out, exist_ok=True)
    for row in rows:  # a proof left from an earlier run must not stand for this one
        for ext in (".png", ".ppst"):
            if os.path.exists(os.path.join(a.out, row[0] + ext)):
                os.remove(os.path.join(a.out, row[0] + ext))
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        results = []
        for with_save in (False, True):  # the scenes that write the saves run first
            results += pool.map(lambda r: run_one(r, a.iso, a.out), [r for r in rows if bool(r[5]) == with_save])
    shots = [os.path.join(a.out, n + ".png") for n, err in results if not err]
    if shots:
        skill_py = os.path.join(os.path.dirname(__file__), "..", "skill.py")
        subprocess.run([sys.executable, skill_py, "sheet.py", *shots, "--max", str(len(shots)), "--cols", "6",
                        "--out", os.path.join(a.out, "sheet.png")], check=True)
    bad = [(n, err) for n, err in results if err]
    for n, err in bad:
        print("FAIL %s: %s" % (n, err))
    print("%d/%d scenes reached" % (len(results) - len(bad), len(results)))
    sys.exit(1 if bad or not rows else 0)


if __name__ == "__main__":
    main()
