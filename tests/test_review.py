import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import review  # noqa: E402

REPORT = """### Issues
#### Important
- **1960:7** - 「理解」 means "understands". The `old` line was wrong.
  `Listen well, Mano.$n$nIt’s how the world works…`

- `3583@6412` - too formal.
  `It ain't got a damn thing to do with us.`
- 13489:0, 13489:1 - both drift.

**5682:18** - no bullet.

`It's all thanks to the Fragment.`
- **8127@40460** - labelled, asks `why`.
  **Suggested EN:** Are you getting along all right?
- **5066:2, 14905:2** - the same line twice.
  `He's still chasing skirts.`
#### Minor
- **12:3** - no suggestion here.
### Assessment
Needs fixes - see `above text`.
"""


def test_corrections():
    found, missing = review.corrections(REPORT)
    assert found == {"1960:7": "Listen well, Mano.$n$nIt's how the world works...",
                     "3583@6412": "It ain't got a damn thing to do with us.",
                     "5682:18": "It's all thanks to the Fragment.",
                     "8127@40460": "Are you getting along all right?",
                     "5066:2": "He's still chasing skirts.", "14905:2": "He's still chasing skirts."}
    assert missing == ["13489:0", "13489:1", "12:3"]


BARE = """### Issues

#### Critical

None.

#### Important

9968:4 - Azel begs for a signal. - "Please be absolutely sure" sounds procedural. - Please promise me you'll send it.$n$nWe'll come running.

#### Minor

7542:1 - They must climb. - An old-fashioned turn of phrase. - No choice. We'll have to take the stairs.

### Assessment

**issue** - One line falls flat.
"""


def test_bare_ids_and_one_line_findings():
    found, missing = review.corrections(BARE)
    assert found == {"9968:4": "Please promise me you'll send it.$n$nWe'll come running.",
                     "7542:1": "No choice. We'll have to take the stairs."}
    assert missing == []
    assert review.findings(BARE) == {"critical": [], "important": ["9968:4"], "minor": ["7542:1"]}


def test_a_report_passes_only_with_nothing_open():
    assert "9968:4" in review.open_findings(BARE)
    unreadable = "#### Important\nThe third line falls flat.\n### Assessment\nissue - see above\n"
    assert "no Critical or Important finding could be read" in review.open_findings(unreadable)
    assert review.open_findings("#### Important\nNone.\n") == "no ok/issue assessment"
    assert review.open_findings("#### Important\nNone.\n#### Minor\n1:2 - x\n### Assessment\n`ok` - fine\n") is None


def test_chapter_rows():
    assert review.rows(">> 8270:1 | Calintz | ん？　どんな事だ？\n   Hm? What is it?\n## END - 1 entries\n") == {
        "8270:1": ("Calintz", "Hm? What is it?")}


def test_doubtful_positions_keep_their_speaker():
    assert review.batches.speakers("0,2-3,5? Calintz; 1 ?Haren; 4? ?Chris") == {
        0: "Calintz", 1: "?Haren", 2: "Calintz", 3: "Calintz", 4: "?Chris", 5: "?Calintz"}


def test_hunch_is_not_chi():
    entry = {"jp": "うわ～ん、ただのカンよカン。", "box": "message", "max": 0}
    terms = [(["カン"], ["Chi"], [])]
    assert review.batches.problems(entry, "It was just a hunch, hon!", terms) == []
    for chi in ("カンの嵐が…", "ただのカンよカン。カンの嵐が…"):
        assert review.batches.problems(entry | {"jp": chi}, "The storm...", terms) == ["glossary: カン -> Chi"]
