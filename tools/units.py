"""Whole messages over the row-per-line script: translators write a paragraph, this module lays it out in the game's rows.

A unit is a dict like a script entry (id, jp, en, box, speaker, ...) plus `rows`, the script entries it covers:
- dialogue: the rows of one box. JP rows are joined with " / "; the prefix (%r, *1, ...) and the final \\E or \\K are left
  out and put back by lay_out(). A box ending in \\E or \\K may use all three rows of the window: extra ones are stored in
  the last entry after "\\n", which tools/scr.py writes as further FEFE rows.
- plate: a speaker's name plate. One unit per distinct name, covering every place it is shown.
- quest_detail: the three rows of one quest's description.
- everything else: one entry, without its choice, colour or timeline prefix.
In the English, " / " forces a row break."""
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import windows

ROOT = Path(__file__).resolve().parents[1]
VOICES = ROOT / "tbl/voices.tsv"
SEP = " / "
WINDOW = 3  # rows in the dialogue box
PREFIX = re.compile(r"(?:#[0-9A-F]{6},[0-9]+,[0-9]+,|%S%L[0-9]{7}|%S(?:~[0-9]{2}|\*[01]|%(?![a-zA-Z]))?|\*[01]?|~[0-9]{2}|%r|%L[0-9]{7})")
SUFFIX = re.compile(r"\\[EK][ 　]*$")
BLANK = " 　"
MESSAGE = ("dialogue", "speaker", "timeline")


@lru_cache(None)
def voices():
    return dict(line.split("\t") for line in VOICES.read_text(encoding="utf-8").splitlines())


def prefix(jp):
    m = PREFIX.match(jp)
    return m[0] if m else ""


def opening(jp):
    """The prefix as the English row needs it: the stray % of "%S%" is harmless before a kanji, but %K is a code."""
    return re.sub(r"^%S%$", "%S", prefix(jp))


def suffix(jp):
    m = SUFFIX.search(jp)
    return m[0] if m else ""


def core(text):
    return text[len(prefix(text)):len(text) - len(suffix(text))]


def join(rows):
    """The English of rows as one paragraph. A colour closed at a row end only to reopen on the next is one span."""
    parts = [p.strip(" ") for r in rows for p in re.split(r"\n", core(r)) if p.strip(" ")]
    return re.sub(r"%P0 %P1", " ", " ".join(parts))


@lru_cache(None)
def voice_fixes():
    """tbl/voice-fixes.tsv: unit id, speaker, why. Labels the opcodes can't give or give wrongly (found by story readers)."""
    return dict(line.split("\t")[:2] for line in (ROOT / "tbl/voice-fixes.tsv").read_text(encoding="utf-8").splitlines())


def make(rows, box, speaker="", key=None):
    first = rows[0]
    unit = {"id": key or first["id"], "box": box, "speaker": speaker, "rows": rows, "event": first.get("event"),
            "jp": SEP.join(core(r["jp"]) for r in rows), "en": join([r.get("en") or "" for r in rows])}
    if first.get("kind"):
        unit["kind"] = first["kind"]
    return unit


def single(entry, speaker=""):
    unit = make([entry], entry["box"], speaker)
    unit["en"] = core(entry.get("en") or "") if entry.get("en") else ""
    return unit


def of(name, entries):
    """The units of one script file in file order; plates come from plates()."""
    if name == "tables":
        details, out = [], []
        for e in entries:
            if e["box"] != "quest_detail":
                out.append(single(e))
                continue
            details.append(e)
            if len(details) == 3:
                out.append(make(details, "quest_detail"))
                details = []
        return out
    if not name.startswith("sol"):
        return [single(e, voice_fixes().get(e["id"]) or voices().get(e["id"], "")) for e in entries]
    groups = defaultdict(list)
    for e in entries:
        groups[e.get("dup") or e["id"]].append(e)
    out, plate = [], ""
    for group in groups.values():
        who = voices().get(group[-1]["id"], "")
        if windows.group(group[0]) == "speaker" or len(group) > 1 and not group[0]["jp"]:
            plate = group[0].get("en") or group[0]["jp"]
            group = group[1:]
        if not group:
            continue
        name_ = "/".join(dict.fromkeys(plate or "narration" if w == "plate" else w for w in who.split("/")))
        name_ = voice_fixes().get(group[0]["id"], name_)
        if group[0]["box"] == "choice" or any(prefix(e["jp"]) for e in group[1:]) \
                or any(suffix(e["jp"]) for e in group[:-1]):
            out += [single(e, name_) for e in group]
        else:
            out.append(make(group, "dialogue", name_))
    return out


def plates(docs):
    """One unit per distinct name plate, keyed plate:JP."""
    found = defaultdict(list)
    for path, _, entries in docs:
        if path.stem.startswith("sol"):
            for e in entries:
                if windows.group(e) == "speaker":
                    found[e["jp"]].append(e)
    return [make(rows[:1], "dialogue", "", f"plate:{jp}") | {"rows": rows, "en": rows[0].get("en") or ""}
            for jp, rows in found.items()]


def is_plate(unit):
    return unit["id"].startswith("plate:")


def is_message(unit):
    """Laid out in rows by lay_out()."""
    return not is_plate(unit) and (unit["box"] == "quest_detail"
                                   or unit["box"] == "dialogue" and windows.group(unit["rows"][0]) != "timeline")


def capacity(unit):
    """(fewest rows, most rows, cells per row)"""
    n = len(unit["rows"])
    if unit["box"] == "quest_detail":
        return 1, 3, windows.limits()["quest_detail"]
    free = unit["rows"][-1]["box"] == "dialogue" and suffix(unit["rows"][-1]["jp"])
    return n, max(n, WINDOW) if free else n, windows.limits()["dialogue"]


def wrap(text, low, high, limit, token):
    """Rows of a paragraph: as few as fit but at least LOW, even in length, rather broken after a sentence or a comma.
    None when it can't fit HIGH rows."""
    width = lambda t: windows.cells(windows.display(t, token))
    if SEP in text:
        rows = [r.strip() for r in text.split(SEP)]
        return rows if len(rows) <= high and all(width(r) <= limit for r in rows) else None
    words = text.split(" ")
    size = [width(w) for w in words]
    count = len(words)

    def length(a, b):
        return sum(size[a:b]) + b - a - 1

    for k in range(min(low, count), high + 1):
        target = min(limit, (length(0, count) + 1) / k)
        best = [{0: (0, None)}]
        for r in range(1, k + 1):
            now = {}
            for b in range(r, count + 1):
                for a in best[-1]:
                    if a < b and (n := length(a, b)) <= limit:
                        cost = best[-1][a][0] + (n - target) ** 2
                        if b < count:
                            end = re.sub(r"%[A-Z]+[0-9]+", "", words[b - 1])[-1:]
                            cost -= 160 if end in ".!?" else 60 if end in ",:;" else 0
                            cost += 80 if words[b - 1].lower() in ("a", "an", "the", "of", "to", "i") else 0
                        if b not in now or cost < now[b][0]:
                            now[b] = (cost, a)
            best.append(now)
        if count in best[k]:
            cuts, b = [], count
            for r in range(k, 0, -1):
                a = best[r][b][1]
                cuts.append(" ".join(words[a:b]))
                b = a
            return cuts[::-1]
    return None


def recolour(rows):
    """Close and reopen a %P1/%P2 span that a row break splits."""
    out, colour = [], ""
    for row in rows:
        text = colour + row
        for code in re.findall(r"%P[0-9]", row):
            colour = "" if code == "%P0" else code
        out.append(text + ("%P0" if colour and row is not rows[-1] else ""))
    return out


def lay_out(unit, english, token):
    """English for each of the unit's rows, codes back in place; None when it doesn't fit."""
    entries = unit["rows"]
    if is_plate(unit):
        return [english] * len(entries)
    if not is_message(unit):
        return [opening(entries[0]["jp"]) + english + suffix(entries[0]["jp"])]
    low, high, limit = capacity(unit)
    rows = wrap(english, low, high, limit, token)
    if rows is None:
        return None
    rows = recolour(rows)
    n = len(entries)
    # a spare row is a blank, never "": that would leave the Japanese in place
    rows = rows[:n - 1] + ["\n".join(rows[n - 1:])] if len(rows) > n else rows + [" "] * (n - len(rows))
    rows[0] = opening(entries[0]["jp"]) + rows[0]
    rows[-1] += suffix(entries[-1]["jp"])
    return rows
