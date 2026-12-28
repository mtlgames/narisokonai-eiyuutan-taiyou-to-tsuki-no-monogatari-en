"""movie_subtitles.py: English subtitles on voiced movies that had none (a library, run by movies.py).

The lines and their times are in gfx/subtitles.tsv. White letters with a dark outline and a soft shadow, no box, centred at
the bottom inside the title-safe area (the middle 80% of the picture). Nothing of the original picture is removed."""
import functools

import numpy as np

import movie_draw as draw
import pmf

MOVIES = ("v7_tako",)
TSV = draw.ROOT / "gfx/subtitles.tsv"
STYLE = "Nunito-wght.ttf", 26, 800, 0.90        # capitals 18 px high, 1/15 of the picture
SAFE = 0.1                      # share of the picture left free at each side
DROP = 0.25                     # how far g and y reach below the baseline, share of the size
RATE = 30000 / 1001             # frames a second
TUNE = None


@functools.cache
def lines(movie):
    """[(first frame, frame after the last, text)] of a movie, in order."""
    out = []
    for name, start, end, _, _, text in draw.rows(TSV, 6):
        if name not in MOVIES:
            raise ValueError(f"subtitles.tsv: no movie {name}")
        if name != movie:
            continue
        a, b = round(float(start) * RATE), round(float(end) * RATE)
        if b - a < RATE:
            raise ValueError(f"subtitles.tsv: '{text}' is on screen for less than a second")
        if out and a < out[-1][1]:
            raise ValueError(f"subtitles.tsv: '{text}' starts before the line above it ends")
        out.append((a, b, text))
    return out


@functools.cache
def letters(text):
    """(ink, shade) of a line."""
    s = draw.Style(*STYLE)
    width = s.width(text)
    if width > draw.W * (1 - 2 * SAFE):
        raise ValueError(f"subtitles.tsv: '{text}' is {width:.0f} px wide")
    base = round(draw.H * (1 - SAFE) - DROP * s.size)
    ink = draw.shrink(s.text(text, (draw.W - width) / 2, base))
    outline = draw.edge(ink, 0.6, (0, 0), 1.0, 3)
    shadow = draw.edge(ink, 2.5, (1.5, 2), 0.7, 3)
    return ink, np.maximum(outline, shadow)


class Painter:
    name = MOVIES[0]            # the one movie so far

    def __init__(self, movie, _):
        self.movie = movie

    def wanted(self, a, b):
        return any(a < last and b > first for first, last, _ in lines(self.name))

    def frames_of(self, a, b):
        """The English frames a..b-1 (I420)."""
        out = pmf.decode(self.movie, a, b).copy()
        for first, last, text in lines(self.name):
            for n in range(max(a, first), min(b, last)):
                draw.letter(out[n - a], *letters(text))
        return out


def sheet_frames():
    """The first, a middle and the last frame of each line, and the frames beside it."""
    return [n for first, last, _ in lines(MOVIES[0]) for n in (first - 1, first, (first + last) // 2, last - 1, last)]
