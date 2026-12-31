"""docs/long-text.tsv: system texts whose full wording needs more room than their slot or field gives (D4: engine first).

    python -X utf8 tools/longtext.py GROUP ...   add the reviewer's wording from work/review/<GROUP>.md wherever the
                                                 check refuses it for size, and waive the finding in docs/review-waived.tsv
    python -X utf8 tools/longtext.py             list the rows still shortened, with what stops the full wording
    python -X utf8 tools/longtext.py check       exit 1 if a "now" is not the script's text any more, or a row is done
    python -X utf8 tools/longtext.py refresh     write the script's text into "now"; read "wanted" again after it
    python -X utf8 tools/longtext.py drop KEY ... remove rows whose new wording says it all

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


def write(known):
    LIST.write_text("id\tjp\tnow\twanted\n" + "".join("\t".join([k, *v]) + "\n" for k, v in sorted(known.items())),
                    encoding="utf-8", newline="\n")


def check(entries, known):
    """Rows that no longer say what the script says, and rows whose full wording is already in."""
    bad = [k for k, (jp, now, wanted) in known.items()
           if k not in entries or (jp, now) != (entries[k]["jp"], entries[k].get("en")) or now == wanted]
    print(f"{len(known)} texts wait for more room, {len(bad)} rows out of date {bad}")
    return 1 if bad else 0


def main(groups):
    entries, terms, known = review.everything(), batches.glossary(), rows()
    if groups == ["check"]:
        return check(entries, known)
    if groups == ["refresh"]:
        for key, row in known.items():
            now = entries[key].get("en") or ""
            if row[1] != now:
                print(f"{key}\n   was    {row[1]}\n   now    {now}\n   wanted {row[2]}")
                row[1] = now
        return write({k: row for k, row in known.items() if row[1] != row[2]})
    if groups[:1] == ["drop"]:      # rows whose new wording says it all, though not in the reviewer's words
        return write({k: row for k, row in known.items() if k not in groups[1:]})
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
    write(known)
    with WAIVED.open("a", encoding="utf-8", newline="\n") as f:
        f.writelines(line + "\n" for line in new)
    print(f"{len(known)} rows in docs/long-text.tsv, {len(new)} findings waived")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
