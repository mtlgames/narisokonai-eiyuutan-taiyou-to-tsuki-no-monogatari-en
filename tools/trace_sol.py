"""Trace table reads by loader MODE [INDEX], or --check to verify the extractor (requires unicorn)."""
import struct
import sys
from collections import Counter

import unicorn as uc
from unicorn.mips_const import UC_MIPS_REG_A0, UC_MIPS_REG_RA, UC_MIPS_REG_SP, UC_MIPS_REG_PC

from extract import originals
from textfields import BASE, require, sol_fields


def trace(files, mode, index=0):
    data = files["tables"]
    cpu = uc.Uc(uc.UC_ARCH_MIPS, uc.UC_MODE_MIPS32 | uc.UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0x08000000, 0x2000000)
    cpu.mem_write(BASE, files["eboot"])
    cpu.mem_write(0x8a3eef4, struct.pack("<I", 0x09b00000))
    cpu.mem_write(0x09b00000, data)
    cpu.reg_write(UC_MIPS_REG_SP, 0x9fff000)
    cpu.reg_write(UC_MIPS_REG_RA, 0x08000000)
    for i, arg in enumerate([0x09b00000, len(data), mode, index]):
        cpu.reg_write(UC_MIPS_REG_A0 + i, arg)
    reads = []

    def record(cpu, address, size, user):
        pos, = struct.unpack("<I", cpu.mem_read(0x98ec930, 4))
        dst, a, b = [cpu.reg_read(UC_MIPS_REG_A0 + i) for i in range(3)]
        reads.append((cpu.reg_read(UC_MIPS_REG_RA) - 8, pos, a * b, dst))

    cpu.hook_add(uc.UC_HOOK_CODE, record, begin=0x883a0d4, end=0x883a0d4)
    cpu.emu_start(0x883a834, 0x08000000, timeout=20000000)
    require(cpu.reg_read(UC_MIPS_REG_PC) == 0x08000000, f"incomplete trace after {reads[-3:]}")
    return reads


def check(files):
    sites = {0x883AF04, 0x883D314, 0x883D11C, 0x883D168, 0x883D654, 0x883CBD8, 0x883CC40}
    # A nonexistent name index makes mode 13 continue to the end of the names.
    actual = Counter((pos, size) for mode in (11, 13, 14)
                     for site, pos, size, _ in trace(files, mode, 999) if site in sites and size)
    expected = Counter((f.pos, 24 if f.box == "place" else len(f.raw))
                       for f in sol_fields(files["tables"]) if f.raw)
    require(actual == expected, f"loader only: {actual-expected}, extractor only: {expected-actual}")
    print(f"All {actual.total()} nonempty fields match the loader's offsets and byte counts")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        check(originals())
    elif len(sys.argv) in (2, 3) and sys.argv[1].isdigit():
        for site, pos, size, dst in trace(originals(), *map(int, sys.argv[1:])):
            print(f"{site:08x} {pos:6} {size:4} -> {dst:08x}")
    else:
        sys.exit(__doc__)
