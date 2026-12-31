"""Build the English ISO: python -X utf8 tools/build.py -> build/narisokonai_en.iso

Checks the dump against rom.sha1 first, then writes every file replacements() returns into a copy of it: the script
and the EBOOT patches (insert.py), the redrawn textures and save icons (gfx.py) and the movies (movies.py, which
must be built first: python -X utf8 tools/movies.py build)."""
import sys

import check_rom
import iso9660

ROOT = check_rom.ROOT
ROM = ROOT / "rom/Narisokonai Eiyuutan - Taiyou to Tsuki no Monogatari.iso"
OUT = ROOT / "build/narisokonai_en.iso"
PHEAD = "/PSP_GAME/USRDIR/umd/phead.pak"


def disc_files(paths):
    with open(ROM, "rb") as f:
        at = {path: (lba, size) for path, lba, size, _ in iso9660.listing(f)}
        out = {}
        for path in paths:
            lba, size = at[path]
            f.seek(lba * 2048)
            out[path] = f.read(size)
    return out


def graphics():
    """{disc path: bytes}: loose pictures as they are, textures packed back into their pak and its header list."""
    import gfx
    import pak
    out, paks = {}, {}
    for key, data in gfx.files().items():
        if key in gfx.ENTRIES:
            name, index = gfx.ENTRIES[key]
            paks.setdefault(name, {})[index] = data
        else:
            out[key] = data
    originals = disc_files([*paks, PHEAD])
    headers = {}
    phead = originals[PHEAD]
    pos = 0
    while pos < len(phead):
        old = pak.header(phead[pos:])
        headers[old] = old
        pos += len(old)
    for name, edits in paks.items():
        packed = originals[name]
        body = __import__("gzip").decompress(packed)
        new = pak.rebuild(body, edits)
        if pak.header(body) not in headers:
            raise ValueError(f"{name}: its header is not in phead.pak")
        headers[pak.header(body)] = pak.header(new)
        out[name] = pak.pack_gzip(packed, new)
    out[PHEAD] = pak.rebuild_phead(phead, headers)
    return out


def replacements():
    import batches
    import insert
    import movies
    files = insert.replacements(row for _, _, rows in batches.docs() for row in rows)
    files.update(graphics())
    files.update({path: movie.read_bytes() for path, movie in movies.files().items()})
    return files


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
