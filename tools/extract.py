"""Extract the original script, or verify every source row and table against the verified ISO.

    python -X utf8 tools/extract.py dump    # create missing files only
    python -X utf8 tools/extract.py check
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

import build
import check_rom
import iso9660
import smpf
import textbank as tb

SCRIPT = build.ROOT / "script"
# Deliberately independent of the layouts. Search the original bytes, even between fields.
RUN = re.compile(rb"(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){3,}|"
                 rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]){2,}|[A-Za-z]{4,}")
GAP = re.compile(rb"\0+")


def originals():
    """One canonical source per key and the bundles that also contain those sources."""
    check_rom.check()
    return read_tables(build.ISO)


def read_tables(iso):
    """Read back text and verify all copies, including on a resized disc."""
    raw, bundles = {}, {}
    with iso.open("rb") as f:
        files = {name: (lba * 2048, size) for name, lba, size, _ in iso9660.listing(f)}
        base = files[build.SHIP][0]
        mirror = files[build.SHIP1][0]
        directory = smpf.directory(f, base)
        if directory != smpf.directory(f, mirror):
            raise ValueError("SHIP directories differ")
        for i, (key, sector, size) in enumerate(directory):
            offset = sector * 2048
            f.seek(base + offset)
            if f.read(10)[8:10] == b"\x78\x01" and key != 65532:
                continue
            f.seek(base + offset)
            data = f.read(size)
            f.seek(mirror + offset)
            if data != f.read(size):
                raise ValueError(f"SHIP1 differs at entry {i}")
            if key == 65532:
                bundles["65532"] = smpf.inflate(data)
            else:
                raw[key] = data
        if len(raw) != 3375:
            raise ValueError(f"expected 3375 raw SHIP entries, got {len(raw)}")
        for path in build.PRELOADS:
            pos, size = files[path]
            f.seek(pos)
            bundles[Path(path).name] = smpf.inflate(f.read(size))
    for name, blob in bundles.items():
        if name in tb.MAP_OFFSETS:
            pair = tb.map_buttons(blob, name)
            if raw.setdefault(tb.MAP_BUTTONS, pair) != pair:
                raise ValueError("map buttons differ between preloads")
        seen = []
        for key, start, end in tb.members(blob):
            seen.append(key)
            data = blob[start:end]
            if key in tb.CELF_ONLY and name == "CELFGM.LIX":
                if key in raw:
                    raise ValueError(f"unexpected duplicate {key}")
                raw[key] = data
            if raw[key] != data:
                raise ValueError(f"{name} differs at table {key}")
        expected = {953} if name == "65532" else tb.CELF_ONLY | tb.CELF_SHARED
        if sorted(seen) != sorted(expected):
            raise ValueError(f"{name}: unexpected text members {seen}")
    return raw, bundles


def source(key, field, data, lang):
    value = field.read(data)
    encoding = "cp949" if key in tb.KOREAN else "cp932"
    if key == 106:
        encoding = "raw"  # test pool has pointers splitting double-byte characters
    table = tb.codec(encoding)
    text, used = table.decode(value, length=len(value))
    label = field.label(key)
    if used != len(value) or table.encode(text) != value:
        raise ValueError(f"{label}: codec roundtrip failed")
    note = ""
    if key == 106:
        note = "Misaligned test pool. Preserve raw bytes."
    elif key == 218:
        note = "Korean field-event test with trailing NULs."
    elif value.isascii():
        note = "Original ASCII or placeholder. Preserve verbatim."
    row = dict(id=label, offset=field.offset, jp=text)
    row[lang] = ""
    row.update(box=field.role, status="data" if note else "todo")
    if field.ident is None:
        row["max"] = field.size - 1
    if encoding != "cp932":
        row["encoding"] = encoding
    if note:
        row["notes"] = note
    elif encoding == "cp932" and value.decode(encoding).encode(encoding) != value:
        # Noncanonical CP932 duplicates escape in tbl.py. These are letters, not game controls.
        row["notes"] = "Source reading: " + value.decode(encoding)
    return row


def inventory(key, data, lang, totals):
    rows = []
    covered = bytearray(len(data))
    last = 0
    for field in tb.fields(data, key):
        start, end = field.offset, field.offset + field.size
        if start < last or end > len(data):
            raise ValueError(f"{field.label(key)}: overlap or out of range")
        last = end
        covered[start:end] = b"\1" * field.size
        if field.ident is None:
            totals["slots"] += 1
            if not field.read(data):
                totals["empty"] += 1
                continue
        else:
            totals["messages"] += 1
        row = source(key, field, data, lang)
        totals[row["status"]] += 1
        totals["bytes"] += len(field.read(data))
        rows.append(row)
    # Scan original runs, then recheck any uncovered fragments at field boundaries.
    for run in RUN.finditer(data):
        for gap in GAP.finditer(covered, run.start(), run.end()):
            missed = RUN.search(data, gap.start(), gap.end())
            if missed:
                raise ValueError(f"{key}@{missed.start()}: uncovered text-like bytes {missed[0][:24]!r}")
    if rows:
        totals["pools" if rows[0]["box"] == "message" else "fixed"] += 1
    return rows


def verify_rows(path, rows, lang):
    saved = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(saved, list) or len(rows) != len(saved):
        raise ValueError(f"{path}: wrong row count, expected {len(rows)}")
    values = {}
    for expected, actual in zip(rows, saved):
        label = expected["id"]
        for name in ("id", "offset", "jp", "encoding", "max"):
            if expected.get(name) != actual.get(name):
                raise ValueError(f"{path}: {label} changed {name}")
        if not isinstance(actual.get(lang), str) or not actual.get("box"):
            raise ValueError(f"{label}: missing {lang} or box")
        if (expected["status"] == "data") != (actual.get("status") == "data"):
            raise ValueError(f"{label}: data classification changed")
        values[label] = tb.codec(actual.get("encoding", "cp932")).encode(actual["jp"])
    return values


def run(dump=False, lang="en", folder=SCRIPT):
    if lang in {"id", "offset", "jp", "box", "status", "encoding", "notes", "max"}:
        raise ValueError("language conflicts with source fields")
    raw, bundles = originals()
    totals, tables, paths = Counter(), {}, set()
    if dump:
        folder.mkdir(parents=True, exist_ok=True)
    for key, data in sorted(raw.items()):
        rows = inventory(key, data, lang, totals)
        if not rows:
            continue
        path = folder / f"{key:05}.json"
        paths.add(path)
        if dump and not path.exists():
            with path.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(rows, f, ensure_ascii=False, indent=1)
                f.write("\n")
        values = verify_rows(path, rows, lang)
        tables[key] = tb.rebuild(key, data, values)
        if tables[key] != data:
            raise ValueError(f"table {key} differs after rebuilding")
    extra = set(folder.glob("*.json")) - paths
    if extra:
        raise ValueError(f"unexpected script file: {min(extra)}")
    for name, blob in bundles.items():
        if tb.rebuild_bundle(blob, tables, name) != blob:
            raise ValueError(f"{name} differs after rebuilding")
    print(dict(totals))
    if totals != dict(pools=710, messages=8027, fixed=282, slots=11345, empty=4547,
                      data=940, todo=13885, bytes=715070):
        raise ValueError("source text inventory changed")
    print(f"{len(paths)} tables roundtrip, both SHIP archives, 65532 and both CELF preloads verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("dump", "check"))
    parser.add_argument("--lang", default="en")
    args = parser.parse_args()
    run(args.command == "dump", args.lang)
