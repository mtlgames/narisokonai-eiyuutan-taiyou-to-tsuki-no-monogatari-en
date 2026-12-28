"""Run the tests and lint all English present. Switch to strict lint after translation."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    for args in (["-m", "pytest", "-q", "tests"], ["tools/batches.py", "check"]):
        result = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL)
        if result.returncode:
            sys.exit(result.returncode)
