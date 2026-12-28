"""Build, then cold-boot the built ISO to the title menu: python -X utf8 tools/smoke.py [--no-build]

Exit 0 only when the build and emu.py --smoke both pass. Shots land in work/qa/smoke/."""
import subprocess
import sys

from build import OUT, ROOT, build
from skill import SCRIPTS

if __name__ == "__main__":
    if "--no-build" not in sys.argv[1:]:
        build()
    sys.exit(subprocess.run(
        [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(OUT), "--out", "work/qa/smoke",
         "--route", "tools/routes/boot.txt", "--smoke"],
        cwd=ROOT, stdin=subprocess.DEVNULL).returncode)
