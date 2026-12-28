"""EBOOT.BIN patch: raise the automatic line break of the text boxes (docs/re/text.md, Line breaks).

execSetAutoNewLine inserts $N after 24 characters of any width, sized for full-width kana. The English carries its own
$n breaks from tools/fit.py, so the counter only has to stay out of the way."""
import os
import struct
import tempfile
from pathlib import Path

import pyeboot

SEGMENT = 0x54  # file offset of the first program segment (vaddr 0)
OLD, NEW = 0x24020018, 0x24020060  # addiu $v0, $zero, 24 -> 96
LINE_BREAKS = (0x1CF290, 0x1CF3AC, 0x1CF9F0, 0x1D0130, 0x1D01DC, 0x1D07A0, 0x1D07B4)


def _run(fn, data, *args):
    """fn(infile, outfile, *args) on bytes, without the lines pyeboot prints from C."""
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp, "in"), Path(tmp, "out")
        src.write_bytes(data)
        keep, null = os.dup(1), os.open(os.devnull, os.O_WRONLY)
        os.dup2(null, 1)
        try:
            fn(str(src), str(dst), *args)
        finally:
            os.dup2(keep, 1)
            os.close(keep)
            os.close(null)
        return dst.read_bytes()


def patch(signed):
    """The disc's encrypted EBOOT in, a signed EBOOT with the raised limit out."""
    elf = bytearray(_run(pyeboot.decrypt, signed))
    for at in LINE_BREAKS:
        if struct.unpack_from("<I", elf, SEGMENT + at)[0] != OLD:
            raise ValueError(f"unexpected instruction at {at:#x}")
        struct.pack_into("<I", elf, SEGMENT + at, NEW)
    out = _run(pyeboot.sign, bytes(elf), "1")
    if out[:4] != b"~PSP" or _run(pyeboot.decrypt, out) != elf:
        raise ValueError("the signed EBOOT does not decrypt to the patched ELF")
    return out
