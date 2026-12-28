"""One-command check (the pre-commit hook runs it): every test in tests/. Exit 1 when any fails.

The text lint (batches.py lint) joins here once script/ exists (phase 4)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "tests"],
                            cwd=ROOT, stdin=subprocess.DEVNULL).returncode)
