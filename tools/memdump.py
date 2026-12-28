"""Dump PSP RAM after a route:  python -X utf8 tools/memdump.py OUT.bin ADDR SIZE [--route FILE] [--state FILE]

ADDR and SIZE are hex (ADDR 0x08804000..0x0A000000). The route defaults to tools/routes/boot.txt."""
import argparse
import os
import sys
from pathlib import Path

from skill import SCRIPTS

sys.path.append(str(SCRIPTS))
import psp  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ISO = ROOT / "rom/Narisokonai Eiyuutan - Taiyou to Tsuki no Monogatari.iso"


def dump(ranges, route="tools/routes/boot.txt", state=None, iso=ISO, out="work/qa/memdump"):
    """Run ROUTE and return the bytes of each (addr, size) in ranges."""
    steps = psp.parse_route(Path(route).read_text(encoding="utf-8")) if route else []
    frames = sum(n for n, _ in steps) or 600
    ms = os.path.abspath(os.path.join(out, "memstick"))
    run = psp.Run(psp.find_emu(None), str(iso), out, state, memstick=ms)
    try:
        for f, _, keys in psp.plan(steps, frames, set()):
            run.run_to(f)
            run.press(keys)
        return [run.ws.mem(a, n) for a, n in ranges]
    finally:
        run.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("outfile")
    ap.add_argument("addr", type=lambda s: int(s, 16))
    ap.add_argument("size", type=lambda s: int(s, 16))
    ap.add_argument("--route", default="tools/routes/boot.txt")
    ap.add_argument("--state")
    a = ap.parse_args()
    Path(a.outfile).write_bytes(dump([(a.addr, a.size)], a.route, a.state)[0])
    print(f"{a.outfile}: {a.size:#x} bytes from {a.addr:#010x}")
