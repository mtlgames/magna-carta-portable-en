"""Phase 5 marker key and text insertion. Short tags are unique across the entire script."""
import argparse
import json
import re
import subprocess
import sys

import build
import extract
import fit
import font
import textbank

ROOT = extract.SCRIPT.parent
OUT = ROOT / "work/qa/marker"
STRESS = OUT / "stress.iso"
FORMAT = re.compile(r"%\d*[ds]")

# Menu layouts vary within a single UI table. Keep unclassified fields visible to boxes.py.
UI = {682: "fortune", 1238: "smith", 1239: "shop", 1240: "camp", 1249: "gym", 1255: "field",
      2380: "gift", 2381: "quiz", 2382: "reply", 2459: "styles", 2788: "battle", 2789: "skills",
      2792: "names", 9962: "road", 11012: "travel", 14107: "profile"}
BOOK = {6460: "charm", 6461: "monster", 29090: "gallery"}

# Main column of each .tui, indexed from zero (offset = 12 + 260 * ordinal).
# Keep even the sample strings with no known caller within the real widget's budget.
PARTY = {"カリンツ", "リース", "アゼル", "ハレン", "エオニス", "クリス", "マヤ", "ジャスティーナ", "リアンナ", "ラウル", "セリナ", "オルハ", "アミラ"}
WIDGETS = {
    682: {
        "fortune.action": [1, 2, 3, 4, 5, 6, 22], "fortune.who": [8, 10],
        "store.title": [0], "fortune.reading": [9, 13, 14, *range(23, 29), 33],
        "field.prompt": [7, 11, 12, 15, 16, 29, 30], "charm.index": [17, 19],
        "charm.index_detail": [18, 20], "fortune.ui_detail": [21], "shop.list": [31, 32],
    },
    1238: {
        "smith.action": [1, 2, 3, 23], "smith.unit": [21],
        "store.title": [0], "smith.prompt": [4, 5, 7, *range(39, 52), *range(53, 61)],
        "order": [6, *range(28, 39)], "item": [8],
        "smith.header": [9, 10, 11, 12, 16, 17, 20, 24, 25, 26],
        "camp.stat": [13, 14, 15], "shop.key": [18, 19], "shop.answer": [22],
        "smith.ui_detail": [27], "shop.list": [52], "smith.sign": [61, 62],
    },
    1239: {
        "shop.key": [1, 2], "shop.action": [6, 7, 8, 16, 17, 25, 26], "shop.note": [9],
        "shop.qty": [11, 29, 30], "shop.answer": [21, 22], "shop.list": [24],
        "shop.scroll": [0, 3, 4, 28, 31, 32, 33], "store.title": [5, 15], "shop.offer": [10, 18],
        "shop.prompt": [12, 13, 14, 19, 23, 27], "shop.compare": [20],
    },
    1240: {
        "camp.tab": range(6), "location": [6, 21, 22, 202, 203, 204],
        "camp.list": [*range(7, 14), 25, 32, 33, 34, 158, 169, 171, 210],
        "camp.info": range(14, 19), "monster.index": [23, 24], "style": range(27, 32),
        "camp.switch": [35, 38, 39, 49, 71], "camp.config": [*range(41, 48), *range(190, 198)],
        "camp.back": [36], "camp.ok": [37], "camp.sort": [40], "camp.save": [238],
        "camp.equipslot": [159, 160, 161], "camp.money": [206], "camp.lead": [209],
        "field.dialogue": [48, 162], "field.rest": [200], "map.link": range(172, 179),
        "camp.stat": [*range(153, 157), 208], "camp.friendship": range(57, 63), "camp.element": range(73, 81),
        "inn.title": [164], "inn.action": [64, 65, 147, 165, 166, 167, 168, 170, 199, 216],
        "save.system": [*range(91, 108), 112, *range(114, 141), 239, 240],
        "save.title": [108], "save.summary": [111], "save.party": [113], "field.answer": [109, 110],
        "camp.header": [142, 151, 152], "camp.prompt": [144, 145, 163, 211, 212, 213, 214],
        "style.suffix": [68, 69, 157, 198], "profile.ui": range(179, 190),
        "battle.escape": [205, *range(218, 238)],
        "field.prompt": [19, 20, 56, 63, 66, 67, 70, 72, *range(81, 91), 141, 143,
                         146, 148, 149, 150, 201, 207, 215, 217],
    },
    1249: {
        "dojo": [4], "gym.action": [0, 1, 2, 3, 5, 6, 7, 8, 9, 25], "gym.ui_detail": [10],
        "gym.cost": [*range(11, 25), 26],
    },
    1255: {
        "field.menu": [3, 4, 7], "shop.key": [5, 6],
        "field.answer": [1, 2], "field.prompt": [8, 9, 10, 11, 19, 20],
        "field.fragment": [0, 12, 13, *range(21, 35)],
    },
    2380: {"camp.prompt": [0], "camp.list": [1], "gift.sample": range(2, 7),
           "field.fragment": [7, 8]},
    2381: {"quiz.question": [0], "quiz.choice": [1, 2, 3], "map.prompt": [4], "field.prompt": [5]},
    2788: {"battle.button": range(4), "camp.list": [8], "battle.notice": [10, 11, 12, 19],
           "field.menu": [9, 13, 14], "battle.escape": [15, 16, 17, 18, *range(20, 27)]},
}
ALIASES = {2459: "style", 2789: "ability", 2792: "character"}


def group(key, row):
    role = row["box"]
    if role == "ui":
        if key in ALIASES:
            return ALIASES[key]
        for widget, indices in WIDGETS.get(key, {}).items():
            if row["offset"] // 260 in indices:
                return widget
    if role == "message":
        if key == 1944:
            return "message"
        if key == 11463 and row["id"].split(":")[1] in {"1", "2", "5", "6"}:
            return "quiz.choice"
        return "field.dialogue"
    if role == "character" and row["jp"] not in PARTY:
        return "character.npc"
    if key == 1240 and role == "ui_detail":
        return "camp.prompt"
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


def tag(i, row=None):
    if row and row["box"] == "map.answer":
        return "[MY]" if row["offset"] == 0 else "[MN]"
    digits = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    if not 0 <= i < 36 ** 3:
        raise ValueError(i)
    return "[" + "".join(digits[i // n % 36] for n in (1296, 36, 1)) + "]"


def probe(i, row):
    prefix = tag(i, row)
    if row["box"] == "map.answer":
        return prefix
    if "%" in row["jp"]:
        return prefix + " ".join(FORMAT.findall(row["jp"]))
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
                if (name in result or mode != "px" or not note or int(px) <= 0
                        or int(lines) <= 0 or int(chars) < 0):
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
    if name == "smith.sign":
        return "+" if row["offset"] == 15872 else "-"
    if name == "map.answer":
        return probe(i, row)
    line = font.fill(tag(i), limit, widths)
    if (chars and len(line) > chars) or len("$n".join([line] * lines)) > row.get("max", 65535):
        line = font.fill(tag(i) + "M" * ((limit - font.pixels(tag(i), widths) - 10) // 10), limit, widths)
    if chars and len(line) > chars:
        line = (tag(i) + "W" * chars)[:chars]
    while lines > 1 and len("$n".join([line] * lines)) > row.get("max", 65535):
        lines -= 1  # A 69-byte gift reply cannot fill three rows.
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
            print(tag(i, row), row["id"], group(key, row), value, sep="\t", file=f)
    if len(values) != 13885:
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


def expand(name, text, budgets, widths):
    """Measure the two PSP save formats with a filled name and wide numeric values."""
    if name == "save.summary":
        values = (font.fill("", budgets["location"][0], widths), 999, 59, 59, 2147483647)
    elif name == "save.party":
        values = (font.fill("", budgets["character"][0], widths), 99, 9999, 9999)
    else:
        return text
    return text % values


def fits(text, budget, widths):
    px, lines, chars = budget
    parts = text.split(r"\n")
    return len(parts) <= lines and all(font.pixels(part, widths) <= px
                                       and (not chars or len(part) <= chars) for part in parts)


def check(widths):
    budgets = limits()
    problems = []
    counts = {}
    with (OUT / "text.tsv").open("w", encoding="utf-8") as f:
        for i, (key, row) in enumerate(rows()):
            name = group(key, row)
            counts[name] = counts.get(name, 0) + 1
            if name in budgets:
                sample = stress(i, key, row, widths, budgets)
                if (len(sample) > row.get("max", 65535)
                        or not fits(drawn(sample), budgets[name], widths)):
                    problems.append(row["id"] + " invalid stress probe for " + name)
            en = drawn(fit.layout(name, row["en"], budgets[name], widths) if name in budgets else row["en"])
            if en and "%" in row["jp"]:
                if FORMAT.findall(en) != FORMAT.findall(row["jp"]) or "%" in FORMAT.sub("", en):
                    problems.append(row["id"] + " changed format arguments")
                    continue
                en = expand(name, en, budgets, widths)
            print(row["id"], name, drawn(row["jp"]), en, sep="\t", file=f)
            if set(en.replace(r"\n", "")) - (widths.keys() - set("$|\\")) - fit.WIDE.keys():
                problems.append(row["id"] + " uses a reserved or unsupported glyph")
                continue
            if not en or name not in budgets:
                continue
            if len(en.replace(r"\n", "$n")) > row.get("max", 65535):
                problems.append(row["id"] + " exceeds storage limit")
            px, lines, chars = budgets[name]
            if not fits(en, (px, 999 if name in fit.PAGED else lines, chars), widths | fit.WIDE):
                problems.append(row["id"] + " over budget in " + name)
    with (OUT / "widths.tsv").open("w", encoding="utf-8") as f:
        for ch, width in (widths | fit.WIDE).items():
            print(ch, width, sep="\t", file=f)
    print(f"{len(counts)} groups, {len(counts.keys() - budgets.keys())} unmeasured", flush=True)
    ret = subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "boxes.py",
                          str(OUT / "text.tsv"), "docs/boxes.tsv"], cwd=ROOT)
    try:
        from PIL import Image
        for shot in ("smoke/final.png", "proof/more1.png", "stress/dialogue.png"):
            with Image.open(OUT / shot) as image:
                if image.size != (480, 272):
                    problems.append(f"unexpected PSP frame size for {shot}")
                image.verify()
        sys.path.insert(0, str(ROOT / "tools/debug"))
        import measure
        if measure.measure() != {ch: w for ch, w in widths.items() if ch != "$"}:
            problems.append("glyph torture render does not match the NormalFont advances")
    except (OSError, ValueError, IndexError) as exc:
        problems.append(f"missing or invalid emulator proof: {exc}")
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
        widths = verify(build.MARKER, tables())
        if action == "check":
            sys.exit(check(widths))
