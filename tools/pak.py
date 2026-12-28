"""Irem .pak archives (the game's RLE, decompressor at 0x8813A40).

    python -X utf8 tools/pak.py list FILE.pak[.gz]
    python -X utf8 tools/pak.py extract FILE.pak[.gz].. --out DIR

Layout: u32 count, u32 0, count x (8 bytes: u32 key, u16 start, u16 padding), then the entries. An entry starts at
file offset start*256 + (key >> 24). Entry data: byte 0 = 0 means stored, else a token stream. Token =
type nibble, length nibble (length-1), 0-2 extra length bytes; types 0-2 literal, 3-5 byte fill, 6-8 pair fill,
9-B quad fill."""
import argparse
import gzip
import struct
import sys
import zlib
from pathlib import Path

UNIT = {3: 1, 4: 1, 5: 1, 6: 2, 7: 2, 8: 2, 9: 4, 10: 4, 11: 4}


def decompress(src, layout=None):
    """Optionally save run boundaries (unit size, count) for an exact re-encode."""
    if src[0] == 0:
        return bytes(src[1:])
    if src[0] != 1:
        raise ValueError("bad pak compression flag")
    out = bytearray()
    p = 1
    while p < len(src):
        kind, n = src[p] >> 4, src[p] & 15
        p += 1
        if kind > 11:
            raise ValueError(f"bad RLE token at {p - 1:#x}")
        for i in range(kind % 3):
            n |= src[p] << (4 + 8 * i)
            p += 1
        n += 1
        unit = UNIT.get(kind, 0)
        if layout is not None:
            layout.append((unit, n))
        if not unit:
            out += src[p:p + n]
            p += n
        else:
            out += src[p:p + unit] * n
            p += unit
    if p != len(src):
        raise ValueError("truncated RLE payload")
    return bytes(out)


def encode(body, layout=None):
    """New entries can be stored verbatim. Replay the original runs for unchanged entries."""
    if layout is None:
        return b"\0" + body
    out = bytearray(b"\1")
    pos = 0
    kinds = {0: 0, 1: 3, 2: 6, 4: 9}
    for unit, count in layout:
        n = count - 1
        extra = (n >= 16) + (n >= 4096)
        out.append((kinds[unit] + extra) << 4 | (n & 15))
        if extra:
            out += (n >> 4).to_bytes(extra, "little")
        chunk = body[pos:pos + (unit or count)]
        if unit and chunk * count != body[pos:pos + unit * count]:
            raise ValueError("body no longer matches RLE layout")
        out += chunk
        pos += (unit or 1) * count
    if pos != len(body):
        raise ValueError("RLE layout does not cover the entry")
    return bytes(out)


def read(path):
    data = Path(path).read_bytes()
    return gzip.decompress(data) if str(path).endswith(".gz") else data


def entries(data):
    """[(key, start offset, padding length, encoded entry without padding)]"""
    count, reserved = struct.unpack_from("<II", data)
    if reserved:
        raise ValueError("unexpected pak header")
    heads = [struct.unpack_from("<IHH", data, 8 + 8 * i) for i in range(count)]
    offs = [start * 256 + (key >> 24) for key, start, _ in heads]
    out = []
    for (key, _, pad), a, end in zip(heads, offs, offs[1:] + [len(data)]):
        if a % 16 or pad >= 16 or a >= end - pad or any(data[end - pad:end]):
            raise ValueError(f"bad pak entry at {a:#x}")
        out.append((key, a, pad, data[a:end - pad]))
    return out


def header(data):
    return data[:8 + 8 * struct.unpack_from("<I", data)[0]]


def rebuild(data, edits=None):
    """Rebuild a pak from decoded entries. Edits map zero-based indices to new payloads."""
    pending = dict(edits or {})
    items = entries(data)
    table = bytearray(struct.pack("<II", len(items), 0))
    start = 8 + 8 * len(items)
    body = bytearray(-start % 16)
    for i, (key, _, _, raw) in enumerate(items):
        if i in pending:
            packed = encode(pending.pop(i))
        else:
            layout = [] if raw[0] else None
            packed = encode(decompress(raw, layout), layout)
            if packed != raw:
                raise ValueError(f"entry {i} did not round-trip")
        offset = start + len(body)
        pad = -len(packed) % 16
        table += (key & 0xffffff).to_bytes(3, "little") + offset.to_bytes(3, "little")
        table += struct.pack("<H", pad)
        body += packed + bytes(pad)
    if pending:
        raise ValueError(f"unknown pak entry {min(pending)}")
    return bytes(table + body)


def pack_gzip(original, data):
    """Preserve the filename, timestamp and original DEFLATE stream when possible."""
    if original[:4] != b"\x1f\x8b\x08\x08":
        raise ValueError("unexpected gzip flags")
    start = original.index(0, 10) + 1
    stream = original[start:-8]
    if zlib.decompress(stream, wbits=-15) != data:
        stream = zlib.compress(data, level=6, wbits=-15)
    return original[:start] + stream + struct.pack("<II", zlib.crc32(data), len(data))


def rebuild_phead(data, headers):
    """Re-emit the original sequence of headers, including repeated references."""
    out = bytearray()
    pos = 0
    while pos < len(data):
        old = header(data[pos:])
        out += headers[old]
        pos += len(old)
    return bytes(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["list", "extract"])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out")
    a = ap.parse_args()
    for f in a.files:
        data = read(f)
        for i, (key, off, pad, raw) in enumerate(entries(data)):
            body = decompress(raw)
            if a.mode == "list":
                print(f"{i:3} key={key:08x} off={off:#x} pad={pad} raw={len(raw)} out={len(body)} {body[:16]!r}")
            else:
                if not a.out:
                    sys.exit("extract needs --out")
                dest = Path(a.out) / f"{Path(f).name.split('.')[0]}_{i:03}.bin"
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(body)
