"""Insert English or probe strings by original physical offset. No debug code in the image."""
import struct
from bisect import bisect_right
from pathlib import Path
from tempfile import TemporaryDirectory

import scr
from extract import UMD, originals
from textfields import BASE, SECTIONS, SUFFIXES, elf_fields, require, sol_fields, title_field

TABLE_SIZE, SCRIPT_SIZE = 0x9A000, 0x140000


def encode(row, text):
    if row["id"] == "eboot:088F7220" and text == "...":
        # 08837C64 compares and copies a halfword followed by a NUL.
        text = "…"
    data = text.replace("[0A]", "\n").encode(row.get("encoding", "cp932"))
    require(b"\0" not in data and b"\xfe" not in data, row["id"])
    if row["box"] in ("party_comment","battle_comment"):
        # 0889DC7C copies pairs then tests the following byte for NUL.
        if len(data) % 2:
            data += b" "
        require(len(data) <= 78, f'{row["id"]}: comment staging slot')
    return data


def edits(rows, override=None):
    changes = {}
    for row in rows:
        value = override.get(row["id"]) if override is not None else row.get("en")
        if not value:
            continue
        require(row.get("kind") != "data", f'data edit: {row["id"]}')
        data = encode(row, value)
        for key in row.get("slots", [row["id"]]):
            file, offset = key.split(":")
            pos = int(offset, 16) - (BASE if file == "eboot" else 0)
            pending = changes.setdefault(file, {})
            require(pos not in pending, f"duplicate edit {key}")
            pending[pos] = data
    return changes


def tables(blob, pending):
    pending = pending.copy()
    out = bytearray()
    last = 0
    ends, deltas = [0], [0]
    for f in sol_fields(blob):
        if f.pos not in pending:
            continue
        raw = pending.pop(f.pos)
        limit = 25 if f.box == "name" else f.capacity
        require(len(raw) <= limit, f"{f.box} at {f.pos:#x} exceeds {limit} bytes")
        if f.storage == "u8":
            out += blob[last:f.pos-1] + bytes([len(raw)]) + raw
            last = f.pos + len(f.raw)
            ends.append(last)
            deltas.append(len(out)-last)
        else:
            out += blob[last:f.pos] + raw.ljust(limit+1, b"\0")
            last = f.pos+limit+1
    out += blob[last:]

    def moved(pos):
        return pos + deltas[bisect_right(ends, pos)-1]

    for start, end in section_links(blob):
        struct.pack_into("3s", out, moved(start), moved(end).to_bytes(3, "little"))
    require(not pending and len(out) <= TABLE_SIZE, f"sol00.bin: {len(out)} bytes, unknown {list(pending)[:2]}")
    require(moved(336900)-moved(278417) < 65536, "item index overflow")
    require(scr.arg_table(out) == scr.arg_table(blob), "opcode table moved incorrectly")
    return bytes(out)


def section_links(blob):
    """Top-level links and the absolute next pointers following one-byte IDs."""
    for start, end in zip(SECTIONS, SECTIONS[1:]):
        yield start, end
        if start in (13530, 15094, 251853, 255410, 256019, 256348):
            p = start+3
            while p < end:
                q = int.from_bytes(blob[p+1:p+4], "little")
                require(p+4 <= q <= end, f"bad nested link at {p}")
                yield p+1, q
                p = q


def capacity(field):
    """Partition shared strings into disjoint slots, retaining all suffix pointers."""
    addr = field.pos + BASE
    if addr == 0x088F7220:
        return 2
    if addr in SUFFIXES:
        return SUFFIXES[addr]-addr-1
    if field.storage == "suffix":
        return len(field.raw) | 3
    return field.capacity


def executable(blob, pending):
    out = bytearray(blob)
    pending = pending.copy()
    for parent, suffix in SUFFIXES.items():
        if suffix-BASE in pending:
            require(parent-BASE in pending, f"translate parent {parent:#x} with suffix {suffix:#x}")
    for f in elf_fields(blob):
        if f.pos not in pending:
            continue
        raw = pending.pop(f.pos)
        n = capacity(f)
        if f.pos+BASE in SUFFIXES:  # it may run on into the suffix when it ends in the same text
            at = SUFFIXES[f.pos+BASE]-BASE
            tail = pending.get(at, blob[at:blob.index(b"\0", at)])
            if raw[n+1:] == tail and tail:
                out[f.pos:at] = raw[:n+1]
                continue
        require(not f.data and len(raw) <= n, f"EBOOT {BASE+f.pos:#x}: {len(raw)} bytes, slot {n}")
        out[f.pos:f.pos+n+1] = raw.ljust(n+1, b"\0")
    require(not pending, "unknown EBOOT edit")
    # OSK data.outtextlength includes NUL. Give both UTF-16 buffers 11 units,
    # in the unused tails of the two 1024-byte error prompts (max 55 bytes).
    # Keep the 12-byte CP932 result conversion. Use the Latin alphabet and digits.
    for pc, before, after in (
        (0x8812254, 0x24020006, 0x2402000B),
        (0x8812B08, 0x2405000C, 0x24050016),
        (0x8812B14, 0x26A4A8F8, 0x26A49CD8),
        (0x8812BD8, 0x26A2A8F8, 0x26A29CD8),
        (0x8812D8C, 0x26A2A8F8, 0x26A29CD8),
        (0x894954C, 0x08A298EC, 0x08A2A0D8),
        (0x8949554, 0x5300, 0x0007),
        (0x8812230, 0x8C4898E8, 0x24080002),
    ):
        require(struct.unpack_from("<I", out, pc-BASE)[0] == before, hex(pc))
        struct.pack_into("<I", out, pc-BASE, after)
    # Aligned heap allocations at startup and the matching read limits on each reload.
    for old, new, high, low in (
        (0x91000, TABLE_SIZE, (0x880D740, 0x88075B4), (0x880D760, 0x880D778, 0x88075C4)),
        (0xEB000, SCRIPT_SIZE, (0x880D738, 0x8807624), (0x880D770, 0x880D7A0, 0x8807638)),
    ):
        for sites, shift, op in ((high, 16, 15), (low, 0, 13)):
            for pc in sites:
                word, = struct.unpack_from("<I", blob, pc-BASE)
                require(word >> 26 == op and word & 65535 == (old >> shift) & 65535, hex(pc))
                struct.pack_into("<H", out, pc-BASE, (new >> shift) & 65535)
    return bytes(out)


def sign(elf):
    import pyeboot
    with TemporaryDirectory() as folder:
        plain, signed, check = [Path(folder)/f for f in ("out.elf", "EBOOT.BIN", "check.elf")]
        plain.write_bytes(elf)
        require(pyeboot.sign(str(plain), str(signed), "1"), "sign failed")
        require(pyeboot.decrypt(str(signed), str(check)) and check.read_bytes() == elf, "ELF mismatch")
        return signed.read_bytes()


def sfo(blob, pending):
    out = bytearray(blob)
    f = title_field(blob)
    require(set(pending) == {f.pos}, "unknown PARAM.SFO edit")
    title = pending[f.pos]
    require(len(title) <= f.capacity, "TITLE too long")
    out[f.pos:f.pos+f.capacity+1] = title.ljust(f.capacity+1, b"\0")
    _, values, count = struct.unpack_from("<III", blob, 8)
    for p in range(20, 20+16*count, 16):
        if values+struct.unpack_from("<I", blob, p+12)[0] == f.pos:
            struct.pack_into("<I", out, p+4, len(title)+1)
    require(title_field(out).raw == title, "TITLE mismatch")
    return bytes(out)


def replacements(rows, override=None, files=None):
    pending = edits(rows, override)
    if not pending:
        return {}
    files = files or originals()
    result = {"/PSP_GAME/SYSDIR/EBOOT.BIN": sign(executable(files["eboot"], pending.pop("eboot", {})))}
    if "sfo" in pending:
        result["/PSP_GAME/PARAM.SFO"] = sfo(files["sfo"], pending.pop("sfo"))
    if "tables" in pending:
        result[UMD+"sol00.bin"] = tables(files["tables"], pending.pop("tables"))
    args = scr.arg_table(files["tables"])
    for name, changes in pending.items():
        data = scr.rebuild(files[name], args, changes)
        limit = 0x40000 if name.startswith("niko") else SCRIPT_SIZE
        require(len(data) <= limit, f"{name}: {len(data)} > {limit}")
        result[UMD+name+".scr"] = data
    return result
