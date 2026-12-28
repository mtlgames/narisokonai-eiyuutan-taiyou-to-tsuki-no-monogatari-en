"""Phase 1's check: the recon findings still hold against the dump.  python -X utf8 tools/recon_check.py

Every event script parses with no unexplained byte, every pak entry is found through its table, phead.pak holds the
pak headers, and docs/re/ has the text, pak and graphics notes. Reads the ISO only."""
import gzip
import struct
import sys

import check_rom
import iso9660
import pak
import scr

ROOT = check_rom.ROOT
ISO = ROOT / "rom/Narisokonai Eiyuutan - Taiyou to Tsuki no Monogatari.iso"
UMD = "/PSP_GAME/USRDIR/umd/"


def disc_files():
    with open(ISO, "rb") as f:
        out = {}
        for path, lba, size, _ in iso9660.listing(f):
            if path.startswith(UMD) and path.endswith((".scr", ".bin", ".pak.gz", "phead.pak")):
                f.seek(lba * 2048)
                out[path[len(UMD):]] = f.read(size)
        return out


def main():
    check_rom.check()
    files = disc_files()
    table = scr.arg_table(files["sol00.bin"])
    scripts = [n for n in files if n.endswith(".scr")]
    lines = [line for n in scripts for _, line in scr.lines(files[n], table)]
    assert len(scripts) == 57, len(scripts)
    print(f"scripts: {len(scripts)} files, {len(lines)} lines, {len(set(lines))} unique")

    heads, entries, pictures = files["phead.pak"], 0, 0
    in_phead = paks = 0
    for name in sorted(n for n in files if n.endswith(".pak.gz")):
        data = gzip.decompress(files[name])
        paks += 1
        in_phead += data[:8 + 8 * struct.unpack_from("<I", data)[0]] in heads
        for _, _, _, raw in pak.entries(data):
            assert raw[0] in (0, 1), (name, raw[:4])
            entries += 1
            pictures += pak.decompress(raw)[:4] in (b"MIG.", b"OMG.")
    print(f"paks: {paks}, {entries} entries, {pictures} textures and models, {in_phead} headers in phead.pak")
    assert entries > 1800 and pictures > 1400 and in_phead > 190

    for note in ("text", "paks", "graphics"):
        assert (ROOT / f"docs/re/{note}.md").stat().st_size > 1000, f"docs/re/{note}.md"
    print("recon check ok")


if __name__ == "__main__":
    sys.exit(main())
