"""Irem .pak archives (the game's RLE, decompressor at 0x8813A40).

    python -X utf8 tools/pak.py list FILE.pak[.gz]
    python -X utf8 tools/pak.py extract FILE.pak[.gz].. --out DIR

Layout: u32 count, u32 0, count x (8 bytes: u32 key, u16 start, u16 kind), then the entries. An entry starts at
file offset start*256 + (key >> 24). Entry data: byte 0 = 0 means stored, else a token stream. Token =
type nibble, length nibble (length-1), 0-2 extra length bytes; types 0-2 literal, 3-5 byte fill, 6-8 pair fill,
9-B quad fill."""
import argparse
import gzip
import struct
import sys
from pathlib import Path

UNIT = {3: 1, 4: 1, 5: 1, 6: 2, 7: 2, 8: 2, 9: 4, 10: 4, 11: 4}


def decompress(src):
    if not src or src[0] == 0:
        return bytes(src[1:])
    out = bytearray()
    p = 1
    while p < len(src):
        kind, n = src[p] >> 4, src[p] & 15
        p += 1
        if kind > 11:
            break
        for i in range(kind % 3):
            n |= src[p] << (4 + 8 * i)
            p += 1
        n += 1
        if kind < 3:
            out += src[p:p + n]
            p += n
        else:
            unit = UNIT[kind]
            out += src[p:p + unit] * n
            p += unit
    return bytes(out)


def read(path):
    data = Path(path).read_bytes()
    return gzip.decompress(data) if str(path).endswith(".gz") else data


def entries(data):
    """[(key, start offset, kind, raw entry bytes up to the next entry)]"""
    count = struct.unpack_from("<I", data)[0]
    heads = [struct.unpack_from("<IHH", data, 8 + 8 * i) for i in range(count)]
    offs = [start * 256 + (key >> 24) for key, start, _ in heads]
    ends = sorted(set(offs) | {len(data)})
    out = []
    for (key, _, kind), a in zip(heads, offs):
        out.append((key, a, kind, data[a:ends[ends.index(a) + 1]]))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["list", "extract"])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out")
    a = ap.parse_args()
    for f in a.files:
        data = read(f)
        for i, (key, off, kind, raw) in enumerate(entries(data)):
            body = decompress(raw)
            if a.mode == "list":
                print(f"{i:3} key={key:08x} off={off:#x} kind={kind} raw={len(raw)} out={len(body)} {body[:16]!r}")
            else:
                if not a.out:
                    sys.exit("extract needs --out")
                dest = Path(a.out) / f"{Path(f).name.split('.')[0]}_{i:03}.bin"
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(body)
