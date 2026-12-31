"""How the script's events lead to each other: python -X utf8 tools/flow.py -> tbl/flow.tsv (needs the original ISO).

Columns: place (file:offset), kind, text. Read from the original sol0N scripts, for `batches.py chapters`, which needs no ISO.
- event: an event starts here. Text: its number, then what leads to it: `jump EVENT`, or `choice EVENT PLACE` with the
  place of the option that was picked.
- when: from this line on (to the next row) the text is shown only then. Conditions, outermost first, joined by " + ":
  `Peter leads`, `Peter in the party` (0x80F2 with 0x00 or 0xFF; flag 8 is the leader too), `flag 33 up to 11` (0x808C-0x808F, mostly story stages),
  `person 5006`, `map 5C`, `a check` (items, quests), `otherwise` (the cases above it at the same level didn't hold).
  Empty: always. Only what the event itself opens is listed."""
import struct
from collections import defaultdict
from pathlib import Path

import scr
from voices import FACES

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tbl/flow.tsv"
OPEN, CLOSE, CASE, ELSE, RETURN, CHOICE, JUMP = 0x8149, 0x814A, 0x80F2, 0x80F3, 0x80F6, 0x80A1, 0x80A7
FLAG = {0x808C: "{}", 0x808D: "not {}", 0x808E: "{} or more", 0x808F: "up to {}"}
LEADER = 8  # the flag that holds the leader's hero number
CHECKS = {0x8088, 0x8089, 0x8090, 0x8091, 0x8092, 0x809F, 0x80EC, 0x80ED, 0x816D, *FLAG}


def u16s(args):
    return [v for v, in struct.iter_unpack("<H", args[:len(args) // 2 * 2])]


def condition(op, args):
    if op in FLAG:
        flag, value = u16s(args)[:2]
        if flag == LEADER and 3 <= value <= 12 and op in (0x808C, 0x808D):
            return f"{FACES[value]} leads" if op == 0x808C else f"{FACES[value]} doesn't lead"
        return f"flag {flag} " + FLAG[op].format(value)
    return "a check"


def cases(tokens):
    """{index of an OPEN: the condition its block needs}, {indexes of the blocks that only hold a condition}."""
    found, bare, before = {}, set(), None
    i = 0
    while i < len(tokens):
        op = tokens[i][2] if tokens[i][0] == "op" else None
        if op == CASE:
            hero, how = tokens[i][3][:2]
            before = f"{FACES.get(hero, f'npc{hero:02X}')} {'in the party' if how else 'leads'}"
        elif op == 0x8136:
            before = f"person {tokens[i][3][1]:02X}{tokens[i][3][0]:02X}"
        elif op in (0x8135, 0x813A):
            before = f"map {tokens[i][3][0]:02X}"
        elif op == OPEN:
            if before:
                found[i], before = before, None
            j = i + 1
            while j < len(tokens) and tokens[j][0] == "op" and tokens[j][2] in CHECKS:
                j += 1
            if j > i + 1 and j + 1 < len(tokens) and [t[2] if t[0] == "op" else None for t in tokens[j:j + 2]] == [CLOSE, OPEN]:
                found[j + 1] = " and ".join(dict.fromkeys(condition(*t[2:]) for t in tokens[i + 1:j]))
                bare |= {i, j}
        else:
            before = None
        i += 1
    return found, bare


def flow(name, data, table):
    index = scr.events(data)
    first = {}
    for event, start, _ in index:
        first.setdefault(start, event)
    alias = {event: first[start] for event, start, _ in index}
    tokens, starts = [], {}
    for start, end in sorted({(s, e) for _, s, e in index}):
        starts[len(tokens)] = start
        tokens += scr.tokens(data, start, end, table)
    found, bare = cases(tokens)
    into, rows, texts = defaultdict(list), [], []
    stack, base, other, event, last, ended = [], 0, False, None, None, False
    for i, token in enumerate(tokens):
        if i in starts:
            event, base, other, last, texts = first[starts[i]], len(stack), False, "", []
            rows.append((starts[i], "event", str(event)))
        if token[0] == "text":
            texts.append(token[1])
            chain = [c for case, late in stack[base:] for c in (late and "otherwise", case) if c] + ["otherwise"] * other
            when = " + ".join(c for a, c in zip([""] + chain, chain) if a != c)
            if when != last:
                rows.append((token[1], "when", when))
                last = when
            ended = False
            continue
        op, args = token[2:]
        if i in bare:
            continue
        if op == OPEN:
            case = found.get(i, "")
            stack.append((case, other and not case))
            other = False
        elif op == CLOSE:
            if stack:
                case, late = stack.pop()
                other = late or bool(case) and ended
            base = min(base, len(stack))
        elif op == ELSE:
            other = True
        elif op in (CHOICE, JUMP):
            targets = u16s(args)
            options = texts[-len(targets):] if op == CHOICE and len(texts) >= len(targets) else [None] * len(targets)
            for target, option in zip(targets, options):
                if target in alias:
                    how = f"choice {event}" + (f" {name}:{option:06X}" if option else "") if op == CHOICE else f"jump {event}"
                    if how not in into[alias[target]]:
                        into[alias[target]].append(how)
        ended = op in (RETURN, JUMP, CHOICE) or ended and op in (CLOSE, ELSE)
    return [(f"{name}:{place:06X}", kind, "; ".join([text, *into[int(text)]]) if kind == "event" else text)
            for place, kind, text in rows]


def main():
    from extract import originals
    files = originals()
    table = scr.arg_table(files["tables"])
    rows = [row for name in sorted(files) if name.startswith("sol0") for row in flow(name, files[name], table)]
    OUT.write_text("".join("\t".join(row) + "\n" for row in rows), encoding="utf-8", newline="\n")
    print(f"{len(rows)} rows -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
