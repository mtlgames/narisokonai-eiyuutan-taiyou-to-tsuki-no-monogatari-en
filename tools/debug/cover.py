"""A small set of events that runs every opcode the scripts use: the debug tool's tour of every kind of screen.

    python -X utf8 tools/debug/cover.py            greedy set cover over all 57 script files
    python -X utf8 tools/debug/cover.py 818a 816d  events using these opcodes (first 12 each, with counts)
"""
import sys

import warp  # sets sys.path for scr
import scr

SCRIPTS = [f"sol{i:02d}" for i in range(6)] + ["niko"] + [f"niko{i:04d}" for i in range(50)]


def usage(iso=warp.ISO):
    """{(script, event): (set of opcodes, line count)} over every event block."""
    table = scr.arg_table(warp.disc_file(str(iso), "sol00.bin"))
    out = {}
    for name in SCRIPTS:
        data = warp.disc_file(str(iso), f"{name}.scr")
        seen = set()
        for i, start, end in scr.events(data):
            if start in seen:
                continue
            seen.add(start)
            toks = list(scr.tokens(data, start, end, table))
            out[name, i] = ({t[2] for t in toks if t[0] == "op"}, sum(t[0] == "text" for t in toks))
    return out


def cover(events):
    left = set().union(*(ops for ops, _ in events.values()))
    chosen = []
    while left:
        # most new opcodes, then the fewest lines (quick to run)
        key = max(events, key=lambda k: (len(events[k][0] & left), -events[k][1]))
        chosen.append((key, sorted(events[key][0] & left)))
        left -= events[key][0]
    return chosen


if __name__ == "__main__":
    events = usage()
    if sys.argv[1:]:
        for arg in sys.argv[1:]:
            op = int(arg, 16)
            hits = [k for k, (ops, _) in events.items() if op in ops]
            print(f"{op:04x}: {len(hits)} events", " ".join(f"{s}:{i}" for s, i in hits[:12]))
    else:
        chosen = cover(events)
        print(len(events), "events,", len(chosen), "cover",
              len(set().union(*(o for o, _ in events.values()))), "opcodes")
        for (s, i), new in chosen:
            print(s, i, events[s, i][1], " ".join(f"{o:04x}" for o in new))
