"""Phase 7 done-when, in one command: the English build holds the text and graphics, and writes only where meant to.

    python -X utf8 tools/phase7.py

Runs check.py (tests, strict text lint and control codes, box gate), longtext.py (the list of shortened texts is
current), the redrawn textures and movies, audit.py (hooks and references of the EBOOT patches) and docs/polish.md
(every box ticked). Then it builds, checks that only the files the translation touches differ from the disc, that the
EBOOT in the image differs only by the writes the build logs (romdiff.py --writes), that no Japanese is left in the
image (jp_scan.py), and boots the build to the title menu.
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
CHECKS = {
    "tests, lint, boxes": ["tools/check.py"],
    "long text": ["tools/longtext.py", "check"],
    "textures": ["tools/gfx.py", "check"],
    "movies": ["tools/movies.py", "check"],
    "EBOOT audit": ["tools/audit.py"],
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


def eboot_diff():
    """romdiff.py on the decrypted EBOOT inside the image: it may differ from the disc's only by the logged writes."""
    import batches
    import build
    import extract
    import insert
    original = extract.originals()["eboot"]
    built = extract.disc_files(build.OUT)["eboot"]
    log = []
    insert.executable(original, insert.edits([r for _, _, rows in batches.docs() for r in rows])["eboot"], log)
    if len(built) != len(original):
        raise ValueError("the EBOOT changed size")
    with TemporaryDirectory() as folder:
        old, new, writes = [Path(folder) / f for f in ("disc.elf", "built.elf", "writes.txt")]
        old.write_bytes(original)
        new.write_bytes(built)
        writes.write_text("\n".join(log) + "\n", encoding="utf-8")
        return run(["tools/romdiff.py", str(old), str(new), "--writes", str(writes)])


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
    failed |= bool(stray)
    failed |= report("EBOOT writes", eboot_diff())
    failed |= report("Japanese left", run(["tools/jp_scan.py", "build/narisokonai_en.iso"]))
    failed |= report("smoke", run(["tools/smoke.py", "--no-build"]))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
