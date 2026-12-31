"""pmf_audio.py: the sound of a movie on the disc as a WAV, to listen to (ffmpeg does not see the ATRAC3plus stream of a .pmf).

    python -X utf8 tools/pmf_audio.py v7_tako OUT.wav [START END]     seconds from the first picture; ffmpeg filters after --af

Private stream 1 (0xBD) holds a 4-byte header per packet, then frames `0F D0, u16 format, 4 zero bytes, data`. The format word is
the one an .oma header has, so the frames go to ffmpeg as an .oma file."""
import subprocess
import sys

import pmf
from movies import originals

FRAME = 2048 / 44100            # seconds of one frame


def pts(pk, o):
    """The presentation time of the packet at o, in seconds, or None."""
    return pmf.pts_of(pk[o + 9:o + 14]) / 90000 if pk[o + 7] & 0x80 else None


def oma(movie):
    """(.oma bytes, seconds the sound starts after the picture)."""
    stream, sound, picture = bytearray(), None, None
    for pk, items in pmf.packs(movie):
        for sid, o, _, start in items:
            if sid == 0xE0 and picture is None:
                picture = pts(pk, o)
            if sid == 0xBD:
                sound = pts(pk, o) if sound is None else sound
                stream += pk[start + 4:o + 6 + int.from_bytes(pk[o + 4:o + 6], "big")]
    if stream[:2] != b"\x0f\xd0":
        raise ValueError(f"no ATRAC3plus frame at the start: {stream[:8].hex()}")
    word = stream[2:4]
    size = (int.from_bytes(word, "big") & 0x3FF) * 8 + 8
    frames = [stream[p:p + 8 + size] for p in range(0, len(stream) - size - 7, 8 + size)]
    if any(f[:4] != stream[:4] for f in frames):
        raise ValueError("a frame header is not where the frame size puts it")
    header = b"EA3\x01\x00\x60\xff\xff" + bytes(24) + b"\x01\x00" + word
    return header.ljust(96, b"\0") + b"".join(f[8:] for f in frames), sound - picture


def main(args):
    extra = args[args.index("--af") + 1] if "--af" in args else ""
    args = args[:args.index("--af")] if "--af" in args else args
    name, out, *span = args
    data, late = oma(originals([name])[name])
    filters = [f"adelay={round(late * 1000)}:all=1"] if late > 0 else [f"atrim=start={-late}", "asetpts=PTS-STARTPTS"]
    if span:
        filters += [f"atrim=start={span[0]}:end={span[1]}", "asetpts=PTS-STARTPTS"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "oma", "-i", "-", "-af", ",".join(filters + [extra] * bool(extra)), out],
                   input=data, check=True)
    print(f"{out}: sound starts {late:+.3f} s from the first picture")


if __name__ == "__main__":
    main(sys.argv[1:])
