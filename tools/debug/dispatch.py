"""Trace the first script dispatches after hero select, including the live event index."""
import sys
import struct
from pathlib import Path

import warp
import scr
import psp


def trace(iso):
    name = Path(iso).stem
    game = warp.Game(iso, warp.ROOT/"work/qa/dispatch"/name)
    b = warp.disc_file(iso, "sol00.scr")
    index = scr.events(b)
    base = 3 + 3*len(index)
    try:
        game.boot()
        game.play("6 circle;120 -")
        ws = game.run.ws
        mem = ws.mem(0x097D96F0, len(index)*4)
        errors = [(i, s-base, actual) for (i,s,_), (actual,) in zip(index, struct.iter_unpack("<I", mem))
                  if s-base != actual]
        print(len(errors), "index differences", errors[:3])
        pc = 0x882ebec
        ws.call("cpu.breakpoint.add", address=pc, enabled=True)
        game.run.press(["circle"])
        target = game.run.base+round((game.frame+60)*psp.FRAME_US)
        with open(Path(game.out)/"trace.tsv", "w") as log:
            for _ in range(900):
                ws.call("cpu.runUntilTime", us=target)
                game.run.wait_stop(target)
                st = ws.call("cpu.status")
                if st["pc"] != pc:
                    break
                pos = game.u32(warp.POS)+base
                op = int.from_bytes(b[pos:pos+2], "little")
                entry = next((j for j,s,e in index if s <= pos < e), None)
                print(pos, entry, hex(op), b[pos+2:pos+6].hex(), sep="\t", file=log)
                if not (scr.FIRST_OP <= op < scr.FIRST_OP+scr.OPS or op == scr.NEWLINE):
                    print("bad dispatch at", pos, hex(op))
                    break
    finally:
        game.close()


if __name__ == "__main__":
    trace(sys.argv[1] if sys.argv[1:] else warp.ISO)
