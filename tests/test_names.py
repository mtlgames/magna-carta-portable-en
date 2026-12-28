"""Items keep the item list's name wherever the game quotes them: the talisman book, recipes, smith orders."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches  # noqa: E402


def test_item_names():
    rows = batches.index().values()
    items = {}
    for r in rows:
        if r["box"] == "item":
            items.setdefault(r["jp"].strip(), r["en"].strip().lower())
    assert len(items) > 400
    wrong = []
    for r in rows:
        if r["box"] not in ("charm.index", "npc", "order", "smith.prompt"):
            continue
        en = " ".join(r["en"].replace("$n", " ").split()).lower()
        # the longest names only: ゴージャスな服 is also in 超ゴージャスな服
        named = [n for n in items if len(n) >= 4 and n in r["jp"]]
        wrong += [(r["id"], items[n]) for n in named if not any(n != m and n in m for m in named) and items[n] not in en]
    assert not wrong
