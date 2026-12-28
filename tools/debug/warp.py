"""Debug tool: from a cold boot, run any event of any script file.

    python -X utf8 tools/debug/warp.py SCRIPT EVENT [--iso ISO] [--out DIR] [--pages N] [--shot-every N] [--keys K]
    python -X utf8 tools/debug/warp.py sol01 120 --pages 20

SCRIPT is sol00..sol05, niko or niko0000..niko0049; EVENT is the index in that file's offset table (tools/scr.py FILE N
prints it). The run cold boots, starts a new game, and at the first dialogue box writes the script file over the script
buffer and points the interpreter at the event; then it presses KEYS `pages` times (one box per press), shooting after
each. PPSSPP has no Lua and save states of this game do not load in the headless build, so every warp is a cold boot
(about 15 s)."""
import argparse
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import iso9660  # noqa: E402
import scr  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(str(SCRIPTS))
import psp  # noqa: E402

ISO = ROOT / "rom/Narisokonai Eiyuutan - Taiyou to Tsuki no Monogatari.iso"
UMD = "/PSP_GAME/USRDIR/umd/"

BUF_PTR = 0x08A3EEF0  # u32: the script buffer (the whole .scr file)
DATA_PTR = 0x097DC8F8  # u32: the buffer's event data (after the offset table)
POS = 0x097D941C  # u32: interpreter position, from DATA_PTR
BUF_SIZE = 0xEB000

# New game: hero Danish, default name, sit through the opening, stop at the merchant's first box.
NEW_GAME = "6 circle;120 -;6 circle;200 -;6 start;120 -;6 circle;2600 -;" + "6 circle;200 -;" * 3


def disc_file(iso, name):
    with open(iso, "rb") as f:
        for path, lba, size, _ in iso9660.listing(f):
            if path == UMD + name:
                f.seek(lba * 2048)
                return f.read(size)
    sys.exit(f"{name}: not on the disc")


class Game:
    """One headless PPSSPP driven from a cold boot."""

    def __init__(self, iso=ISO, out="work/qa/warp"):
        self.iso, self.out = str(iso), str(out)
        ms = os.path.abspath(os.path.join(self.out, "memstick"))
        import shutil
        shutil.rmtree(ms, ignore_errors=True)
        self.run = psp.Run(psp.find_emu(None), self.iso, self.out, memstick=ms)
        self.run.ws.s.settimeout(600)  # a long run_to under a loaded machine passes the default 30 s
        self.frame = 0
        self.watch = set()  # code addresses with a breakpoint; each is removed once it runs

    def play(self, route):
        """Play a route string from the current frame."""
        for n, keys in psp.parse_route(route):
            self.run.press(keys)
            self.frame += n
            self._run_to(self.frame)

    def _run_to(self, frame):
        if not self.watch:
            return self.run.run_to(frame)
        ws, target = self.run.ws, self.run.base + round(frame * psp.FRAME_US)
        while True:
            st = ws.call("cpu.status")
            if st["stepping"] and st["pc"] in self.watch:
                ws.call("cpu.breakpoint.remove", address=st["pc"])
                self.watch.remove(st["pc"])
            if st["us"] >= target - 100:
                return
            if st["stepping"]:
                ws.call("cpu.runUntilTime", us=target)
            self.run.wait_stop(target)

    def executes(self, addresses, route="40 -"):
        """Which of the code ADDRESSES run while ROUTE plays (the game's proof that a screen came up)."""
        self.watch = set(addresses)
        for a in self.watch:
            self.run.ws.call("cpu.breakpoint.add", address=a, enabled=True)
        self.play(route)
        hit = set(addresses) - self.watch
        for a in self.watch:
            self.run.ws.call("cpu.breakpoint.remove", address=a)
        self.watch = set()
        return hit

    def u32(self, addr):
        return struct.unpack("<I", self.run.ws.mem(addr, 4))[0]

    def write(self, addr, data):
        import base64
        for i in range(0, len(data), 0x8000):
            self.run.ws.call("memory.write", address=addr + i, base64=base64.b64encode(data[i:i + 0x8000]).decode())

    def boot(self):
        """Cold boot to the title menu."""
        route = (ROOT / "tools/routes/boot.txt").read_text(encoding="utf-8")
        self.play(";".join(l for l in route.splitlines() if not l.startswith("#")))

    def new_game(self):
        self.boot()
        self.play(NEW_GAME)
        if self.u32(POS) == 174 + scr.events(disc_file(self.iso, "sol00.scr"))[899][1] - (
                self.u32(DATA_PTR) - self.u32(BUF_PTR)):
            # Let the carriage finish and arrive at the merchant's actual wait.
            self.play("6 circle;200 -")

    def warp(self, script, event):
        """At a dialogue box: the next command the interpreter reads is EVENT's first."""
        data = disc_file(self.iso, f"{script}.scr")
        found = scr.events(data)
        if not 0 <= event < len(found):
            sys.exit(f"{script}: events are 0..{len(found) - 1}")
        buf = self.u32(BUF_PTR)
        base = 3 + 3 * len(found)
        # The loader replaces its size word with the read count. Read the patched
        # lui/ori pair instead, so both original and enlarged buffers work.
        capacity = (self.u32(0x08807624) & 65535) << 16 | (self.u32(0x08807638) & 65535)
        assert len(data) <= capacity, f"{script}.scr is {len(data):#x} bytes, buffer {capacity:#x}"
        assert self.run.ws.mem(buf, 3) != b"\0\0\0", "no script loaded: not in the game yet"
        self.write(buf, data)
        self.write(DATA_PTR, struct.pack("<I", buf + base))
        self.write(POS, struct.pack("<I", found[event][1] - base))

    def inject(self, event):
        """At a dialogue box: run EVENT (raw event bytes) next, as the only event of a script."""
        buf = self.u32(BUF_PTR)
        assert len(event) + 6 <= BUF_SIZE, f"event of {len(event):#x} bytes"
        self.write(buf, (1).to_bytes(3, "little") + bytes(3) + event)
        self.write(DATA_PTR, struct.pack("<I", buf + 6))
        self.write(POS, struct.pack("<I", 0))

    def shot(self, name):
        return self.run.shot(name)

    def close(self):
        self.run.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script")
    ap.add_argument("event", type=int)
    ap.add_argument("--iso", default=str(ISO))
    ap.add_argument("--out", default="work/qa/warp")
    ap.add_argument("--pages", type=int, default=8)
    ap.add_argument("--wait", type=int, default=120, help="frames between presses")
    ap.add_argument("--keys", default="circle")
    a = ap.parse_args(argv)
    game = Game(a.iso, a.out)
    try:
        game.new_game()
        game.warp(a.script, a.event)
        for i in range(a.pages):
            game.play(f"6 {a.keys};{a.wait} -")
            game.shot(f"p{i:03d}.png")
    finally:
        game.close()
    print(f"{a.script} event {a.event}: {a.pages} shots in {a.out}")


if __name__ == "__main__":
    main()
