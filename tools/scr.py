"""The game's event scripts (sol0N.scr, niko*.scr). Format: docs/re/text.md.

    python -X utf8 tools/scr.py FILE.scr [EVENT]     print one event, or a summary of the file

A file is u24 count, count x u24 offsets (from the end of that table), then the events. An event is a stream of
u16 opcodes (0x8080-0x81B5, argument size from a table in sol00.bin) and lines `FE FE text FE FE` in Shift-JIS."""
import struct
import sys
from pathlib import Path

FIRST_OP, OPS = 0x8080, 310
ARG_TABLE_OFFSET = 336903  # in sol00.bin; the game copies it to 0x0982534C
LIST_ARGS = -2  # u16 values up to the next opcode
NEWLINE = 0xFEFE
# These conditionals jump over a whole branch, sometimes across indexed events.
# Offset from the first byte of the opcode to the relative u24 itself.
BRANCH = {0x8135: 3, 0x8136: 4, 0x813A: 3}


def arg_table(sol00_bin):
    offset = 0
    for _ in range(16):
        nxt = int.from_bytes(sol00_bin[offset:offset+3], "little")
        if not offset < nxt < len(sol00_bin):
            raise ValueError(f"invalid section link at {offset:#x}")
        offset = nxt
    return struct.unpack_from(f"<{OPS}h", sol00_bin, offset+3)


def char_len(lead):
    """The game's rule (0x08816358): ASCII and half-width kana are 1 byte, everything else 2."""
    return 1 if lead < 0x80 or 0xA0 <= lead < 0xE0 else 2


def events(data):
    """[(event id, start, end)]; ids that share an offset share the block."""
    count = int.from_bytes(data[:3], "little")
    base = 3 + 3 * count
    offsets = [base + int.from_bytes(data[3 + 3 * i:6 + 3 * i], "little") for i in range(count)]
    ends = sorted(set(offsets) | {len(data)})
    nxt = {a: b for a, b in zip(ends, ends[1:])}
    return [(i, o, nxt[o]) for i, o in enumerate(offsets)]


def tokens(data, start, end, table):
    """Yield ("text", pos, bytes) or ("op", pos, opcode, args). ValueError on any byte the format does not explain."""
    p = start
    u16 = lambda q: data[q] | data[q + 1] << 8
    while p < end:
        value = u16(p)
        if value == NEWLINE:
            q = p + 2
            while u16(q) != NEWLINE:
                q += char_len(data[q])
                if q + 1 >= end:
                    raise ValueError(f"unterminated line at {p:#x}")
            yield "text", p, data[p + 2:q]
            p = q + 2
        elif FIRST_OP <= value < FIRST_OP + OPS:
            size = table[value - FIRST_OP]
            q = p + 2
            if size == LIST_ARGS:
                while q + 1 < end and u16(q) < FIRST_OP:
                    q += 2
            else:
                q += size
            yield "op", p, value, data[p + 2:q]
            p = q
        else:
            raise ValueError(f"unknown value {value:#06x} at {p:#x}")
    if p != end:
        raise ValueError(f"event at {start:#x} overruns its end")


def lines(data, table):
    """Every text line of a file, in file order, each event block once."""
    for start, end in sorted({(s, e) for _, s, e in events(data)}):
        for token in tokens(data, start, end, table):
            if token[0] == "text":
                yield token[1], token[2]


def rebuild(data, table, edits=None):
    """Re-emit the events in physical order. Edits map original FEFE offsets to line bytes."""
    pending = dict(edits or {})
    index = events(data)
    base = 3 + 3 * len(index)
    blocks = sorted({(s, e) for _, s, e in index})
    # sol0N has a prologue between the index and the first indexed block.
    body = bytearray(data[base:blocks[0][0]])
    offsets = {}
    positions, branches = {}, []
    for start, end in blocks:
        offsets[start] = len(body).to_bytes(3, "little")
        for token in tokens(data, start, end, table):
            positions[token[1]] = len(body)
            if token[0] == "text":
                # "\n" in an edit starts another row of the same message
                rows = pending.pop(token[1]).split(b"\n") if token[1] in pending else [token[2]]
                body += b"".join(b"\xfe\xfe" + row + b"\xfe\xfe" for row in rows)
            else:
                if token[2] in BRANCH:
                    delta = BRANCH[token[2]]
                    p = token[1] + delta
                    branches.append((len(body)+delta, p+int.from_bytes(data[p:p+3], "little")))
                body += struct.pack("<H", token[2]) + token[3]
    positions[len(data)] = len(body)
    for p, target in branches:
        if target not in positions:
            raise ValueError(f"conditional targets non-token {target:#x}")
        body[p:p+3] = (positions[target]-p).to_bytes(3, "little")
    if pending:
        raise ValueError(f"no text at {min(pending):#x}")
    return (len(index).to_bytes(3, "little")
            + b"".join(offsets[s] for _, s, _ in index) + body)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path = Path(sys.argv[1])
    data = path.read_bytes()
    table = arg_table(path.with_name("sol00.bin").read_bytes())
    if len(sys.argv) > 2:
        _, start, end = events(data)[int(sys.argv[2])]
        for token in tokens(data, start, end, table):
            if token[0] == "text":
                print(f"{token[1]:06x}   {token[2].decode('cp932')!r}")
            else:
                print(f"{token[1]:06x} {token[2]:04x} {token[3].hex(' ')}")
    else:
        found = [t for _, t in lines(data, table)]
        print(f"{path.name}: {len(events(data))} events, {len(found)} lines, {len(set(found))} unique, "
              f"{sum(map(len, found))} text bytes")
