"""Leftover-Japanese scan of the built ISO (Phase 9 release gate).

    python -X utf8 tools/jp_check.py [build/magna-carta-portable_en.iso]

Checks every text-bearing part of the built UMD:
  1. Decrypted PSP_GAME/SYSDIR/EBOOT.BIN via the skill's jp_left.py --sjis (+ UTF-8 kana scan).
  2. Inflated CELFGM.LIX, CELFID.LIX, and SHIP entry 65532 via jp_left.py --sjis.
  3. All 992 text tables read back from SHIP.PPS, SHIP1.PPS, 65532, CELFGM.LIX and CELFID.LIX:
     0 Japanese characters anywhere, and only the known Korean test string (218:0, status=data) in data rows.
  4. PSP_GAME/PARAM.SFO TITLE has no Japanese.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
import eboot  # noqa: E402
import extract  # noqa: E402
import iso9660  # noqa: E402
import pyeboot  # noqa: E402
import smpf  # noqa: E402
import textbank as tb  # noqa: E402
from skill import SCRIPTS  # noqa: E402

JP_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")
KR_RE = re.compile(r"[\uac00-\ud7af]")
UTF8_KANA = re.compile(rb"(?:\xe3[\x81-\x83][\x80-\xbf]){2,}")
KNOWN_DATA_KR = {"218:0"}


def run_jp_left(path, label):
    cmd = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "jp_left.py"), str(path), "--sjis", "--limit", "30"]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        return f"{label}: jp_left.py --sjis exit {r.returncode}:\n{r.stdout.strip()}"
    return None


def check_iso(iso_path):
    iso_path = Path(iso_path)
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        with iso_path.open("rb") as f:
            files = {p: (lba * 2048, sz) for p, lba, sz, _ in iso9660.listing(f)}

            def read_file(p):
                off, sz = files[p]
                f.seek(off)
                return f.read(sz)

            # 1. Decrypted EBOOT.BIN
            eb = read_file(build.EBOOT)
            if eb[:4] != b"~PSP":
                problems.append(f"{build.EBOOT}: not signed (~PSP header missing)")
            elf = eboot._run(pyeboot.decrypt, eb)
            elf_path = Path(tmp, "EBOOT.ELF")
            elf_path.write_bytes(elf)
            if err := run_jp_left(elf_path, "EBOOT.ELF"):
                problems.append(err)
            if m := UTF8_KANA.search(elf):
                problems.append(f"EBOOT.ELF: UTF-8 kana run at 0x{m.start():X}: {m.group(0).decode('utf-8', 'replace')}")

            # 2. Inflated preloads
            for p in build.PRELOADS:
                blob = smpf.inflate(read_file(p))
                out = Path(tmp, Path(p).name + ".bin")
                out.write_bytes(blob)
                if err := run_jp_left(out, Path(p).name):
                    problems.append(err)

            # 4. PARAM.SFO
            sfo_bytes = read_file(build.PARAM)
            if m := UTF8_KANA.search(sfo_bytes):
                problems.append(f"PARAM.SFO: UTF-8 kana run: {m.group(0).decode('utf-8', 'replace')}")

        # 3. All 992 text tables + SHIP key 65532 (also verifies SHIP == SHIP1 and preload copies)
        raw, bundles = extract.read_tables(iso_path)
        b65532 = Path(tmp, "ship_65532.bin")
        b65532.write_bytes(bundles["65532"])
        if err := run_jp_left(b65532, "SHIP[65532]"):
            problems.append(err)

    data_ids = set()
    for p in sorted(extract.SCRIPT.glob("*.json")):
        for row in json.loads(p.read_text(encoding="utf-8")):
            if row["status"] == "data":
                data_ids.add(row["id"])

    table_hits = []
    for key, data in sorted(raw.items()):
        enc = "cp949" if key in tb.KOREAN else ("raw" if key == 106 else "cp932")
        if enc == "raw":
            continue
        for field in tb.fields(data, key):
            val = field.read(data)
            if not val:
                continue
            label = field.label(key)
            try:
                text = val.decode(enc)
            except UnicodeDecodeError:
                text = tb.codec(enc).decode(val, length=len(val))[0]
            if JP_RE.search(text):
                table_hits.append(f"{label}: JP {text[:50]!r}")
            elif KR_RE.search(text) and label not in KNOWN_DATA_KR:
                table_hits.append(f"{label}: KR {text[:50]!r}")
            elif label in KNOWN_DATA_KR and label not in data_ids:
                table_hits.append(f"{label}: expected status=data")
    if table_hits:
        problems.append(f"{len(table_hits)} leftover JP/KR rows in built tables, first: {table_hits[:5]}")

    if problems:
        for p in problems:
            print("FAIL", p)
        return 1
    print(f"ok: 0 Japanese runs in EBOOT.ELF, CELFGM/CELFID, SHIP[65532], PARAM.SFO, and all {len(raw)} built tables")
    return 0


if __name__ == "__main__":
    iso = sys.argv[1] if len(sys.argv) > 1 else str(build.OUTPUT)
    sys.exit(check_iso(iso))
