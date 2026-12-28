"""Who speaks each script line: python -X utf8 tools/voices.py -> tbl/voices.tsv (id<TAB>speaker label).

Read from the original scripts. 0x8125 and 0x80F8 set the portrait: 3..12 are the ten heroes in table order, 14 Folia,
15 the seed spirit, 0xF0 whoever leads the party. 0x80F2 is a case of the switch on the leader and 0x80F3 its else, so a
0xF0 line gets the heroes who can say it. Events are entry points into one stream whose 0x8149/0x814A blocks balance
only over the whole file, so the walk is continuous. Choice targets (0x80A1) and jumps (0x80A7) end the running path and
hand their cases to the event they name. Only rows that catalogue ids point at are written."""
import json
import struct
from collections import defaultdict
from pathlib import Path

import scr

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tbl/voices.tsv"
FIXES = ROOT / "tbl/voice-fixes.tsv"  # id, speaker, why: labels the opcodes can't give or give wrongly (found by story readers)
HEROES = ["Danish", "Peter", "Bread", "Muffin", "Croque", "Cornet", "Pudding", "Roll", "Savarin", "Panini"]
# niko*.scr has one event per speaker, in an order of its own (read from the lines: pronouns, verb endings, who is named)
NIKO = {1: "Croque", 2: "apprentice adventurer", 3: "Schneider", 4: "Roll", 5: "Peter", 6: "Pudding", 7: "Bread",
        8: "Cornet", 9: "Danish", 10: "Muffin", 11: "Savarin", 32: "fire temple guard", 33: "Danish", 34: "Peter",
        35: "Bread", 36: "Muffin", 37: "Muffin", 38: "Cornet", 39: "Pudding", 40: "Savarin", 41: "Aranei",
        **dict.fromkeys(range(42, 46), "Spirit"), 46: "Zelf", 47: "Zelf", 48: "Altair"}
# the same events in niko.scr and niko0000.scr are other fighters
BOSSES = {19: "Pudding", **dict.fromkeys((21, 22, 24, 25), "tainted fruit"), 23: "Swindell", 26: "Auguste",
          29: "Panini", 30: "Schneider", 31: "Velguor", 32: "Holto", 33: "Aranei",
          **dict.fromkeys(range(34, 38), "Spirit"), 38: "Zelf", 39: "Zelf", 40: "Altair"}
FIRST, ALL, NONE = 3, frozenset(range(3, 13)), frozenset()
FACES = {1: "narration", 14: "Folia", 15: "Spirit", **{FIRST + i: n for i, n in enumerate(HEROES)}}
LEADER = 0xF0
PLATE = -1  # the last name plate speaks until a portrait instruction names someone else; label "plate"


def label(face, cases):
    if face == LEADER:
        return "Leader" if cases in (ALL, NONE) else "/".join(HEROES[c - FIRST] for c in sorted(cases))
    return "" if face is None else FACES.get(face, f"npc{face:02X}")


def voices(data, table):
    index = scr.events(data)
    starts = defaultdict(list)
    for event, start, _ in index:
        starts[start].append(event)
    blocks = [(s, e, list(scr.tokens(data, s, e, table))) for s, e in sorted({(s, e) for _, s, e in index})]
    known = {}
    for _ in range(8):  # calls nest a few levels deep
        reached, texts = defaultdict(frozenset), {}
        stack, now, seen, pending, face, named = [], ALL, NONE, None, None, False
        for start, _, tokens in blocks:
            now |= frozenset().union(*(known.get(i, NONE) for i in starts[start]))
            if not stack:
                face = None
            for token in tokens:
                if token[0] == "text":
                    if named:
                        face, named = PLATE, False
                    texts[token[1]] = "plate" if face == PLATE else label(face, now)
                    continue
                op, args = token[2], token[3]
                if op == 0x8081:
                    named = True
                elif op == 0x80F2:
                    pending = args[0] if args[0] in ALL else None
                elif op == 0x8149:
                    stack.append((now, seen, pending))
                    now, seen, pending = (frozenset({pending}) if pending else now), NONE, None
                elif op == 0x814A:
                    now, seen, case = stack.pop()
                    seen |= {case} if case else NONE
                    pending = None
                elif op == 0x80F3:
                    now -= seen
                elif op == 0x8125:  # second byte 1: an NPC portrait numbered from 0 again
                    face = args[0] + 0x100 * args[1]
                elif op == 0x80F8:
                    face = args[0]
                elif op in (0x80A1, 0x80A7):
                    for event, in struct.iter_unpack("<H", args[:len(args) // 2 * 2]):
                        reached[event] |= now
                    now = NONE
        if dict(reached) == known:
            break
        known = dict(reached)
    return texts


def main():
    from extract import originals
    # one row stands for every place the disc shows the same text (slots): name everyone who says it
    wanted = {row["id"]: row.get("slots") or [row["id"]]
              for path in (ROOT / "script").glob("*.json") for row in json.loads(path.read_text("utf-8"))}
    files = originals()
    table = scr.arg_table(files["tables"])
    rows = []
    for name in sorted(files):
        if name.startswith("sol"):
            rows += [(f"{name}:{pos:06X}", who) for pos, who in sorted(voices(files[name], table).items())]
        elif name.startswith("niko"):
            for start, end in sorted({(s, e) for _, s, e in scr.events(files[name])}):
                event = next(i for i, s, _ in scr.events(files[name]) if s == start)
                who = (NIKO | BOSSES if name in ("niko", "niko0000") else NIKO).get(event, f"battle{event}")
                rows += [(f"{name}:{t[1]:06X}", who) for t in scr.tokens(files[name], start, end, table)
                         if t[0] == "text"]
    label = dict(rows)
    said = {i: "/".join(dict.fromkeys(w for s in slots for w in (label.get(s) or "").split("/") if w))
            for i, slots in wanted.items()}
    said |= dict(r.split("\t")[:2] for r in FIXES.read_text(encoding="utf-8").splitlines())
    rows = [f"{i}\t{who}" for i, who in sorted(said.items()) if who]
    OUT.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} lines with a speaker -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
