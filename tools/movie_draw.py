"""movie_draw.py: what the redrawn movies share (a library for movie_narration.py, movie_credits.py and movies.py).

Pictures are I420, 408 x 480 (272 rows of Y, then U and V at half size), as pmf.decode gives them. "yuv" is the same picture
as 272 x 480 x 3 float32 with full-size chroma. Lettering is white with a dark edge, so only its strength matters: `ink`
and `shade` are 272 x 480 maps from 0 to 1."""
from functools import cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "fonts"
W, H = 480, 272
WHITE, BLACK = 235, 16          # Y of the two in video range
SS = 8                          # letters are drawn this many times larger

cv2.setNumThreads(2)


# ---- pictures

def split(frame):
    """The Y, U and V planes of an I420 picture (views)."""
    return frame[:H], frame[H:H * 5 // 4].reshape(H // 2, W // 2), frame[H * 5 // 4:].reshape(H // 2, W // 2)


def to_yuv(frame):
    y, u, v = split(np.ascontiguousarray(frame))
    return np.dstack([y, *(cv2.resize(p, (W, H), interpolation=cv2.INTER_LINEAR) for p in (u, v))]).astype(np.float32)


def put(frame, yuv, mask):
    """Write yuv into the I420 frame where the mask (272 x 480, 0..1) is set; other pixels keep their bytes."""
    y, u, v = split(frame)
    half = cv2.resize(mask.astype(np.float32), (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    for plane, k, m in ((y, 0, mask), (u, 1, half), (v, 2, half)):
        new = yuv[..., k] if k == 0 else cv2.resize(yuv[..., k], (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        at = m > 0
        plane[at] = np.clip(plane[at] * (1 - m[at]) + new[at] * m[at] + 0.5, 0, 255)


def letter(frame, ink, shade):
    """White letters with their dark edge onto the I420 frame."""
    y, u, v = split(frame)
    grey = 1 - (1 - ink) * (1 - shade)
    at = grey > 0
    y[at] = np.clip((y[at] * (1 - shade[at]) + BLACK * shade[at]) * (1 - ink[at]) + WHITE * ink[at] + 0.5, 0, 255)
    half = cv2.resize(grey, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    at = half > 0
    for p in (u, v):
        p[at] = np.clip(p[at] * (1 - half[at]) + 128 * half[at] + 0.5, 0, 255)


def to_bgr(frame):
    return cv2.cvtColor(np.ascontiguousarray(frame), cv2.COLOR_YUV2BGR_I420)


def black():
    f = np.full((H * 3 // 2, W), 128, np.uint8)
    f[:H] = BLACK
    return f


# ---- letters

@cache
def font(name, size, weight=None):
    f = ImageFont.truetype(str(FONTS / name), size * SS)
    if weight:
        f.set_variation_by_axes([weight])
    return f


class Style:
    """A font with its size, weight and width; text() gives masks, width() pixels."""

    def __init__(self, name, size, weight=None, xscale=1.0):
        self.font, self.xscale, self.size = font(name, size, weight), xscale, size
        self.cap = -self.font.getbbox("H", anchor="ls")[1] / SS

    def width(self, text):
        return self.font.getlength(text) * self.xscale / SS

    def text(self, text, x, base, box=(H, W)):
        """The text as a mask of the box (rows, columns), SS times larger both ways: left edge x, baseline base."""
        big = Image.new("L", (int(self.font.getlength(text)) + 4 * SS, int(self.size * 2) * SS))
        ImageDraw.Draw(big).text((2 * SS, int(self.size * 1.4) * SS), text, 255, font=self.font, anchor="ls")
        big = big.resize((max(1, round(big.width * self.xscale)), big.height), Image.LANCZOS)
        out = Image.new("L", (box[1] * SS, box[0] * SS))
        out.paste(big, (round((x - 2 * self.xscale) * SS), round((base - int(self.size * 1.4)) * SS)))
        return np.asarray(out)


def shrink(big):
    """A mask drawn SS times larger, at its real size, 0..1."""
    h, w = big.shape
    return cv2.resize(big, (w // SS, h // SS), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def edge(ink, soft=0.7, shift=(0, 0), strength=0.9, grow=1):
    """The dark edge around letters: `grow` px wide, moved by shift (x, y)."""
    if grow:
        ink = cv2.dilate(ink, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1)))
    if shift != (0, 0):
        ink = cv2.warpAffine(ink, np.float32([[1, 0, shift[0]], [0, 1, shift[1]]]), ink.shape[::-1])
    return np.clip(cv2.GaussianBlur(ink, (0, 0), soft) * strength, 0, 1)


# ---- clean pictures

def slides(yuv, mask, source, bad, reach, most=6, share=0.02):
    """The sideways shifts (px, at most `most`) that carry the source's layers to where they are in yuv: each spot of the
    picture votes for the shift that fits it best, on pictures of half size."""
    f, ok = yuv[::2, ::2, 0], mask[::2, ::2] == 0
    s, fine = source[::2, ::2, 0], (bad[::2, ::2] == 0).astype(np.uint8)
    size = f.shape[::-1]

    def box(p):
        return cv2.boxFilter(p, cv2.CV_32F, (13, 13), normalize=False, borderType=cv2.BORDER_CONSTANT)

    fo = f - BLACK
    detail = np.sqrt(np.maximum(cv2.blur(fo * fo, (13, 13)) - cv2.blur(fo, (13, 13)) ** 2, 0)) > 6
    best, pick = np.full(f.shape, np.inf, np.float32), np.zeros(f.shape, np.int32)
    for dx in range(-reach // 2, reach // 2 + 1):
        move = np.float32([[1, 0, dx], [0, 1, 0]])
        g = cv2.warpAffine(s, move, size, flags=cv2.INTER_NEAREST, borderValue=BLACK) - BLACK
        both = (ok & (cv2.warpAffine(fine, move, size, flags=cv2.INTER_NEAREST) > 0)).astype(np.float32)
        n, fg, gg, ff = box(both), box(fo * g * both), box(g * g * both), box(fo * fo * both)
        gain = np.clip((fg + 30 * n) / (gg + 30 * n + 1e-3), 0, 1.15)
        cost = (ff - 2 * gain * fg + gain * gain * gg) / np.maximum(n, 1) + 5000 * (n < 60) + 0.02 * abs(dx)
        win = cost < best
        best[win], pick[win] = cost[win], dx
    sure = detail & ok & (best < 150)
    found, votes = np.unique(pick[sure], return_counts=True)
    order = [int(found[i]) for i in np.argsort(-votes) if votes[i] >= share * max(sure.sum(), 1)]
    kept = []
    for dx in order:
        if all(abs(dx - k) > 1 for k in kept):
            kept.append(dx)
    return [(2 * dx + d, 0) for dx in kept[:most] for d in (-1, 0, 1)]


def rebuilt(yuv, mask, sources, window=23, fading=True):
    """yuv with the masked pixels taken from other pictures.

    sources: [(yuv, mask of its own bad pixels, [(dx, dy)])]. Every masked pixel takes the source and shift whose picture
    fits best around it (after a brightness factor of its own if a layer may be fading), so art that slides or fades in
    pieces comes back layer by layer."""
    y = np.nonzero(mask.any(1))[0]
    x = np.nonzero(mask.any(0))[0]
    y0, y1 = max(0, int(y[0]) - window), min(H, int(y[-1]) + window)
    x0, x1 = max(0, int(x[0]) - window), min(W, int(x[-1]) + window)
    area = slice(y0, y1), slice(x0, x1)
    f, ok = yuv[area][..., 0] - BLACK, (mask[area] == 0).astype(np.float32)
    best = np.full(f.shape, np.inf, np.float32)
    out = yuv[area].copy()

    def box(a, d):
        return cv2.boxFilter(a, cv2.CV_32F, (d, d), normalize=False, borderType=cv2.BORDER_CONSTANT)

    for src, bad, shifts in sources:
        for dx, dy in shifts:
            m = np.float32([[1, 0, dx - x0], [0, 1, dy - y0]])
            size = x1 - x0, y1 - y0
            s = cv2.warpAffine(src[..., 0], m, size, flags=cv2.INTER_NEAREST, borderValue=BLACK) - BLACK
            good = cv2.warpAffine((bad == 0).astype(np.uint8), m, size, flags=cv2.INTER_NEAREST, borderValue=0)
            both = ok * good
            sums = np.stack([both, f * s * both, s * s * both, f * f * both])
            n, fs, ss, ff = near = np.stack([box(a, window) for a in sums])
            few = n < 2 * window                # deep inside a large patch: look further
            if few.any():
                near[:, few] = np.stack([box(a, 3 * window) for a in sums])[:, few]
            gain = np.clip((fs + 30 * n + 1) / (ss + 30 * n + 1), 0, 1.15)      # flat black tells nothing: leans to 1
            if not fading:
                gain = np.ones_like(gain)
            cost = (ff - 2 * gain * fs + gain * gain * ss) / np.maximum(n, 1) + 5000 * (n < 2 * window)
            cost += 0.02 * (abs(dx) + abs(dy))
            win = (cost < best) & (good > 0)
            if not (win & (mask[area] > 0)).any():
                continue
            best[win] = cost[win]
            full = cv2.warpAffine(src, m, size, flags=cv2.INTER_NEAREST, borderValue=(BLACK, 128, 128))
            zero = np.array([BLACK, 128, 128], np.float32)
            new = (full - zero) * gain[..., None] + zero
            out[win] = new[win]
    lost = (~np.isfinite(best)) & (mask[area] > 0)
    result = yuv.copy()
    take = mask[area] > 0
    result[area][take] = out[take]
    if lost.any():
        m = np.zeros((H, W), np.uint8)
        m[area] = lost
        result = cv2.inpaint(result.clip(0, 255).astype(np.uint8), m, 3, cv2.INPAINT_TELEA).astype(np.float32)
    return result


def soften(mask, grow=1):
    """A mask with a soft rim, so that a filled patch has no hard border."""
    m = cv2.dilate(mask.astype(np.uint8), np.ones((2 * grow + 1, 2 * grow + 1), np.uint8)).astype(np.float32)
    return np.maximum(cv2.GaussianBlur(m, (3, 3), 0), mask.astype(np.float32))


def ellipse(d):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d))


def rows(path, columns):
    """The cells of a .tsv without its comments, filled up to so many columns."""
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip() and not line.startswith("#"):
            cells = line.split("\t")
            if len(cells) > columns:
                raise ValueError(f"{path.name}:{n}: {len(cells)} columns, not {columns}")
            out.append(cells + [""] * (columns - len(cells)))
    return out
