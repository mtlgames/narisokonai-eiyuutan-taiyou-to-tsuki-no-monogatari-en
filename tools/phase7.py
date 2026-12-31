"""Phase 7 done-when, in one command: the English build holds the text and graphics, and writes only where meant to.

    python -X utf8 tools/phase7.py

Runs check.py (tests, text lint and control codes), longtext.py (the list of shortened texts is current), the redrawn
textures and movies, and docs/polish.md (every box ticked). Then it builds, checks that only the files the translation
touches differ from the disc and that the EBOOT changes only in string slots, caves, hook sites and repointed
references, and boots the build to the title menu.
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS = {
    "tests and lint": ["tools/check.py"],
    "strict lint": ["tools/batches.py", "lint"],
    "long text": ["tools/longtext.py", "check"],
    "textures": ["tools/gfx.py", "check"],
    "movies": ["tools/movies.py", "check"],
}
UMD = "/PSP_GAME/USRDIR/umd/"
MAY_CHANGE = re.compile(
    r"/PSP_GAME/(PARAM\.SFO|SYSDIR/EBOOT\.BIN|USRDIR/umd/(sol0[0-5]\.scr|sol00\.bin|niko(\d{4})?\.scr"
    r"|phead\.pak|tex01\.pak\.gz|icon_(game|inst|sys)\.png|end_roll\.pmf|v7_(op_m|op_w|tako|title)\.pmf))")


def run(args):
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def report(name, result):
    text = (result.stdout + result.stderr).strip().splitlines()
    print(f"{'ok  ' if not result.returncode else 'FAIL'} {name}: {text[-1] if text else ''}")
    if result.returncode:
        print("\n".join("     " + t for t in text[-15:-1]))
    return bool(result.returncode)


def changed_files():
    """Disc paths whose bytes differ between the dump and the build."""
    import build
    import iso9660
    out = []
    with open(build.ROM, "rb") as old, open(build.OUT, "rb") as new:
        a, b = ({path: (lba, size) for path, lba, size, _ in iso9660.listing(f)} for f in (old, new))
        if set(a) != set(b):
            raise ValueError(f"files added or lost: {set(a) ^ set(b)}")
        for path, (lba, size) in a.items():
            old.seek(lba * 2048)
            new.seek(b[path][0] * 2048)
            if size != b[path][1] or old.read(size) != new.read(size):
                out.append(path)
    return out


def allowed_eboot(blob):
    """Offsets the EBOOT patches may write."""
    import engine
    import insert
    from textfields import BASE, elf_fields
    spans = [(BASE + f.pos, insert.capacity(f) + 1) for f in elf_fields(blob) if not f.data]
    spans += engine.CAVES
    spans += [(c[1], 8) for c in engine.COPIES]
    spans += [(at, 8) for at in (0x088050DC, 0x088051BC, 0x08805200, 0x0880526C, 0x0880527C,
                                  0x0881E718, 0x0881E79C, 0x0881E7D4, 0x0881E84C)]        # condensed text
    spans += [(at, 4) for at in (0x08822FA0, 0x08822FA8, 0x08822FAC, 0x08822FC4)]           # month table
    spans += [(at, 4) for words, pairs in engine.refs().values() for at in words + pairs]   # moved strings
    spans += [(pc, 4) for pc, _, _ in insert.OSK]
    spans += [(pc, 4) for *_, high, low in insert.HEAP for pc in high + low]
    return {at - BASE + i for at, n in spans for i in range(n)}


def eboot_strays():
    import batches
    import insert
    blob = insert.originals()["eboot"]
    patched = insert.executable(blob, insert.edits([r for _, _, rows in batches.docs() for r in rows])["eboot"])
    if len(patched) != len(blob):
        raise ValueError("the EBOOT changed size")
    allowed = allowed_eboot(blob)
    return [i for i, (a, b) in enumerate(zip(blob, patched)) if a != b and i not in allowed]


def main():
    failed = False
    with ThreadPoolExecutor(len(CHECKS)) as pool:
        for name, result in zip(CHECKS, list(pool.map(run, CHECKS.values()))):
            failed |= report(name, result)
    left = (ROOT / "docs/polish.md").read_text(encoding="utf-8").count("- [ ]")
    print(f"{'FAIL' if left else 'ok  '} polish: {left} boxes open")
    failed |= bool(left)
    if report("build", run(["tools/build.py"])):
        return 1
    changed = changed_files()
    stray = [p for p in changed if not MAY_CHANGE.fullmatch(p)]
    print(f"{'FAIL' if stray else 'ok  '} disc: {len(changed)} files changed, unexpected: {stray}")
    strays = eboot_strays()
    print(f"{'FAIL' if strays else 'ok  '} EBOOT: {len(strays)} bytes written outside the allowed ranges "
          f"{[hex(i) for i in strays[:8]]}")
    failed |= bool(stray or strays)
    failed |= report("smoke", run(["tools/smoke.py", "--no-build"]))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
