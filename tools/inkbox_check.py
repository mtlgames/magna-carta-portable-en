"""Verify choice boxes and centred menu boxes pass inkbox.py (Phase 8 done-when).

    python -X utf8 tools/inkbox_check.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# (screenshot, [x,y,w,h interior rects], ink RGB, diff, tol)
CHECKS = [
    ("work/qa/tour/windows/prompt.png",
     ["18,104,444,24", "176,148,125,11", "176,165,125,11"], "255,255,255", "25", "3"),
    ("work/qa/tour/windows/flight_confirm.png",
     ["155,109,170,12", "196,148,85,11", "176,165,125,11"], "255,255,255", "20", "3"),
    ("work/qa/tour/windows/choices.png",
     ["145,114,190,12", "145,138,190,12"], "255,255,255", "30", "3"),
    ("work/qa/en_states/camp_info.png",
     ["54,88,156,16", "54,118,156,16", "54,148,156,16", "54,178,156,16"], "255,255,255", "25", "3"),
    ("work/qa/en_states/camp_config.png",
     ["42,88,125,12", "42,112,125,12", "42,136,125,12"], "255,255,255", "25", "3"),
    ("work/qa/tour/dojo_battle/combat/final.png",
     ["47,163,125,12", "47,185,125,12", "47,207,125,12"], "255,255,255", "30", "3"),
]


def main():
    bad = 0
    for rel, rects, ink, diff, tol in CHECKS:
        path = ROOT / rel
        if not path.exists():
            print(f"MISSING {rel}")
            bad += 1
            continue
        r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "inkbox.py",
                            str(path), *rects, "--ink", ink, "--diff", diff, "--tol", tol],
                           cwd=ROOT, capture_output=True, text=True)
        status = "PASS" if r.returncode == 0 else "FAIL"
        print(f"{status} {rel}")
        if r.returncode:
            bad += 1
            print((r.stdout + r.stderr).strip())
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
