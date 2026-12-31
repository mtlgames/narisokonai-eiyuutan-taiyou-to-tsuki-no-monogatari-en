"""Verify build/narisokonai_en.iso contains only production writes and no debug code or stray disc changes."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import audit  # noqa: E402
import phase7  # noqa: E402


def main():
    if audit.main():
        return 1
    changed = phase7.changed_files()
    stray = [p for p in changed if not phase7.MAY_CHANGE.fullmatch(p)]
    if stray:
        print(f"unexpected disc files changed: {stray}", file=sys.stderr)
        return 1
    r = phase7.eboot_diff()
    if r.returncode:
        print(r.stdout + r.stderr, file=sys.stderr)
        return 1
    print(f"debug_off: {len(changed)} expected disc files, EBOOT matches production writes only")
    return 0


if __name__ == "__main__":
    sys.exit(main())
