"""Phase 8 done-when, in one command: emulator QA, visual-QA verdicts, inkbox alignment, text coverage, and smoke.

    python -X utf8 tools/phase8.py

Verifies:
  - tests, strict text lint, and boxes.py width gate (tools/check.py)
  - no unexplained Japanese left in the built ISO (tools/jp_scan.py)
  - cold-boot smoke test on the built ISO (tools/smoke.py --no-build)
  - all 30 visual-QA contact sheets pass on the current build hash with 0 issues and 0 unticked polish items
    (qa_gate.py check work/qa/manifest.tsv work/qa/verdicts --polish docs/polish.md)
  - all 32 play-order story-pass chapters remain current and passing (work/qa/story/manifest.tsv)
  - all centred prompt/menu/travel/OSK boxes pass inkbox.py alignment checks (tools/inkbox_check.py)
  - text coverage exits 0 against build/strings.tsv and docs/text_unshown.tsv (textcover.py)
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

STEPS = [
    ("tests, lint, boxes", ["tools/check.py"]),
    ("Japanese left", ["tools/jp_scan.py", "build/narisokonai_en.iso"]),
    ("smoke", ["tools/smoke.py", "--no-build"]),
    ("visual QA gate", [f"{SCRIPTS}/qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md"]),
    ("story pass gate", [f"{SCRIPTS}/qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts", "--polish", "docs/polish.md"]),
    ("inkbox alignment", ["tools/inkbox_check.py"]),
    ("text coverage", [f"{SCRIPTS}/textcover.py", "work/qa/cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv"]),
]


def main():
    failed = False
    for name, args in STEPS:
        r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        lines = (r.stdout + r.stderr).strip().splitlines()
        tail = lines[-1] if lines else ""
        print(f"{'ok  ' if not r.returncode else 'FAIL'} {name}: {tail}", flush=True)
        if r.returncode:
            print("\n".join("     " + l for l in lines[-15:-1]), flush=True)
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
