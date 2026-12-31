"""EBOOT patches for English that needs more room (docs/re/engine.md).

    python -X utf8 tools/engine.py refs     write tbl/reloc.tsv: every EBOOT string's pointers (from the disc's EBOOT)

Three patches, all in library functions nothing calls (CAVES):
- condensed text: a byte 0x15..0x1E in a string draws what follows at that many 32nds of its width (0x10: normal again),
- full copies: the compiler copied some strings with the Japanese length built in; a strcpy runs after each,
- month names from a pointer table instead of a five-byte array, and longer strings moved with their pointers.
"""
import struct
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELOC = ROOT / "tbl/reloc.tsv"
BASE = 0x08803000       # address - file offset
TEXT = 0x08804018
SCALE_RESET = 0x10

# Unreferenced GU/GUM functions: (address, bytes). No jal, j, branch, data word or lui pair points into them.
CAVES = [(0x088D9D60, 520), (0x088D0790, 376), (0x088D0908, 360), (0x088D8580, 252), (0x088D937C, 236),
         (0x088D239C, 200), (0x088D8908, 188), (0x088D92C8, 180), (0x088D0D30, 180), (0x088D9CB4, 172),
         (0x088D0DE4, 172), (0x088D4004, 164), (0x088E6FD0, 144), (0x088D9238, 144), (0x088D91AC, 140),
         (0x088D7734, 136), (0x088D7330, 136), (0x088E6E48, 112), (0x088D7ED0, 112), (0x088D9FC4, 108),
         (0x088D884C, 104), (0x088D3F9C, 104), (0x088D26C4, 104), (0x088D7B20, 100), (0x088D7AC0, 96),
         (0x088D76D4, 96), (0x088D89E4, 92), (0x088D8A40, 88), (0x088D88B4, 84), (0x088D7684, 80)]

MONTHS = [0x088F6EB4 + 5 * i for i in range(12)]

# Inline copies: (string, first of the two instructions replaced, instructions of those kept, register, offset, resume).
# Register None: the offset is an address.
AT, V0, V1, A0, A1, A2, T8, T9, S0, S1, S4, SP, RA = 1, 2, 3, 4, 5, 6, 24, 25, 16, 17, 20, 29, 31
COPIES = [
    (0x088F606C, 0x0881AABC, 2, SP, 0x58, None),
    (0x088F6100, 0x088215E0, "delay", SP, 0x74, 0x088213E8),
    (0x088F6108, 0x08821574, "delay", SP, 0x74, 0x088213E8),
    (0x088F6120, 0x08821518, "delay", SP, 0x74, 0x088213E8),
    # two quest states that jump into the tail above
    (0x088F6118, 0x08821534, "drop", SP, 0x74, 0x088213E8),
    (0x088F6110, 0x08821550, "drop", SP, 0x74, 0x088213E8),
    (0x088F765C, 0x08848964, 2, S0, 0, None),
    (0x088F7670, 0x08848A40, "drop", S0, 0, 0x088489D8),
    (0x088F767C, 0x08848A64, 2, S0, 0, None),
    (0x088F768C, 0x08848994, 2, S0, 0, None),
    (0x088F76A0, 0x08848AD8, "drop", S0, 0, 0x08848AB8),
    (0x088F76C4, 0x08848A1C, 2, S0, 0, None),
    (0x088F76D8, 0x08848C0C, 2, S0, 0, None),
    (0x088F76D8, 0x0889E3F0, "delay", A1, 0, 0x0889E25C),
    (0x088F76E0, 0x08848C68, 2, S0, 0, None),
    (0x088F76E8, 0x08848C38, 2, S0, 0, None),
    (0x08944170, 0x0889E2A4, "delay", A1, 0, 0x0889E25C),
    (0x08944178, 0x0889E42C, "delay", A1, 0, 0x0889E25C),
    (0x08944180, 0x0889E384, "delay", A1, 0, 0x0889E25C),
    (0x089441B4, 0x0889E324, "delay", A1, 0, 0x0889E25C),
    (0x0894415C, 0x0889E3CC, "drop", S0, 0, 0x0889E25C),
    # jumps into the next one's tail at 0x0889E2D8, so it leaves before that
    (0x08944164, 0x0889E474, "drop", S0, 0, 0x0889E25C),
    (0x08944190, 0x0889E300, "delay", S0, 0, 0x0889E25C),
    (0x08944450, 0x088A3558, 2, None, 0x09A5601C, None),
    (0x08944450, 0x088B0EC0, "delay", SP, 0x80, 0x088B0C58),
    (0x08944440, 0x088A34D0, 2, None, 0x09A55E30, None),
    (0x08944170, 0x088A34D0, 2, None, 0x09A55ED4, None),
    (0x088F67D4, 0x0882DACC, "delay", S1, 0x344C, 0x0882D994),
    # the delay slot of the call that follows stores byte 16 of the Japanese: give it the English one
    (0x088F37F8, 0x08809C18, "byte16", S4, 0, None),
    (0x088F37F8, 0x0880B354, "byte16", A2, 0, None),
    # "No Memory Stick": 37 bytes copied into a 256-byte line buffer
    (0x08946FC4, 0x088B93C4, 2, S1, -0x3124, 0x088B9994),
    (0x08946FC4, 0x088B9448, 2, S1, -0x3124, 0x088B94FC),
]


def require(ok, message):
    if not ok:
        raise ValueError(message)


# ---------------------------------------------------------------- a few MIPS instructions

def itype(op, rs, rt, imm):
    return op << 26 | rs << 21 | rt << 16 | imm & 0xFFFF


def rtype(rs, rt, rd, shift, funct):
    return rs << 21 | rt << 16 | rd << 11 | shift << 6 | funct


def lui(rt, imm): return itype(15, 0, rt, imm)
def addiu(rt, rs, imm): return itype(9, rs, rt, imm)
def lbu(rt, off, rs): return itype(36, rs, rt, off)
def lhu(rt, off, rs): return itype(37, rs, rt, off)
def lw(rt, off, rs): return itype(35, rs, rt, off)
def sb(rt, off, rs): return itype(40, rs, rt, off)
def sw(rt, off, rs): return itype(43, rs, rt, off)
def sltiu(rt, rs, imm): return itype(11, rs, rt, imm)
def beq(rs, rt, words): return itype(4, rs, rt, words)
def bne(rs, rt, words): return itype(5, rs, rt, words)
def j(addr): return 2 << 26 | addr >> 2 & 0x3FFFFFF
def jal(addr): return 3 << 26 | addr >> 2 & 0x3FFFFFF
def addu(rd, rs, rt): return rtype(rs, rt, rd, 0, 0x21)
def mult(rs, rt): return rtype(rs, rt, 0, 0, 0x18)
def mflo(rd): return rtype(0, 0, rd, 0, 0x12)
def sra(rd, rt, shift): return rtype(0, rt, rd, shift, 3)
def andi(rt, rs, imm): return itype(12, rs, rt, imm)
def ori(rt, rs, imm): return itype(13, rs, rt, imm)


NOP = 0


def split(addr):
    """(hi, lo) for lui + a sign-extending low half."""
    return (addr + 0x8000) >> 16, addr & 0xFFFF


# ---------------------------------------------------------------- the image

class Image:
    """The EBOOT being patched. Every write goes through here: no two may overlap, unless the first was released."""

    def __init__(self, out):
        self.out = out
        self.original = bytes(out)
        self.writes = {}        # file offset: (length, writer)
        self.free = [list(c) for c in CAVES]

    def word(self, addr):
        return struct.unpack_from("<I", self.out, addr - BASE)[0]

    def write(self, addr, data, writer):
        off, n = addr - BASE, len(data)
        clash = [w for at, (size, w) in self.writes.items() if at < off + n and off < at + size]
        require(not clash, f"{writer} at {addr:#x} overwrites {clash[:3]}")
        self.writes[off] = n, writer
        self.out[off:off + n] = data

    def release(self, addr, n):
        """The slots in [addr, addr+n) are about to be reused: forget what was written there."""
        off = addr - BASE
        for at in [at for at, (size, _) in self.writes.items() if off <= at and at + size <= off + n]:
            del self.writes[at]

    def log(self):
        """Lines for romdiff.py --writes."""
        return [f"{at:06X} {self.original[at:at+n].hex()} {bytes(self.out[at:at+n]).hex()} {writer}"
                for at, (n, writer) in sorted(self.writes.items()) if n]

    def put(self, addr, word, before=None, writer="code"):
        if before is not None:
            require(self.word(addr) == before, f"{addr:#x}: {self.word(addr):#010x}, expected {before:#010x}")
        self.write(addr, struct.pack("<I", word), writer)

    def alloc(self, size):
        """Word-aligned space of `size` bytes in a cave (best fit)."""
        size = (size + 3) & ~3
        fits = [c for c in self.free if c[1] >= size]
        require(fits, f"no cave of {size} bytes left")
        cave = min(fits, key=lambda c: c[1])
        addr = cave[0]
        cave[0] += size
        cave[1] -= size
        return addr

    def code(self, build):
        """build(address) -> words; returns where they went."""
        n = len(build(0))
        addr = self.alloc(4 * n)
        for i, w in enumerate(build(addr)):
            self.put(addr + 4 * i, w)
        return addr


def layout(image, state):
    """The text layout (0x0881E660) walks a string character by character: it draws menus one letter at a time, so
    the marker's scale has to outlast the string drawer's calls. state: scale, base, depth, pad, eight saved bases."""
    hi, lo = split(state)
    BASE_, DEPTH, SAVED = lo + 1, lo + 2, lo + 4

    # entry (in place of a call): keep the caller's scale, a layout can lay out a part of its string
    def enter(at):
        return [lui(T9, hi), lbu(T8, DEPTH, T9), andi(AT, T8, 7), addu(AT, AT, T9), lbu(V0, BASE_, T9),
                sb(V0, SAVED, AT), addiu(T8, T8, 1), j(0x088068B8), sb(T8, DEPTH, T9)]

    def leave(at):
        return [lui(T9, hi), lbu(T8, DEPTH, T9), addiu(T8, T8, -1), sb(T8, DEPTH, T9), andi(AT, T8, 7),
                addu(AT, AT, T9), lbu(T8, SAVED, AT), sb(T8, BASE_, T9), sb(T8, lo, T9), lw(RA, 0x3F4, SP),
                j(0x0881E854), NOP]

    # a marker: set the scale, keep the byte when the layout is copying the string, advance nothing
    def marker(at):
        return [addiu(AT, S0, -SCALE_RESET),                # 0
                sltiu(AT, AT, 0x1F - SCALE_RESET),
                bne(AT, 0, 3),                              # to 6
                lw(A1, 0x3B0, SP),
                j(0x0881E7A4),
                NOP,
                addiu(AT, 0, SCALE_RESET),                  # 6
                bne(AT, S0, 2),                             # to 10
                addu(T8, S0, 0),
                addiu(T8, 0, 32),
                lui(T9, hi),                                # 10
                sb(T8, lo, T9),
                sb(T8, BASE_, T9),
                beq(A1, 0, 9),                              # to 23
                NOP,
                beq(22, 0, 7),                              # s6: no copy; to 23
                lw(AT, 0x400, SP),
                lw(V0, 0, AT),
                addu(T8, 22, V0),
                sb(S0, 0, T8),
                addiu(V0, V0, 1),
                sw(V0, 0, AT),
                NOP,
                addiu(19, 18, 1),                           # 23: s3 = s2 + 1
                lw(8, 0x39C, SP),
                j(0x0881E7DC),
                addu(A1, 0, 0)]

    # single-byte advance
    def advance(at):
        return [lui(T9, hi), lbu(T9, BASE_, T9), mult(A1, T9), mflo(A1), addiu(A1, A1, 16), sra(A1, A1, 5),
                j(0x0881E7DC), lw(8, 0x39C, SP)]

    image.put(0x0881E718, jal(image.code(enter)), jal(0x088068B8))
    image.put(0x0881E84C, j(image.code(leave)), lw(RA, 0x3F4, SP))
    image.put(0x0881E79C, j(image.code(marker)), lw(A1, 0x3B0, SP))
    image.put(0x0881E7D4, j(image.code(advance)), lw(8, 0x39C, SP))


def condense(image):
    """The string drawer (0x08805108) and the glyph blit (0x0880507C); layout() hooks the menu text layout."""
    scale = image.alloc(12)
    for i, word in enumerate((32 | 32 << 8, 0x20202020, 0x20202020)):
        image.put(scale + 4 * i, word)
    hi, lo = split(scale)
    layout(image, scale)

    # a marker sets the scale and is neither drawn nor advanced over
    def marker(at):
        return [addiu(T8, 16, 0x336C),                      # s0 = a0 + 0x099D0000 + 0x336C
                addu(S0, T8, 0),
                lw(V0, 0, SP),
                lhu(T8, 0, S0),
                addiu(AT, T8, -SCALE_RESET),
                sltiu(AT, AT, 0x1F - SCALE_RESET),
                beq(AT, 0, 13),                             # not a marker: back to the loop
                NOP,
                addiu(AT, 0, SCALE_RESET),
                bne(AT, T8, 2),
                NOP,
                addiu(T8, 0, 32),
                lui(T9, hi),
                sb(T8, lo, T9),
                addiu(20, 20, 1),                           # s4: glyphs done
                addiu(V0, 0, 0x50),
                beq(20, V0, 5),
                addiu(19, 19, 2),                           # s3: next cache index
                j(0x088051DC),
                NOP,
                j(0x0880520C),
                NOP,
                j(0x0880527C),
                NOP]

    # ASCII advance: ((halfwidth + 1) * scale + 16) / 32
    def half(at):
        return [sra(T8, V1, 1), addiu(T8, T8, 1), lui(T9, hi), lbu(T9, lo, T9), mult(T8, T9), mflo(T8),
                addiu(T8, T8, 16), sra(T8, T8, 5), j(0x088051D0), addu(S1, S1, T8)]

    # other characters: the size is already in s1, take it out and add (size + spacing) * scale / 32
    def full(at):
        return [addu(T8, V1, A0), lui(T9, hi), lbu(T9, lo, T9), mult(T8, T9), mflo(T8), sra(T8, T8, 5),
                subu(S1, S1, V1), j(0x08805274), addu(S1, S1, T8)]

    def leave(at):
        return [lui(T9, hi), lbu(T8, lo + 1, T9), sb(T8, lo, T9), j(0x08805284), addu(V0, S1, 0)]

    # glyph width: the game's text scale (t3) times ours; the height stays
    def width(at):
        return [lui(T9, hi), lbu(T9, lo, T9), mult(11, T9), mflo(T9), sra(T9, T9, 5),
                lui(V0, 0x08A4), j(0x0880480C), sw(T9, -0xFCC, V0)]

    image.put(0x08805200, j(image.code(marker)), addiu(V0, V0, 0x336C))
    image.put(0x088051BC, j(image.code(half)), 0x000317C2)          # srl v0, v1, 31
    image.put(0x0880526C, j(image.code(full)), addu(V1, V1, A0))
    image.put(0x0880527C, j(image.code(leave)), addu(V0, S1, 0))
    image.put(0x088050DC, jal(image.code(width)), jal(0x0880480C))
    return scale


def subu(rd, rs, rt):
    return rtype(rs, rt, rd, 0, 0x23)


def copy_stubs(image, homes):
    """homes: {string address: address of its English}, only for those longer than the Japanese."""
    # Every site is hooked, grown or not: some jump into another's tail, which would copy that other string.
    # Battle-log copy of Team Skill (0x088B0EC0) has a full 58-cell line: copy the uncondensed text there.
    plain_team = None
    if 0x08944450 in homes:
        at = homes[0x08944450] - BASE
        raw = bytes(b for b in image.out[at:image.out.index(0, at)] if not 0x10 <= b <= 0x1E)
        if raw != image.out[at:image.out.index(0, at)]:
            plain_team = image.alloc(len(raw) + 1)
            image.write(plain_team, raw + b"\0", "battle log Team Skill")
    sites = {}
    for copy in COPIES:
        if copy[2] != "byte16" or copy[0] in homes:  # byte16 reads past a short string
            sites.setdefault(copy[1], []).append(copy)
    for site, copies in sites.items():
        kind, resume = copies[0][2], copies[0][5] or site + 8
        old = [image.word(site), image.word(site + 4)]
        if kind == "delay":
            require(old[0] >> 26 == 2 and old[0] & 0x3FFFFFF == resume >> 2 & 0x3FFFFFF, f"{site:#x}: not the jump")
            kept = old[1:]
        elif kind == "drop":
            require(old[0] >> 26 == 2, f"{site:#x}: not a jump")
            kept = []
        else:
            require(all(w >> 26 not in (1, 2, 3, 4, 5, 6, 7) for w in old), f"{site:#x}: a jump")
            kept = old

        def stub(at, copies=copies, kept=kept, kind=kind, resume=resume, site=site):
            words = list(kept)
            for string, _, _, reg, off, _ in copies:
                src = plain_team if site == 0x088B0EC0 and plain_team else homes.get(string, string)
                hi, lo = split(src)
                words += [lui(T8, hi), addiu(T8, T8, lo)]
                if reg is None:
                    words += [lui(T9, split(off)[0]), addiu(T9, T9, off & 0xFFFF)]
                else:
                    words += [addiu(T9, reg, off)]
                words += [lbu(AT, 0, T8), sb(AT, 0, T9), addiu(T8, T8, 1), bne(AT, 0, -4), addiu(T9, T9, 1)]
                if kind == "byte16":
                    hi, lo = split(homes[string] + 16)
                    words += [lui(T8, hi), lbu(V1, lo, T8)]
            return words + [j(resume), NOP]

        image.put(site, j(image.code(stub)))
        image.put(site + 4, NOP)


def months(image, homes):
    """homes: {address of the month's five bytes: address of its English}."""
    table = image.alloc(48)
    for i, old in enumerate(MONTHS):
        image.put(table + 4 * i, homes.get(old, old))

    def load(at):
        return [lw(A2, 0, A2), j(0x088E6EB8), NOP]

    hi, lo = split(table)
    image.put(0x08822FA8, NOP, addu(V0, V0, 8))                     # index * 4, not * 5
    image.put(0x08822FA0, lui(A2, hi), lui(A2, 0x088F))
    image.put(0x08822FAC, addiu(A2, A2, lo), addiu(A2, A2, 0x6EB4))
    image.put(0x08822FC4, j(image.code(load)), j(0x088E6EB8))


def nickname_space(image):
    """Separate a nickname and its NPC name with a space (0x08836064 and 0x08837744 shared 0x088F67FC '%s%s')."""
    fmt = image.alloc(6)
    image.write(fmt, b"%s %s\0", "nickname format")
    hi, lo = split(fmt)
    for lui_pc, addiu_pc in ((0x0883605C, 0x08836064), (0x0883773C, 0x08837744)):
        image.put(lui_pc, lui(A1, hi), lui(A1, 0x088F), writer="nickname format")
        image.put(addiu_pc, addiu(A1, A1, lo), addiu(A1, A1, 0x67FC), writer="nickname format")


def choice_ellipsis(image):
    """0x08837CB8 skipped appending '…' only when the last 2 bytes equalled Shift-JIS '…' (0x6381).
    English choices end in ASCII '...' (last 2 bytes 0x2E2E), so match '..' instead to avoid '... …'."""
    image.put(0x08837CA8, ori(A1, 0, 0x2E2E), 0x7C122E20, writer="choice ellipsis")


# ---------------------------------------------------------------- pointers

@lru_cache(None)
def refs():
    """{string address: (pointer words, addiu instructions)} from tbl/reloc.tsv."""
    out = {}
    if RELOC.exists():
        for line in RELOC.read_text(encoding="utf-8").splitlines()[1:]:
            addr, words, pairs = line.split("\t")
            out[int(addr, 16)] = tuple([int(x, 16) for x in col.split(",") if x != "-"] for col in (words, pairs))
    return out


def movable(addr):
    return addr in refs() or addr in MONTHS


def repoint(image, old, new):
    words, pairs = refs()[old]
    for at in words:
        image.put(at, new, old, writer="pointer")
    for at in pairs:
        w = image.word(at)
        require(w >> 26 == 9 and w & 0xFFFF == old & 0xFFFF and split(old)[0] == split(new)[0], f"pair at {at:#x}")
        image.put(at, w & 0xFFFF0000 | new & 0xFFFF, writer="addiu")


def find_refs():
    """Scan the disc's decrypted EBOOT (work/eboot.elf) for the pointers to every translatable string."""
    import mips
    from textfields import elf_fields
    wanted = {BASE + f.pos for f in elf_fields(mips.data) if not f.data}
    words, pairs = {}, {}
    for off in range(0x1018, len(mips.data) - 3, 4):
        w, = struct.unpack_from("<I", mips.data, off)
        if w in wanted:
            words.setdefault(w, []).append(off + BASE)
    hi = {}
    for i, w in enumerate(mips.words):
        at = TEXT + 4 * i
        op, rs, rt, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
        if op == 15:
            hi[rt] = (imm << 16, i)
        elif op == 9 and rs in hi and i - hi[rs][1] < 60:
            t = (hi[rs][0] + mips.sext(imm)) & 0xFFFFFFFF
            if t in wanted:
                pairs.setdefault(t, []).append(at)
    lines = ["address\twords\taddiu"]
    for addr in sorted({*words, *pairs}):
        cols = [",".join(f"{a:08X}" for a in d.get(addr, [])) or "-" for d in (words, pairs)]
        lines.append("\t".join([f"{addr:08X}", *cols]))
    RELOC.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"{RELOC.relative_to(ROOT)}: {len(lines) - 1} strings with pointers")


if __name__ == "__main__":
    if sys.argv[1:] != ["refs"]:
        sys.exit(__doc__)
    find_refs()
