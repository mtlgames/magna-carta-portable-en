"""Independent reviews of the English by the review agent (docs/decisions.md), several at a time.

    python -X utf8 tools/review.py batches b020+b021+b022 b023+b024 ..   one review per argument, on those batches
        -> work/review/<name>.txt (pairs) and <name>.md (report); corrections go in work/tl/fix_<name>.tsv
    python -X utf8 tools/review.py story 01 02 ..                        one story pass per chapter number (`all`)
        -> work/qa/story/reports/<chapter>.md, and the text it read in work/qa/story/read/<chapter>.txt
    python -X utf8 tools/review.py recheck [01 02 ..]                    chapters edited after their last review (default:
        all of them): same report and reviewer, asked about the old findings and the changed entries. A finding that was
        not applied needs its reason in docs/story-declined.tsv (id<TAB>reason), which the reviewer sees and may reject.
    python -X utf8 tools/review.py fixes REPORT.md ..                    its corrections as work/tl/fix_<name>.tsv
        (read them, then `batches.py fix work/tl/fix_<name>.tsv`; a `#unit` line names pieces of one message, which go
        in together or not at all)
    python -X utf8 tools/review.py settle [01 ..]                        batch findings the script does not hold word for
        word: does today's text settle them? One not applied needs its reason in docs/batch-declined.tsv (id<TAB>reason)
        -> work/review/settled/reports/NN.md
    python -X utf8 tools/review.py verdicts                              reports -> manifest, verdicts, docs/polish.md
    python -X utf8 tools/review.py gate                                  exit 1 unless every chapter's last review read
        today's text and left nothing open, and every batch finding is applied or settled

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
SETTLED = REVIEW / "settled/reports"
DECLINED, POLISH = ROOT / "docs/story-declined.tsv", ROOT / "docs/polish.md"
BATCH_DECLINED = ROOT / "docs/batch-declined.tsv"
JOBS = 6
CHUNK = 60  # batch findings per settle review
SETTLE = """
This is a follow-up on earlier reviews of these UI, item and dialogue lines. Each entry shows the Japanese, the English
now, the English the finding was about, the reason if a finding was declined, and the finding itself. The English now
is not the proposed correction word for word. Judge one thing: does the English now settle the finding (by an equally
good wording, or because the reason given holds)? Later story-order reviews changed many lines with more context than
the first reviewer had, so different wording is fine. Entries whose finding says "together with" are pieces the game
joins into one message, with no blanks added: read them joined. Don't open new matters of taste.
Answer with `### Issues`, `#### Critical`, `#### Important`, `#### Minor` (one line per issue, starting with its id;
"None." where empty), then `### Assessment` with `ok` on the next line when no Critical or Important issue is left,
else `issue`."""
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
    base = out.parent.parent if out.parent in (REPORTS, SETTLED) else None  # these keep the text each review read
    if base and out.exists():
        (base / "archive").mkdir(exist_ok=True)
        out.replace(base / "archive" / f"{out.stem}-{time.strftime('%Y%m%d-%H%M%S')}.md")
    done = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/review_agent.py", agent, "--out", str(out)],
                          input=prompt, text=True, encoding="utf-8", capture_output=True, cwd=ROOT)
    if base and not done.returncode:
        (base / "read").mkdir(exist_ok=True)
        (base / "read" / text.name).write_text(shown, encoding="utf-8", newline="\n")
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
        text = re.findall(r"(?m)^\s*\*\*[^*\n]+:\*\*\s*([^`\n]+?)\s*$", body)
        alone = [] if text else [s for s in re.findall(r"(?m)^[ \t]*(?:[-*][ \t]+)?`([^`\n]+)`[ \t]*$", body)
                                 if not re.fullmatch(ID, s)]  # on a line of its own: a correction, even one word long
        text = text or alone or re.findall(r"`([^`]*)`", body)
        if not text and len(cells := re.split(DASH, head)) > 3:
            text = [cells[-1].strip().strip('"')]
        # one text for several ids: repeats. The blanks inside backticks are part of the text: the game joins pieces.
        if (len(ids) == 1 and text or len(text) == 1) and (len(alone) == 1 or " " in text[-1].strip()):
            found |= dict.fromkeys(ids, text[-1].replace("\n", " ").translate(ASCII))
        else:
            missing += ids
    return found, missing


def issues(report):
    """{id: the whole text of its issue}"""
    out = {}
    for issue in re.split(rf"(?m)^\s*(?:[-*]\s+)?(?=[*`]*{ID})", report)[1:]:
        body = re.split(r"\n#{2,4} ", issue)[0].strip()
        out |= dict.fromkeys(re.findall(ID, re.split(DASH, body.split("\n", 1)[0], maxsplit=1)[0]), body)
    return out


def units(report):
    """Sets of ids whose corrections only work together ("Rewrite together with 1255@3392"): pieces of one message."""
    out = []
    for i, body in issues(report).items():
        linked = re.findall(rf"(?i)together with\W*({ID}(?:(?:\W|and)+{ID})*)", body)
        unit = {i, *re.findall(ID, " ".join(linked))}
        if len(unit) > 1:
            for other in [u for u in out if u & unit]:
                out.remove(other)
                unit |= other
            out.append(unit)
    return out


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
        report = Path(path).read_text(encoding="utf-8")
        found, missing = corrections(report)
        linked = units(report)
        for unit in linked:  # half a message must not go in alone
            if not unit <= found.keys():
                missing += sorted(i for i in unit if found.pop(i, None) is not None)
        out = batches.TL / f"fix_{Path(path).stem}.tsv"
        out.write_text("".join(f"{i}\t{en}\n" for i, en in found.items())
                       + "".join("\t".join(["#unit", *sorted(u)]) + "\n" for u in linked if u <= found.keys()),
                       encoding="utf-8", newline="\n")
        print(f"{out.name}: {len(found)} corrections; by hand: {' '.join(missing) or 'none'}")
    return 0


def unsettled():
    """(findings of the batch reports that today's script does not hold word for word, ids nobody dealt with). A
    finding is dealt with when the text is no longer what the reviewer read, or docs/batch-declined.tsv says why not."""
    script = batches.index()
    declined = dict(r[:2] for r in batches.read_tsv(BATCH_DECLINED)) if BATCH_DECLINED.exists() else {}
    shown, ignored = [], []
    for path in sorted(REVIEW.glob("*.md")):
        report = path.read_text(encoding="utf-8")
        found, _ = corrections(report)
        body, kind = issues(report), {i: k for k, ids in findings(report).items() for i in ids}
        pairs = path.with_suffix(".txt").read_text(encoding="utf-8")
        read = dict(re.findall(rf"(?m)^>> ({ID}) \| .*\n   (.*)$", pairs))
        for i, severity in kind.items():
            now = script[i]["en"] if i in script else None
            if now is None or i in found and now.replace("$n", " ") == found[i].replace("$n", " "):
                continue
            if now == read.get(i) and i not in declined:
                ignored.append(i)
            shown.append(f">> {i} | {script[i]['jp']}\n   now: {now}\n   was: {read.get(i, '?')}\n"
                         f"   reason: {declined.get(i, '-')}\n   {severity} finding: {body[i]}\n")
    return shown, ignored


def settled_texts():
    shown, ignored = unsettled()
    return {f"{n // CHUNK + 1:02}.txt": "\n".join(shown[n:n + CHUNK]) for n in range(0, len(shown), CHUNK)}, ignored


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
    texts, ignored = settled_texts()
    bad += [f"{i}: batch finding neither applied nor in docs/batch-declined.tsv" for i in ignored]
    for name, text in texts.items():
        read, report = SETTLED.parent / "read" / name, SETTLED / name.replace(".txt", ".md")
        if not (read.exists() and report.exists()) or read.read_text(encoding="utf-8") != text:
            bad.append(f"batch findings {name}: changed since their last review (review.py settle)")
        elif why := open_findings(report.read_text(encoding="utf-8")):
            bad.append(f"batch findings {name}: {why}")
    print("\n".join(bad) or f"{total} chapters: the last review read today's text and left nothing open; "
          "every batch finding is applied or settled")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["batches", "story", "recheck", "fixes", "settle", "verdicts", "gate"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--agent", default="codex")
    args = ap.parse_args()
    if args.kind in ("verdicts", "gate"):
        return verdicts() if args.kind == "verdicts" else gate()
    if not args.names and args.kind not in ("recheck", "settle"):
        ap.error("names needed")
    if args.kind == "fixes":
        return fixes(args.names)
    jobs = []
    if args.kind == "settle":
        texts, ignored = settled_texts()
        if ignored:
            sys.exit(f"apply these findings, or give a reason in docs/batch-declined.tsv: {' '.join(ignored)}")
        for name, text in texts.items():
            path, read = SETTLED.parent / name, SETTLED.parent / "read" / name
            if not read.exists() or read.read_text(encoding="utf-8") != text or args.names and name[:2] in args.names:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8", newline="\n")
                jobs.append(("docs/reviewer-brief.md", path, SETTLED / f"{path.stem}.md", args.agent, SETTLE))
    elif args.kind == "batches":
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
