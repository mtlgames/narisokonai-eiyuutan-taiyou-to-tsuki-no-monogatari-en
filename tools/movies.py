"""movies.py: the movies with Japanese text or voices, in English (gfx/movies.tsv, credits.tsv, subtitles.tsv), encoded again.

    python -X utf8 tools/movies.py build [NAME...]                 write gfx/out/movies/NAME.pmf; only what changed since
    python -X utf8 tools/movies.py check                           layout, decoding, untouched frames; needs built movies
    python -X utf8 tools/movies.py preview NAME A-B|N,N.. OUT.png [COLUMNS]    original | English, drawn, not encoded
    python -X utf8 tools/movies.py sheet NAME A-B|N,N.. OUT.png [COLUMNS]      the same from the built movie

files() returns {disc path: path of the new movie} for the build. NAMEs: v7_op_m, v7_op_w, v7_title, v7_tako, end_roll. The movies
keep their size, their packs and their sound (pmf.py); beside each stands NAME.sha1, the hash of all it was made from, so
a second build is instant. JOBS encoders run at a time; the outputs are not in git."""
import hashlib
import sys
import time

import cv2
import numpy as np

import check_rom
import iso9660
import movie_credits
import movie_draw
import movie_narration
import movie_subtitles
import pmf

ROOT = check_rom.ROOT
ROM = ROOT / "rom/Narisokonai Eiyuutan - Taiyou to Tsuki no Monogatari.iso"
OUT = ROOT / "gfx/out/movies"
DISC = "/PSP_GAME/USRDIR/umd/{}.pmf"
JOBS = 2
KINDS = {name: module for module in (movie_narration, movie_subtitles, movie_credits) for name in module.MOVIES}


def originals(names):
    """{name: bytes} from the disc."""
    with open(ROM, "rb") as f:
        at = {path: (lba, size) for path, lba, size, _ in iso9660.listing(f)}
        out = {}
        for name in names:
            lba, size = at[DISC.format(name)]
            f.seek(lba * 2048)
            out[name] = f.read(size)
    return out


def inputs_hash(name, movies):
    """The hash of the movie(s), the words, the fonts and the code that draws and encodes."""
    module = KINDS[name]
    fonts = {v[0] for v in vars(module).values() if isinstance(v, tuple) and v and str(v[0]).endswith(".ttf")}
    h = hashlib.sha1(name.encode())
    for other in module.MOVIES:
        h.update(movies[other])
    for path in [module.TSV, module.__file__, movie_draw.__file__, pmf.__file__, *(movie_draw.FONTS / f for f in sorted(fonts))]:
        with open(path, "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def painter(name, movies):
    return KINDS[name].Painter(movies[name], tuple(movies[n] for n in KINDS[name].MOVIES))


def current(name, movies):
    done, mark = OUT / f"{name}.pmf", OUT / f"{name}.sha1"
    return done.is_file() and mark.is_file() and mark.read_text().strip() == inputs_hash(name, movies)


def needed(names):
    """The originals these movies are made from."""
    return originals(dict.fromkeys(n for name in names for n in KINDS[name].MOVIES))


def build(names):
    movies = needed(names)
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        if current(name, movies):
            print(f"{name}: up to date", flush=True)
            continue
        start, key, p = time.time(), inputs_hash(name, movies), painter(name, movies)

        def say(text):
            print(f"{name} {time.time() - start:5.0f} s{text}", flush=True)
        new = pmf.rebuild(movies[name], p.frames_of, p.wanted, JOBS, KINDS[name].TUNE, say)
        (OUT / f"{name}.sha1").unlink(missing_ok=True)
        (OUT / f"{name}.pmf").write_bytes(new)
        (OUT / f"{name}.sha1").write_text(key + "\n")
        print(f"{name}: built in {time.time() - start:.0f} s", flush=True)


def files():
    """{disc path: path of the English movie}; stops if one is missing or older than its words, fonts or code."""
    movies = needed(KINDS)
    late = [name for name in KINDS if not current(name, movies)]
    if late:
        raise SystemExit(f"movies out of date: python -X utf8 tools/movies.py build {' '.join(late)}")
    return {DISC.format(name): OUT / f"{name}.pmf" for name in KINDS}


def compare(name, old, new):
    """Problems of a built movie against the original."""
    bad = pmf.problems(old, new)
    if bad:
        return bad
    p = painter_spans(name)
    a, b, at = pmf.packs(old), pmf.packs(new), 0
    for first, end, n in pmf.gops(a):
        touched = p(at, at + n)
        same = [x for x, _ in a[first:end]] == [x for x, _ in b[first:end]]
        if not touched and not same:
            bad.append(f"frames {at}-{at + n - 1}: changed, with no text there")
        if touched and same:
            bad.append(f"frames {at}-{at + n - 1}: still the original")
        at += n
    # frames without text that share a GOP with text were encoded again: they must look the same. A drawing fault moves
    # the mean of a 16 x 16 block (over 20 where text was replaced, 2.5 at most elsewhere); the encoder adds only noise,
    # most of it in the last frames of a GOP (squared error up to 12.2)
    at = 0
    for n in pmf.contents(old)[0]:
        quiet = [f for f in range(at, at + n) if p(at, at + n) and not p(f, f + 1)]
        if quiet:
            x, y = (pmf.decode(m, at, at + n) for m in (old, new))
            for f in quiet:
                off = x[f - at].astype(np.float32) - y[f - at]
                block = float(np.abs(cv2.resize(off[:movie_draw.H], (30, 17), interpolation=cv2.INTER_AREA)).max())
                noise = float(np.square(off).mean())
                if block > 5 or noise > 16:     # 16 = 36 dB
                    bad.append(f"frame {f}: has no text, but differs from the original (block {block:.1f}, noise {noise:.1f})")
        at += n
    return bad


def painter_spans(name):
    """wanted() of the movie's painter, without the painter's work."""
    module = KINDS[name]
    return module.Painter.wanted.__get__(object.__new__(module.Painter))


def check():
    movies, bad = needed(KINDS), []
    for name in KINDS:
        if not current(name, movies):
            bad.append(f"{name}: not built from the present words, fonts and code")
        else:
            bad += [f"{name}: {b}" for b in compare(name, movies[name], (OUT / f"{name}.pmf").read_bytes())]
    print("\n".join(bad + [f"movies: {len(KINDS)}, {len(bad)} problems"]))
    return bool(bad)


def numbers(text):
    if "-" in text:
        a, b = text.split("-")
        return list(range(int(a), int(b) + 1))
    return [int(n) for n in text.split(",")]


def pairs(command, name, frames, out, columns=2):
    """original | English of the frames, `columns` pairs beside each other."""
    movies, tiles, seen = needed([name]), [], None
    if command == "preview":
        p = painter(name, movies)
    else:
        built = (OUT / f"{name}.pmf").read_bytes()
    for n in frames:
        old = pmf.decode(movies[name], n, n + 1)[0]
        new = p.frames_of(n, n + 1)[0] if command == "preview" else pmf.decode(built, n, n + 1)[0]
        tile = np.hstack([movie_draw.to_bgr(old), movie_draw.to_bgr(new)])
        cv2.putText(tile, str(n), (3, 268), 0, 0.4, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(cv2.copyMakeBorder(tile, 0, 2, 0, 2, cv2.BORDER_CONSTANT, value=(255, 0, 255)))
    while len(tiles) % columns:
        tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(out, np.vstack([np.hstack(tiles[i:i + columns]) for i in range(0, len(tiles), columns)]))


def main(args):
    if args[:1] == ["build"] and set(args[1:]) <= set(KINDS):
        return build(args[1:] or list(KINDS))
    if args == ["check"]:
        return check()
    if args[:1] in (["preview"], ["sheet"]) and len(args) in (4, 5) and args[1] in KINDS:
        module = KINDS[args[1]]
        frames = module.sheet_frames() if args[2] == "all" else numbers(args[2])
        return pairs(args[0], args[1], frames, args[3], int((args + [2])[4]))
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
