"""check.py: the repo's one-command check (the pre-commit hook runs it). Runs its steps side by side, prints each
step's result, exits 1 if any step fails.

    python -X utf8 tools/check.py
    python -X utf8 tools/check.py translated    # phase 6: every row English, story pass done, graphics redrawn
                                                # (needs work/, so a clone or the hook can't run it)"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]


def steps():
    # The extraction gate verifies rom.sha1 first.
    yield "script", PY + ["tools/extract.py", "check"]
    yield "English", PY + ["tools/batches.py", "lint"]
    for test in sorted((ROOT / "tests").glob("test_*.py")):
        yield test.name, PY + ["-m", "pytest", "-q", "-p", "no:cacheprovider", str(test)]


def translated():
    yield "English", PY + ["tools/batches.py", "lint"]
    yield "story pass", PY + ["tools/skill.py", "qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"]
    yield "story reports", PY + ["tools/review.py", "gate"]
    yield "graphics", PY + ["tools/graphics.py", "check"]


def run(step):
    name, cmd = step
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return name, p.returncode, (p.stdout + p.stderr).strip()


if __name__ == "__main__":
    bad = 0
    if sys.argv[1:] not in ([], ["translated"]):
        sys.exit(__doc__)
    with ThreadPoolExecutor(4) as pool:
        for name, code, out in pool.map(run, translated() if sys.argv[1:] else steps()):
            print(f"{'PASS' if code == 0 else 'FAIL'} {name}")
            if code:
                bad += 1
                print(out)
    sys.exit(1 if bad else 0)
