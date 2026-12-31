"""check.py: the repo's one-command check (the pre-commit hook runs it). Runs its steps side by side, prints each
step's result, exits 1 if any step fails.

    python -X utf8 tools/check.py
    python -X utf8 tools/check.py translated    # phase 6: every row English, story pass done, graphics redrawn
                                                # (needs work/, so a clone or the hook can't run it)
    python -X utf8 tools/check.py insert        # phase 7: build both ISOs, check writes, boxes, lint, tests, boot
    python -X utf8 tools/check.py qa            # phase 8: smoke, visual QA gate, inkbox, text coverage, graphics, lint"""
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


def insert():
    """Phase 7: both ISOs built (first, one at a time), then everything that reads them."""
    yield "build", PY + ["tools/build.py"]
    yield "marker build", PY + ["tools/build.py", "--marker"]


def inserted():
    yield from steps()
    yield "disc writes", PY + ["tools/isocheck.py"]
    yield "graphics", PY + ["tools/graphics.py", "check"]
    yield "box widths", PY + ["tools/marker.py", "check"]
    yield "polish", PY + ["-c", "import sys; sys.exit(any(s.startswith('- [ ]') for s in open('docs/polish.md', encoding='utf-8')))"]
    yield "boot", PY + ["tools/skill.py", "emu.py", "build/magna-carta-portable_en.iso", "--out", "work/qa/smoke",
                        "--route", "tools/routes/boot.txt", "--smoke", "--timeout", "3600"]


def qa():
    yield from inserted()
    yield "inkbox", PY + ["tools/inkbox_check.py"]
    yield "text coverage", PY + ["tools/skill.py", "textcover.py", "work/qa/cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv"]
    yield "visual QA", PY + ["tools/skill.py", "qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md"]


def run(step):
    name, cmd = step
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return name, p.returncode, (p.stdout + p.stderr).strip()


if __name__ == "__main__":
    bad = 0
    modes = {(): steps, ("translated",): translated, ("insert",): inserted, ("qa",): qa}
    mode = modes.get(tuple(sys.argv[1:])) or sys.exit(__doc__)
    if mode is inserted:
        for step in insert():
            name, code, out = run(step)
            if code:
                sys.exit(f"FAIL {name}\n{out}")
    with ThreadPoolExecutor(4) as pool:
        for name, code, out in pool.map(run, mode()):
            print(f"{'PASS' if code == 0 else 'FAIL'} {name}")
            if code:
                bad += 1
                print(out)
    sys.exit(1 if bad else 0)
