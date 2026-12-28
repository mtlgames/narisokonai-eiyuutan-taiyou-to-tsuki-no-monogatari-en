"""Which handler each script opcode runs, and what that handler calls.

    python -X utf8 tools/opcodes.py               opcode  handler  calls
    python -X utf8 tools/opcodes.py 8125 817a     only these opcodes

The interpreter (0x0882EBD0) picks a handler with a compare tree and jump tables on $s1 = opcode; this walks that
tree for each of the 310 opcodes. A handler's calls are the jal targets from its entry to the first jump back to the
dispatch loop."""
import sys

import mips
import scr

DISPATCH = 0x0882EC0C


def handler(op):
    """Address the dispatch tree sends OP to."""
    reg = [0] * 32
    reg[17] = op
    pc, entry = DISPATCH, DISPATCH
    s = lambda v: v - (1 << 32) if v & 0x80000000 else v

    def alu(w):
        """Run one dispatch-tree instruction; False if W is anything else."""
        o, rs, rt, rd = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31
        imm, fn = w & 0xFFFF, w & 63
        if w == 0:
            return True
        if o == 13:
            reg[rt] = reg[rs] | imm
        elif o == 9:
            reg[rt] = (reg[rs] + mips.sext(imm)) & 0xFFFFFFFF
        elif o == 10:
            reg[rt] = int(s(reg[rs]) < mips.sext(imm))
        elif o == 11:
            reg[rt] = int(reg[rs] < (mips.sext(imm) & 0xFFFFFFFF))
        elif o == 15:
            reg[rt] = imm << 16
        elif o == 35 and mips.TEXT <= (a := (reg[rs] + mips.sext(imm)) & 0xFFFFFFFF) < 0x08960000:
            reg[rt] = mips.word(a)
        elif o == 0 and fn == 42:
            reg[rd] = int(s(reg[rs]) < s(reg[rt]))
        elif o == 0 and fn == 33:
            reg[rd] = (reg[rs] + reg[rt]) & 0xFFFFFFFF
        elif o == 0 and fn == 35:
            reg[rd] = (reg[rs] - reg[rt]) & 0xFFFFFFFF
        elif o == 0 and fn == 0:
            reg[rd] = (reg[rt] << (w >> 6 & 31)) & 0xFFFFFFFF
        else:
            return False
        reg[0] = 0
        return True

    for _ in range(200):
        w = mips.word(pc)
        o, rs, rt = w >> 26, w >> 21 & 31, w >> 16 & 31
        target = None
        if o in (4, 5, 20, 21):
            taken = (reg[rs] == reg[rt]) == (o in (4, 20))
            if taken:
                target = pc + 4 + 4 * mips.sext(w & 0xFFFF)
            if taken or o < 20:
                alu(mips.word(pc + 4))
        elif o == 2:
            target = (w & 0x3FFFFFF) << 2
            alu(mips.word(pc + 4))
        elif o == 0 and w & 63 == 8 and rs != 31:
            target = reg[rs]
            alu(mips.word(pc + 4))
        elif alu(w):
            pc += 4
            continue
        else:
            return entry
        if target is None:
            pc += 8
        else:
            pc = entry = target
    return entry


def calls(start, limit=400):
    """jal targets from START until an unconditional jump back into the loop."""
    out, a, far = [], start, start
    for _ in range(limit):
        w = mips.word(a)
        o = w >> 26
        if o == 3:
            out.append((w & 0x3FFFFFF) << 2)
        elif o in (1, 4, 5, 6, 7, 20, 21):
            far = max(far, a + 4 + 4 * mips.sext(w & 0xFFFF))
        elif (o == 2 or w == mips.JR_RA) and a >= far:
            d = mips.word(a + 4)
            if d >> 26 == 3:
                out.append((d & 0x3FFFFFF) << 2)
            break
        a += 4
    return out


if __name__ == "__main__":
    wanted = [int(x, 16) for x in sys.argv[1:]] or range(scr.FIRST_OP, scr.FIRST_OP + scr.OPS)
    for op in wanted:
        h = handler(op)
        print(f"{op:04x} {h:08x} " + " ".join(f"{c:x}" for c in calls(h)))
