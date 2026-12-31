"""Phase 8 centred-box alignment gate using the skill's inkbox.py on raw English tour frames.

    python -X utf8 tools/inkbox_check.py

Checks every centred system prompt, Yes/No block, travel strip, header bar, and OSK prompt captured under
work/qa/tour_frames/. Exits 0 only if every checked box passes inkbox.py within tolerance.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

INKBOX = Path(SCRIPTS) / "inkbox.py"
FRAMES = ROOT / "work/qa/tour_frames"

# (relative png path, rect x,y,w,h, extra inkbox args)
CHECKS = [
    ("boot_title/01_boot_prompt.png", "92,108,296,32", ["--ink", "250,250,250", "--diff", "50", "--tol", "3"]),
    ("install_screens/01_install_info.png", "87,98,306,54", ["--ink", "250,250,250", "--diff", "50", "--tol", "3"]),
    ("install_screens/01_install_info.png", "87,150,306,26", ["--ink", "250,250,250", "--diff", "50", "--tol", "4"]),
    ("install_screens/02_install_confirm.png", "97,60,286,98", ["--ink", "250,250,250", "--diff", "50", "--tol", "3"]),
    ("install_screens/02_install_confirm.png", "97,155,286,55", ["--ink", "250,250,250", "--diff", "50", "--tol", "3"]),
    ("install_screens/03_installing.png", "97,108,286,22", ["--ink", "250,250,250", "--diff", "50", "--tol", "4"]),
    ("world_map_events/travel/02_travel_strip.png", "0,0,480,32", ["--ink", "250,250,250", "--diff", "50", "--tol", "3"]),
    ("hero_select/01_danish.png", "140,2,208,18", ["--ink", "250,250,250", "--diff", "50", "--tol", "4"]),
    ("hero_select/03_name_entry.png", "0,0,480,40", ["--ink", "250,250,250", "--diff", "50", "--tol", "6"]),
]


def main():
    failed = 0
    for rel, rect, extra in CHECKS:
        path = FRAMES / rel
        if not path.is_file():
            print(f"MISSING {rel}")
            failed += 1
            continue
        r = subprocess.run([sys.executable, "-X", "utf8", str(INKBOX), str(path), rect, *extra],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        line = (r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout + r.stderr).strip() else ""
        print(f"{'ok  ' if r.returncode == 0 else 'FAIL'} {rel} {rect}: {line}")
        if r.returncode:
            failed += 1
    print(f"inkbox: {len(CHECKS) - failed}/{len(CHECKS)} centred boxes ok")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
