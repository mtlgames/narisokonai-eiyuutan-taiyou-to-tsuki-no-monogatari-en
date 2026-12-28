"""The script as a play, for reading: python -X utf8 tools/readable.py [--en] -> work/read/<file>_<n>.txt

One line per message, `speaker: text`, under a header per event; --en prints the English instead of the Japanese."""
import re
import sys

import batches

OUT = batches.ROOT / "work/read"
PART = 100_000  # characters per file


def main(english):
    OUT.mkdir(parents=True, exist_ok=True)
    for path, units in batches.unit_docs():
        if not path.stem.startswith(("sol", "niko")):
            continue
        parts, event = [[]], None
        for u in units:
            text = (u["en"] if english else re.sub(r" / ", "", u["jp"])) or u["jp"]
            if not text.strip(" 　"):
                continue
            if u["event"] != event:
                if sum(map(len, parts[-1])) > PART:
                    parts.append([])
                event = u["event"]
                parts[-1].append(f"# {path.stem} event {event}")
            mark = "> " if u["box"] == "choice" else ""
            parts[-1].append(f"{mark}{u['speaker'] or '-'}: {text}")
        for n, lines in enumerate(parts):
            (OUT / f"{path.stem}_{n}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        if path.stem.startswith("sol"):
            print(path.stem, [f"{sum(map(len, p))} chars, {len(p)} lines" for p in parts])


if __name__ == "__main__":
    main("--en" in sys.argv[1:])
