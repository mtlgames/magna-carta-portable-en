"""Release integrity & debug-off gate for tools/release.py.

    python -X utf8 tools/release_verify.py

Verifies:
  1. EBOOT.BIN in the built ISO is signed (~PSP) and differs from the original EBOOT ONLY at the
     7 line-break limit instructions (tools/eboot.py) — proving no debug tool or cheat code is compiled in.
  2. tools/isocheck.py passes (only intended files and SHIP entries changed; SHIP == SHIP1).
  3. tools/graphics.py check passes (every surveyed texture, disc image, crawl and movie matches its table).
  4. tools/inkbox_check.py passes (centred/choice boxes).
  5. tools/review.py gate passes (every story chapter and batch review matches today's script/).
"""
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
import eboot  # noqa: E402
import iso9660  # noqa: E402
import pyeboot  # noqa: E402


def check_eboot_no_debug():
    with build.ISO.open("rb") as fa, build.OUTPUT.open("rb") as fb:
        ma = {p: (lba * 2048, sz) for p, lba, sz, _ in iso9660.listing(fa)}
        mb = {p: (lba * 2048, sz) for p, lba, sz, _ in iso9660.listing(fb)}
        fa.seek(ma[build.EBOOT][0])
        orig_eb = fa.read(ma[build.EBOOT][1])
        fb.seek(mb[build.EBOOT][0])
        built_eb = fb.read(mb[build.EBOOT][1])
    if built_eb[:4] != b"~PSP":
        return "built EBOOT.BIN is not signed (~PSP)"
    orig_elf = eboot._run(pyeboot.decrypt, orig_eb)
    built_elf = eboot._run(pyeboot.decrypt, built_eb)
    if len(orig_elf) != len(built_elf):
        return f"EBOOT ELF size changed ({len(orig_elf)} -> {len(built_elf)})"
    allowed = {eboot.SEGMENT + at + k for at in eboot.LINE_BREAKS for k in range(4)}
    extra = [i for i, (a, b) in enumerate(zip(orig_elf, built_elf)) if a != b and i not in allowed]
    if extra:
        return f"unexpected EBOOT ELF edits outside LINE_BREAKS ({len(extra)} bytes, first at 0x{extra[0]:X})"
    for at in eboot.LINE_BREAKS:
        got = struct.unpack_from("<I", built_elf, eboot.SEGMENT + at)[0]
        if got != eboot.NEW:
            return f"EBOOT patch missing at 0x{at:X}: got 0x{got:08X}, wanted 0x{eboot.NEW:08X}"
    print("PASS eboot debug-off (signed ~PSP, only 7 line-break instructions changed)", flush=True)
    return None


def main():
    if err := check_eboot_no_debug():
        sys.exit(f"FAIL eboot: {err}")
    for label, cmd in [
        ("disc writes", PY + ["tools/isocheck.py"]),
        ("graphics", PY + ["tools/graphics.py", "check"]),
        ("inkbox", PY + ["tools/inkbox_check.py"]),
        ("review gate", PY + ["tools/review.py", "gate"]),
    ]:
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode:
            sys.exit(f"FAIL {label}: exit {r.returncode}")
        print(f"PASS {label}", flush=True)
    print("ok: release integrity and debug-off checks passed")


if __name__ == "__main__":
    main()
