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
