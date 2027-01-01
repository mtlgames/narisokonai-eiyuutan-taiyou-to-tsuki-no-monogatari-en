"""pmf.py: change frames of a PSP movie (.pmf) in place: same size, same packs, same audio.

    python -X utf8 tools/pmf.py info FILE          groups of pictures, frames, bit rate
    python -X utf8 tools/pmf.py problems OLD NEW   what differs from the original's layout (exit 1 if anything)

    decode(pmf, a, b) -> frames a..b-1 as I420 (n x 408 x 480);  rebuild(pmf, english) -> new movie bytes

A movie is a 0x800 byte PSMF header and MPEG-PS packs of 2048 bytes: H.264 Main@2.1, 480x272, 29.97 fps, in groups of
pictures (GOP) that open with an IDR frame and a 0xBF index packet, and ATRAC3plus audio. A GOP has 59 frames here in the
openings, 21 to 49 in end_roll. Only GOPs with a changed frame are encoded again; their data goes into the same packs, so
the movie keeps its size and all other packs keep their bytes. Pictures stay in the movie's own YUV: a pixel nobody
touches reaches the encoder as it was.
A movie has one sequence header (SPS) from start to end, and the new pictures keep it, with the original's timing (SEI) and
IDR frames: PPSSPP 2.0.2 ends a movie at a GOP with another SPS (the QA build of PPSSPPHeadless plays on).
(Container code after twinkle-crusaders-starlit-brave-en tools/pmf.py; new here: frames over 64 KB in the index, GOPs of
changing length, decoding a range of frames.)"""
import functools
import re
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HDR, PACK, W, H, FPS = 0x800, 2048, 480, 272, "30000/1001"
PTS_FRAMES = (16, 32, 48)
CRF = 15, 44                    # the best quality ever used (better only grows the patch), and the worst tried
X264 = ("profile=main:level=2.1:ref=1:bframes=0:keyint=600:min-keyint=600:scenecut=0:aud=1"
        ":no-8x8dct=1:weightp=0:colorprim=smpte170m:transfer=smpte170m:colormatrix=smpte170m:threads=1")
SLICE, IDR, SEI, SPS, PPS, AUD = 1, 5, 6, 7, 8, 9       # NAL unit types


def pts_of(b):
    return ((b[0] >> 1) & 7) << 30 | b[1] << 22 | (b[2] >> 1) << 15 | b[3] << 7 | b[4] >> 1


def ts(prefix, v):
    """5-byte PES timestamp with the 4-bit prefix (3 = PTS of a PTS+DTS pair, 1 = its DTS)."""
    return bytes([prefix << 4 | ((v >> 30) & 7) << 1 | 1, (v >> 22) & 0xFF, ((v >> 15) & 0x7F) << 1 | 1,
                  (v >> 7) & 0xFF, (v & 0x7F) << 1 | 1])


def packs(pmf):
    """[(pack, [(stream id, offset, length with its 6-byte start, offset of the payload)])]."""
    out = []
    for at in range(HDR, len(pmf), PACK):
        pk = pmf[at:at + PACK]
        if pk[:4] != b"\0\0\1\xba":
            raise ValueError(f"no pack at {at:X}")
        o, items = 14 + (pk[13] & 7), []
        while o < PACK:
            n = struct.unpack_from(">H", pk, o + 4)[0]
            items.append((pk[o + 3], o, 6 + n, o + 9 + pk[o + 8] if pk[o + 3] in (0xE0, 0xBD) else o + 6))
            o += 6 + n
        out.append((pk, items))
    return out


def video(pk):
    return b"".join(p[pay:o + n] for p, items in pk for sid, o, n, pay in items if sid == 0xE0)


def access_units(es):
    """The stream split at its access unit delimiters."""
    at = [m.start() for m in re.finditer(b"\0\0\0\1\x09", es)]
    return [es[a:b] for a, b in zip(at, at[1:] + [len(es)])]


def gops(pk):
    """[(first pack, end, frames)] of the groups of pictures."""
    at = [p for p, (_, items) in enumerate(pk) if any(s == 0xBF for s, *_ in items)]
    out = []
    for a, b in zip(at, at[1:] + [len(pk)]):
        pay = next(pay for s, _, _, pay in pk[a][1] if s == 0xBF)
        out.append((a, b, struct.unpack_from(">H", pk[a][0], pay + 16)[0]))
    return out


def sizes(pk, a, n):
    """The frame sizes the index packet in pack a lists."""
    pay = next(pay for s, _, _, pay in pk[a][1] if s == 0xBF)
    return [v & 0x7FFFFF for v in struct.unpack_from(f">{n}I", pk[a][0], pay + 18)]


def pad(n, raw):
    """A padding packet of n bytes that ends a pack; its body keeps the original's bytes, so a patch need not carry any."""
    return b"\0\0\1\xbe" + struct.pack(">H", n - 6) + raw[PACK - n + 6:]


def refill(old, units):
    """The packs of a GOP with other access units, or None when they do not fit. Audio packs keep their bytes."""
    es, ends = b"".join(units), np.cumsum([len(u) for u in units])
    pos, last, new, carried = 0, 0, [], []
    for p, (raw, items) in enumerate(old):
        sids = [s for s, *_ in items]
        if 0xBD in sids:
            new.append(raw)
            carried.append(0)
            continue
        head, pre = raw[:14 + (raw[13] & 7)], b""
        if p == 0:                              # system header, index, first frame with its time
            o, pay = next((o, pay) for s, o, _, pay in items if s == 0xE0)
            pre, pes, first = raw[len(head):o], bytearray(raw[o:pay]), pts_of(raw[o + 9:o + 14])
        else:
            pes = bytearray(b"\0\0\1\xe0\0\0\x81\0\0")
            full = PACK - len(head) - len(pes)
            starts = [j for j in range(1, len(ends)) if pos <= ends[j - 1] < pos + full]
            goal = next((t for t in PTS_FRAMES if t > last), None)
            k = starts[0] if starts and goal is not None and starts[0] >= goal else None
            if k is not None and ends[k - 1] < pos + full - 10:
                pes = bytearray(b"\0\0\1\xe0\0\0\x81\xc0\x0a") + ts(3, first + 3003 * k) + ts(1, first + 3003 * (k - 1))
                last = k
            elif k is not None:                 # it would start where the time goes: push it into the next pack
                n = int(pos + full - ends[k - 1])
                pes = bytearray(b"\0\0\1\xe0\0\0\x81\0") + bytes([n]) + b"\xff" * n
        room = PACK - len(head) - len(pre) - len(pes)
        take = min(room, len(es) - pos)
        if take <= 0 and p:
            new.append(head + pad(PACK - len(head), raw))
            carried.append(0)
            continue
        if 0 < room - take < 6:                 # too small for a padding packet
            pes[8] += room - take
            pes += b"\xff" * (room - take)
        struct.pack_into(">H", pes, 4, len(pes) - 6 + take)
        packet = head + pre + bytes(pes) + es[pos:pos + take]
        new.append(packet + (pad(PACK - len(packet), raw) if len(packet) < PACK else b""))
        pos += take
        carried.append(take)
    if pos < len(es):
        return None
    done = np.cumsum(carried)
    index = b"\1\xe0" + struct.pack(">4H", *(int(np.searchsorted(done, ends[k])) if k < len(ends) else 0 for k in range(4)))
    index += b"\0" * 4 + struct.pack(">HH", 2 + 4 * len(units), len(units))
    index += b"".join(struct.pack(">I", 0x80 << 16 | len(u)) for u in units)     # the size has 23 bits
    o = new[0].index(b"\0\0\1\xbf")
    if struct.unpack_from(">H", new[0], o + 4)[0] != len(index):
        raise ValueError("index of another length")
    new[0] = new[0][:o + 6] + index + new[0][o + 6 + len(index):]
    return b"".join(new)


def ffmpeg(*args, **kw):
    return subprocess.run(["ffmpeg", "-v", "error", "-threads", "2", *args], capture_output=True, check=True, **kw)


@functools.lru_cache(3)
def contents(pmf):
    """(frames per GOP, access units)."""
    pk = packs(pmf)
    return [n for *_, n in gops(pk)], access_units(video(pk))


def decode(pmf, a=0, b=None):
    """Frames a..b-1 (default: all) as I420 pictures, n x 408 x 480."""
    (counts, units), at, first = contents(pmf), 0, 0
    b = len(units) if b is None else b
    for n in counts:                            # every GOP decodes on its own
        if at <= a:
            first = at
        at += n
    r = ffmpeg("-f", "h264", "-i", "-", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-",
               input=b"".join(units[first:b]))
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, H * 3 // 2, W)[a - first:]


def frame_count(pmf):
    r = ffmpeg("-f", "mpeg", "-i", "-", "-an", "-f", "framecrc", "-", input=pmf[HDR:])
    if r.stderr:
        raise ValueError(r.stderr.decode(errors="replace")[:300])
    return sum(not line.startswith(b"#") for line in r.stdout.splitlines())


class Bits:
    """Reads the fields of a NAL unit."""
    def __init__(self, nal):
        raw = nal.replace(b"\0\0\3", b"\0\0")
        self.text, self.at = bin(int.from_bytes(b"\1" + raw, "big"))[3:], 8     # behind the NAL's own byte

    def u(self, n):
        self.at += n
        return int(self.text[self.at - n:self.at], 2)

    def ue(self):
        zeros = self.text.index("1", self.at) - self.at
        self.at += zeros
        return self.u(zeros + 1) - 1


def nals(unit):
    """The NAL units of an access unit, without start codes."""
    return [n.rstrip(b"\0") for n in unit.split(b"\0\0\1") if n.rstrip(b"\0")]


def kind(nal):
    return nal[0] & 31


def sequence(sps):
    """(bits of a frame number, bit/s, buffer size in bits) of a Main profile SPS; the last two None without an HRD."""
    b = Bits(sps)
    profile = b.u(24) >> 16
    b.ue()
    frame_bits = b.ue() + 4
    if profile != 77 or b.ue() != 2:            # the picture order has no bits of its own in a slice
        raise ValueError("another kind of SPS")
    b.ue(), b.u(1), b.ue(), b.ue()
    if b.u(1) != 1 or b.u(2) & 1 or not b.u(1):
        raise ValueError("an SPS with fields or cropping, or without VUI")
    if b.u(1) and b.u(8) == 255:
        b.u(32)
    if b.u(1):
        b.u(1)
    if b.u(1) and b.u(5) & 1:
        b.u(24)
    if b.u(1):
        b.ue(), b.ue()
    if b.u(1):
        b.u(65)
    if not b.u(1):
        return frame_bits, None, None
    b.ue()
    rate, size = b.u(4) + 6, b.u(4) + 4
    return frame_bits, (b.ue() + 1) << rate, (b.ue() + 1) << size


def reslice(nal, was, bits, idr_id):
    """A slice of x264 with a frame number of `bits` bits (it had `was`) and the IDR number idr_id. The header changes
    its length, so the picture data, which starts on a whole byte, is moved."""
    b = Bits(nal)
    b.ue()
    intra = b.ue() % 5 == 2
    b.ue()
    head, number = b.text[8:b.at], b.u(was)
    head += format(number, f"0{bits}b")
    if kind(nal) == IDR:
        b.ue()
        code = bin(idr_id + 1)[2:]
        head += "0" * (len(code) - 1) + code
    rest = b.at
    if not intra and b.u(2):
        raise ValueError("a slice with its own references")
    if b.u(2 if kind(nal) == IDR else 1):
        raise ValueError("a slice that marks references")
    if not intra:
        b.ue()                                  # cabac_init_idc
    b.ue()                                      # slice_qp_delta
    if b.ue() != 1:
        b.ue(), b.ue()                          # the deblocking filter's offsets
    head += b.text[rest:b.at]
    head += "1" * (-len(head) % 8)
    body = b.text[b.at + -b.at % 8:]
    raw = b"".join(int(t, 2).to_bytes(len(t) // 8, "big") for t in (head, body))
    return bytes([1 << 5 | kind(nal)]) + re.sub(b"\0\0(?=[\0-\3])", b"\0\0\3", raw)


def idr_number(nal, bits):
    b = Bits(nal)
    b.ue(), b.ue(), b.ue(), b.u(bits)
    return b.ue()


def dress(units, old):
    """x264's pictures in the original's access units: its SPS and SEI, x264's PPS and slices."""
    first = {kind(n): n for n in nals(units[0])}
    sps = next(n for n in nals(old[0]) if kind(n) == SPS)
    was, bits, out = sequence(first[SPS])[0], sequence(sps)[0], []
    for unit, model in zip(units, old, strict=True):
        new, = (n for n in nals(unit) if kind(n) in (SLICE, IDR))
        parts = []
        for n in nals(model):
            if kind(n) in (SLICE, IDR):
                if kind(n) != kind(new):
                    raise ValueError("an IDR frame in another place")
                parts.append(reslice(new, was, bits, idr_number(n, bits) if kind(n) == IDR else 0))
            elif kind(n) != PPS:
                parts.append(n)
            elif not out:                       # one PPS for the GOP; the original may change it on the way
                parts.append(first[PPS])
        out.append(b"\0" + b"".join(b"\0\0\1" + p for p in parts))
    return out


def encode(frames, crf, old, tune=None):
    """Access units of the I420 frames as one GOP, in place of the access units `old`."""
    models = [nals(u) for u in old]
    _, rate, size = sequence(next(n for n in models[0] if kind(n) == SPS))
    keys = "+".join(f"eq(n,{i})" for i, m in enumerate(models) if any(kind(n) == IDR for n in m))
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "v.264"
        ffmpeg("-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", FPS, "-i", "-", "-c:v", "libx264",
               "-preset", "veryslow", *(("-tune", tune) if tune else ()), "-crf", str(crf), "-maxrate", str(rate),
               "-bufsize", str(size), "-force_key_frames", f"expr:{keys}", "-forced-idr", "1",
               "-x264-params", X264, "-f", "h264", str(out), input=np.ascontiguousarray(frames).tobytes())
        units = access_units(out.read_bytes())
    if len(units) != len(frames):
        raise ValueError(f"{len(units)} access units for {len(frames)} frames")
    return dress(units, old)


def fit(old, frames, tune=None):
    """(new packs of a GOP, crf): the best quality of the CRF range that fits the old packs."""
    models = access_units(video(old))
    low, high, best = *CRF, None
    while low < high:
        crf = low if best is None and low == CRF[0] else (low + high) // 2      # the best often fits at once
        data = refill(old, encode(frames, crf, models, tune))
        if data:
            best, high = data, crf
        else:
            low = crf + 1
    if best is None:
        raise ValueError("a GOP does not fit its packs")
    return best, low


def rebuild(pmf, english, wanted, jobs=3, tune=None, say=print):
    """The movie with new pictures, the same size. wanted(a, b) says whether frames a..b-1 change at all, and
    english(a, b) returns these frames as I420 (called in order, one GOP at a time, from this thread)."""
    pk = packs(pmf)
    out, at, running, done = bytearray(pmf), 0, [], 0
    spans = []
    for a, b, n in gops(pk):
        if wanted(at, at + n):
            spans.append((a, b, at, at + n))
        at += n

    def collect():
        nonlocal done
        (a, b, f0, f1), job = running.pop(0)
        data, crf = job.result()
        out[HDR + a * PACK:HDR + b * PACK] = data
        done += 1
        say(f"  {done}/{len(spans)}: frames {f0}-{f1 - 1}, crf {crf}")

    with ThreadPoolExecutor(jobs) as pool:
        for span in spans:
            a, b, f0, f1 = span
            running.append((span, pool.submit(fit, pk[a:b], english(f0, f1), tune)))
            while len(running) > jobs:          # few pictures wait in memory
                collect()
        while running:
            collect()
    return bytes(out)


def problems(old, new):
    """What differs from the original's layout."""
    if len(old) != len(new) or old[:HDR] != new[:HDR]:
        return ["size or header differ"]
    a, b, bad = packs(old), packs(new), []
    if gops(a) != gops(b):
        return ["GOPs differ"]
    if any(x[:14] != y[:14] or (any(s == 0xBD for s, *_ in i) and x != y) for (x, i), (y, _) in zip(a, b)):
        bad.append("a clock or an audio pack changed")
    units, at = access_units(video(b)), 0
    for first, _, n in gops(b):
        if sizes(b, first, n) != [len(u) for u in units[at:at + n]]:
            bad.append(f"frames {at}-{at + n - 1}: the index lists other sizes")
        at += n
    if len(units) != at or frame_count(new) != at:
        bad.append("frames are missing")
    for i, pair in enumerate(zip(access_units(video(a)), units)):
        x, y = ([(kind(n), b"" if kind(n) in (SLICE, IDR) else n) for n in nals(u) if kind(n) != PPS] for u in pair)
        if x != y:
            bad.append(f"frame {i}: another sequence header, timing or frame type (players stop there)")
            break
    return bad


def main(args):
    if len(args) == 3 and args[0] == "problems":
        bad = problems(*(Path(p).read_bytes() for p in args[1:]))
        print("\n".join(bad) or "same layout")
        return bool(bad)
    if len(args) != 2 or args[0] != "info":
        print(__doc__)
        return 2
    pmf = Path(args[1]).read_bytes()
    pk, at = packs(pmf), 0
    units = access_units(video(pk))
    print(len(units), "access units,", frame_count(pmf), "frames decode")
    for a, b, n in gops(pk):
        size = sum(map(len, units[at:at + n]))
        same = refill(pk[a:b], units[at:at + n])
        print(f"packs {a}-{b}  frames {at}-{at + n - 1}  {size * 8 * 29.97 / n / 1000:.0f} kbit/s  "
              f"refill {'fits' if same else 'TOO BIG'}")
        at += n
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
