"""Disassemble the decrypted EBOOT (work/eboot.elf).

    python -X utf8 tools/mips.py dis ADDR [COUNT]     COUNT instructions from ADDR (hex), with resolved addresses
    python -X utf8 tools/mips.py func ADDR            the whole function around ADDR
    python -X utf8 tools/mips.py xref ADDR..          jal/j sites, data words and lui pairs that reach ADDR
"""
import struct
import sys
from pathlib import Path

import capstone

ELF = Path(__file__).resolve().parents[1] / "work/eboot.elf"
BASE = 0x08803000  # address - file offset
TEXT = 0x08804018
JR_RA = 0x03E00008
data = ELF.read_bytes()
words = struct.unpack_from(f"<{(len(data) - 0x1018) // 4}I", data, 0x1018)
md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)


def word(a):
    return words[(a - TEXT) // 4]


def cstr(a):
    off = a - BASE
    if not 0x1018 <= off < len(data):
        return None
    raw = data[off:off + 80].split(b"\0")[0]
    if len(raw) < 3:
        return None
    try:
        s = raw.decode("cp932")
    except UnicodeDecodeError:
        return None
    return s if s.isprintable() else None


def sext(v):
    return v - 0x10000 if v & 0x8000 else v


def resolve(start, end):
    """{addr: target} for lui+addiu/load/store pairs, tracked linearly."""
    hi, out = {}, {}
    for a in range(start, end, 4):
        w = word(a)
        op, rs, rt, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
        if op == 15:
            hi[rt] = imm << 16
        elif op in (9, 13) or 32 <= op <= 46 or op in (49, 57):
            if rs in hi:
                t = hi[rs] | imm if op == 13 else (hi[rs] + sext(imm)) & 0xFFFFFFFF
                out[a] = t
            if op in (9, 13) or 32 <= op <= 38:
                if op in (9, 13) and rs in hi:
                    hi[rt] = out[a]
                else:
                    hi.pop(rt, None)
        elif op == 0:
            hi.pop(w >> 11 & 31, None)
    return out


def dis(start, count):
    end = min(start + 4 * count, TEXT + 4 * len(words))
    refs = resolve(start, end)
    for a in range(start, end, 4):
        w = word(a)
        got = next(md.disasm(struct.pack("<I", w), a), None)
        text = f"{got.mnemonic} {got.op_str}" if got else f".word {w:#010x}"
        note = ""
        if a in refs:
            s = cstr(refs[a])
            note = f"  ; {refs[a]:#010x}" + (f" {s!r}" if s else "")
        print(f"{a:08x}  {text}{note}")


def func_bounds(a):
    """Between the previous `jr ra` (+delay slot) and the next one."""
    s = a
    while s > TEXT and word(s - 8) != JR_RA:
        s -= 4
    while word(s) == 0:
        s += 4
    e = a
    while word(e) != JR_RA:
        e += 4
    return s, e + 8


def xref(target):
    out = []
    jal = 3 << 26 | (target >> 2 & 0x3FFFFFF)
    j = 2 << 26 | (target >> 2 & 0x3FFFFFF)
    hi = {}
    for i, w in enumerate(words):
        a = TEXT + 4 * i
        op, rs, rt, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
        if w == jal:
            out.append((a, "jal"))
        elif w == j:
            out.append((a, "j"))
        elif w == target:
            out.append((a, "word"))
        elif op == 15:
            hi[rt] = (imm << 16, i)
        elif (op == 9 or 32 <= op <= 46) and rs in hi and i - hi[rs][1] < 40:
            if (hi[rs][0] + sext(imm)) & 0xFFFFFFFF == target:
                out.append((a, "addr" if op == 9 else "store" if op >= 40 else "load"))
    return out


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, addr = sys.argv[1], int(sys.argv[2], 16)
    if cmd == "dis":
        dis(addr, int(sys.argv[3]) if len(sys.argv) > 3 else 60)
    elif cmd == "func":
        s, e = func_bounds(addr)
        dis(s, (e - s) // 4)
    elif cmd == "xref":
        for t in sys.argv[2:]:
            print(t, [(f"{a:08x}", k) for a, k in xref(int(t, 16))])
    else:
        sys.exit(__doc__)
