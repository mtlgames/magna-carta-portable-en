"""Messages the game joins from pieces with UnrealScript's `$`, which adds no blank (docs/re/text.md, "Joined messages")."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def text(key):
    table = json.loads((ROOT / f"script/{int(key.split('@')[0]):05}.json").read_text(encoding="utf-8"))
    return next(e["en"] for e in table if e["id"] == key)


@pytest.mark.parametrize("pieces, message", [
    (["1255@3132", 100, "1255@3392"], "You lost 100 Sid."),
    (["Calintz", "1255@5732", "Fuget", "1255@7292"], 'Calintz learned a style: "Fuget"!'),
    (["Calintz", "1249@5992", "Fuget", "1249@6252"], "Calintz learned the style Fuget."),
    (["1240@62152", "320 KB", "1240@62412"],
     "To create save data for this game, you need at least 320 KB of free space."),
    (["Calintz", "1255@7552", "Strength", "1255@7812", 5, "1255@8072"], "Calintz's Strength increased by 5."),
    (["Calintz", "1255@6252", "Eonis", "1255@6772"], "Calintz's party: Eonis joined."),
    (["Calintz", "1255@6512", "Eonis", "1255@7032"], "Calintz's party: Eonis left."),
])
def test_joined(pieces, message):
    assert "".join(text(p) if "@" in str(p) else str(p) for p in pieces) == message
