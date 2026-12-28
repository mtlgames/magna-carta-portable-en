"""Phase 5 marker key and text insertion. Short tags are unique across the entire script."""
import argparse
import json
import re
import subprocess
import sys

import build
import extract
import font
import textbank

ROOT = extract.SCRIPT.parent
OUT = ROOT / "work/qa/marker"
STRESS = OUT / "stress.iso"

# Menu layouts vary within a single UI table. Keep unclassified fields visible to boxes.py.
CAMP = {
    "camp.stat": (39792, 40052, 40312, 40572),
    "camp.lead": (54352,),
    "camp.header": (39272, 39532),
    "camp.money": (53572,),
    "camp.prompt": (54872, 55132, 55392, 55652),
    "camp.equipslot": (41352, 41612, 41872),
    "camp.list": (2872, 41092, 44472),
    "camp.sort": (10412,),
    "camp.info": (3652, 3912, 4172, 4692),
    "camp.config": (49412, 49672, 10672),
    "camp.back": (9372,),
    "camp.ok": (9632,),
    "camp.save": (61892,),
    "camp.switch": (9892, 12752),
    "inn.action": (42912, 43172, 43432, 43692),
    "inn.title": (42652,),
    "map.link": range(44732, 46293, 260),
    "save.summary": (28872,),
}
UI = {682: "fortune", 1238: "smith", 1239: "shop", 1240: "camp", 1249: "gym", 1255: "field",
      2380: "gift", 2381: "quiz", 2382: "reply", 2459: "styles", 2788: "battle", 2789: "skills",
      2792: "names", 9962: "road", 11012: "travel", 14107: "profile"}
BOOK = {6460: "charm", 6461: "monster", 29090: "gallery"}
BUTTONS = {682: (272, 532, 792, 1052, 1312, 1572, 5732),
           1238: (272, 532, 792, 5992),
           1239: (1572, 1832, 2092, 4172, 4432, 6512, 6772),
           1249: (12, 272, 532, 792)}


def group(key, row):
    role = row["box"]
    if row["offset"] in BUTTONS.get(key, ()):
        return UI[key] + ".action"
    if key == 1239 and row["offset"] in (272, 532):
        return "shop.key"
    if key == 1239 and row["offset"] in (5472, 5732):
        return "shop.answer"
    if key == 1239 and row["offset"] == 2352:
        return "shop.note"
    if key == 1239 and row["offset"] in (2872, 7552, 7812):
        return "shop.qty"
    if key == 1239 and row["offset"] in (7292, 8072):
        return "shop.scroll"
    if key == 1239 and row["offset"] == 6252:
        return "shop.list"
    if key == 1238 and row["offset"] in (2612, 4432, 5212, 6252, 6512, 6772):
        return "smith.header"
    if key == 1238 and row["offset"] == 5472:
        return "smith.unit"
    if key == 682 and row["offset"] in (2092, 2612):
        return "fortune.who"
    if key == 1255 and row["offset"] in (272, 532):
        return "field.answer"
    if key == 1255 and row["offset"] == 2872:
        return "field.prompt"
    if key == 2381 and row["offset"] in (272, 532, 792):
        return "quiz.choice"
    if key == 2788 and row["offset"] == 2352:
        return "field.menu"
    if key == 2788 and row["offset"] in (12, 272, 532, 792):
        return "battle.button"
    if key == 2788 and row["offset"] in (5472, 5732):
        return "battle.escape"
    if key == 1249 and row["offset"] == 3132:
        return "gym.cost"
    if key == 1240 and row["offset"] == 52012:
        return "field.rest"
    if key == 11463 and role == "message":
        return "field.dialogue"
    if key == 1240:
        if role == "ui_detail":
            return "camp.prompt"
        for name, offsets in CAMP.items():
            if row["offset"] in offsets:
                return name
    if role in ("ui", "ui_detail"):
        return UI[key] + "." + role
    if role in ("index", "index_detail"):
        return BOOK[key] + "." + role
    return role


def rows():
    for path in sorted(extract.SCRIPT.glob("*.json")):
        for row in json.loads(path.read_text(encoding="utf-8")):
            if row["status"] != "data":
                yield int(path.stem), row


def tag(i):
    digits = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    if not 0 <= i < 36 ** 3:
        raise ValueError(i)
    return "[" + "".join(digits[i // n % 36] for n in (1296, 36, 1)) + "]"


def probe(i, row):
    prefix = tag(i)
    if "%" in row["jp"]:
        return prefix + " ".join(re.findall(r"%\d*[ds]", row["jp"]))
    length = dict(message=48, item=22, item_detail=33, character=10, location=16,
                  index=20, index_detail=28, ability=18, style=20, style_detail=32,
                  ui_detail=36, ui=6).get(row["box"], 30)
    line = (prefix + " The quick brown fox jumps over the lazy dog. " * 2)[:length]
    return line + "".join(re.findall(r"\$D\d\d", row["jp"]))


def limits():
    result = {}
    with (ROOT / "docs/boxes.tsv").open(encoding="utf-8") as f:
        for line in f:
            if line.strip() and not line.startswith("#"):
                name, mode, px, shot, note, lines, chars = line.rstrip().split("\t")
                if name in result or mode != "px" or not note:
                    raise ValueError(line)
                result[name] = int(px), int(lines), int(chars)
    return result


def stress(i, key, row, widths, budgets):
    name = group(key, row)
    if name == "message":
        return (tag(i) + "M" * 19 + "$n" + "W" * 24 + "$n" + "0123456789" * 2 + "last"
                + "".join(re.findall(r"\$D\d\d", row["jp"])))
    if name not in budgets or "%" in row["jp"]:
        return probe(i, row)
    limit, lines, chars = budgets[name]
    if name == "smith.unit":
        return "1Ui"  # Unique short form of [19U], 7 + 8 + 3 px.
    line = font.fill(tag(i), limit, widths)
    if (chars and len(line) > chars) or len("$n".join([line] * lines)) > row.get("max", 65535):
        line = font.fill(tag(i) + "M" * ((limit - font.pixels(tag(i), widths) - 10) // 10), limit, widths)
    if chars and len(line) > chars:
        line = (tag(i) + "W" * chars)[:chars]
    return "$n".join([line] * lines) + "".join(re.findall(r"\$D\d\d", row["jp"]))


def tables(stress_test=False):
    raw, bundles = extract.originals()
    widths = font.advances(bundles)
    budgets = limits() if stress_test else {}
    values = {}
    keys = set()
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / ("stress.tsv" if stress_test else "key.tsv")).open("w", encoding="utf-8") as f:
        for i, (key, row) in enumerate(rows()):
            value = stress(i, key, row, widths, budgets) if stress_test else probe(i, row)
            values[row["id"]] = value.encode("ascii")
            keys.add(key)
            print(tag(i), row["id"], group(key, row), value, sep="\t", file=f)
    if len(values) != 13883:
        raise ValueError("marker inventory changed")
    print(f"{len(values)} markers in {len(keys)} tables")
    return {key: textbank.rebuild(key, raw[key], values) for key in keys}


def verify(iso, expected):
    actual, bundles = extract.read_tables(iso)
    for key, data in expected.items():
        if actual[key] != data:
            raise ValueError(f"wrong table {key} on {iso}")
    print(f"{iso.name}: {len(expected)} tables verified across both archives and preloads")
    return font.advances(bundles)


def drawn(text):
    return re.sub(r"\$D\d\d|\[09\]", "", text).replace("$n", r"\n")


def check(widths):
    budgets = limits()
    problems = []
    counts = {}
    with (OUT / "text.tsv").open("w", encoding="utf-8") as f:
        for key, row in rows():
            name = group(key, row)
            counts[name] = counts.get(name, 0) + 1
            en = drawn(row["en"])
            print(row["id"], name, drawn(row["jp"]), en, sep="\t", file=f)
            if set(en.replace(r"\n", "")) - (widths.keys() - set("$|\\")):
                problems.append(row["id"] + " uses a reserved or unsupported glyph")
                continue
            if not en or name not in budgets:
                continue
            px, lines, chars = budgets[name]
            parts = en.split(r"\n")
            if len(parts) > lines or any(font.pixels(s, widths) > px or (chars and len(s) > chars)
                                         for s in parts):
                problems.append(row["id"] + " over budget in " + name)
    with (OUT / "widths.tsv").open("w", encoding="utf-8") as f:
        for ch, width in widths.items():
            print(ch, width, sep="\t", file=f)
    print(f"{len(counts)} groups, {len(counts.keys() - budgets.keys())} unmeasured", flush=True)
    ret = subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "boxes.py",
                          str(OUT / "text.tsv"), "docs/boxes.tsv"], cwd=ROOT)
    try:
        sys.path.insert(0, str(ROOT / "tools/debug"))
        import measure
        if measure.measure() != {ch: w for ch, w in widths.items() if ch != "$"}:
            problems.append("glyph torture render does not match the NormalFont advances")
    except (OSError, ValueError, IndexError) as exc:
        problems.append(f"missing or invalid glyph proof: {exc}")
    if budgets.keys() - counts.keys():
        problems.append(f"unknown box rows: {sorted(budgets.keys() - counts.keys())}")
    for problem in problems[:20]:
        print(problem)
    return int(bool(problems or ret.returncode))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=("check", "verify", "stress"))
    action = ap.parse_args().action
    if action == "stress":
        expected = tables(True)
        build.build(STRESS, expected)
        verify(STRESS, expected)
    else:
        widths = verify(build.OUTPUT, tables())
        if action == "check":
            sys.exit(check(widths))
