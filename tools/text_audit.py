"""Supplementary coverage audit against the original ISO. Use --assets to sweep graphics too."""
import gzip
import re
import sys
from collections import Counter

import extract
import iso9660
import pak
import scr
from textfields import BASE, elf_fields, sol_fields

# Overlapping searches also find text preceded by bytes that look like a Shift-JIS lead.
KANA = rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96])"


def candidates(names, minimum=4):
    return re.compile(rb"(?=(" + KANA + b"{%d}|" % minimum
                      + b"|".join(map(re.escape, sorted(names, key=len, reverse=True))) + b"))")


def gaps(pattern, blob, fields):
    covered = bytearray(len(blob))
    for pos, raw in fields:
        covered[pos:pos+len(raw)] = b"\1" * len(raw)
    for match in pattern.finditer(blob):
        if not covered[match.start()]:
            yield match.start(), match[1].decode("cp932", "replace")


def assets():
    with extract.ISO.open("rb") as disc:
        for name, lba, size, _ in iso9660.listing(disc):
            if not name.endswith((".pak.gz", ".bin", ".dat", ".gim", ".gmo", ".gmo.gz", ".pak", ".bmp")):
                continue
            if name.endswith("/sol00.bin"):
                continue
            disc.seek(lba*2048)
            raw = disc.read(size)
            if name.endswith(".gz"):
                raw = gzip.decompress(raw)
            if name.endswith(".pak.gz"):
                for i, (_, _, _, entry) in enumerate(pak.entries(raw)):
                    yield f"{name}/{i}", pak.decompress(entry)
            else:
                yield name, raw


def main():
    files = extract.originals()
    sol = list(sol_fields(files["tables"]))
    names = {f.raw for f in sol if f.box in ("name", "place") and f.raw.strip()}
    pattern = candidates(names)
    table = scr.arg_table(files["tables"])
    for name, blob in files.items():
        if name == "sfo":
            continue
        if name in ("eboot", "tables"):
            fields = ((f.pos, f.raw) for f in (elf_fields(blob) if name == "eboot" else sol))
        else:
            fields = ((p+2, raw) for p, raw in scr.lines(blob, table))
        hits = list(gaps(pattern, blob, fields))
        if hits:
            print(name, len(hits), [(hex(p + (BASE if name == "eboot" else 0)), s) for p, s in hits[:8]])
    print(f"Scanned all text sources for four consecutive kana and {len(names)} names")
    if "--assets" in sys.argv:
        # A small prefix set keeps the name scan fast on large textures.
        by_prefix = {}
        for n in names:
            by_prefix.setdefault(n[:4], []).append(n)
        prefix = re.compile(b"|".join(map(re.escape, by_prefix)))
        kana = re.compile(KANA + b"{5,}")
        counts = Counter()
        examples = []
        for i, (name, blob) in enumerate(assets(), 1):
            for m in prefix.finditer(blob):
                if any(blob.startswith(n, m.start()) for n in by_prefix[m[0]]):
                    counts["name"] += 1
                    if counts["name"] <= 5:
                        examples.append((name, m.start(), m[0].hex()))
            for m in kana.finditer(blob):
                counts["kana"] += 1
                counts[blob[:4].hex()] += 1
                if counts["kana"] <= 5:
                    examples.append((name, m.start(), m[0][:24].decode("cp932", "replace")))
        print(i, "assets/blocks, five consecutive kana or names:", dict(counts), examples)


if __name__ == "__main__":
    main()
