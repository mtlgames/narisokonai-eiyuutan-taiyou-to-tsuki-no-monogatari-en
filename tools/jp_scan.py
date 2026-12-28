"""Run the skill's jp_left scan on the files actually shipped in a built PSP image."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import extract
from skill import SCRIPTS
from textfields import require

sys.path.append(SCRIPTS)
import jp_left


def known_runs(key, data, original):
    # Offsets in decrypted EBOOT. The first six are Unicode conversion table
    # entries. The last two straddle a series of increasing little-endian u16s.
    if key == "eboot":
        for pos in (0x11F9EB, 0x120C4E, 0x1211F2, 0x12142A, 0x122C2F, 0x122DC1, 0x1455BB, 0x1455CF):
            if data[pos-8:pos+16] == original[pos-8:pos+16]:
                yield pos
    elif key == "tables":
        # Repeated coordinate tuples inside record 256229..256269, after names.
        shift = int.from_bytes(data[:3], "little") - int.from_bytes(original[:3], "little")
        if data[256233+shift:256269+shift] == original[256233:256269]:
            yield 256254 + shift


def scan(iso):
    originals = extract.originals()
    files = extract.disc_files(iso)
    failed = []
    with TemporaryDirectory() as directory:
        known = Path(directory)/"known.txt"
        for key, data in files.items():
            src = Path(directory)/key
            src.write_bytes(data)
            known.write_text("".join(f"{p:X}\n" for p in known_runs(key, data, originals[key])))
            with redirect_stdout(StringIO()) as report:
                rc = jp_left.main([str(src), "--sjis", "--known", str(known)])
            if rc:
                print(key, report.getvalue())
                failed.append(key)
    require(not failed, f"check Japanese runs in {failed}")
    print(f"jp_left: {len(files)} files, no unexplained Shift-JIS runs")


if __name__ == "__main__":
    scan(Path(sys.argv[1]))
