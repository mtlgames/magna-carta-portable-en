import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gfx_insert  # noqa: E402
import utx  # noqa: E402


def test_swizzle_undoes_unswizzle():
    pixels = bytes(i % 251 for i in range(64 * 32))
    assert gfx_insert.swizzle(utx.unswizzle(pixels, 64, 32), 64, 32) == pixels


def test_only_changed_pixels_get_new_indices(tmp_path):
    palette = bytes(x for i in range(256) for x in (i % 16, 0, 0, 255))  # every colour 16 times over
    pixels = bytes(range(128))  # 16x8, one swizzle block
    picture = utx.image(16, 8, palette, pixels)
    picture.putpixel((0, 0), (3, 0, 0, 255))
    picture.save(tmp_path / "a.png")
    assert gfx_insert.indices(tmp_path / "a.png", 16, 8, palette, pixels) == bytes([3]) + pixels[1:]
