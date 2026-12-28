"""Choices whose spoken line opens with other words.

    python -X utf8 tools/echo.py [--tsv FILE] [STEM ...]     exit 1 when any is left

After a choice the hero says it aloud, and in the Japanese the line opens with the choice's own words. The English has to
do the same, or the player picks one thing and hears another. --tsv writes choice id, line id, choice, spoken, JP.
docs/echo-waived.tsv (line id, reason) lists the ones left apart on purpose.
"""
import re
import sys

import batches

NEAR = 0x1800  # a choice and its line lie within one conversation
WAIVED = batches.ROOT / "docs/echo-waived.tsv"


def plain(text):
    text = batches.TOKEN.sub(lambda m: m[0] if m[0].startswith("%PN") else "", text)
    return re.sub(r"[\W_]+", "", text.replace(" / ", "")).lower()


def pairs(units):
    """(choice, line): the line's Japanese opens with the choice's, and no nearer or longer choice fits it."""
    at = {u["id"]: int(u["id"].split(":")[1], 16) for u in units}
    choices = [(plain(u["jp"]), u) for u in units if u["box"] == "choice" and u.get("en")]
    choices = [(jp, u) for jp, u in choices if len(jp) > 2]
    for line in units:
        if line["box"] != "dialogue" or not line.get("en"):
            continue
        said, here = plain(line["jp"]), at[line["id"]]
        near = [(len(jp), -abs(here - at[u["id"]]), u) for jp, u in choices
                if abs(here - at[u["id"]]) < NEAR and said.startswith(jp)
                and set(u.get("speaker", "").split("/")) & set(line.get("speaker", "").split("/"))]
        if near:
            yield max(near, key=lambda n: n[:2])[2], line


def main(args):
    out = batches.opt(args, "--tsv")
    waived = {r.split("\t")[0] for r in WAIVED.read_text(encoding="utf-8").splitlines()} if WAIVED.exists() else set()
    found, total = [], 0
    for path, units in batches.unit_docs():
        if not path.stem.startswith("sol") or args and path.stem not in args:
            continue
        for choice, line in pairs(units):
            total += 1
            if line["id"] not in waived and not plain(line["en"]).startswith(plain(choice["en"])):
                found.append((choice["id"], line["id"], choice["en"], line["en"], line["jp"]))
    rows = ["\t".join(f) for f in found]
    if out:
        (batches.ROOT / out).write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    else:
        print("\n".join(rows))
    print(f"{total} spoken choices, {len(found)} open with other words")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
