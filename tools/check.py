"""Run the tests, the strict text lint and the box gate."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    for args in (["-m", "pytest", "-q", "tests"], ["tools/batches.py", "lint"], ["tools/boxcheck.py"]):
        result = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL)
        if result.returncode:
            sys.exit(result.returncode)
