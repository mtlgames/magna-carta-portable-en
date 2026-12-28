import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gfx_movies  # noqa: E402
import graphics  # noqa: E402


def cue(first, end, english):
    return {"movie": "1", "first": str(first), "end": str(end), "english": english}


def test_change_outside_the_box_is_counted():
    src = Image.new("RGBA", (20, 20))
    new = src.copy()
    new.paste((255, 0, 0, 255), (4, 4, 11, 8))
    assert graphics.outside(src, new, [(4, 4, 11, 8)]) == 0
    assert graphics.outside(src, new, [(5, 4, 11, 8)]) == 4


def test_the_dimmed_atlas_uses_the_atlas_boxes():
    rows = [{"file": "01002_1481_256x128", "box": "2,79,30,94", "style": ""}, {"file": "04019", "box": "", "style": ""}]
    assert graphics.boxes(rows, "65533_68662_256x128") == [(2, 79, 30, 94)]
    assert graphics.boxes(rows, "04019_1475_256x256") is None


def test_subtitles_stay_a_second_and_are_readable():
    assert gfx_movies.FONT.size * 15 >= gfx_movies.H
    assert gfx_movies.span(cue(14, 39, "Who's there!?")) == (14, 39, 44)
    assert list(gfx_movies.problems([cue(14, 39, "Who's there!?"), cue(44, 90, "Me.")])) == []
    bad = list(gfx_movies.problems([cue(14, 39, "a/b/c"), cue(40, 90, "wide " * 20)]))
    assert len(bad) == 3 and "3 lines" in bad[0] and "runs into" in bad[1] and "px" in bad[2]
