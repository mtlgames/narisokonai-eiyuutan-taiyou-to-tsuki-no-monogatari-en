"""movie_credits.py: end_roll.pmf with the credits in English (a library, run by movies.py). The words: gfx/credits.tsv.

Three parts, all measured on the original (frame numbers count from 0):
- 150-245 the word Cast on black, faded in and out.
- 240-4200 sixteen cast cards. Cards 1-10 come every 300 frames; their picture stands still while the text is there, and
  the frames after the text has gone show it clean. The characters fly in from the left and stand up; they fade out one
  after the other. On cards 11-16 whole lines slide in (CURVE_A, CURVE_B) while the art still moves or fades: the
  picture under the Japanese is rebuilt from frames without the text there (movie_draw.rebuilt). On cards 11 and 12 a
  second figure slides over the first: the two layers are taken apart and put together again for each frame (Card.layers).
- 4270-8399 the staff roll: SPEED px a frame in whole pixels, over ten sepia stills of 390 frames. A still grows from
  twice its size to full size as it fades in (30 frames) and back as it fades out, so every background is computed from
  one clean plate per still, the median of what each pixel shows when no text is on it."""
import functools
import warnings

import cv2
import numpy as np

import movie_draw as draw
import pmf

MOVIES = ("end_roll",)
TSV = draw.ROOT / "gfx/credits.tsv"
TUNE = "animation"

# ---- the cast cards

NAME, ACTOR = ("FiraSansCondensed-Medium.ttf", 22), ("FiraSansCondensed-Medium.ttf", 26)      # cards 1-10, 15, 16
ROLE, VOICE = ("FiraSansCondensed-Medium.ttf", 18), ("FiraSansCondensed-Medium.ttf", 23)      # cards 11-14, four or eight names
TITLE = "FiraSansCondensed-MediumItalic.ttf", 14
CARD = 300                      # frames from one card to the next; card k starts at 240 + 300 (k - 1)
TEXT = 136, 270                 # first frame of a card with text, last frame that still shows the clean picture
CLEAN = 268, 271                # frames of a card without its text
IN = (136, 166), (138, 180)     # when the two lines fly in, frames of the card
OUT = (242.8, 248.2), (250.2, 257)      # when the first and the last character are half gone
LEFT = (240, 268), (47, 76)     # x of the two lines on odd and even cards
HEIGHT = 122, 160               # their middle
FADE = 8                        # frames one character takes to go
TAIL = 14                       # frames after which nothing of the last Japanese character is left

CURVE_A = 0, 2, 6, 12, 21, 32, 47, 66, 89, 117, 152, 196, 252, 329, 420, 520    # px from its place, frames before it is there
CURVE_B = 0, 2, 9, 21, 39, 65, 101, 151, 221, 328, 520
# per line: x, middle, style, the frame it stands still, the side it comes from, when first and last character are half gone
GROUPS = {
    11: (CURVE_A, [(14, 197, ROLE, 3277, 1, 3364, 3369), (23, 232, VOICE, 3292, 1, 3372, 3377),
                   (298, 197, ROLE, 3307, -1, 3363, 3367.5), (319, 232, VOICE, 3322, -1, 3370, 3375.5)]),
    12: (CURVE_A, [(52, 194, ROLE, 3427, 1, 3513, 3520), (73, 230, VOICE, 3442, 1, 3523, 3527.5),
                   (261, 194, ROLE, 3457, -1, 3513, 3520), (271, 230, VOICE, 3472, -1, 3523, 3527.5)]),
    13: (CURVE_B, [(10, 122, ROLE, 3628, 1, 3693, 3698), (30, 158, VOICE, 3632, 1, 3698.5, 3701),
                   (261, 122, ROLE, 3635, 1, 3710, 3713.5), (277, 158, VOICE, 3639, 1, 3713.5, 3716.5),
                   (13, 204, ROLE, 3640, 1, 3701, 3704.5), (28, 240, VOICE, 3644, 1, 3705, 3708),
                   (261, 204, ROLE, 3647, 1, 3716.5, 3720), (278, 240, VOICE, 3651, 1, 3720.5, 3723.5)]),
    14: (CURVE_B, [(16, 122, ROLE, 3837, 1, 3903, 3907), (31, 158, VOICE, 3841, 1, 3907.5, 3910),
                   (256, 122, ROLE, 3844, 1, 3918, 3921), (272, 158, VOICE, 3848, 1, 3922, 3925),
                   (16, 208, ROLE, 3849, 1, 3910, 3914), (31, 244, VOICE, 3853, 1, 3914.5, 3918),
                   (260, 208, ROLE, 3856, 1, 3925, 3928), (276, 244, VOICE, 3860, 1, 3929.5, 3932)]),
    15: (CURVE_B, [(276, 130, NAME, 4005, 1, 4053, 4059), (290, 166, ACTOR, 4015, 1, 4062, 4067.5)]),
    16: (CURVE_B, [(52, 54, NAME, 4106.6, -1, 4173, 4174), (67, 88, ACTOR, 4110, -1, 4175, 4176.5),
                   (67, 124, ACTOR, 4113.3, -1, 4177, 4179), (67, 160, ACTOR, 4116.6, -1, 4179.5, 4181.5),
                   (67, 196, ACTOR, 4120, -1, 4182, 4185), (67, 232, ACTOR, 4123.3, -1, 4185.5, 4187.5)])}
JP_WIDTH = {11: (218, 178, 78, 135), 12: (171, 100, 188, 138), 13: (219, 142, 219, 169, 199, 160, 179, 162),
            14: (225, 133, 222, 141, 222, 140, 220, 132), 15: (139, 133), 16: (65, 102, 133, 133, 163, 132)}
# per card: a frame at rest with all its text; frames that show its art without the text there
REST = {11: 3340, 12: 3490, 13: 3680, 14: 3885, 15: 4035, 16: 4145}
KEYS = {13: (3617,), 14: (3826,), 15: (3996,), 16: (4099,)}
BEFORE = {13: (3617,), 14: (3826,), 15: (3996,)}        # what the layers in front hide later
SLIDES = 11, 12, 15             # cards whose art moves sideways under the text
REACH = 260
# cards of two layers, one sliding over the other: (the frame it stands still, px a frame until then, px a frame on the
# way out) of the back and of the front, the frame both leave, the frames that show the back alone, the front's first frame
LAYERS = {11: ((3270, 21.0, -12.5), (3300, -19.5, 10.55), 3360, (3257, 3277), 3280),
          12: ((3420, 17.45, -9.83), (3450, -17.23, 8.11), 3510, (3407, 3425), 3427)}
ZERO = np.float32([draw.BLACK, 128, 128])
TOP = 160                       # the layers are taken apart from this row down
EMPTY = {11: (267, 148), 12: (300, 236)}        # the front has nothing left of these columns, at row TOP and at the last row
SIDE = 240                    # px the layers' canvases go on to the left and right of the screen

# ---- the staff roll

ROLL = 4270                     # first frame of the scroll's count
SPEED, PHASE, STOP = 1.57299, 0.62, 6355        # px a frame; where the last line stays
ROW, FIRST = 21.006, 274.5      # line r stands at FIRST + ROW * r of the strip
CUTS = 4350, 4740, 5130, 5520, 5910, 6300, 6690, 7080, 7470, 7860, 8250
ZOOM = 30                       # frames of a fade, in which the still goes from 2 x to 1 x or back
CENTRE = 239.5, 135.5
END = 8370.2, 8399.2            # the last line fades out
ROLL_STYLE = "FiraSansCondensed-MediumItalic.ttf", 14
RIGHT = 470                     # no text goes past this


def ramp(x):
    return float(np.clip(x, 0, 1))


@functools.cache
def style(kind):
    return draw.Style(*kind)


@functools.cache
def words():
    """({card: [line, ...]}, [(row, x or None, text)])."""
    cards, roll = {}, []
    for _, en, where, _ in draw.rows(TSV, 4):
        kind, a, *b = where.split()
        if kind == "card":
            card, line = map(int, a.split("."))
            if len(cards.setdefault(card, [])) != line - 1:
                raise ValueError(f"credits.tsv: {where} is out of order")
            cards[card].append(en)
        else:
            roll.append((int(a), None if b[0] == "c" else int(b[0]), en))
    want = {0: 1, **{k: 2 for k in range(1, 11)}, **{k: len(v[1]) for k, v in GROUPS.items()}}
    if {k: len(v) for k, v in cards.items()} != want:
        raise ValueError(f"credits.tsv: lines per card {[(k, len(v)) for k, v in cards.items()]}")
    return cards, roll


class Line:
    """One line of a card as separate characters, each cut out with room for its slant."""
    PAD = 12

    def __init__(self, text, kind, x, middle):
        s = style(kind)
        self.x = x = min(x, RIGHT - s.width(text))      # a long name starts a little further left
        if x < 0:
            raise ValueError(f"credits.tsv: '{text}' is {s.width(text):.0f} px wide")
        self.base, self.width = middle + s.cap / 2, s.width(text)
        self.high, self.row0 = 44, int(middle) - 22
        self.chars = []
        for i, c in enumerate(text):
            if c != " ":
                left = x + s.width(text[:i + 1]) - s.width(c)
                wide = int(s.width(c)) + 2 * self.PAD
                at = int(left) - self.PAD
                big = s.text(c, left - at, self.base - self.row0, (self.high, wide))
                self.chars.append((at, big, i / max(1, len(text) - 1)))

    def draw(self, ink, pose):
        """Add the line to an ink map; pose(u) -> (dx, slant, strength) for the character at u (0 first, 1 last)."""
        for at, big, u in self.chars:
            dx, slant, strength = pose(u)
            if strength <= 0:
                continue
            room = int(abs(slant) * 30) + 2
            whole = int(np.floor(dx))
            wide = big.shape[1] // draw.SS + 2 * room
            m = np.float32([[1, -slant, (room + dx - whole + slant * (self.base - self.row0)) * draw.SS], [0, 1, 0]])
            small = draw.shrink(cv2.warpAffine(big, m, (wide * draw.SS, big.shape[0]), flags=cv2.INTER_LINEAR)) * strength
            x0, y0 = at - room + whole, self.row0
            xa, xb, ya, yb = max(0, x0), min(draw.W, x0 + wide), max(0, y0), min(draw.H, y0 + self.high)
            if xa < xb:
                np.maximum(ink[ya:yb, xa:xb], small[ya - y0:yb - y0, xa - x0:xb - x0], out=ink[ya:yb, xa:xb])


def lettering(poses):
    """(ink, shade) of [(Line, pose)]."""
    ink = np.zeros((draw.H, draw.W), np.float32)
    for line, pose in poses:
        line.draw(ink, pose)
    return ink, draw.edge(ink, 0.6, (0, 0), 1.0, 1)


def gone(n, u, first, last):
    """How much of the character at u is left at frame n of the fade-out."""
    return ramp(0.5 - (n - first - u * (last - first)) / FADE)


@functools.cache
def card_lines(k):
    text = words()[0][k]
    if k in GROUPS:
        return [Line(t, kind, x, mid) for t, (x, mid, kind, *_) in zip(text, GROUPS[k][1])]
    return [Line(t, kind, x, mid) for t, kind, x, mid in zip(text, (NAME, ACTOR), LEFT[(k + 1) % 2], HEIGHT)]


def simple_card(k, n):
    """Letters of card 1-10 at frame n of the card."""
    out = []
    for line, (t0, t1), ends in zip(card_lines(k), IN, OUT):
        far = min(75, 0.55 * line.width)        # short words keep their order on the way

        def pose(u, t0=t0, t1=t1, ends=ends, far=far):
            start = t0 + u * (t1 - t0) * 0.35
            rest = (1 - ramp((n - start) / ((t1 - t0) * 0.65))) ** 2        # 1 at the start, 0 in place
            return -far * rest, 0.9 * rest, min(ramp((n - t0 + 1) / 16), gone(n, u, *ends))
        out.append((line, pose))
    return lettering(out)


def offset(curve, before):
    """px from its place, so many frames before a line stands still; None while it is out of sight."""
    if before <= 0:
        return 0.0
    if before >= len(curve) - 1:
        return None
    return float(np.interp(before, range(len(curve)), curve))


def group_card(k, n):
    curve, places = GROUPS[k]
    out = []
    for line, (_, _, _, rest, side, first, last) in zip(card_lines(k), places):
        dx = offset(curve, rest - n)
        if dx is not None:
            out.append((line, lambda u, dx=dx, s=side, f=first, e=last: (s * dx, 0.0, gone(n, u, f, e))))
    return lettering(out)


def group_span(k):
    """First and last frame with text on a card 11-16."""
    curve, places = GROUPS[k]
    return (int(min(p[3] for p in places)) - len(curve) + 1, int(max(p[6] for p in places)) + TAIL)


class Card:
    """The clean picture of cards 11-16."""

    def __init__(self, k, look):
        self.k, self.look = k, look
        self.span = group_span(k)
        self.boxes, rest = [], look(REST[k])
        y = rest[..., 0].astype(np.uint8)
        grey = 1.2 * np.abs(rest[..., 1:] - 128).sum(2)
        strokes = cv2.morphologyEx(y, cv2.MORPH_TOPHAT, np.ones((9, 9), np.uint8)) - grey > 45
        strokes = cv2.morphologyEx(strokes.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        for (x, mid, kind, *_), width in zip(GROUPS[k][1], JP_WIDTH[k]):
            half = 12 if kind in (ROLE, NAME) else 16
            box = np.zeros((draw.H, draw.W), np.uint8)
            area = slice(int(mid) - half, int(mid) + half + 1), slice(max(0, x - 3), x + width + 3)
            box[area] = strokes[area] if k in SLIDES else 1
            box = cv2.morphologyEx(cv2.dilate(box, draw.ellipse(7)), cv2.MORPH_CLOSE, draw.ellipse(11))
            self.boxes.append(box)
        self.plate, whole = None, self.mask(REST[k])
        if k in LAYERS:
            self.layers()
        else:
            self.plate = draw.rebuilt(rest, whole, self.sources(rest, whole, KEYS[k]), 31, k not in SLIDES)

    def slid(self, n, layer):
        """px the layer (0 back, 1 front) is to the right of its place at rest in frame n."""
        rest, come, go = LAYERS[self.k][layer]
        return come * max(0, rest - n) + go * max(0, n - LAYERS[self.k][2])

    def layers(self):
        """Take the two layers of card 11 or 12 apart. A pixel of the front is seen over many places of the back, and
        picture = front + through * back, so a straight line through its values gives front and through."""
        def canvas(picture, dx):                # screen -> canvas of a layer
            return cv2.warpAffine(picture[TOP:], np.float32([[1, 0, SIDE - dx], [0, 1, 0]]), (draw.W + 2 * SIDE, draw.H - TOP))

        def seen(n, dx):
            free = 1 - cv2.dilate(self.mask(n), np.ones((3, 3), np.uint8)).astype(np.float32)
            return (canvas(free, dx) > 0.99).astype(np.float32)

        _, _, leave, alone, first = LAYERS[self.k]
        stack = []
        for n in range(*alone):
            dx = self.slid(n, 0)
            stack.append(np.where(seen(n, dx)[..., None] > 0, canvas(self.look(n) - ZERO, dx), np.nan))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)         # pixels never seen: black
            self.back = np.nan_to_num(np.nanmedian(np.stack(stack), 0)).astype(np.float32)

        frames = [*range(first, leave - 50), *range(leave - 2, leave + 18)]
        values, behind, weight = [], [], []
        for n in frames:
            dx, g = self.slid(n, 1), max(0.0, 1 - (n - leave) * 0.0305) if n > leave else 1.0
            back = cv2.warpAffine(self.back, np.float32([[1, 0, self.slid(n, 0) - dx], [0, 1, 0]]), self.back.shape[1::-1])
            values.append((canvas(self.look(n) - ZERO, dx) / g).astype(np.float32))
            behind.append(back)
            weight.append(seen(n, dx) * g * g)
        v, b, w = np.stack(values), np.stack(behind), np.stack(weight)[..., None]
        for _ in range(4):
            total = w.sum(0) + 1e-6
            mv, mb = (w * v).sum(0) / total, (w * b).sum(0) / total
            var = (w * (b - mb) ** 2).sum((0, 3)) / total[..., 0]
            both = (w * (b - mb) * (v - mv)).sum((0, 3)) / total[..., 0]
            through = (both + 30) / (var + 30)          # where the back never changes: nothing in front of it
            through = np.clip((through - 0.12) / 0.76, 0, 1)[..., None]
            front = mv - through * mb
            solid = (np.abs(front) > (1 - through) * 220 + 14).any(-1)      # glass cannot add or take that much
            front[solid], through[solid] = mv[solid], 0
            miss = np.abs(v - front - through * b).max(-1, keepdims=True)
            w = np.stack(weight)[..., None] / (1 + (miss / 12) ** 2)      # letters' remains and blurred edges count less
        never = np.stack(weight).sum(0) < 0.5
        if self.k in EMPTY:
            x, y = np.meshgrid(np.arange(front.shape[1]) - SIDE, np.arange(TOP, draw.H))
            never |= x < np.interp(y, (TOP, draw.H - 1), EMPTY[self.k])
        front[never], through[never] = 0, 1
        self.front, self.through = front, through

    def composed(self, n):
        """Frame n of card 11 or 12 from its two layers."""
        def screen(layer, dx, out=0):
            return cv2.warpAffine(layer, np.float32([[1, 0, dx - SIDE], [0, 1, 0]]), (draw.W, draw.H - TOP), borderValue=out)

        dx = self.slid(n, 1)
        out = screen(self.front, dx) + screen(self.through, dx, 1)[..., None] * screen(self.back, self.slid(n, 0))
        if n > LAYERS[self.k][2]:               # the picture darkens while it leaves
            look, free = self.look(n)[TOP:, :, 0] - ZERO[0], self.mask(n)[TOP:] == 0
            at = free & (out[..., 0] > 60)
            out *= np.median(look[at] / out[..., 0][at]) if at.sum() > 200 else 0
        return np.pad(out, ((TOP, 0), (0, 0), (0, 0))) + ZERO

    def mask(self, n):
        """Where frame n has Japanese."""
        curve, places = GROUPS[self.k]
        out = np.zeros((draw.H, draw.W), np.uint8)
        for box, (_, _, _, rest, side, _, last) in zip(self.boxes, places):
            dx = offset(curve, rest - n)
            if dx is not None and n < last + TAIL:
                out |= cv2.warpAffine(box, np.float32([[1, 0, side * round(dx)], [0, 1, 0]]), (draw.W, draw.H), flags=cv2.INTER_NEAREST)
                if 0 < rest - n < len(curve):   # a line in flight sits between two pixels
                    out |= cv2.dilate(out, np.ones((1, 3), np.uint8))
        return out

    def sources(self, yuv, mask, frames):
        """[(picture, its Japanese, the shifts its layers may have)] for movie_draw.rebuilt."""
        pairs = [(self.look(n), self.mask(n)) for n in frames]
        if self.plate is not None:
            pairs.append((self.plate, np.zeros_like(mask)))
        slid = self.k in SLIDES
        return [(p, bad, draw.slides(yuv, mask, p, bad, REACH) if slid else [(0, 0)]) for p, bad in pairs]

    def clean(self, n):
        """(picture, mask) of frame n without the Japanese."""
        yuv, mask = self.look(n), self.mask(n)
        places = GROUPS[self.k][1]
        leaving = min(p[5] for p in places) - 5
        if self.k in LAYERS:
            return self.composed(n), mask
        if not mask.any() or self.k == 16 or max(p[3] for p in places) <= n < leaving:
            return self.plate, mask
        return draw.rebuilt(yuv, mask, self.sources(yuv, mask, BEFORE[self.k] if n < leaving else ()), 31), mask


def scroll(n):
    return min(STOP, int(np.floor(SPEED * (n - ROLL) + PHASE)))


@functools.cache
def roll_lines():
    """[(first row in the strip, ink, shade)] of the staff roll."""
    s, out = style(ROLL_STYLE), {}
    for r, x, text in words()[1]:
        width = s.width(text)
        x = (draw.W - width) / 2 if x is None else x
        if x + width > RIGHT:
            raise ValueError(f"credits.tsv: '{text}' ends at {x + width:.0f}, past {RIGHT}")
        middle = FIRST + ROW * r
        top = int(middle) - 14
        ink = draw.shrink(s.text(text, x, round(middle + s.cap / 2) - top, (28, draw.W)))
        if r in out:
            if (np.minimum(out[r][1], ink) > 0.05).any() or np.nonzero(out[r][1].any(0))[0][-1] + 4 > x:
                raise ValueError(f"credits.tsv: '{text}' runs into the text before it")
            ink = np.maximum(ink, out[r][1])
        out[r] = top, ink, None
    return [(top, ink, draw.edge(ink, 0.6, (0, 0), 1.0, 1)) for top, ink, _ in out.values()]


def still_at(n):
    """(still, zoom, brightness) of the staff roll's background at frame n; brightness 0 = black."""
    k = next((i for i, (a, b) in enumerate(zip(CUTS, CUTS[1:])) if a <= n < b), None)
    if k is None:
        return 0, 1.0, 0.0
    away = max(ramp((CUTS[k] + ZOOM - n) / ZOOM), ramp((n - (CUTS[k + 1] - ZOOM)) / ZOOM))
    return k, 1 + away, 1 - away


@functools.cache
def plate(movie, k):
    """Still k without text (yuv)."""
    a, b = CUTS[k] + ZOOM + 4, CUTS[k + 1] - ZOOM - 4
    chunks = []
    for at in range(a, b, 45):
        chunks.append(pmf.decode(movie, at, min(b, at + 45))[::4].copy())
    f = np.concatenate(chunks)
    y = f[:, :draw.H]
    guess = np.median(y[::2], 0).astype(np.float32)
    masks = np.stack([cv2.dilate((np.abs(p.astype(np.float32) - guess) > 10).astype(np.uint8), draw.ellipse(7)) for p in y])
    out = np.empty((draw.H * 3 // 2, draw.W), np.float32)

    def median(values, bad):
        v = np.where(bad > 0, np.nan, values.astype(np.float32))
        few = (bad == 0).sum(0) < 6
        v[:, few] = values[:, few]
        return np.nanmedian(v, 0)

    for r in range(0, draw.H, 34):
        out[r:r + 34] = median(y[:, r:r + 34], masks[:, r:r + 34])
    half = np.stack([cv2.resize(m, (draw.W // 2, draw.H // 2), interpolation=cv2.INTER_AREA) for m in masks])
    half = np.concatenate([half.reshape(len(f), -1, draw.W)] * 2, 1)
    out[draw.H:] = median(f[:, draw.H:], half)
    return out


def background(movie, n):
    """The I420 picture under the staff roll at frame n."""
    k, zoom, light = still_at(n)
    if light <= 0:
        return draw.black()
    p = plate(movie, k)
    if light < 1:
        out = np.empty_like(p)
        zero = 16, 128, 128
        for dst, src, z in zip(draw.split(out), draw.split(p), zero):
            h, w = src.shape
            f = w / draw.W
            c = [(v + 0.5) * f - 0.5 for v in CENTRE]
            m = np.float32([[zoom, 0, c[0] * (1 - zoom)], [0, zoom, c[1] * (1 - zoom)]])
            dst[:] = (cv2.warpAffine(src, m, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - z) * light + z
        p = out
    return np.clip(p + 0.5, 0, 255).astype(np.uint8)


class Painter:
    def __init__(self, movie, _):
        self.movie, self.kept, self.card, self.plates = movie, {}, None, {}
        self.first, self.frames = 0, np.empty((0, 408, 480), np.uint8)
        for k in range(1, 17):                  # a text that doesn't fit stops the build before it starts
            card_lines(k)
        roll_lines()

    def wanted(self, a, b):
        spans = [(150, 246), (ROLL, 8400)] + [(240 + CARD * (k - 1) + TEXT[0], 241 + CARD * (k - 1) + TEXT[1]) for k in range(1, 11)]
        spans += [(group_span(k)[0], group_span(k)[1] + 1) for k in GROUPS]
        return any(a < e and b > s for s, e in spans)

    def look(self, n):
        """Frame n as yuv, from the pictures at hand or from the movie."""
        if self.first <= n < self.first + len(self.frames):
            return draw.to_yuv(self.frames[n - self.first])
        if n not in self.kept:
            self.kept[n] = draw.to_yuv(pmf.decode(self.movie, n, n + 1)[0])
        return self.kept[n]

    def still(self, k):
        """The clean picture of card 1-10 (I420)."""
        if k not in self.plates:
            at = 240 + CARD * (k - 1)
            self.plates = {k: np.median(pmf.decode(self.movie, at + CLEAN[0], at + CLEAN[1]), 0).astype(np.uint8)}
        return self.plates[k]

    def frame(self, n, old):
        """English frame n (I420); old = the original."""
        if n >= ROLL:
            out = background(self.movie, n)
            at, fade = scroll(n), 1 - ramp((n - END[0]) / (END[1] - END[0]))
            for top, ink, shade in roll_lines():
                y = top - at
                if -28 < y < draw.H:
                    a, b = max(0, y), min(draw.H, y + 28)
                    full = np.zeros((2, draw.H, draw.W), np.float32)
                    full[0, a:b], full[1, a:b] = ink[a - y:b - y] * fade, shade[a - y:b - y] * fade
                    draw.letter(out, *full)
            return out
        if 150 <= n < 246:
            out = draw.black()
            s, text = style(TITLE), words()[0][0][0]
            ink = draw.shrink(s.text(text, (draw.W - s.width(text)) / 2, round(136 + s.cap / 2)))
            fade = min(ramp((n - 150.2) / 30), ramp((240.7 - n) / 30.8))
            draw.letter(out, ink * fade, draw.edge(ink) * 0)
            return out
        k = (n - 240) // CARD + 1
        if 1 <= k <= 10 and TEXT[0] <= n - 240 - CARD * (k - 1) <= TEXT[1]:
            out = self.still(k).copy()
            draw.letter(out, *simple_card(k, n - 240 - CARD * (k - 1)))
            return out
        for k in GROUPS:
            a, b = group_span(k)
            if a <= n <= b:
                if self.card is None or self.card.k != k:
                    self.kept = {}
                    self.card = Card(k, self.look)
                out = old.copy()
                picture, mask = self.card.clean(n)
                if mask.any():
                    draw.put(out, picture, draw.soften(mask, 0))
                draw.letter(out, *group_card(k, n))
                return out
        return old

    def frames_of(self, a, b):
        """The English frames a..b-1 (I420)."""
        near = any(a - 9 <= e and b + 9 >= s for s, e in map(group_span, GROUPS))
        self.first = max(0, a - 8) if near else a
        if a >= ROLL:
            return np.stack([self.frame(n, None) for n in range(a, b)])
        self.frames = pmf.decode(self.movie, self.first, b + (9 if near else 0))
        return np.stack([self.frame(n, self.frames[n - self.first]) for n in range(a, b)])


def sheet_frames():
    """Frames worth a look: each card at rest, coming and going, and one frame per page of the roll."""
    out = [200]
    for k in range(1, 11):
        at = 240 + CARD * (k - 1)
        out += [at + 215] + ([at + 150, at + 247] if k in (1, 4, 8) else [])
    for k in GROUPS:
        out += [REST[k], GROUPS[k][1][-1][3] // 1 - 6, GROUPS[k][1][-1][5] // 1 - 6]
    return [int(n) for n in out] + list(range(4360, 8310, 130)) + [8350, 8385]
