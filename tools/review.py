"""Independent reviews of the English by the review agent (docs/decisions.md), several at a time.

    python -X utf8 tools/review.py batches b020+b021+b022 b023+b024 ..   one review per argument, on those batches
        -> work/review/<name>.txt (pairs) and <name>.md (report); corrections go in work/tl/fix_<name>.tsv
    python -X utf8 tools/review.py story 01 02 ..                        one story pass per chapter number (`all`)
        -> work/qa/story/reports/<chapter>.md
    python -X utf8 tools/review.py fixes REPORT.md ..                    its corrections as work/tl/fix_<name>.tsv
        (read them, then `batches.py fix work/tl/fix_<name>.tsv`)

The agent can't open files, so the prompt carries the brief, voices, glossary, plot and text.
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches
from skill import SKILL

ROOT = batches.ROOT
REVIEW, CHAPTERS = ROOT / "work/review", ROOT / "work/qa/story/chapters"
JOBS = 6
ASCII = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "…": "...", "—": "--", "–": "-", "é": "e"})


def run(job):
    brief, text, out, agent = job
    parts = [f"<{p}>\n{(ROOT / p).read_text(encoding='utf-8')}\n</{p}>" for p in
             (brief, "docs/style-reference.md", "glossary.md", "docs/synopsis.md")]
    prompt = ("Follow the brief below. Every input it names is in this message: open no files, run no commands. "
              "`$n` is a line break, `$n$n` a page break; the build wraps lines, so don't report layout. "
              "End each issue with the full corrected English of the entry, ready to paste.\n\n"
              + "\n\n".join(parts) + f"\n\n<text to review>\n{text.read_text(encoding='utf-8')}\n</text to review>\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    done = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/review_agent.py", agent, "--out", str(out)],
                          input=prompt, text=True, encoding="utf-8", capture_output=True, cwd=ROOT)
    print(f"{out.relative_to(ROOT)}: " + ("ok" if not done.returncode else f"FAILED {done.stderr[-300:]}"), flush=True)
    return done.returncode


def corrections(report):
    """({id: English}, [ids without a pasteable correction]) of a report: `- **id** - why` then the English, in
    backticks or after a bold label (**Suggested EN:** ...). The bullet is optional before a bold id."""
    found, missing = {}, []
    for issue in re.split(r"(?m)^\s*(?:[-*]\s+(?=[*`]*\d+[:@]\d+)|(?=\*\*\d+[:@]\d+))", report)[1:]:
        head = issue.split("\n", 1)[0]
        ids = re.findall(r"\d+[:@]\d+", re.split(r"\s[-–—]\s", head, maxsplit=1)[0])
        body = issue.split("\n## ")[0].split("\n### ")[0]
        text = re.findall(r"(?m)^\s*\*\*[^*\n]+:\*\*\s*([^`\n]+?)\s*$", body) or re.findall(r"`([^`]*)`", body)
        if (len(ids) == 1 and text or len(text) == 1) and " " in text[-1].strip():  # one text for several ids: repeats
            found |= dict.fromkeys(ids, " ".join(text[-1].split("\n")).strip().translate(ASCII))
        else:
            missing += ids
    return found, missing


def fixes(paths):
    for path in paths:
        found, missing = corrections(Path(path).read_text(encoding="utf-8"))
        out = batches.TL / f"fix_{Path(path).stem}.tsv"
        out.write_text("".join(f"{i}\t{en}\n" for i, en in found.items()), encoding="utf-8", newline="\n")
        print(f"{out.name}: {len(found)} corrections; by hand: {' '.join(missing) or 'none'}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["batches", "story", "fixes"])
    ap.add_argument("names", nargs="+")
    ap.add_argument("--agent", default="codex")
    args = ap.parse_args()
    if args.kind == "fixes":
        return fixes(args.names)
    jobs = []
    if args.kind == "batches":
        for group in args.names:
            names = group.split("+")
            stem = names[0] if len(names) == 1 else f"{names[0]}-{names[-1][1:]}"
            batches.pairs(names, REVIEW / f"{stem}.txt")
            jobs.append(("docs/reviewer-brief.md", REVIEW / f"{stem}.txt", REVIEW / f"{stem}.md", args.agent))
    else:
        for path in sorted(CHAPTERS.glob("*.txt")):
            if "all" in args.names or path.stem[:2] in args.names:
                jobs.append(("docs/story-reviewer-brief.md", path, ROOT / f"work/qa/story/reports/{path.stem}.md", args.agent))
    with ThreadPoolExecutor(JOBS) as pool:
        return max(pool.map(run, jobs), default=1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
