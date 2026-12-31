"""Phase 6 done-when, in one command: everything is in English, reviewed, and read through as a story.

    python -X utf8 tools/phase6.py

Runs side by side: batches.py lint (every line English, 0 problems), echo.py (spoken lines open as their choices do),
review.py check (every batch reviewed, no Critical or Important finding open), chapters.py check (the chapter files are
the script as it is now), the story pass gate over them, longtext.py check (the list for phase 7 is current), and the
checks of the redrawn textures (gfx.py) and movies (movies.py). A row of docs/re/graphics.md still marked "redraw" fails too.
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
CHECKS = {
    "lint": ["tools/batches.py", "lint"],
    "choices": ["tools/echo.py"],
    "reviews": ["tools/review.py", "check"],
    "chapters": ["tools/chapters.py", "check"],
    "long text": ["tools/longtext.py", "check"],
    "story pass": [str(Path(SCRIPTS) / "qa_gate.py"), "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"],
    "textures": ["tools/gfx.py", "check"],
    "movies": ["tools/movies.py", "check"],
}


def run(args):
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def undone():
    """Graphics rows without "done" or "keep"/"none" at the start of their action column. Tables without one are notes."""
    header = None
    for line in (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            header = cells[-1]
        elif header == "action" and not re.match(r"-+$|done|keep|none", cells[-1]):
            yield f"{cells[0]}: {cells[-1]}"


def main():
    with ThreadPoolExecutor(len(CHECKS)) as pool:
        results = list(pool.map(run, CHECKS.values()))
    failed = False
    for name, result in zip(CHECKS, results):
        failed |= result.returncode != 0
        text = (result.stdout + result.stderr).strip().splitlines()
        print(f"{'ok  ' if not result.returncode else 'FAIL'} {name}: {text[-1] if text else ''}")
        if result.returncode:
            print("\n".join("     " + t for t in text[-12:-1]))
    left = list(undone())
    print(f"{'FAIL' if left else 'ok  '} graphics rows: {len(left)} not done {left[:6]}")
    return 1 if failed or left else 0


if __name__ == "__main__":
    sys.exit(main())
