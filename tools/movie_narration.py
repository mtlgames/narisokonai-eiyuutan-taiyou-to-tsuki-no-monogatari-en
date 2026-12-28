"""movie_narration.py: the scrolling narration of v7_op_m, v7_op_w and v7_title in English (a library, run by movies.py).

The five lines (gfx/movies.tsv) are one still layer that scrolls up by SPEED px a frame, the same in all three movies. Its
letters are found once: laid on top of each other along the scroll, the frames of all three movies keep only what scrolls
with the layer bright. Under them the footage is rebuilt from frames up to 22 before and after, which show the same place
beside the letters (dense optical flow between the pictures, weighted by how well they agree there); a plain inpaint is the
rest. The English scrolls at the same height, whole pictures in the movie's own YUV."""
import functools

import cv2
import numpy as np

import movie_draw as draw
import pmf

MOVIES = "v7_op_m", "v7_op_w", "v7_title"
TSV = draw.ROOT / "gfx/movies.tsv"
FRAMES = 342, 907               # the frames that show any of it
SPEED, HOME = 0.89865, 545      # a letter at height v in frame HOME is at v - SPEED * (n - HOME) in frame n
TOP, ROWS = 60, 300             # the layer's rows, in frame HOME
CENTRES = 98, 205.5, 241.5, 278, 314.5      # middle of each line, in frame HOME
STYLE = "Nunito-wght.ttf", 16, 800, 0.80
STEPS = 4, 8, 12, 17, 22        # neighbours, frames away
TUNE = None


def lines():
    out = [en for _, _, en in draw.rows(TSV, 3)]
    if len(out) != len(CENTRES):
        raise ValueError(f"movies.tsv: {len(out)} lines, not {len(CENTRES)}")
    return out


def shifted(layer, n, interpolation=cv2.INTER_LINEAR):
    """The layer's picture at frame n."""
    m = np.float32([[1, 0, 0], [0, 1, TOP - SPEED * (n - HOME)]])
    return cv2.warpAffine(layer, m, (draw.W, draw.H), flags=interpolation)


@functools.cache
def japanese(sources):
    """The mask of the Japanese letters and their shadow in the layer, from the movies (bytes of all three)."""
    seen = []
    for movie in sources:
        frames = pmf.decode(movie, *FRAMES)
        for i in range(3, len(frames), 5):
            m = np.float32([[1, 0, 0], [0, 1, TOP - SPEED * (FRAMES[0] + i - HOME)]])
            y = np.ascontiguousarray(frames[i][:draw.H]).astype(np.float32)
            seen.append(cv2.warpAffine(y, m, (draw.W, ROWS), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=-1)
                        .astype(np.int16))
        del frames
    low = np.empty((ROWS, draw.W), np.uint8)
    for r in range(ROWS):                       # the darkest twentieth of what each spot showed
        a = np.stack([s[r] for s in seen]).astype(np.float32)
        a[a < 0] = np.nan
        low[r] = np.nan_to_num(np.nanpercentile(a, 5, 0))
    core = (low.astype(np.int16) - cv2.medianBlur(low, 31) > 40).astype(np.uint8)
    mask = cv2.dilate(core, draw.ellipse(5))
    mask |= np.roll(mask, (1, 1), (0, 1))       # the shadow falls to the lower right
    found = [int(core[int(c) - TOP - 9:int(c) - TOP + 10].sum()) for c in CENTRES]
    if min(found) < 400 or core.sum() > 1.1 * sum(found):
        raise ValueError(f"narration: letters found per line {found}, {int(core.sum())} in all")
    return mask


@functools.cache
def english():
    """The English layer, SS times larger, with a margin for the scroll."""
    style = draw.Style(*STYLE)
    out = np.zeros((ROWS * draw.SS, draw.W * draw.SS), np.uint8)
    for text, centre in zip(lines(), CENTRES):
        width = style.width(text)
        if width > draw.W - 24:
            raise ValueError(f"narration: {width:.0f} px: {text}")
        out = np.maximum(out, style.text(text, (draw.W - width) / 2, centre - TOP + style.cap / 2, (ROWS, draw.W)))
    return out


def letters(n):
    """(ink, shade) of the English at frame n."""
    m = np.float32([[1, 0, 0], [0, 1, (TOP - SPEED * (n - HOME)) * draw.SS]])
    big = cv2.warpAffine(english(), m, (draw.W * draw.SS, draw.H * draw.SS), flags=cv2.INTER_NEAREST)
    ink = draw.shrink(big)
    return ink, draw.edge(ink, 0.7, (1, 1), 0.75, 1)


class Painter:
    def __init__(self, movie, others):
        self.movie, self.mask = movie, japanese(others)
        self.flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        self.grid = np.meshgrid(np.arange(draw.W, dtype=np.float32), np.arange(draw.H, dtype=np.float32))
        self.first, self.frames, self.seen = 0, None, {}

    def wanted(self, a, b):
        return a < FRAMES[1] and b > FRAMES[0]

    def look(self, n):
        """(picture, mask of the Japanese, picture with a plain inpaint) of frame n."""
        if n not in self.seen:
            p = draw.to_yuv(self.frames[n - self.first])
            m = (shifted(self.mask.astype(np.float32), n) > 0.2).astype(np.uint8)
            u8 = p.round().astype(np.uint8)
            self.seen[n] = p, m, cv2.inpaint(u8, m, 3, cv2.INPAINT_TELEA) if m.any() else u8
        return self.seen[n]

    def clean(self, n):
        """Frame n without the Japanese."""
        p, m, plain = self.look(n)
        if not m.any():
            return p, m
        keep, total, weights = 1 - m.astype(np.float32), 0, 1e-6
        near = cv2.GaussianBlur(keep, (0, 0), 5) + 1e-3
        for step in STEPS:
            for k in (n - step, n + step):
                if not self.first <= k < self.first + len(self.frames):
                    continue
                q, bad, other = self.look(k)
                flow = self.flow.calc(plain[..., 0], other[..., 0], None)
                around = np.dstack([cv2.GaussianBlur(flow[..., c] * keep, (0, 0), 5) / near for c in (0, 1)])
                flow = np.where(m[..., None] > 0, around, flow).astype(np.float32)
                x, y = self.grid[0] + flow[..., 0], self.grid[1] + flow[..., 1]
                src = cv2.remap(q, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                good = (cv2.remap(bad.astype(np.float32), x, y, cv2.INTER_LINEAR, borderValue=1) < 0.05).astype(np.float32)
                ok = keep * good
                error = (cv2.GaussianBlur(np.abs(src - p).sum(2) * ok, (0, 0), 4) / (cv2.GaussianBlur(ok, (0, 0), 4) + 1e-3))
                w = good * np.exp(-(error / 9) ** 2) / step
                total, weights = total + src * w[..., None], weights + w
        share = np.clip(weights / 0.02, 0, 1)[..., None]
        return total / weights[..., None] * share + plain * (1 - share), m

    def frames_of(self, a, b):
        """The English frames a..b-1 (I420)."""
        reach = STEPS[-1]
        self.first = max(0, a - reach)
        self.frames = pmf.decode(self.movie, self.first, b + reach)
        self.seen = {n: s for n, s in self.seen.items() if n >= self.first}
        out = self.frames[a - self.first:b - self.first].copy()
        for n in range(max(a, FRAMES[0]), min(b, FRAMES[1])):
            picture, mask = self.clean(n)
            if mask.any():
                draw.put(out[n - a], picture, draw.soften(mask, 0))
            draw.letter(out[n - a], *letters(n))
            for k in [k for k in self.seen if k < n - reach]:
                del self.seen[k]
        return out


def sheet_frames():
    """Frames worth a look: every line low, in the middle and high, over each shot."""
    return [372, 430, 470, 498, 545, 600, 630, 663, 700, 740, 780, 828, 861, 890]
