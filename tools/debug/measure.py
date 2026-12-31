"""Cold-boot measurement routes for build/markers.iso. One invocation per independent boot."""
import struct
import sys
from pathlib import Path
import shutil

import regen
import show
import warp
import psp
import iso9660
import sfo

ROOT = warp.ROOT
# measure.py ROUTE shoots build/markers.iso; measure.py ROUTE ISO OUTDIR shoots any other build by the same route.
ISO = ROOT/"build/markers.iso"
OUT = ROOT/"work/qa/marker"
if len(sys.argv) == 4:
    ISO, OUT = ROOT/sys.argv[2], ROOT/sys.argv[3]


def route(name):
    game = warp.Game(ISO, OUT/name)

    def shot(file, path=""):
        if path:
            game.play(regen.expand(path))
        if psp.blank(game.shot(file+".png")):
            raise ValueError(f"{name}/{file} is blank")

    try:
        if name == "type":
            game.play("700 -")
            shot("prompt")
            game.play("6 circle;200 -;6 circle;200 -;6 circle;300 -;6 circle;300 -;6 start;300 -")
            shot("hero", "6 circle;120 -")
            shot("entry", "6 circle;200 -")
            shot("opening", "6 start;120 -;6 circle;2600 -;4*(6 circle;200 -);300 -")
            assert game.u32(0x08A3EEF4) + 0x9A000 <= game.u32(warp.BUF_PTR)
            ruler = b"1234567890"*4+b"123456"
            lines = ["".join(chr(i+0xfee0 if chr(i) in "%*\\^~" else i) for i in r).encode("cp932")
                     for r in (range(32,64), range(64,96), range(96,127))]
            lines[0] += b"  AB"
            boxes = [(b"[00] ABCDEFGHIJKL", [ruler]*3),
                     (b"[01] Danish", lines),
                     (None, [b"[02] Short line."])]
            game.inject(show.event(boxes))
            for i in range(len(boxes)):
                shot(f"page{i}", "6 circle;510 -")
        elif name == "preview":
            game.boot()
            # Reuse the fresh system save's artwork in an isolated slot for the
            # firmware list only. Never load this as game progress.
            saves = Path(game.run.ms)/"PSP/SAVEDATA"
            slot = saves/"ULJS00177DATA00"
            shutil.copytree(saves/"ULJS00177DATA_S", slot)
            param = slot/"PARAM.SFO"
            with ISO.open("rb") as iso:
                _, lba, size, _ = next(r for r in iso9660.listing(iso) if r[0]=="/PSP_GAME/PARAM.SFO")
                iso.seek(lba*2048)
                title = sfo.read(iso.read(size))["TITLE"][-1]
            place = game.run.ws.mem(0x992b9b0, 24).split(b"\0")[0].decode("cp932")
            meta = sfo.set_str(param.read_bytes(), "SAVEDATA_DIRECTORY", slot.name)
            meta = sfo.set_str(meta, "TITLE", title)
            meta = sfo.set_str(meta, "SAVEDATA_DETAIL", f"99:59\n{place} Lv.99\n[4E]Danish [4J]Cornet")
            param.write_bytes(meta)
            shot("slot", "6 down;20 -;6 circle;300 -")
            shot("details", "6 triangle;90 -")
        elif name == "alias":
            game.new_game()
            game.play("300 -")
            game.write(0x09a5579c, struct.pack("<i", 40))
            game.write(0x09a55798, struct.pack("<i", 0))
            game.inject(bytes.fromhex("25812800")+show.event([(None, [b"[A] Nickname"])]))
            shot("plate", "6 circle;210 -")
        elif name in ("travel", "fly"):
            if name == "travel":
                regen.reach(game, "sol02:939")
                shot("world", "3*(6 circle;250 -)")
            else:
                game.new_game()
                game.warp(*regen.FIELD)
                shot("world", "5*(6 circle;300 -)")
            layout = game.u32(0x894b030)
            mode = game.u32(0x9a532a4)
            assert all(0x8800000 < x < 0x9ffff00 for x in (layout, mode))
            game.write(layout+0xb8, b"\x06")
            game.write(mode+0x18, struct.pack("<3h", 1, 1, 0))
            assert 0x886ad60 in game.executes([0x886ad60], "24 -")
            shot("target", "25 -")
        elif name == "map":
            regen.reach(game, "sol02:939")
            for i in range(8):
                game.play("6 circle;250 -")
                game.shot(f"map{i}.png")
        elif name in ("field", "book", "stats", "magic", "bag", "journal", "options"):
            game.new_game()
            game.warp(*regen.FIELD)
            shot("land", "5*(6 circle;300 -)")
            if name == "journal":
                # The book filter at 08849070 reads accepted state 2 by quest flag.
                game.write(0x099BD828+152*2, struct.pack("<4h", 2, 2, 2, 2))
            shot("menu", "6 triangle;90 -")
            if name == "options":
                shot("system", "6*(6 down;20 -);6 circle;90 -")
                shot("options", "6 down;20 -;6 circle;90 -")
                return
            if name == "journal":
                shot("journal", "5*(6 down;20 -);6 circle;90 -;6 down;20 -;6 circle;90 -")
                shot("detail", "6 circle;90 -")
                return
            if name == "stats":
                shot("status", "4*(6 down;20 -);6 circle;90 -")
                shot("other", "6 square;90 -")
                return
            if name == "book":
                data = warp.disc_file(ISO, "sol00.scr")
                base = 3+3*int.from_bytes(data[:3], "little")
                # the marker build's "%r[5R]"; a translated build's first timeline entry
                start = (data.find(b"%r[5R]") if b"%r[5R]" in data else data.index(b"%r")) - base
                shot("book", "5*(6 down;20 -);6 circle;90 -")
                shot("empty", "2*(6 down;20 -);6 circle;90 -")
                game.write(0x097cc9dc, struct.pack("<I", 2))
                game.write(0x097d966c, struct.pack("<h", 2))
                game.write(0x097d6ffa, bytes(2))
                game.write(0x097d6fb6, bytes(2))
                game.write(0x097d8a18, struct.pack("<h", 4))
                game.write(0x097dca34, struct.pack("<II", 123, 234))
                game.write(0x097d6650, struct.pack("<4I", start, 0, start-2, 1))
                assert len(game.executes([0x8823224,0x881f160], "10 -")) == 2
                shot("timeline", "30 -")
                shot("quests", "6 cross;60 -;6 up;20 -;6 circle;90 -")
                return
            if name == "magic":
                shot("magic", "6 down;20 -;6 circle;90 -;6 circle;90 -")
                return
            shot("items", "6 circle;90 -")
            if name == "bag":
                shot("inventory", "6 circle;90 -")
                return
            shot("equipment", "6 down;20 -;6 circle;90 -")
            shot("equip_detail", "6 circle;90 -")
            shot("back", "2*(6 cross;90 -)")
            shot("return", "6 cross;90 -")
            shot("status", "4*(6 down;20 -);6 circle;90 -")
        elif name in ("buy", "monster"):
            game.new_game()
            shot("before", "300 -")
            game.inject(bytes.fromhex("6d811d016e81f680"))
            game.run.ws.s.settimeout(70)
            shot("shop", "6 circle;260 -")
            shot("buy", "6 circle;90 -")
            if name == "monster":
                # Exercise the monster description selector in the same two-line help panel.
                address = 0x0980BACC+30*70
                assert game.run.ws.mem(address, 7) == b"%Ms0099"
                game.write(address, b"%Ms0097\0")
                game.write(0x099C878C, bytes(2))
                assert 0x8822394 in game.executes([0x8822394], "30 -")
                shot("entry", "30 -")
                return
            shot("quantity", "6 circle;90 -")
        elif name == "battle":
            regen.reach(game, "sol04:139")
            shot("intro", "6*(6 circle;120 -)")
            for i in range(7):
                shot(f"step{i}", "6 circle;110 -")
        elif name == "turn":
            regen.reach(game, "sol04:139")
            game.play(regen.expand("6*(6 circle;120 -);6*(6 circle;110 -);6 circle"))
            for i in range(24):
                game.play("21 -")
                game.shot(f"f{i:02}.png")
        elif name == "comments":
            regen.reach(game, "sol04:139")
            game.play(regen.expand("6*(6 circle;120 -);4*(6 circle;110 -)"))
            # Scrolling comment queue at 0889DBB0: text, metadata and motion in 112 bytes.
            for i in range(2):
                raw = (f"[{i}] ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz 1234567890").encode()
                slot = bytearray(112)
                slot[:len(raw)] = raw
                struct.pack_into("<hh2xIIhhhhhhh", slot, 82, 0, 1, 0xffffffff, 0xffffffff, 4, 365,
                                 31+35*i, 0, 20*len(raw), -1, 0)
                game.write(0x08a2f744+112*i, slot)
            for i in range(13):
                shot(f"scroll{i}", "21 -")
            assert struct.unpack("<h",game.run.ws.mem(0x08a2f744+98,2))[0] < 0
        elif name == "quests":
            regen.reach(game, "sol00:40")
            game.write(0x099BD828+153*2, struct.pack("<4h", 1, 1, 1, 1))
            shot("list", "6*(6 circle;170 -)")
            shot("details", "6 circle;120 -")
        else:
            _, start, path, _ = next(r for r in regen.read(regen.SCENES) if r[0] == name)
            regen.reach(game, start)
            if name == "choice_list":
                # Longer dialogue needs time to finish before advancing.
                path = "8*(6 circle;230 -)"
            shot("proof", path)
    finally:
        game.close()


if __name__ == "__main__":
    route(sys.argv[1])
