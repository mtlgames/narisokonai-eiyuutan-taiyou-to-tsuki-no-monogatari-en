"""docs/long-text.tsv: system texts whose full wording needs more room than their slot or field gives (D4: engine first).

    python -X utf8 tools/longtext.py GROUP ...   add the reviewer's wording from work/review/<GROUP>.md wherever the
                                                 check refuses it for size, and waive the finding in docs/review-waived.tsv
    python -X utf8 tools/longtext.py             list the rows still shortened, with what stops the full wording

Phase 7 widens the field or moves the string, sets the wanted text, and drops the row.
"""
import re
import sys

import batches
import review

LIST = batches.ROOT / "docs/long-text.tsv"
WAIVED = batches.ROOT / "docs/review-waived.tsv"
SIZE = re.compile(r"limit \d|slot \d|doesn't fit")


def rows():
    if not LIST.exists():
        return {}
    lines = LIST.read_text(encoding="utf-8").splitlines()[1:]
    return {r[0]: r[1:] for r in (line.split("\t") for line in lines if line)}


def refused(group, entries, terms):
    """(id, wanted, reasons) of the suggestions that fail on size and nothing else."""
    for key, wanted in review.suggestions(group):
        if key in entries:
            bad = batches.problems(entries[key], wanted, terms)
            if bad and all(SIZE.search(b) for b in bad):
                yield key, wanted, "; ".join(bad)


def main(groups):
    entries, terms, known = review.everything(), batches.glossary(), rows()
    if not groups:
        for key, (_, now, wanted) in known.items():
            print(f"{key}: {now} -> {wanted}: {'; '.join(batches.problems(entries[key], wanted, terms)) or 'fits now'}")
        return 0
    waived = {line.split("\t")[0] for line in WAIVED.read_text(encoding="utf-8").splitlines()}
    new = []
    for group in groups:
        for key, wanted, why in refused(group, entries, terms):
            entry = entries[key]
            known[key] = [entry["jp"], entry.get("en") or "", wanted]
            if key not in waived:
                waived.add(key)
                new.append(f"{key}\tno room for it ({why}); the full wording is in docs/long-text.tsv")
    LIST.write_text("id\tjp\tnow\twanted\n" + "".join("\t".join([k, *v]) + "\n" for k, v in sorted(known.items())),
                    encoding="utf-8", newline="\n")
    with WAIVED.open("a", encoding="utf-8", newline="\n") as f:
        f.writelines(line + "\n" for line in new)
    print(f"{len(known)} rows in docs/long-text.tsv, {len(new)} findings waived")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
