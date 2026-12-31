"""String viewer: show any line in the game's own dialogue box, from a cold boot.

    python -X utf8 tools/debug/show.py sol01:0x1234 sol00:0x984e8 [--out DIR] [--iso ISO]
    python -X utf8 tools/debug/show.py --text "Any text\\E" --speaker "Name"
    python -X utf8 tools/debug/show.py --file IDS.txt        one id per line

A line's id is SCRIPT:OFFSET, the file offset of its opening FEFE (tools/scr.py prints it). The box holds the lines up to
the one that ends the message (\\E or \\K), as in the game. --iso shows the strings of a build, so ids are read from the
same image. Every box is one shot, OUT/box000.png..; OUT/shown.tsv records which id each shot holds (coverage)."""
import argparse
import struct
import sys

import warp
import scr

SPEAKER, WAIT = 0x8081, 0x81A2  # "next line is the speaker's name", "wait for a button"
END = (rb"\E", rb"\K")


def message(data, table, offset):
    """The lines of the message that starts at OFFSET."""
    for _, start, end in scr.events(data):
        if not start <= offset < end:
            continue
        lines, taking = [], False
        for token in scr.tokens(data, start, end, table):
            taking = taking or token[1] == offset
            if not taking:
                continue
            if token[0] != "text":
                break
            lines.append(token[2].removeprefix(b"%S"))  # a choice outside its choice op draws nothing
            if token[2].rstrip().endswith(END):
                break
        if lines:
            return lines
    sys.exit(f"no line at {offset:#x}")


def event(boxes):
    """[(speaker bytes or None, [line bytes])] -> event bytes."""
    line = lambda b: b"\xfe\xfe" + b + b"\xfe\xfe"
    out = b""
    for speaker, lines in boxes:
        if speaker is not None:
            out += struct.pack("<H", SPEAKER) + line(speaker)
        if not lines[-1].rstrip().endswith(END):
            lines = [*lines[:-1], lines[-1] + rb"\E"]
        out += b"".join(map(line, lines)) + struct.pack("<H", WAIT)
    return out


def show(boxes, iso, out, names):
    game = warp.Game(iso, out)
    try:
        game.new_game()
        game.inject(event(boxes))
        game.play("180 -;6 circle;60 -")  # closes the merchant's box, once it has typed out
        with open(f"{out}/shown.tsv", "w", encoding="utf-8") as log:
            for i, name in enumerate(names):
                game.play("180 -")  # the box types its text out
                game.shot(f"box{i:03d}.png")
                log.write(f"box{i:03d}.png\t{name}\n")
                game.play("6 circle;30 -")
    finally:
        game.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--file")
    ap.add_argument("--text", action="append", default=[])
    ap.add_argument("--speaker")
    ap.add_argument("--iso", default=str(warp.ISO))
    ap.add_argument("--out", default="work/qa/show")
    a = ap.parse_args(argv)
    ids = list(a.ids)
    if a.file:
        ids += [l.split()[0] for l in open(a.file, encoding="utf-8") if l.strip()]
    table = scr.arg_table(warp.disc_file(a.iso, "sol00.bin"))
    files, boxes, names = {}, [], []
    for i in ids:
        script, _, offset = i.partition(":")
        data = files.setdefault(script, warp.disc_file(a.iso, f"{script}.scr"))
        boxes.append((None, message(data, table, int(offset, 16))))
        names.append(i)
    speaker = a.speaker.encode("cp932") if a.speaker else None
    for text in a.text:
        boxes.append((speaker, [text.encode("cp932")]))
        names.append(text)
    if not boxes:
        ap.error("nothing to show")
    show(boxes, a.iso, a.out, names)
    print(f"{len(boxes)} boxes -> {a.out}")


if __name__ == "__main__":
    main()
