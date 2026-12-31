"""EBOOT patch audit (references/pipeline.md §Checks), over the disc's code with the hooks of tools/engine.py.

    python -X utf8 tools/audit.py

1. No jump, branch or data word lands on the second word of a two-instruction hook, and no hook sits in a delay slot.
2. A string whose English is longer than the Japanese is never read at the Japanese length: every path from code that
   loads it passes one of its hooks (engine.COPIES) before it returns or calls.
3. A moved string has no reference left to its old slot: every data word and addiu to it is in tbl/reloc.tsv.
Exit 1 and one line per problem.
"""
import struct
import sys

import batches
import engine
import insert
import mips
from textfields import BASE, elf_fields

JR_RA = 0x03E00008
CALLER_SAVED = {1, 2, 3, *range(4, 16), 24, 25}
LOADS = set(range(32, 39))
TEXT_END = engine.TEXT + 4 * len(mips.words)
# Read by the disassembly, not a read of the string: instruction, why.
NOT_A_READ = {0x08865E58: "s0 walks a table ending at 0893D4DC; the lui at 08865E54 is in a likely branch's slot"}


def parts(word):
    return word >> 26, word >> 21 & 31, word >> 16 & 31, word & 0xFFFF


def target(at, word):
    """Where a jump or branch at `at` goes, or None."""
    op, rs, rt, imm = parts(word)
    if op in (2, 3):
        return (word & 0x3FFFFFF) << 2 | at & 0xF0000000
    if op in (1, 4, 5, 6, 7, 20, 21, 22, 23) or (op == 17 and rs == 8):
        return at + 4 + 4 * mips.sext(imm)
    return None


def jumps(word):
    return target(engine.TEXT, word) is not None or word >> 26 == 0 and word & 63 in (8, 9)


def hook_sites():
    return {c[1] for c in engine.COPIES}


def hooks():
    """Problems with the places the two-instruction hooks take over."""
    seconds = {site + 4: site for site in hook_sites()}
    out = []
    for i, word in enumerate(mips.words):
        to = target(engine.TEXT + 4 * i, word)
        if to in seconds:
            out.append(f"{engine.TEXT + 4 * i:#x} jumps into the hook at {seconds[to]:#x}")
    for off in range(0x1018, len(mips.data) - 3, 4):
        value, = struct.unpack_from("<I", mips.data, off)
        if value in seconds and off + BASE >= TEXT_END:
            out.append(f"data word at {off + BASE:#x} points into the hook at {seconds[value]:#x}")
    out += [f"hook at {site:#x} is a delay slot" for site in sorted(hook_sites()) if jumps(mips.word(site - 4))]
    return out


def code_refs(spans):
    """(instruction, string) for every lui pair (addiu, ori, load or store) that lands in a string's span."""
    where = {a: key for key, size in spans.items() for a in range(key, key + size)}
    hi, after = {}, None
    for i, word in enumerate(mips.words):
        op, rs, rt, imm = parts(word)
        if (op in (9, 13) or 32 <= op <= 46) and rs in hi and i - hi[rs][1] < 60:
            value = (hi[rs][0] | imm) if op == 13 else (hi[rs][0] + mips.sext(imm)) & 0xFFFFFFFF
            if value in where:
                yield engine.TEXT + 4 * i, where[value]
        # forget a register once something else is in it: after a call or a return, after its delay slot
        if op == 15:
            hi[rt] = imm << 16, i
        elif op == 0:
            hi.pop(word >> 11 & 31, None)
        elif 8 <= op <= 14 or op in LOADS:
            hi.pop(rt, None)
        if after == "return":
            hi = {}
        elif after == "call":
            hi = {r: v for r, v in hi.items() if r not in CALLER_SAVED}
        after = "return" if word == JR_RA else "call" if op == 3 or op == 0 and word & 63 == 9 else None


def effect(word, held):
    """(registers holding the string's address after this instruction, whether it reads through one)."""
    op, rs, rt, imm = parts(word)
    reads = (op in LOADS) and rs in held
    if op == 0:
        rd, funct = word >> 11 & 31, word & 63
        copies = funct in (0x21, 0x25) and (rs in held and rt == 0 or rt in held and rs == 0)
        if funct not in (8, 9, 0x18, 0x19, 0x1A, 0x1B):
            held = held | {rd} if copies or funct == 0x21 and (rs in held or rt in held) else held - {rd}
    elif op == 9:
        held = held | {rt} if rs in held else held - {rt}
    elif 8 <= op <= 15 or op in LOADS:
        held = held - {rt}
    return held - {0}, reads


def unhooked_read(start, string):
    """The first read of `string` on a path from `start` that reaches a call or return without its hook, or None."""
    sites = {c[1] for c in engine.COPIES if c[0] == string}
    word = mips.word(start)
    op, _, rt, _ = parts(word)
    todo = [(start + 4, frozenset() if op in LOADS else frozenset({rt}), start if op in LOADS else None)]
    seen = set()
    while todo:
        at, held, read = todo.pop()
        if (at, held, read is None) in seen or at in sites:
            continue
        seen.add((at, held, read is None))
        if not held and read is None:
            continue
        word = mips.word(at)
        held, reads = effect(word, held)
        read = at if reads and read is None else read
        if not jumps(word):
            todo.append((at + 4, frozenset(held), read))
            continue
        held, reads = effect(mips.word(at + 4), held)       # the delay slot runs first
        read = at + 4 if reads and read is None else read
        op = word >> 26
        call = op == 3 or op == 0 and word & 63 == 9
        if word == JR_RA or op == 0 and word & 63 == 8:
            if read:
                return read
        elif call:
            if read and at + 8 not in sites:     # the hook right after the call copies the string over again
                return read
            todo.append((at + 8, frozenset(held - CALLER_SAVED), read))
        else:
            to = target(at, word)
            always = op == 2 or op == 4 and word >> 16 & 0x3FF == 0
            todo.append((to, frozenset(held), read))
            if not always:
                todo.append((at + 8, frozenset(held), read))
    return None


def readers():
    """Problems with code that still reads a longer string the old way."""
    rows = [r for _, _, entries in batches.docs() for r in entries]
    changes = insert.edits(rows)["eboot"]
    fields = {BASE + f.pos: f for f in elf_fields(mips.data) if not f.data}
    grown = {BASE + pos: data for pos, data in changes.items() if len(data) > len(fields[BASE + pos].raw)}
    moved = {a for a, data in grown.items() if len(data) > insert.capacity(fields[a])
             and not (a in insert.SUFFIXES and data.endswith(changes.get(insert.SUFFIXES[a] - BASE, b"\0\0")))}
    spans = {a: len(fields[a].raw) + 1 for a in grown}
    # a suffix is its own string: references at or past it belong to it, not to the parent
    for parent, suffix in insert.SUFFIXES.items():
        if parent in spans:
            spans[parent] = suffix - parent
    refs, out = engine.refs(), []
    replaced = {site + i for site in hook_sites() for i in (0, 4)}
    for at, string in code_refs(spans):
        if at not in replaced and at not in NOT_A_READ and (read := unhooked_read(at, string)):
            out.append(f"{string:#x} grew; {read:#x} reads it from {at:#x} without a hook")
        if string in moved and string not in {c[0] for c in engine.COPIES} and at not in refs.get(string, ([], []))[1]:
            out.append(f"{string:#x} moved; {at:#x} still refers to its old slot")
    inside = {a: s for s in moved for a in range(s, s + spans[s])}
    for off in range(0x1018, len(mips.data) - 3, 4):
        value, = struct.unpack_from("<I", mips.data, off)
        if value in inside and off + BASE not in refs.get(inside[value], ([], []))[0]:
            out.append(f"{inside[value]:#x} moved; the word at {off + BASE:#x} still points into its old slot")
    return out


def main():
    problems = hooks() + readers()
    print("\n".join(problems))
    print(f"audit: {len(hook_sites())} hooks, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
