"""Redraw the game's still graphics in English, from the original disc plus gfx/textures.tsv.

    python -X utf8 tools/gfx.py          write gfx/out/textures/: KEY.png + KEY.gim, icon_*.png
    python -X utf8 tools/gfx.py check    rebuild in memory and prove it: nothing changed outside the rects in the tsv,
                                         no Japanese left uncovered, same byte length, GIM decodes to the PNG

Library: files() -> {key: new bytes}. A key is a texture's (1636_0; ENTRIES gives its pak and entry number) or, for a
loose file, its disc path (/PSP_GAME/USRDIR/umd/icon_game.png), as iso9660.patch() takes it.

gfx/textures.tsv: key, rect (x,y,w,h in the image: the sprite cell or text box the label may change), style (a function
in STYLES), text (\\n = a second line), jp. Message rects are the game's sprite cells (UV table at 0x097E7CAC in RAM,
12-byte records: u, v, w, h, origin), so text must stay inside its cell."""
import functools
import io
import struct
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import check_rom
import iso9660
import pak
from skill import SCRIPTS

sys.path.append(str(SCRIPTS))
import gim  # noqa: E402
import rectcover  # noqa: E402

ROOT = check_rom.ROOT
ROM = ROOT / "rom/Narisokonai Eiyuutan - Taiyou to Tsuki no Monogatari.iso"
TSV = ROOT / "gfx/textures.tsv"
OUT = ROOT / "gfx/out/textures"
FONTS = ROOT / "fonts"
UMD = "/PSP_GAME/USRDIR/umd/"
TEX01 = UMD + "tex01.pak.gz"
ENTRIES = {"1636_0": (TEX01, 0), "1647_0": (TEX01, 11), "1648_0": (TEX01, 12)}  # key: (pak, entry index)


# ---------------------------------------------------------------- sources

@functools.lru_cache(None)
def originals():
    """{key: original bytes}, read from the disc image."""
    want = {r["key"] for r in rows()}
    paths = {ENTRIES[k][0] if k in ENTRIES else k for k in want}
    raw = {}
    with open(ROM, "rb") as f:
        for path, lba, size, _ in iso9660.listing(f):
            if path in paths:
                f.seek(lba * 2048)
                raw[path] = f.read(size)
    out = {}
    for k in want:
        if k in ENTRIES:
            path, n = ENTRIES[k]
            out[k] = pak.decompress(pak.entries(pak.gzip.decompress(raw[path]))[n][3])
        else:
            out[k] = raw[k]
    return out


@functools.lru_cache(None)
def rows():
    out = []
    for n, line in enumerate(TSV.read_text(encoding="utf-8").splitlines(), 1):
        if not line or line.startswith("#"):
            continue
        key, rect, style, text, jp = line.split("\t")
        rect = tuple(int(v) for v in rect.split(","))
        if len(rect) != 4 or style not in STYLES:
            raise ValueError(f"{TSV.name}:{n}: bad rect or style")
        out.append(dict(key=key, rect=rect, style=style, text=text.replace("\\n", "\n"), jp=jp))
    return out


def decode(data):
    """GIM or PNG bytes -> H x W x 4 uint8 array."""
    if data[:4] == b"MIG.":
        w, h, lines = gim.to_rgba(data, gim.parse(data)[0])
        return np.frombuffer(b"".join(lines), np.uint8).reshape(h, w, 4).copy()
    return np.array(Image.open(io.BytesIO(data)).convert("RGBA"))


# ---------------------------------------------------------------- encoders

def encode_gim(data, new):
    """Write the pixels that differ from data's own as the nearest entry of its palette; every other byte stays."""
    img, = gim.parse(data)
    if img.swz or img.fmt not in (4, 5):
        raise ValueError("only linear indexed GIMs are used here")
    pal, cache, out = gim.palette(data, img), {}, bytearray(data)
    pitch = (img.w * img.bpp // 8 + 15) // 16 * 16
    ys, xs = np.nonzero((decode(data) != new).any(2))
    for y, x in zip(ys.tolist(), xs.tolist()):
        i = gim._nearest(pal, tuple(new[y, x].tolist()), cache)
        if img.fmt == 5:
            out[img.pix + y * pitch + x] = i
        else:
            p, sh = img.pix + y * pitch + (x >> 1), 4 * (x & 1)
            out[p] = out[p] & ~(15 << sh) & 255 | i << sh
    return bytes(out)


def _chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def encode_png(data, new):
    """data with its picture replaced: same header and colour chunks, padded to the same length by a private chunk."""
    chunks, p = [], 8
    while p < len(data):
        n = struct.unpack_from(">I", data, p)[0]
        chunks.append((data[p + 4:p + 8], data[p + 8:p + 8 + n]))
        p += 12 + n
    if chunks[0][1][8:] != bytes((8, 2, 0, 0, 0)):
        raise ValueError("expected a plain 8-bit RGB PNG")
    buf = io.BytesIO()
    Image.fromarray(new[..., :3]).save(buf, "PNG", optimize=True)
    tmp, idat, p = buf.getvalue(), b"", 8
    while p < len(tmp):
        n = struct.unpack_from(">I", tmp, p)[0]
        if tmp[p + 4:p + 8] == b"IDAT":
            idat += tmp[p + 8:p + 8 + n]
        p += 12 + n
    head = data[:8] + b"".join(_chunk(k, b) for k, b in chunks if k not in (b"IDAT", b"IEND")) + _chunk(b"IDAT", idat)
    tail = _chunk(b"IEND", b"")
    room = len(data) - len(head) - len(tail)
    if room and room < 12:
        raise ValueError(f"the new PNG is {-room} bytes too long, or leaves no room for a pad chunk")
    return head + (_chunk(b"paDd", bytes(room - 12)) if room else b"") + tail


# ---------------------------------------------------------------- lettering

@functools.lru_cache(None)
def font(name, size, weight=None):
    f = ImageFont.truetype(str(FONTS / name), size)
    if weight:
        f.set_variation_by_axes([weight])
    return f


def halo(cov, diag):
    """Coverage grown by one pixel; diag = how strongly it grows diagonally."""
    p, h, w = np.pad(cov, 1), *cov.shape
    return np.max([p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] * (diag if dx and dy else 1)
                   for dy in (-1, 0, 1) for dx in (-1, 0, 1)], axis=0)


def message(img, rect, text):
    """White 13 px lettering with a hard black outline, centred, 14 px a line, on a transparent texture."""
    x, y, w, h = rect
    f = font("FiraSansCondensed-Medium.ttf", 13)
    lines = text.split("\n")
    if len(lines) * 14 != h:
        raise ValueError(f"{text!r}: one line per 14 px")
    cov = Image.new("L", (w, h))
    for i, line in enumerate(lines):
        tw = f.getlength(line)
        if tw > w - 2:
            raise ValueError(f"{line!r} is {tw:.0f} px wide, the cell holds {w - 2}")
        ImageDraw.Draw(cov).text((round((w - tw) / 2), 14 * i + 10), line, font=f, fill=255, anchor="ls")
    cov = np.array(cov) / 255
    solid = (halo(cov, .6) > .4) | (cov > .1)
    grey = (16 + 239 * cov).round()
    img[y:y + h, x:x + w] = np.where(solid[..., None], np.dstack([grey] * 3 + [np.full_like(grey, 255)]), 0)


# 7 px capitals drawn for these buttons: at this size every outline font turned to mush. Rows from the cap line down.
GLYPHS = {
    " ": "..",
    "D": "###. #..# #..# #..# #..# #..# ###.",
    "E": "### #.. #.. ### #.. #.. ###",
    "G": ".### #... #... #.## #..# #..# .###",
    "L": "#... #... #... #... #... #... ####",
    "O": ".##. #..# #..# #..# #..# #..# .##.",
    "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "U": "#..# #..# #..# #..# #..# #..# .##.",
    "a": ".... .... .##. ...# .### #..# .###",
    "d": "...# ...# .### #..# #..# #..# .###",
    "e": ".... .... .##. #..# #### #... .###",
    "f": ".## #.. ### #.. #.. #.. #..",
    "i": "# . # # # # #",
    "k": "#... #... #..# #.#. ##.. #.#. #..#",
    "l": "# # # # # # #",
    "m": "..... ..... ####. #.#.# #.#.# #.#.# #.#.#",
    "n": ".... .... ###. #..# #..# #..# #..#",
    "o": ".... .... .##. #..# #..# #..# .##.",
    "p": ".... .... ###. #..# #..# #..# ###. #... #...",
    "r": "... ... #.# ##. #.. #.. #..",
    "t": "... #.. ### #.. #.. #.. .##",
    "w": "..... ..... #.#.# #.#.# #.#.# #.#.# .#.#.",
    "x": "... ... #.# #.# .#. #.# #.#",
}


def glyph_run(text):
    cols = []
    for i, c in enumerate(text):
        g = GLYPHS[c].split()
        g += ["." * len(g[0])] * (9 - len(g))
        if text[max(i - 1, 0):i + 1] == "Ta":  # kern
            cols.pop()
        cols += [[ch == "#" for ch in col] for col in zip(*g)] + [[False] * 9]
    return np.array(cols[:-1], float).T


def button(img, rect, text):
    """Field action button: repaint the art the Japanese covered, then the label over it, dark brown outline."""
    x, y, w, h = rect
    sx, sy = max((o for o in CLEAN if o[0] <= x and o[1] <= y), key=lambda o: (o[1], o[0]))
    cell = img[sy:sy + 32, sx:sx + 50]
    before = cell.copy()
    CLEAN[sx, sy](cell)
    run = glyph_run(text)
    lx, base = LABEL[sx, sy]
    if lx + run.shape[1] >= x - sx + w:
        raise ValueError(f"{text!r} is {run.shape[1]} px wide: too long for its button")
    cov = np.zeros(cell.shape[:2])
    cov[base - 7:base + 2, lx:lx + run.shape[1]] = run
    edge = halo(cov, .7)[..., None]
    rgb = cell[..., :3] * (1 - edge) + np.array((52, 38, 36)) * edge
    rgb = rgb * (1 - cov[..., None]) + 255 * cov[..., None]
    cell[..., :3] = rgb.round()
    keep = np.ones(cell.shape[:2], bool)
    keep[y - sy:y - sy + h, x - sx:x - sx + w] = False
    cell[keep] = before[keep]


# Cell origin -> label's left edge and the row under its baseline. The game draws a 19x16 circle button over cell
# x 30-48, y 6-21, so labels end by x 32.
LABEL = {(0, 0): (5, 24), (53, 0): (3, 24), (105, 0): (4, 24), (156, 0): (14, 24), (0, 32): (3, 23), (53, 32): (3, 23)}


def plate(c, x0, x1, y0, y1, frame=24):
    """Blue plate (rows above frame) or its lower frame, copied from the untouched right of the same button."""
    for yy in range(y0, y1):
        for xx in range(x0, x1):
            c[yy, xx] = c[yy, 36 + xx % 4 if yy < frame else 32]


def trunk(c, x0, x1, src):
    """Tree trunk under the label: its top rows again, below the visible part."""
    for yy, s in zip(range(17, 26), (15, 14, 3, 4, 5, 6, 7, 8, 9)):
        for xx in range(x0, x1):
            c[yy, xx] = c[s, src + (xx - x0) % 6]


def rail(c, x, y0):
    c[y0:25, x:x + 3] = c[4, 3:6]
    c[25, x:x + 3] = c[25, 3]


def rungs(c, x0, x1):
    plate(c, x0, x1, 16, 26, 23)
    for yy, s in ((18, 13), (19, 14), (20, 15)):
        c[yy, x0:x1] = c[s, 6]


def clean_talk(c):
    chin = c[16, 7:19].copy()
    plate(c, 5, 31, 16, 27)
    plate(c, 23, 31, 15, 16)
    c[16, 7:19] = chin
    c[16:23, 4] = c[14, 4]


def clean_examine(c):
    handle = [(yy, xx, c[yy, xx].copy()) for yy, x1 in ((16, 10), (17, 9), (18, 8), (19, 7)) for xx in range(5, x1)]
    plate(c, 4, 32, 16, 27)
    plate(c, 24, 32, 14, 16)
    c[16:23, 3] = c[14, 3]
    for yy, xx, v in handle:
        c[yy, xx] = v


def clean_down(c):
    feet = c[16, 14:21].copy()
    plate(c, 15, 25, 17, 21)
    plate(c, 15, 29, 21, 27)
    trunk(c, 2, 15, 3)
    plate(c, 3, 15, 26, 27)
    c[17, 14:21] = feet
    c[18, 14:21] = c[12, 22]


def clean_up(c):
    plate(c, 24, 33, 16, 18)
    plate(c, 17, 33, 18, 27)
    trunk(c, 4, 17, 5)
    plate(c, 5, 17, 26, 27)
    c[18, 16:23] = c[10, 24]


def clean_get_off(c):
    plate(c, 14, 29, 16, 26, 23)
    rungs(c, 6, 11)
    rail(c, 3, 16)
    rail(c, 11, 16)
    c[16, 14:24] = c[6, 23]


def clean_ladder(c):
    legs = c[16:19, 19:24].copy()
    plate(c, 14, 34, 16, 26, 23)
    plate(c, 30, 34, 15, 16)
    rungs(c, 6, 11)
    rail(c, 11, 16)
    c[16:19, 19:24] = legs


CLEAN = {(0, 0): clean_talk, (53, 0): clean_examine, (105, 0): clean_down, (156, 0): clean_up,
         (0, 32): clean_get_off, (53, 32): clean_ladder}


@functools.lru_cache(None)
def icon_background():
    """The icons' shared picture without a subtitle: where two of the three agree, else diffused from the pixels
    around (they are identical outside the subtitles)."""
    a = np.stack([decode(originals()[k])[..., :3].astype(int) for k in sorted(originals()) if k.endswith(".png")])
    differ = (a != a[0]).any(axis=(0, 3))
    bg, known = a[0].astype(float), ~differ
    ys, xs = np.nonzero(differ)
    box = slice(ys.min() - 1, ys.max() + 2), slice(xs.min() - 1, xs.max() + 2)

    def paper(v):  # neither lettering (grey: the paper and its sketch lines are green) nor the pixels beside it
        ink = (v.min(-1) < 100) | (v[..., 1] - v[..., ::2].max(-1) < 15)
        return halo(ink.astype(float), 0) == 0
    known[box] = False
    for i, j in ((0, 1), (0, 2), (1, 2)):
        same = (a[i] == a[j]).all(-1) & paper(a[i])
        take = np.zeros_like(known)
        take[box] = (same & ~known)[box]
        bg[take] = a[i][take]
        known |= take
    while not known.all():
        p, k = np.pad(bg * known[..., None], ((1, 1), (1, 1), (0, 0))), np.pad(known.astype(float), 1)
        s = sum(p[1 + dy:81 + dy, 1 + dx:145 + dx] for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)))
        n = sum(k[1 + dy:81 + dy, 1 + dx:145 + dx] for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)))
        fill = ~known & (n > 0)
        bg[fill] = s[fill] / n[fill][:, None]
        known |= fill
    return bg


def subtitle(img, rect, text):
    """Save-data icon subtitle: heavy white rounded lettering with a black outline, centred."""
    x, y, w, h = rect
    z = 8
    f = font("MPLUSRounded1c-Black.ttf", 11 * z)
    big = [Image.new("L", (w * z, h * z)) for _ in range(2)]
    for im, stroke in zip(big, (0, round(1.3 * z))):
        ImageDraw.Draw(im).text((w * z / 2, 11 * z), text, font=f, fill=255, anchor="ms", stroke_width=stroke)
    fill, edge = (np.array(im.resize((w, h), Image.BOX))[..., None] / 255 for im in big)
    bg = icon_background()[y:y + h, x:x + w]
    img[y:y + h, x:x + w, :3] = ((bg * (1 - edge) + 12 * edge) * (1 - fill) + 255 * fill).round()


STYLES = {"message": message, "button": button, "subtitle": subtitle}


# ---------------------------------------------------------------- build and check

@functools.lru_cache(None)
def files():
    """{texture key or disc path: new bytes}"""
    out = {}
    for key in dict.fromkeys(r["key"] for r in rows()):
        data = originals()[key]
        img = decode(data)
        for r in rows():
            if r["key"] == key:
                STYLES[r["style"]](img, r["rect"], r["text"])
        out[key] = (encode_gim if key in ENTRIES else encode_png)(data, img)
    return out


def write():
    OUT.mkdir(parents=True, exist_ok=True)
    for key, data in files().items():
        name = key.rsplit("/", 1)[-1]
        if key in ENTRIES:
            (OUT / f"{name}.gim").write_bytes(data)
            Image.fromarray(decode(data)).save(OUT / f"{name}.png")
        else:
            (OUT / name).write_bytes(data)
    print(f"{OUT.relative_to(ROOT)}: {len(files())} images")


def check():
    write()
    bad = []
    for key, data in files().items():
        old, name = originals()[key], key.rsplit("/", 1)[-1]
        rects = [r["rect"] for r in rows() if r["key"] == key]
        a, b = decode(old), decode(data)
        spill = rectcover.outside(*([[tuple(p) for p in line] for line in v.tolist()] for v in (a, b)), rects)
        if spill:
            bad.append(f"{key}: {len(spill)} pixels changed outside the rects, first {spill[0]}")
        inside = np.zeros(a.shape[:2], bool)
        for x, y, w, h in rects:
            inside[y:y + h, x:x + w] = True
        if rows_style(key) == "message" and (a[..., 3] > 0)[~inside].any():
            bad.append(f"{key}: Japanese outside the rects")
        if rows_style(key) == "subtitle":
            others = [decode(originals()[k]) for k in originals() if k.endswith(".png")]
            if any((o != a).any(2)[~inside].any() for o in others):
                bad.append(f"{key}: Japanese outside the rects")
        if len(data) != len(old):
            bad.append(f"{key}: {len(data)} bytes, the original has {len(old)}")
        if key in ENTRIES:
            i, j = gim.parse(old)[0], gim.parse(data)[0]
            if vars(i) != vars(j) or old[:i.pix] != data[:i.pix] or old[i.pix_end:] != data[i.pix_end:]:
                bad.append(f"{key}: header or palette changed")
            if (np.array(Image.open(OUT / f"{name}.png")) != decode((OUT / f"{name}.gim").read_bytes())).any():
                bad.append(f"{key}: the GIM does not decode to the PNG")
        else:
            i, j = (Image.open(io.BytesIO(d)) for d in (old, data))
            if (i.size, i.mode, i.info) != (j.size, j.mode, j.info):
                bad.append(f"{key}: PNG format changed")
        print(f"{name}: {len(rects)} labels, {int((a != b).any(2).sum())} pixels changed, {len(data)} bytes")
    print("\n".join(bad) or "ok")
    return 1 if bad else 0


def rows_style(key):
    return next(r["style"] for r in rows() if r["key"] == key)


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        sys.exit(check())
    if sys.argv[1:]:
        sys.exit(__doc__)
    write()
