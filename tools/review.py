"""Independent reviews by the review agent (AGENT; docs/decisions.md D13), and the gate over them.

    python -X utf8 tools/review.py batch b052+b053 b054 ...   review merged batches (+ joins batches in one report):
                                                  work/review/<b052+b053>.txt (pairs) and .md (report)
    python -X utf8 tools/review.py story [CHAPTER ...]        story pass of chapters without a current verdict
                                                  (needs work/qa/story/manifest.tsv; writes reports/ and verdicts/)
    python -X utf8 tools/review.py draft b052 ...             fix_<group>.tsv from the report's suggestions, with old, new and check
    python -X utf8 tools/review.py apply [b052 ...]           the same, written at once where the check accepts it and the
                                                  line is unchanged since (no names: every report without a fix file)
    python -X utf8 tools/review.py settle CHAPTER ...         write what the story reports suggest; prints what it can't
    python -X utf8 tools/review.py recheck CHAPTER ...        after `batches.py chapters` and `qa_gate.py init`: review the
                                                  corrections of a chapter (rechecks/, new verdict); resettle writes those
    python -X utf8 tools/review.py open [b052+b053 ...]       Critical and Important findings not dealt with yet
    python -X utf8 tools/review.py check                      exit 1 unless every batch has a report and no open finding

A finding is dealt with when its line's English changed after the review, or when docs/review-waived.tsv holds
"id<TAB>reason". --jobs N runs N reviews at a time (default 3). The reviewer gets everything in its prompt.
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import batches
import units
from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/review"
STORY = ROOT / "work/qa/story"
WAIVED = ROOT / "docs/review-waived.tsv"
AGENT = "antigravity:gemini-4-neon-high"
ID = re.compile(r"(?:sol|niko|tables|eboot|plate|sfo)[0-9]*:[^\s|`*,;]+")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def rulings():
    """glossary.md without the generated item table, plus the item rows a text uses."""
    return read("glossary.md").split("## Items from script/tables.json")[0]


def ask(prompt, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    run = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/review_agent.py", AGENT, "--out", str(out)],
                         input=prompt, encoding="utf-8", capture_output=True, timeout=1500, cwd=ROOT)
    good = run.returncode == 0 and "Assessment" in out.read_text(encoding="utf-8")
    print(f"{out.stem}: {'report' if good else 'FAILED ' + (run.stderr or run.stdout)[-400:]}", flush=True)
    return good


def prompt(brief, name, text, kind):
    items = [f"{j} -> {e[0]}" for js, e, _ in batches.glossary() for j in js if j and j in text]
    return "\n\n".join([
        "Everything you need is in this message; you need no tools and no files. Your last message must be the complete report.",
        read(brief), "# glossary.md\n" + rulings(), "# Glossary terms in this text\n" + "\n".join(items),
        read("docs/style-reference.md"), read("docs/synopsis.md"), f"# {kind}: {name}\n{text}"])


def review(group):
    names = group.split("+")
    pairs = OUT / f"{group}.txt"
    batches.pairs(names, pairs)
    return ask(prompt("docs/reviewer-brief.md", group, pairs.read_text(encoding="utf-8"), "Pairs file"), OUT / f"{group}.md")


def tell(name):
    chapter = STORY / "chapters" / f"{name}.txt"
    report = STORY / "reports" / f"{name}.md"
    text = chapter.read_text(encoding="utf-8")
    (STORY / "seen").mkdir(exist_ok=True)
    (STORY / "seen" / f"{name}.txt").write_text(text, encoding="utf-8", newline="\n")  # what recheck compares with
    return ask(prompt("docs/story-reviewer-brief.md", name, text, "Chapter file"), report) and verdict(report, name)


def verdict(report, name):
    return subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/qa_gate.py", "verdict", str(report),
                           str(STORY / "verdicts" / f"{name}.tsv"), "--polish", "docs/polish.md"], cwd=ROOT,
                          stdin=subprocess.DEVNULL).returncode == 0


def findings(report, sections="Critical|Important"):
    """{id: line} of these sections. A finding reads `id - JP gist - problem - suggested EN`."""
    found, on = {}, False
    for line in report.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            on = bool(re.match(rf"#+\s*\**({sections})", line))
        elif on and ID.match(key := re.sub(r"^(?:[-*]|\d+\.)\s+", "", line.strip()).split(" - ")[0].strip("`* ")):
            ids = re.split(r",\s*|\s+and\s+|\s*/\s*", key)  # one finding may name several lines, the file on the first only
            for i in ids:
                found[i if ":" in i else f"{ids[0].split(':')[0]}:{i}"] = line.strip()
    return found


def suggestions(group):
    """(id, wording) of every finding in the group's report (a batch group's name, or a report's path)."""
    report = group if isinstance(group, Path) else OUT / f"{group}.md"
    for key, line in findings(report, "Critical|Important|Minor").items():
        parts = re.sub(r"^(?:[-*]|\d+\.)\s+", "", line).split(" - ", 3)
        if len(parts) < 4:
            print(f"?? {line}")
        else:
            yield key, parts[3].strip().strip("`")


def draft(group, quiet=False, now=None):
    """work/review/fix_<group>.tsv: the reviewer's wording for every finding, to read and correct before
    `batches.py fix`. Prints the old line, the new one and what the check says; quiet: only the rows the check
    refuses, and leaves those out."""
    terms, units_ = batches.glossary(), everything()
    rows = []
    for key, new in suggestions(group):
        if key not in units_:
            print(f"?? {key}: {new}")
            continue
        bad = batches.problems(units_[key], new, terms)
        if not (quiet and bad):
            rows.append((key, new))
        if not quiet or bad: print(f"{key} | {units_[key]['jp']}\n   {units_[key].get('en')}\n-> {new}" + (f"\n   !! {bad}" if bad else ""))
    (OUT / f"fix_{group}.tsv").write_text("".join(f"{k}\t{v}\n" for k, v in rows), encoding="utf-8", newline="\n")
    print(f"{len(rows)} rows in work/review/fix_{group}.tsv")
    return rows


@lru_cache(None)
def everything():
    return {batches.entry_key(e): e for _, entries in batches.unit_docs() for e in entries}


def english():
    return {k: e.get("en") or "" for k, e in everything().items()}


def open_findings(groups):
    now = english()
    waived = {r.split("\t")[0] for r in WAIVED.read_text(encoding="utf-8").splitlines()} if WAIVED.exists() else set()
    left = {}
    for g in groups:
        hashes = dict(r.split("\t") for r in (OUT / f"{g}.txt.hashes").read_text(encoding="utf-8").splitlines())
        for key, line in findings(OUT / f"{g}.md").items():
            if key not in waived and (key not in now or hashes.get(key, batches.digest(now[key])) == batches.digest(now[key])):
                left[key] = (g, line)
    return left


def reported():
    """Groups with a finished report (codex creates the file empty when it starts)."""
    return sorted(p.stem for p in OUT.glob("b*.md") if (OUT / f"{p.stem}.txt.hashes").exists()
                  and "Assessment" in p.read_text(encoding="utf-8"))


def lines_of(folder, name):
    """[(id, heading, English)] of a chapter file, repeated lines (`=`) too; id and English are empty for a label."""
    lines = (STORY / folder / f"{name}.txt").read_text(encoding="utf-8").splitlines()
    return [(a[3:].split(" | ")[0], a, b.strip()) if a.startswith((">> ", "=  ")) else ("", a, "")
            for a, b in zip(lines, lines[1:]) if a.startswith((">> ", "=  ", "-- ", "## "))]


def limits(keys):
    """What the original field allows, for the lines whose suggested wording has no room."""
    import longtext
    wanted, terms = longtext.rows(), batches.glossary()
    for key in keys:
        if key in wanted and key in everything():
            entry = everything()[key]
            why = "; ".join(batches.problems(entry, wanted[key][2], terms)) or "fits"
            yield f"{key}: now {entry.get('en')!r}; wanted {wanted[key][2]!r}: {why}"


def recheck(name):
    """A second look at a corrected chapter: the earlier findings and the lines they name, and every line changed since."""
    before = {key: (a[3:], b) for key, a, b in lines_of("seen", name) if key}
    now = lines_of("chapters", name)
    old = findings(STORY / "reports" / f"{name}.md")
    again = STORY / "rechecks" / f"{name}.md"
    if again.exists():
        old |= findings(again)
    changed = {i for i, (key, a, b) in enumerate(now) if key and (before.get(key) != (a[3:], b) or key in old)}
    if not changed:
        print(f"{name}: nothing changed")
        return True
    text, last = [], -1
    for i in sorted({j for c in changed for j in range(max(0, c-3), min(len(now), c+3))}):
        if i != last+1:
            text.append("...")
        last = i
        key, heading, english_ = now[i]
        text += [heading, f"   now: {english_}"] if key else [heading]
        if i in changed:
            text.append(f"   was: {before.get(key, ('', '(new)'))[1]}")
    message = prompt("docs/story-recheck-brief.md", name, "\n".join(
        ["## The earlier findings", *old.values(), "", "## Limits on these lines", *limits(old), "",
         "## Changed lines", *text]), "Corrected chapter")
    return ask(message, STORY / "rechecks" / f"{name}.md") and verdict(STORY / "rechecks" / f"{name}.md", name)


def settle(names, reports="reports"):
    """Write what the chapters' story reports suggest, Minor included, where the check accepts it and the line still
    reads as the reviewer saw it. Prints the rest: refused ones, and findings whose wording is the line as it stands
    (a wrong speaker label: tbl/voice-fixes.tsv). Drops the settled Minors from docs/polish.md."""
    terms, now, new = batches.glossary(), english(), {}
    for name in names:
        lines = (STORY / "chapters" / f"{name}.txt").read_text(encoding="utf-8").splitlines()
        seen = {a[3:].split(" | ")[0]: b.strip() for a, b in zip(lines, lines[1:]) if a.startswith(">> ")}
        for key, text in suggestions(STORY / reports / f"{name}.md"):
            entry = everything().get(key)
            if not entry or batches.SPAN.sub(" ", seen.get(key, "?")) != batches.SPAN.sub(" ", now[key]).replace(units.SEP, " "):
                print(f"?? {key}: {text}\n   now {now.get(key)}")
            elif text == now[key]:
                print(f"== {key} | {entry.get('speaker')} | {entry['jp']}\n   {text}")
            elif bad := batches.problems(entry, text, terms):
                print(f"!! {key} | {entry['jp']}\n   {now[key]}\n-> {text}\n   {bad}")
            else:
                new[key] = text
    batches.merge(new, True)
    polish = ROOT / "docs/polish.md"
    kept = [line for line in polish.read_text(encoding="utf-8").splitlines()
            if not (line.startswith("- [ ] ") and line[6:].split(" - ")[0].strip("`* ") in new)]
    polish.write_text("\n".join(kept) + "\n", encoding="utf-8", newline="\n")


def main(args):
    jobs = int(args.pop(args.index("--jobs") + 1)) if "--jobs" in args else 3
    args = [a for a in args if a != "--jobs"]
    if not args:
        return print(__doc__) or 2
    kind, names = args[0], args[1:]
    if kind in ("batch", "story"):
        if kind == "story" and not names:
            names = [p.stem for p in sorted((STORY / "chapters").glob("*.txt")) if not (STORY / "verdicts" / f"{p.stem}.tsv").exists()]
        with ThreadPoolExecutor(jobs) as pool:
            return 0 if all(list(pool.map(review if kind == "batch" else tell, names))) else 1
    if kind == "recheck":
        with ThreadPoolExecutor(jobs) as pool:
            return 0 if all(list(pool.map(recheck, names))) else 1
    if kind in ("settle", "resettle"):
        return settle(names, "reports" if kind == "settle" else "rechecks")
    if kind == "draft":
        for name in names:
            draft(name)
        return 0
    if kind == "apply":
        new, now = {}, english()
        for name in names or [g for g in reported() if not (OUT / f"fix_{g}.tsv").exists()]:
            hashes = dict(r.split("\t") for r in (OUT / f"{name}.txt.hashes").read_text(encoding="utf-8").splitlines())
            # a line edited since the review keeps that edit
            new |= {k: v for k, v in draft(name, True, now) if hashes.get(k) == batches.digest(now[k])}
        return batches.merge(new, True)
    if kind == "open":
        for key, (group, line) in open_findings(names or reported()).items():
            print(f"[{group}] {line}")
        return 0
    if kind == "check":
        done = {b for g in reported() for b in g.split("+")}
        missing = [p.stem for p in batches.existing() if p.stem not in done]
        left = open_findings(reported())
        print(f"{len(done)} batches reviewed, {len(missing)} without a report {missing[:8]}, {len(left)} open findings {list(left)[:8]}")
        return 1 if missing or left else 0
    return print(__doc__) or 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
