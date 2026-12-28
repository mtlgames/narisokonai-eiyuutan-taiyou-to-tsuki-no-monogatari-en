"""Physical text fields in the original ULJS00177 tables, executable and system metadata."""
import struct
from dataclasses import dataclass

import scr

BASE = 0x08803000  # ELF virtual address minus file offset


@dataclass(frozen=True)
class Field:
    pos: int                  # file offset of first character, not the length byte
    raw: bytes
    box: str
    storage: str = "u8"
    capacity: int = 0         # bytes before terminator, not a measured width
    encoding: str = "cp932"
    data: bool = False


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fixed(blob, pos, width, box, encoding="cp932", data=False):
    region = blob[pos:pos + width]
    raw, zero, pad = region.partition(b"\0")
    require(len(region) == width and zero and not any(pad), f"bad padding at {pos:#x}")
    return Field(pos, raw, box, "nul", width - 1, encoding, data)


# Absolute u24 links followed by the loader, including empty sections.
SECTIONS = (0, 2644, 13527, 13530, 15088, 15091, 15094, 251853, 255410, 256019,
            256348, 256676, 264731, 267456, 268011, 268015, 336900)


def sol_fields(blob):
    def u16(at):
        return struct.unpack_from("<H", blob, at)[0]

    def string(box, capacity=255):
        nonlocal p
        n = blob[p]
        p += 1
        require(n <= capacity and p+n <= len(blob), f"bad length at {p-1}")
        field = Field(p, blob[p:p+n], box, capacity=capacity)
        p += n
        return field

    for a, b in zip(SECTIONS, SECTIONS[1:]):
        require(int.from_bytes(blob[a:a+3], "little") == b, f"bad section link at {a}")
    p = 5
    for _ in range(u16(3)):
        yield string("name")
    require(p == 2644, "name table end")
    p = 264736
    for _ in range(u16(p-2)):
        yield fixed(blob, p, 24, "place")
        p += 34  # 5 more u16s
    require(p == 267456, "place table end")

    # Mode 14, 0883CDF8..D064. Variable-length lists precede the item dictionary.
    p = 268026
    for index in range(2):
        count = u16(p)
        p += 2
        for _ in range(count):
            p += 1 + 2 * blob[p]
        if index == 0:
            require(p == 275711, "item list end")
            p += 1  # single flag at 0883CE20
    require(p == 276543, "item prelude")
    p += 2 + 26 * u16(p)
    p += 1 + 4 * blob[p]
    p += 1 + 44 * blob[p]
    require(p == 278417, "item dictionary start")
    while p < 336900:
        p += 2  # sparse id, not a count
        yield string("item", 59)
        yield string("help", 59)
        p += 52  # 26 attribute words
    require(p == 336900, "item dictionary end")
    p += 3 + 2 * scr.OPS + 10
    p += 1 + 4 * blob[p]
    require(p == 337554, "message table start")
    p += 2
    for _ in range(u16(p-2)):
        yield string("message", 69)
    require(p == 343751, "message table end")

    # Numeric tables end with 224 words. The last loader loop ends exactly at EOF.
    p = 583833 + 2 * u16(3)
    p += 1
    for _ in range(blob[p-1]):
        p += 1  # id
        yield string("quest", 63)
        for _ in range(3):
            yield string("quest_detail", 63)
        p += 7  # two u16s and three bytes
    require(p == len(blob), "quest table end")


# Half-open RAM ranges. Walk every string, including ASCII, empty padding and symbols.
POOLS = (
    (0x088F3344, 0x088F3A4C, "system"),
    (0x088F476C, 0x088F49EC, "save"),
    (0x088F4AA0, 0x088F4AF4, "name_entry"),
    (0x088F606C, 0x088F61F4, "menu"),
    (0x088F61F4, 0x088F67A4, "nickname"),
    (0x088F67A4, 0x088F680C, "menu"),
    (0x088F7220, 0x088F7224, "menu"),
    (0x088F75AC, 0x088F78C0, "equipment"),
    (0x088F7BB4, 0x088F7ED0, "system"),
    (0x0893F4F8, 0x08940584, "bestiary"),
    (0x08940584, 0x089406C4, "hero"),
    (0x08940DC8, 0x08940E24, "travel"),
    (0x08941320, 0x08941414, "system"),
    (0x08941808, 0x08941AA4, "battle"),
    (0x08943224, 0x08943250, "digits"),
    (0x089433B0, 0x08943838, "battle_voice"),
    (0x089440E0, 0x089440EC, "battle"),
    (0x0894415C, 0x089441EC, "command"),
    (0x0894428C, 0x08944564, "command"),
    (0x089448F0, 0x08944E8C, "battle"),
    (0x08946EF8, 0x08947120, "system"),
    (0x08949BE8, 0x08949C00, "symbols"),
)
# Not translation targets: paths, file modes, interpreter tokens, button and font maps.
DATA = {0x088F3548, 0x088F3550, 0x088F3558, 0x088F3564, 0x088F3568,
        0x088F67B0, 0x088F67BC, 0x088F67C8, 0x088F67CC, 0x088F67D0,
        0x088F67F0, 0x088F67F4, 0x088F67F8, 0x088F6808, 0x089441C4,
        0x089441E0, 0x08946FA4, 0x08949BE8}

# Suffix pooling by the linker. These entry points need independent pointers on relocation.
SUFFIXES = {
    0x088F61B0: 0x088F61B8,  # %d
    0x089404B0: 0x089404B8,  # interpreter compares %K
    0x08941820: 0x08941824,
    0x0894182C: 0x08941830,
    0x08941A64: 0x08941A6C,
    0x08943508: 0x08943514,
    0x08944520: 0x08944530,
}


def elf_fields(blob):
    for start, end, box in POOLS:
        p = start
        while p < end:
            zero = blob.index(0, p-BASE, end-BASE) + BASE
            nxt = (zero + 4) & ~3
            require(nxt <= end and zero > p, f"pool boundary at {p:#x}")
            yield fixed(blob, p-BASE, nxt-p, box, "utf8" if box == "save" else "cp932", p in DATA)
            if p in SUFFIXES:
                q = SUFFIXES[p]
                require(p < q < zero, f"invalid suffix {q:#x}")
                yield Field(q-BASE, blob[q-BASE:zero-BASE], box, "suffix", data=q == 0x089404B8)
            p = nxt
    for i in range(10):
        for j in range(2):
            yield fixed(blob, 0x088F6884-BASE + 160*i + 20*j, 20, "trait")
    for i in range(12):
        yield fixed(blob, 0x088F6EB4-BASE + 5*i, 5, "month")


def title_field(blob):
    keys, values, count = struct.unpack_from("<III", blob, 8)
    for i in range(count):
        key, fmt, size, width, offset = struct.unpack_from("<HHIII", blob, 20+16*i)
        if blob[keys+key:keys+key+6] == b"TITLE\0":
            title = fixed(blob, values+offset, width, "disc_title", "utf8")
            require(fmt == 0x204 and len(title.raw)+1 == size, "SFO TITLE encoding/length")
            return title
    raise ValueError("missing SFO TITLE")
