"""Dump or verify the original text. Run from the repo root with python -X utf8 tools/extract.py dump|check."""
import argparse
import json
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import check_rom
import iso9660
import scr
from recon_check import ISO, ROOT, UMD
from tbl import Table
from textfields import BASE, SUFFIXES, elf_fields, require, sol_fields, title_field

SCRIPT = ROOT / "script"
# FE FE straddling operands, not line delimiters (offsets from an independent byte scan).
EXTRA = {"sol02": {629966, 630644, 632163}, "sol04": {625910}, "sol05": {627830}}


def originals():
    """Always use the verified disc, never a stale unpacked file or emulator state."""
    check_rom.check()
    return disc_files(ISO)


def disc_files(iso):
    """Read the same set of files for extraction or a post-build audit."""
    import pyeboot

    files = {}
    with iso.open("rb") as disc, TemporaryDirectory() as tmp:
        for path, lba, size, _ in iso9660.listing(disc):
            if path in ("/PSP_GAME/SYSDIR/EBOOT.BIN", "/PSP_GAME/PARAM.SFO"):
                disc.seek(lba * 2048)
                if path.endswith(".SFO"):
                    files["sfo"] = disc.read(size)
                else:
                    source, plain = Path(tmp)/"disc.bin", Path(tmp)/"plain.elf"
                    source.write_bytes(disc.read(size))
                    require(pyeboot.decrypt(str(source), str(plain)), "EBOOT read failed")
                    files["eboot"] = plain.read_bytes()
            elif path.startswith(UMD) and (path.endswith(".scr") or path == UMD+"sol00.bin"):
                disc.seek(lba * 2048)
                files["tables" if path.endswith(".bin") else Path(path).stem] = disc.read(size)
    require(len(files) == 60, "expected 57 scripts, sol00.bin, EBOOT and PARAM.SFO")
    return files


def codec(encoding, symbols):
    # Only canonical encodings enter the table. Newlines stay [0A] for single-line TSVs.
    return Table(f"{c.encode(encoding).hex()}={c}" for c in sorted(set(symbols)) if ord(c) >= 32)


def sjis_table():
    chars = [chr(i) for i in range(32, 127)]
    for lead in range(128, 256):
        if scr.char_len(lead) == 1:
            chars.append(bytes([lead]).decode("cp932"))
        else:
            for trail in range(64, 253):
                c = bytes([lead, trail]).decode("cp932", "ignore")
                if len(c) == 1 and len(c.encode("cp932")) == 2:
                    chars.append(c)
    return codec("cp932", chars)


def messages(blob, table, name):
    """One row per FEFE line. Use the whole utterance as context when sharing repeated rows."""
    blocks = {}
    index = scr.events(blob)
    for event, start, end in index:
        blocks.setdefault((start, end), event)
    niko = name.startswith("niko")
    require(min(blocks)[0] == 3 + 3*len(index) + (0 if niko else 1511), f"{name} prologue")
    delimiters = set()
    for (start, end), event in sorted(blocks.items()):
        group = []
        for token in scr.tokens(blob, start, end, table):
            if token[0] == "op":
                if group:
                    yield event, "dialogue", group
                    group = []
                continue
            _, pos, raw = token
            delimiters.update((pos, pos + 2 + len(raw)))
            if niko or raw.startswith(b"%S"):
                if group:
                    yield event, "dialogue", group
                    group = []
                box = ("battle_comment" if raw.startswith(b"#") else "party_comment") if niko else "choice"
                yield event, box, [(pos, raw)]
            else:
                group.append((pos, raw))
                if raw.endswith((b"\\E", b"\\K")):
                    yield event, "dialogue", group
                    group = []
        if group:
            yield event, "dialogue", group
    found = {m.start() for m in re.finditer(b"\xfe\xfe", blob)}
    require(delimiters <= found and found - delimiters == EXTRA.get(name, set()),
            f"{name} delimiter coverage differs at {sorted(found ^ delimiters)[:10]}")


def catalogue(files, lang="en"):
    fields = {"tables": list(sol_fields(files["tables"])), "eboot": list(elf_fields(files["eboot"])),
              "sfo": [title_field(files["sfo"])]}
    utf = "".join(f.raw.decode("utf8") for group in fields.values() for f in group if f.encoding == "utf8")
    codecs = {"cp932": sjis_table(), "utf8": codec("utf8", utf)}

    @lru_cache(maxsize=None)
    def roundtrip(raw, enc="cp932"):
        t = codecs[enc]
        jp, used = t.decode(raw, length=len(raw))
        require(used == len(raw) and t.encode(jp) == raw, f"{enc} roundtrip failed at {jp!r}")
        return jp

    docs = defaultdict(list)
    for source, items in fields.items():
        for f in sorted(items, key=lambda field: field.pos):
            key = f"eboot:{BASE+f.pos:08X}" if source == "eboot" else f"{source}:{f.pos:06X}"
            jp = roundtrip(f.raw, f.encoding)
            row = {"id": key, "box": f.box, "storage": f.storage, "encoding": f.encoding,
                   "jp": jp, lang: ""}
            if f.storage == "suffix":
                parent = next(p for p, q in SUFFIXES.items() if q == f.pos+BASE)
                row["parent"] = f"eboot:{parent:08X}"
            else:
                row["bytes"] = f.capacity
            if f.data:
                row["kind"] = "data"
            docs[source].append(row)

    table = scr.arg_table(files["tables"])
    memory = {}
    for source in sorted(files.keys() - fields.keys(), key=lambda s: (s.startswith("niko"), s)):
        for event, box, group in messages(files[source], table, source):
            context = event if source.startswith("niko") else None
            identity = (box, context, tuple(raw for pos, raw in group))
            slots = [f"{source}:{pos:06X}" for pos, _ in group]
            if identity in memory:
                for row, slot in zip(memory[identity], slots, strict=True):
                    row["slots"].append(slot)
                continue
            rows = []
            for slot, (_, raw) in zip(slots, group, strict=True):
                row = {"id": slot, "event": event, "box": box, "slots": [slot],
                       "jp": roundtrip(raw), lang: ""}
                if len(group) > 1:
                    row["dup"] = slots[0]
                rows.append(row)
            memory[identity] = rows
            docs[source].extend(rows)
    return docs


def verify(docs, directory, lang):
    paths = {p.stem: p for p in directory.glob("*.json")}
    require(paths.keys() == docs.keys(), f"script file mismatch: {paths.keys() ^ docs.keys()}")
    counts = Counter()
    for name, expected in docs.items():
        rows = json.loads(paths[name].read_text(encoding="utf8"))
        require(len(rows) == len(expected), f"wrong row count in {name}")
        for row, original in zip(rows, expected, strict=True):
            key = original["id"]
            require(isinstance(row.get(lang), str), f"{key}: missing {lang}")
            for k, value in original.items():
                if k != lang:
                    require(row.get(k) == value, f"{key}: changed {k}")
            for k in ("slots", "kind", "parent", "dup"):
                require(row.get(k) == original.get(k), f"{key}: unexpected {k}")
            if original.get("kind") == "data":
                require(not row[lang], f"{key}: non-text data must stay unchanged")
            if "slots" in row:
                counts["scripts"] += len(row["slots"])
            else:
                counts[name] += 1
    require(counts == {"scripts": 222468, "tables": 2147, "eboot": 785, "sfo": 1}, f"coverage: {counts}")
    slots = [slot for group in docs.values() for row in group for slot in row.get("slots", [])]
    require(len(set(slots)) == counts["scripts"], "duplicate physical script location")
    print(f"{sum(map(len, docs.values())):,} rows verified, byte-exact roundtrip and coverage: {dict(counts)}")


def dump(docs, directory):
    directory.mkdir(parents=True, exist_ok=True)
    for name, rows in docs.items():
        path = directory / f"{name}.json"
        if not path.exists():
            with path.open("x", encoding="utf8", newline="\n") as f:
                json.dump(rows, f, ensure_ascii=False, indent=1)
                f.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("dump", "check"))
    parser.add_argument("--lang", default="en")
    args = parser.parse_args()
    require(re.fullmatch("[a-z]{2}", args.lang) and args.lang not in ("id", "jp"), "invalid language")
    docs = catalogue(originals(), args.lang)
    if args.command == "dump":
        dump(docs, SCRIPT)
    verify(docs, SCRIPT, args.lang)


if __name__ == "__main__":
    main()
