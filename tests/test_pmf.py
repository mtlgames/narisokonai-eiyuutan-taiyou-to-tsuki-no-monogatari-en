"""New pictures in a movie keep its sequence header and timing (skips when the ISO or ffmpeg is absent)."""
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import movies  # noqa: E402
import pmf  # noqa: E402

pytestmark = pytest.mark.skipif(not movies.ROM.is_file() or not shutil.which("ffmpeg"), reason="no dump in rom/ or no ffmpeg")


def test_new_pictures_keep_the_headers(monkeypatch):
    """v7_op_w, frames 295-345: a GOP with four more IDR frames inside."""
    old = movies.originals(["v7_op_w"])["v7_op_w"]
    packs, at = pmf.packs(old), 0
    for a, b, n in pmf.gops(packs):
        if at == 295:
            break
        at += n
    models = pmf.access_units(pmf.video(packs[a:b]))
    assert sum(any(pmf.kind(x) == pmf.IDR for x in pmf.nals(u)) for u in models) == 5
    frames = pmf.decode(old, at, at + n)
    plain, dress = [], pmf.dress
    monkeypatch.setattr(pmf, "dress", lambda units, old: plain.extend(units) or dress(units, old))
    units = pmf.encode(frames, 30, models)
    data = pmf.refill(packs[a:b], units)
    new = old[:pmf.HDR + a * pmf.PACK] + data + old[pmf.HDR + b * pmf.PACK:]
    assert pmf.problems(old, new) == []
    x264 = pmf.ffmpeg("-f", "h264", "-i", "-", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-",
                      input=b"".join(plain)).stdout
    assert pmf.decode(new, at, at + n).tobytes() == x264         # other headers, the same pictures
    assert np.square(pmf.decode(new, at, at + n).astype(np.float32) - frames).mean() < 60

    sps = next(x for x in pmf.nals(units[0]) if pmf.kind(x) == pmf.SPS)
    other = units[0].replace(sps, sps[:-1] + bytes([sps[-1] ^ 0x40]))       # as x264 would write its own
    data = pmf.refill(packs[a:b], [other, *units[1:]])
    assert any("sequence header" in p for p in pmf.problems(old, old[:pmf.HDR + a * pmf.PACK] + data + old[pmf.HDR + b * pmf.PACK:]))
