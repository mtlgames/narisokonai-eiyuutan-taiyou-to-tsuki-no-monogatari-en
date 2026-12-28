"""Build the English ISO: python -X utf8 tools/build.py -> build/narisokonai_en.iso

Checks the dump against rom.sha1 first, then writes every file replacements() returns into a copy of it."""
import sys

import check_rom
import iso9660

ROOT = check_rom.ROOT
ROM = ROOT / "rom/Narisokonai Eiyuutan - Taiyou to Tsuki no Monogatari.iso"
OUT = ROOT / "build/narisokonai_en.iso"


def replacements():
    import batches
    import insert
    return insert.replacements(row for _, _, rows in batches.docs() for row in rows)


def build(out=OUT):
    check_rom.check()
    out.parent.mkdir(exist_ok=True)
    files = replacements()
    iso9660.patch(str(ROM), str(out), files)
    print(f"{out.relative_to(ROOT)}: {len(files)} files replaced")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(__doc__)
    build()
