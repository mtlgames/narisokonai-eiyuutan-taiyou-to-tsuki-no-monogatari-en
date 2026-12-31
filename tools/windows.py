"""Map catalogue rows to display fields. One half cell is an ASCII advance."""
from functools import lru_cache
from pathlib import Path
import json
import re

import condense
import engine

ROOT = Path(__file__).resolve().parents[1]
BOXES = ROOT/"docs/boxes.tsv"
SPEAKERS = ROOT/"tbl/speakers.txt"


@lru_cache(None)
def limits():
    result = {}
    for line in BOXES.read_text(encoding="utf8").splitlines():
        if not line or line.startswith("#"):
            continue
        group, wrap, width, shot, note = line.split("\t")
        if group in result:
            raise ValueError(f"duplicate box: {group}")
        result[group] = int(width)
    return result


def shared(addr):
    """Bytes of the EBOOT string at addr, English if it has any: what a longer string may end in."""
    for r in json.loads((ROOT/"script/eboot.json").read_text(encoding="utf8")):
        if r["id"] == f"eboot:{addr:08X}":
            return (r.get("en") or r["jp"]).encode("cp932")


@lru_cache(None)
def speakers():
    return set(SPEAKERS.read_text(encoding="utf8").splitlines())


@lru_cache(None)
def table_indices():
    counters, result = {}, {}
    for r in json.loads((ROOT/"script/tables.json").read_text(encoding="utf8")):
        i = counters.get(r["box"], 0)
        result[r["id"]] = i
        counters[r["box"]] = i+1
    return result


def group(row):
    box, key = row.get("box"), row.get("id", "")
    if box == "dialogue" and key in speakers():
        return "speaker"
    if box == "dialogue" and row.get("jp","").startswith("%r"):
        return "timeline"
    if box == "name":
        i = table_indices()[key]
        return "hero_name" if 134 <= i <= 143 or 158 <= i <= 167 else "name"
    if box == "item":
        i = table_indices()[key]
        if i in (252, 254, 255, 256, 350, 501) or 297 <= i <= 304 or 440 <= i <= 448:
            return "battle"  # enemy actions, only ever named in the action log
        if i == 118 or 233 <= i <= 235 or 325 <= i <= 340 or 450 <= i <= 490:
            return "inventory"  # quest and key items: never on a shop's or the status screen's shorter line
    if box == "message":
        i = table_indices()[key]
        if "%X" in row["jp"]:
            return "menu_list"
        if i == 23:
            return "button_pair"  # behind two arrow icons
        if i == 266:
            return "leader_level"
        if i in (259, 309, 312):
            return "compare"  # the shop's before-and-after panel (Defense is shared with status and touches its value at 49 px)
        if i in (23,24,25,71,251,252,314,315,338):
            return "button"
        if i in (26,27,28,29,31,32,45,73):
            return "shop_label"
        if 320 <= i <= 328:
            return "option"
        if 390 <= i <= 449:
            return "job"
        if i in (*range(195,201), *range(271,277)):
            return "slot"
        if i in (*range(254,264), *range(309,313)):
            return "stat"
        if i == 389:
            return "menu"
        if i in (*range(121,137), *range(339,370), 450):
            return "system"
        if i in range(155,162):
            return "place"
        if ("%F1%v" in row["jp"] and i not in (87,319,389)) or i == 162:
            return "heading"
        if i in (88,89,343):
            return "answer"
        if i in range(137,155):
            return "name"
    if key.startswith("eboot:"):
        addr = int(key.split(":")[1], 16)
        if addr == 0x89441D0:
            return "command_prompt"
        if box == "hero" and "%W" in row["jp"]:
            return "hero_stats"
        if box == "equipment" and addr >= 0x88F76F0:
            return "help"
        if box == "command":
            if 0x894428C <= addr < 0x8944440 or 0x8944498 <= addr < 0x8944544:
                return "command_prompt"
            if addr >= 0x8944544:
                return "button"
        if box == "battle" and addr < 0x8941870:
            return "stat"
        if box == "menu" and addr in (0x88F60A0, 0x88F60A8):
            return "option_value"
        if box == "menu" and addr in range(0x88F6100,0x88F6140):
            return "quest_state"
    return box


def views(row):
    primary = group(row)
    yield primary
    if primary == "dialogue":
        yield "portrait"
    if primary == "quest":
        yield "guild_title"
    if primary == "item":
        yield "inventory"
        yield "equipped"
    if primary == "help" and row["box"] == "help":
        yield "item_detail"


def display(text, token):
    def expand(m):
        code = m[0]
        if code in ("%K", "%%K", "[0A]"):
            return "\n"
        if code.startswith(("%PN", "%N")):
            return "N"*10
        if code in ("%G", "%GB", "%GT", "%GH"):
            return "I"*17
        if code.startswith("%W"):
            return "9"*int(code[-1] or 0)
        if re.fullmatch(r"%\d*d", code):
            return "9"*max(3, int(code[1:-1] or 5))
        if code == "%s":
            return "N"*10
        return ""
    return token.sub(expand, text)


def cells(text):
    return sum(1 if ord(c) < 128 or 0xFF61 <= ord(c) <= 0xFF9F else 2 for c in text)


def problems(row, en, token):
    from textfields import SUFFIXES
    box = group(row)
    if not box:
        return []
    result = []
    for view in views(row):
        if view not in limits():
            return [f"unmeasured box: {view}"]
    maximum = min(limits()[view] for view in views(row))
    drawn = display(en, token)
    lines = drawn.split("\n")
    # tools/units.py adds rows to a message after its last one; the window holds three
    added = box == "dialogue" and re.search(r"\\[EK][ 　]*$", row.get("jp", "")) and en.count("\n") < 3
    if not added and len(lines) > len(display(row.get("jp",""), token).split("\n")):
        result.append("extra line in a fixed field")
    longest = max(map(cells, lines))
    if condense.scale(longest, box, maximum) is None:
        result.append(f"{box}: {longest} cells, limit {maximum}")
    if row.get("storage"):
        stored = condense.mark(row, en, token)
        n = row.get("bytes")
        if row["storage"] == "suffix":
            n = len(row["jp"].encode("cp932")) | 3
        if row["id"].startswith("eboot:"):
            addr = int(row["id"].split(":")[1], 16)
            if addr in SUFFIXES:
                n = SUFFIXES[addr]-addr-1
                tail = shared(SUFFIXES[addr])
                if tail and stored.encode("cp932", "replace")[n+1:] == tail:
                    n = None  # ends in the very text stored there, as the Japanese did
            if engine.movable(addr):
                n = 127  # tools/insert.py moves it and its pointers when it outgrows its slot
        try:
            size = len(stored.replace("[0A]", "\n").encode(row["encoding"]))
        except UnicodeEncodeError:
            return result + ["character outside " + row["encoding"]]
        if n is not None and size > n:
            result.append(f"{box}: {size} bytes, slot {n}")
        if row["id"] == "eboot:088F7220" and en != "...":
            result.append("use ... for the two-byte choice ellipsis")
    if "\\n" in en or "\n" in en and not added:
        result.append("use the existing script rows or %K break, not a literal newline")
    if box in ("party_comment","battle_comment") and len(en) > 78:
        result.append("comment over 78 bytes including its prefix")
    if box in ("dialogue", "speaker", "choice", "timeline") and re.search(r"[\\*~]",token.sub("",en)):
        result.append("literal script operator, use its fullwidth form")
    return result
