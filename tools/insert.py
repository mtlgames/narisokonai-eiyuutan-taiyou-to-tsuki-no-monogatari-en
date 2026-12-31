"""Insert English or probe strings by original physical offset. No debug code in the image."""
import re
import struct
from bisect import bisect_right
from pathlib import Path
from tempfile import TemporaryDirectory

import batches
import condense
import engine
import scr
from extract import UMD, originals
from textfields import BASE, SECTIONS, SUFFIXES, elf_fields, require, sol_fields, title_field

TABLE_SIZE, SCRIPT_SIZE = 0x9A000, 0x140000


def encode(row, text):
    if row["id"] in ("eboot:088F7220", "eboot:08943514") and text == "...":
        # 08837C64 compares and copies a halfword followed by a NUL; 088A6F58 copies two bytes and ends them.
        text = "…"
    # "%F1P.." and "%F1S.." are codes to the parser, which would eat those letters: a no-op marker parts them.
    text = re.sub(r"(%F\d)(?=[PS][a-z])", "\\1" + condense.RESET, text)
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
        if override is None:
            value = condense.mark(row, value, batches.TOKEN)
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


# (address, word, patched word). OSK data.outtextlength includes NUL. Give both UTF-16 buffers 11 units, in the unused
# tails of the two 1024-byte error prompts (max 55 bytes). Keep the 12-byte CP932 result conversion. Latin and digits.
OSK = (
    (0x8812254, 0x24020006, 0x2402000B),
    (0x8812B08, 0x2405000C, 0x24050016),
    (0x8812B14, 0x26A4A8F8, 0x26A49CD8),
    (0x8812BD8, 0x26A2A8F8, 0x26A29CD8),
    (0x8812D8C, 0x26A2A8F8, 0x26A29CD8),
    (0x894954C, 0x08A298EC, 0x08A2A0D8),
    (0x8949554, 0x5300, 0x0007),
    (0x8812230, 0x8C4898E8, 0x24080002),
)
# Aligned heap allocations at startup and the matching read limits on each reload: (old, new, lui sites, ori sites).
HEAP = (
    (0x91000, TABLE_SIZE, (0x880D740, 0x88075B4), (0x880D760, 0x880D778, 0x88075C4)),
    (0xEB000, SCRIPT_SIZE, (0x880D738, 0x8807624), (0x880D770, 0x880D7A0, 0x8807638)),
)


def executable(blob, pending, log=None):
    """The patched EBOOT. `log`: a list that gets one romdiff.py --writes line per write."""
    out = bytearray(blob)
    image = engine.Image(out)
    pending = pending.copy()
    for parent, suffix in SUFFIXES.items():
        if suffix-BASE in pending:
            require(parent-BASE in pending, f"translate parent {parent:#x} with suffix {suffix:#x}")
    fields, texts, moving = {}, {}, {}
    for f in elf_fields(blob):
        addr = BASE+f.pos
        fields[addr] = f
        if f.pos not in pending:
            continue
        raw = texts[addr] = pending.pop(f.pos)
        require(not f.data, f"data edit: {addr:#x}")
        n = capacity(f)
        if addr in SUFFIXES:  # it may run on into the suffix when it ends in the same text
            at = SUFFIXES[addr]-BASE
            tail = pending.get(at, blob[at:blob.index(b"\0", at)])
            if raw[n+1:] == tail and tail:
                image.write(addr, raw[:n+1], "string")
                continue
        if len(raw) > n:
            require(engine.movable(addr), f"EBOOT {addr:#x}: {len(raw)} bytes, slot {n}")
            moving[addr] = raw
        else:
            image.write(addr, raw.ljust(n+1, b"\0"), "string")
    require(not pending, "unknown EBOOT edit")
    engine.condense(image)
    homes = relocate(image, fields, texts, moving)
    copied = {c[0] for c in engine.COPIES}
    engine.copy_stubs(image, {a: homes.get(a, a) for a in copied
                              if a in texts and len(texts[a]) > len(fields[a].raw)})
    engine.months(image, homes)
    engine.nickname_space(image)
    engine.choice_ellipsis(image)
    for pc, before, after in OSK:
        image.put(pc, after, before, writer="name keyboard")
    for old, new, high, low in HEAP:
        for sites, shift, op in ((high, 16, 15), (low, 0, 13)):
            for pc in sites:
                word, = struct.unpack_from("<I", blob, pc-BASE)
                require(word >> 26 == op and word & 65535 == (old >> shift) & 65535, hex(pc))
                image.write(pc, struct.pack("<H", (new >> shift) & 65535), "heap")
    if log is not None:
        log += image.log()
    return bytes(out)


def relocate(image, fields, texts, moving):
    """Give every string that outgrew its slot a new home and repoint it: {old address: new address}.

    A pointer word can name any address. A lui+addiu pair keeps its lui, so such a string goes into the slot of a
    neighbour that only words point at, and the neighbour goes to a cave."""
    refs, homes = engine.refs(), {}
    copied = {c[0] for c in engine.COPIES}

    def cave(addr, raw):
        homes[addr] = at = image.alloc(len(raw)+1)
        image.write(at, raw+b"\0", f"moved {addr:08X}")

    pairs = []
    for addr, raw in sorted(moving.items()):
        words, addiu = refs.get(addr, ([], []))
        if addr in copied:          # read by the copy alone, which tools/engine.py redoes from the new address
            require(not words, f"copied string {addr:#x} has pointer words")
            cave(addr, raw)
        elif addiu:
            pairs.append((addr, raw))
        else:
            cave(addr, raw)
            if addr not in engine.MONTHS:
                engine.repoint(image, addr, homes[addr])
    # neighbours: battle voices and nicknames, both reached through pointer tables only
    spare = [a for a, (words, addiu) in refs.items()
             if words and not addiu and a in fields and a not in copied and a not in moving and a not in SUFFIXES
             and fields[a].box in ("nickname", "battle_voice")]
    for addr, raw in sorted(pairs, key=lambda p: -len(p[1])):
        run = neighbours(fields, spare, addr, len(raw)+1)
        for slot in run:
            spare.remove(slot)
            cave(slot, texts.get(slot, fields[slot].raw))
            engine.repoint(image, slot, homes.pop(slot))
        start, size = run[0], sum(capacity(fields[a])+1 for a in run)
        image.release(start, size)
        image.write(start, raw.ljust(size, b"\0"), f"moved {addr:08X}")
        homes[addr] = start
        engine.repoint(image, addr, start)
    # Nothing reads a moved string's old slot (tools/audit.py): clear the Japanese left in it.
    for addr, home in homes.items():
        if addr in moving and home != addr:
            require(not any(s == addr and p in texts and len(texts[p]) > capacity(fields[p]) and p not in homes
                            for p, s in SUFFIXES.items()), f"a string runs on into the moved {addr:#x}")
            image.write(addr, bytes(capacity(fields[addr])+1), "vacated")
    return homes


def neighbours(fields, spare, addr, need):
    """The smallest run of adjacent spare slots of at least `need` bytes that a lui made for `addr` reaches."""
    best = None
    free = set(spare)
    for start in spare:
        if engine.split(start)[0] != engine.split(addr)[0]:
            continue
        run, size, at = [], 0, start
        while at in free and size < need:
            run.append(at)
            size += capacity(fields[at])+1
            at += capacity(fields[at])+1
        if size >= need and (not best or size < best[0]):
            best = size, run
    require(best, f"no room near {addr:#x} for {need} bytes")
    return best[1]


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
