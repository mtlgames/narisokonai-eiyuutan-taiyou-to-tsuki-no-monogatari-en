"""The chapters of the story pass, in play order (also run as `batches.py chapters`).

    python -X utf8 tools/chapters.py [--out DIR]      write work/qa/story/chapters/NN_name.txt; chapter files that are no
                                                      longer made move to work/qa/story/old/ with their verdicts
    python -X utf8 tools/chapters.py check [--out DIR]   exit 1 and name the chapters that differ from the script as it is now
    python -X utf8 tools/chapters.py order            links that lead to an earlier place than they come from: a scene in
                                                      the wrong order, or a way back

docs/story/order.tsv puts the scenes of the sol files in order; tbl/flow.tsv (tools/flow.py) says what leads to each event
and under which condition a line is shown. In a chapter file:
    ## SCENE                            a scene of order.tsv
    -- event 31 (after 1654)            an event, and what leads there: an event, or an option picked in one
    -- when: Peter leads                the next lines are shown only then; neighbours with other conditions are alternatives
    >> id | speaker | JP / EN           a line to review
    =  id | speaker | JP / EN           the same line of the script shown again here; it is reviewed at its other place
"""
import re
import shutil
import sys
from bisect import bisect_right
from collections import defaultdict
from fnmatch import fnmatch
from functools import lru_cache
from pathlib import Path

import batches

ROOT = Path(__file__).resolve().parents[1]
ORDER = ROOT / "docs/story/order.tsv"
FLOW = ROOT / "tbl/flow.tsv"
OUT = ROOT / "work/qa/story/chapters"
SOURCES = 4  # as many are named at an event


def order():
    """[(chapter, file or glob, scene, [starts])]"""
    rows = []
    for line in ORDER.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            chapter, name, scene, starts = (line.split("\t") + [""])[:4]
            rows.append((chapter, name, scene, starts.split()))
    return rows


@lru_cache(None)
def flow():
    """{file: ([place], [event or None], [text])}, {file: {event: place}}"""
    files, events = defaultdict(lambda: ([], [], [])), defaultdict(dict)
    for line in FLOW.read_text(encoding="utf-8").splitlines():
        where, kind, text = line.split("\t")
        name, place = where.split(":")
        event = None
        if kind == "event":
            event, _, text = text.partition("; ")
            events[name][int(event)] = int(place, 16)
        for column, value in zip(files[name], (int(place, 16), event and int(event), text)):
            column.append(value)
    return dict(files), dict(events)


def shown(name, units):
    """[(place, unit, whether it is reviewed here)] of a sol file in storage order, without events that only repeat lines."""
    starts = sorted(flow()[1][name].values())
    event = lambda place: bisect_right(starts, place)
    found = []
    for unit in units:
        for slot in unit["rows"][0].get("slots") or [unit["id"]]:
            if slot.startswith(name + ":"):
                found.append((int(slot.split(":")[1], 16), unit, slot == unit["id"]))
    own = {event(place) for place, _, mine in found if mine}
    return sorted((f for f in found if event(f[0]) in own), key=lambda f: f[0])


def parts(names, units):
    """{(file, start): [shown lines]} for every start of order.tsv; a part ends where the next one starts."""
    found = {}
    for name in names:
        listed = [s for _, n, _, starts in order() if n == name for s in starts]
        places = {s: int(s, 16) if len(s) == 6 else flow()[1][name][int(s)] for s in listed}
        if len(set(places.values())) != len(listed):
            raise ValueError(f"{ORDER.name}: {name} lists a start twice")
        at = sorted((p, s) for s, p in places.items())
        for s in listed:
            found[name, s] = []
        for line in shown(name, units):
            i = bisect_right([p for p, _ in at], line[0]) - 1
            if i < 0:
                raise ValueError(f"{ORDER.name}: {line[1]['id']} is before the first start of {name}")
            found[name, at[i][1]].append(line)
    return found


def sources(text, options):
    named = []
    for source in text.split("; ") if text else []:
        kind, event, *option = source.split(" ")
        said = options.get(option[0]) if option else None
        named.append(f'"{said}" in {event}' if said else f"a choice in {event}" if kind == "choice" else event)
    more = f" and {len(named) - SOURCES} more" if len(named) > SOURCES else ""
    return f" (after {', '.join(named[:SOURCES])}{more})" if named else ""


def entry(unit, mark=">>"):
    return [f"{mark} {batches.entry_key(unit)} | {unit.get('speaker', '')} | {unit['jp']}", f"   {unit.get('en', '')}"]


def scene(name, lines, options):
    """The text of one part."""
    where, events, texts = flow()[0][name]
    out, event, when = [], None, ""
    for place, unit, mine in lines:
        i = now = bisect_right(where, place) - 1
        while events[i] is None:
            i -= 1
        if events[i] != event:
            event, when = events[i], ""
            out.append(f"-- event {event}{sources(texts[i], options)}")
        condition = texts[now] if now != i else ""
        if condition != when:
            when = condition
            out.append(f"-- when: {when or 'always'}")
        out += entry(unit, ">>" if mine else "= ")
    return out


def build():
    """{file name: text} of every chapter, and the ids of the lines in them."""
    loaded = batches.unit_docs()
    units = [u for path, mine in loaded for u in mine if u.get("jp") and path.stem != "plates"]
    options = {slot: u["en"] for u in units if u["box"] == "choice" for slot in u["rows"][0].get("slots") or [u["id"]]}
    cut = parts(sorted({name for _, name, _, starts in order() if starts}), units)
    chapters = {}
    for chapter, name, title, starts in order():
        text = chapters.setdefault(chapter, [])
        if title:
            text.append(f"## {title}")
        for s in starts:
            text += scene(name, cut[name, s], options)
        if not starts:
            text += [line for path, mine in loaded if fnmatch(path.stem, name) for u in mine if u.get("jp") for line in entry(u)]
    files, placed = {}, []
    for n, (chapter, text) in enumerate(chapters.items(), 1):
        slug = re.sub(r"[^a-z0-9]+", "_", chapter.lower()).strip("_")
        ids = [line[3:].split(" | ")[0] for line in text if line.startswith(">> ")]
        files[f"{n:02d}_{slug}.txt"] = "\n".join(text) + f"\n## END - {len(ids)} entries\n"
        placed += ids
    return files, placed


def lost(placed):
    """What is in no chapter, or in two."""
    wanted = {k for k, e in batches.index().items() if e.get("jp")}
    twice = {k for k in placed if placed.count(k) > 1} if len(placed) != len(set(placed)) else set()
    return sorted(wanted ^ set(placed) | twice)


def write(out):
    files, placed = build()
    out.mkdir(parents=True, exist_ok=True)
    for path in sorted(out.glob("*.txt")):
        if path.name not in files:
            old = out.parent / "old"
            for stale in (path, *(out.parent / d / f"{path.stem}{e}" for d, e in
                                  (("verdicts", ".tsv"), ("reports", ".md"), ("rechecks", ".md"), ("seen", ".txt")))):
                if stale.exists():
                    (old / stale.parent.name).mkdir(parents=True, exist_ok=True)
                    shutil.move(stale, old / stale.parent.name / stale.name)
            print(f"moved to {old.name}/: {path.stem}")
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
        print(f"{len(text.encode()) // 1024:4} KB  {name}")
    left = lost(placed)
    print(f"{len(files)} chapters, {len(placed)} entries; {len(left)} in no chapter or in two {left[:8]}")
    return 1 if left or not files else 0


def check(out):
    files, placed = build()
    there = {p.name: p.read_text(encoding="utf-8") for p in out.glob("*.txt")}
    stale = sorted(n for n in files.keys() | there.keys() if files.get(n) != there.get(n))
    left = lost(placed)
    print(f"{len(files)} chapters, {len(stale)} differ from the script (run `batches.py chapters`): {stale}; "
          f"{len(left)} entries in no chapter or in two {left[:8]}")
    return 1 if stale or left else 0


def backwards():
    """Links between listed scenes that go to an earlier place in the order."""
    rank, scenes = {}, {}
    units = [u for path, mine in batches.unit_docs() for u in mine if u.get("jp") and path.stem != "plates"]
    cut = parts(sorted({name for _, name, _, starts in order() if starts}), units)
    for chapter, name, title, starts in order():
        for s in starts:
            for place, _, _ in cut[name, s]:
                rank[name, place] = len(rank)
                scenes[name, place] = f"{title} [{s}]"
    for name, (where, events, texts) in flow()[0].items():
        lines = sorted(p for n, p in rank if n == name)
        first = lambda place: next(iter(lines[bisect_right(lines, place - 1):][:1]), None)
        for place, event, text in zip(where, events, texts):
            to = first(place)
            for source in text.split("; ") if event is not None and text else []:
                kind, origin, *option = source.split(" ")
                came = int(option[0].split(":")[1], 16) if option else first(flow()[1][name][int(origin)])
                if came in lines and to and rank[name, came] > rank[name, to] and scenes[name, came] != scenes[name, to]:
                    yield f"{name}: {origin} ({scenes[name, came]}) -> {event} ({scenes[name, to]})"


def main(argv):
    out = ROOT / batches.opt(argv, "--out", str(OUT))
    if argv[1:] == ["order"]:
        print("\n".join(backwards()) or "every link goes forward")
        return 0
    if argv[1:] == ["check"]:
        return check(out)
    if argv[1:] in ([], ["chapters"]):
        return write(out)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
