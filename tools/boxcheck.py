"""The box gate over the English as it is now: the skill's boxes.py on one row per string and view.

    python -X utf8 tools/boxcheck.py
"""
import subprocess
import sys

import batches
import windows
from skill import SCRIPTS

TEXT = batches.ROOT / "work/qa/boxes/text.tsv"


def main():
    TEXT.parent.mkdir(parents=True, exist_ok=True)
    with TEXT.open("w", encoding="utf-8", newline="\n") as out:
        for _, _, rows in batches.docs():
            for row in rows:
                if row.get("kind") == "data" or row["box"] == "digits":
                    continue
                jp, en = [windows.display(row.get(k) or "", batches.TOKEN).replace("\n", r"\n") for k in ("jp", "en")]
                if not jp.strip() and not en:
                    continue
                for i, view in enumerate(windows.views(row), 1):
                    print(row["id"] + (f"#{i}" if i > 1 else ""), view, jp, en, sep="\t", file=out)
    return subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/boxes.py", str(TEXT), str(windows.BOXES)],
                          cwd=batches.ROOT, stdin=subprocess.DEVNULL).returncode


if __name__ == "__main__":
    sys.exit(main())
