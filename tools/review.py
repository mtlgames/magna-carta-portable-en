"""Independent reviews of the English by the review agent (docs/decisions.md), several at a time.

    python -X utf8 tools/review.py batches b020+b021+b022 b023+b024 ..   one review per argument, on those batches
        -> work/review/<name>.txt (pairs) and <name>.md (report); corrections go in work/tl/fix_<name>.tsv
    python -X utf8 tools/review.py story 01 02 ..                        one story pass per chapter number (`all`)
        -> work/qa/story/reports/<chapter>.md, and the text it read in work/qa/story/read/<chapter>.txt
    python -X utf8 tools/review.py recheck [01 02 ..]                    chapters edited after their last review (default:
        all of them): same report and reviewer, asked about the old findings and the changed entries. A finding that was
        not applied needs its reason in docs/story-declined.tsv (id<TAB>reason), which the reviewer sees and may reject.
    python -X utf8 tools/review.py fixes REPORT.md ..                    its corrections as work/tl/fix_<name>.tsv
        (read them, then `batches.py fix work/tl/fix_<name>.tsv`)
    python -X utf8 tools/review.py verdicts                              reports -> manifest, verdicts, docs/polish.md
    python -X utf8 tools/review.py gate                                  exit 1 unless every chapter's last review read
                                                                         today's text and left nothing open

The agent can't open files, so the prompt carries the brief, voices, glossary, plot and text.
"""
import argparse
import contextlib
import io
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches
from skill import SKILL

ROOT = batches.ROOT
REVIEW, STORY = ROOT / "work/review", ROOT / "work/qa/story"
CHAPTERS, REPORTS, READ = STORY / "chapters", STORY / "reports", STORY / "read"
DECLINED, POLISH = ROOT / "docs/story-declined.tsv", ROOT / "docs/polish.md"
JOBS = 6
ASCII = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "…": "...", "—": "--", "–": "-", "é": "e"})
ID = r"\d+[:@]\d+"
DASH = r"\s[-–—]\s"


def run(job):
    brief, text, out, agent, extra = job
    parts = [f"<{p}>\n{(ROOT / p).read_text(encoding='utf-8')}\n</{p}>" for p in
             (brief, "docs/style-reference.md", "glossary.md", "docs/synopsis.md")]
    shown = text.read_text(encoding="utf-8")
    prompt = ("Follow the brief below. Every input it names is in this message: open no files, run no commands. "
              "`$n` is a line break, `$n$n` a page break; the build wraps lines, so don't report layout. "
              "End each issue with the full corrected English of the entry, ready to paste.\n\n"
              + "\n\n".join(parts) + f"\n\n<text to review>\n{shown}\n</text to review>\n{extra}")
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.parent == REPORTS and out.exists():
        (STORY / "archive").mkdir(exist_ok=True)
        out.replace(STORY / "archive" / f"{out.stem}-{time.strftime('%Y%m%d-%H%M%S')}.md")
    done = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/review_agent.py", agent, "--out", str(out)],
                          input=prompt, text=True, encoding="utf-8", capture_output=True, cwd=ROOT)
    if out.parent == REPORTS and not done.returncode:
        READ.mkdir(exist_ok=True)
        (READ / text.name).write_text(shown, encoding="utf-8", newline="\n")
    print(f"{out.relative_to(ROOT)}: " + ("ok" if not done.returncode else f"FAILED {done.stderr[-300:]}"), flush=True)
    return done.returncode


def corrections(report):
    """({id: English}, [ids without a pasteable correction]) of a report: `- **id** - why` then the English, in
    backticks, after a bold label (**Suggested EN:** ...) or last on the line (`id - gist - why - English`).
    Bullet and bold are optional: an issue is any line that starts with an id."""
    found, missing = {}, []
    for issue in re.split(rf"(?m)^\s*(?:[-*]\s+)?(?=[*`]*{ID})", report)[1:]:
        head = issue.split("\n", 1)[0]
        ids = re.findall(ID, re.split(DASH, head, maxsplit=1)[0])
        body = re.split(r"\n#{2,4} ", issue)[0]
        text = re.findall(r"(?m)^\s*\*\*[^*\n]+:\*\*\s*([^`\n]+?)\s*$", body) or re.findall(r"`([^`]*)`", body)
        if not text and len(cells := re.split(DASH, head)) > 3:
            text = [cells[-1].strip().strip('"')]
        if (len(ids) == 1 and text or len(text) == 1) and " " in text[-1].strip():  # one text for several ids: repeats
            found |= dict.fromkeys(ids, " ".join(text[-1].split("\n")).strip().translate(ASCII))
        else:
            missing += ids
    return found, missing


def findings(report):
    """{"critical": [ids], "important": [ids], "minor": [ids]} of a report."""
    out = {"critical": [], "important": [], "minor": []}
    for part in re.split(r"(?m)^#{2,4}\s*(?=\w)", report)[1:]:
        if (name := re.match(r"\w+", part)[0].lower()) in out:
            found, missing = corrections(part)
            out[name] += [*found, *missing]
    return out


def open_findings(report):
    """Why a story report does not pass, or None. An `issue` whose findings nobody can parse must not pass silently."""
    said = re.search(r"(?mi)^#{2,4}\s*Assessment\s+[*`]*(ok|issue)\b", report)
    got = findings(report)
    if not said:
        return "no ok/issue assessment"
    if hard := got["critical"] + got["important"]:
        return f"open findings: {' '.join(hard)}"
    if said[1].lower() == "issue":
        return "assessed as issue, but no Critical or Important finding could be read from it"
    return None


def fixes(paths):
    for path in paths:
        found, missing = corrections(Path(path).read_text(encoding="utf-8"))
        out = batches.TL / f"fix_{Path(path).stem}.tsv"
        out.write_text("".join(f"{i}\t{en}\n" for i, en in found.items()), encoding="utf-8", newline="\n")
        print(f"{out.name}: {len(found)} corrections; by hand: {' '.join(missing) or 'none'}")
    return 0


def rows(text):
    """{id: (speaker, English)} of a chapter file."""
    return {i: (who, en.strip()) for i, who, en in re.findall(rf"(?m)^>> ({ID}) \| (.*?) \| .*\n(.*)$", text)}


def regenerate(out=CHAPTERS):
    with contextlib.redirect_stdout(io.StringIO()) as said:
        if batches.chapters(ROOT / "docs/synopsis.md", out):
            sys.exit(said.getvalue())


def recheck_note(name):
    """What the reviewer needs besides the chapter: its last report, what changed since, and what was declined."""
    old, new = (rows((d / f"{name}.txt").read_text(encoding="utf-8")) for d in (READ, CHAPTERS))
    report = (REPORTS / f"{name}.md").read_text(encoding="utf-8")
    changed = "".join(f"{i} | {new[i][0]} | was: {' | '.join(old[i]) if i in old else '(not in this chapter)'}\n"
                      f"   now: {new[i][1]}\n" for i in new if new[i] != old.get(i))
    ids = {i for found in findings(report).values() for i in found}
    declined = "".join("\t".join(r) + "\n" for r in batches.read_tsv(DECLINED) if r[0] in ids) if DECLINED.exists() else ""
    return ("\nThis is a second look at a chapter that was reviewed before and edited since. Judge two things: is every "
            "finding of the last report settled (by its own correction or by an equally good one, or declined below for a "
            "reason that holds), and does every changed entry read right in its place. Report what is still wrong with "
            "those entries, and any Critical problem you meet elsewhere; don't open new matters of taste. Write each "
            "issue on one line, starting with its id. Assess `ok` when no Critical or Important issue is left.\n\n"
            f"<last report>\n{report}\n</last report>\n\n<changed entries>\n{changed}</changed entries>\n\n"
            f"<declined findings>\n{declined or 'none'}\n</declined findings>\n")


def verdicts():
    """Record each report that read today's text: the skill's manifest and verdict files, Minors to docs/polish.md."""
    gate_ = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/qa_gate.py"]
    subprocess.run([*gate_, "init", "work/qa/story/manifest.tsv", "work/qa/story/chapters", "--glob", "*.txt"], cwd=ROOT, check=True)
    for path in sorted(CHAPTERS.glob("*.txt")):
        report = REPORTS / f"{path.stem}.md"
        if report.exists() and stale(path) is None:
            subprocess.run([*gate_, "verdict", str(report), f"work/qa/story/verdicts/{path.stem}.tsv", "--polish", str(POLISH)],
                           cwd=ROOT, check=True)
    return gate()


def stale(chapter):
    read = READ / chapter.name
    if not read.exists() or read.read_bytes() != chapter.read_bytes():
        return "changed since its last review (review.py recheck)"
    return None


def gate():
    """The saved verdicts only show that a chapter file kept its hash. This reads the reports, and compares the text
    each review read with the chapter as the script gives it now."""
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        regenerate(Path(tmp))
        for now in sorted(Path(tmp).glob("*.txt")):
            report = REPORTS / now.name.replace(".txt", ".md")
            if not report.exists():
                why = "never reviewed"
            else:
                why = stale(now) or open_findings(report.read_text(encoding="utf-8"))
            if why:
                bad.append(f"{now.stem}: {why}")
        total = len(list(Path(tmp).glob("*.txt")))
    print("\n".join(bad) or f"{total} chapters: the last review read today's text and left nothing open")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["batches", "story", "recheck", "fixes", "verdicts", "gate"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--agent", default="codex")
    args = ap.parse_args()
    if args.kind in ("verdicts", "gate"):
        return verdicts() if args.kind == "verdicts" else gate()
    if not args.names and args.kind != "recheck":
        ap.error("names needed")
    if args.kind == "fixes":
        return fixes(args.names)
    jobs = []
    if args.kind == "batches":
        for group in args.names:
            names = group.split("+")
            stem = names[0] if len(names) == 1 else f"{names[0]}-{names[-1][1:]}"
            batches.pairs(names, REVIEW / f"{stem}.txt")
            jobs.append(("docs/reviewer-brief.md", REVIEW / f"{stem}.txt", REVIEW / f"{stem}.md", args.agent, ""))
    else:
        regenerate()
        again = args.kind == "recheck"
        for path in sorted(CHAPTERS.glob("*.txt")):
            if (path.stem[:2] in args.names or "all" in args.names or again and not args.names) and not (again and not stale(path)):
                note = recheck_note(path.stem) if again else ""
                jobs.append(("docs/story-reviewer-brief.md", path, REPORTS / f"{path.stem}.md", args.agent, note))
    if not jobs:
        print("nothing to review")
        return 0
    with ThreadPoolExecutor(JOBS) as pool:
        return max(pool.map(run, jobs))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
