"""The dump is the UMD the notes describe (docs/re/README.md): encrypted EBOOT, SMPF archives, SHIP1 = copy of SHIP."""
from pathlib import Path

import pytest

ISO = Path(__file__).resolve().parents[1] / "rom" / "Magna Carta Portable.iso"
SECTOR = 2048
SHIP, SHIP1, MUSIC = 139600, 290944, 442560
SHIP_SIZE = 309938176

pytestmark = pytest.mark.skipif(not ISO.is_file(), reason="needs the dump in rom/")


def at(sector, n, offset=0):
    with open(ISO, "rb") as f:
        f.seek(sector * SECTOR + offset)
        return f.read(n)


def test_iso_size():
    assert ISO.stat().st_size == 1611497472


def test_boot_is_blank_and_eboot_is_encrypted():
    assert at(23664, 5613544) == bytes(5613544)
    assert at(32, 4) == b"~PSP"


def test_archives_are_smpf():
    assert [at(s, 4) for s in (SHIP, SHIP1, MUSIC)] == [b"SMPF"] * 3


def test_ship1_is_a_copy_of_ship():
    step = 1 << 24
    for off in range(0, SHIP_SIZE, step):
        n = min(step, SHIP_SIZE - off)
        assert at(SHIP, n, off) == at(SHIP1, n, off), hex(off)
