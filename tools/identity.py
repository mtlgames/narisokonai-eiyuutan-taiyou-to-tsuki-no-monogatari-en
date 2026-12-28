"""Phase 3: rebuild the unedited disc and compare every byte. Run with python -X utf8 tools/identity.py."""
import gzip
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

import build
import check_rom
import iso9660
import pak
import scr
import sol

UMD = "/PSP_GAME/USRDIR/umd/"
EBOOT = "/PSP_GAME/SYSDIR/EBOOT.BIN"


def same(name, actual, expected):
    if actual != expected:
        raise ValueError(f"{name} changed on repack ({len(expected)} -> {len(actual)} bytes)")


def check_eboot(data, folder):
    """The original signed wrapper stays on disc. Test a new wrapper against the same ELF."""
    import pyeboot

    original, plain, signed, check = (folder / n for n in ("disc.bin", "plain.elf", "signed.bin", "check.elf"))
    original.write_bytes(data)
    if not pyeboot.decrypt(str(original), str(plain)) or plain.read_bytes()[:4] != b"\x7fELF":
        raise ValueError("EBOOT did not decode to an ELF")
    if not pyeboot.sign(str(plain), str(signed), "1") or signed.read_bytes()[:4] != b"~PSP":
        raise ValueError("EBOOT signing failed")
    if not pyeboot.decrypt(str(signed), str(check)):
        raise ValueError("could not read the new EBOOT")
    same("EBOOT ELF", check.read_bytes(), plain.read_bytes())
    print(f"EBOOT: {plain.stat().st_size:,} ELF bytes identical after re-signing")


def rebuild_files(folder):
    files = {}
    with build.ROM.open("rb") as src:
        listing = iso9660.listing(src)
        for path, lba, size, _ in listing:
            if path == EBOOT or (path.startswith(UMD) and path.endswith(
                    (".scr", ".pak.gz", "/phead.pak", "/sol00.bin"))):
                src.seek(lba * 2048)
                files[path] = src.read(size)

    check_eboot(files[EBOOT], folder)
    binary = UMD + "sol00.bin"
    tables = sol.Tables.unpack(files[binary])
    rebuilt = {binary: tables.pack()}
    same(binary, rebuilt[binary], files[binary])
    scripts = [p for p in files if p.endswith(".scr")]
    for path in scripts:
        rebuilt[path] = scr.rebuild(files[path], tables.arg_sizes)
        same(path, rebuilt[path], files[path])
    print(f"sol00.bin ({len(tables.names)} names, {len(tables.arg_sizes)} opcode sizes), {len(scripts)} scripts identical")

    headers = {}
    archives = [p for p in files if p.endswith(".pak.gz")]
    entries = textures = 0
    for path in archives:
        original = gzip.decompress(files[path])
        result = pak.rebuild(original)
        same(path[:-3], result, original)
        rebuilt[path] = pak.pack_gzip(files[path], result)
        same(path, rebuilt[path], files[path])
        headers[pak.header(original)] = pak.header(result)
        for _, _, _, raw in pak.entries(result):
            entries += 1
            body = pak.decompress(raw)
            if body.startswith(b"MIG."):
                textures += 1
                if len(body) != 16 + int.from_bytes(body[20:24], "little"):
                    raise ValueError(f"{path}: GIM length mismatch")
    phead = UMD + "phead.pak"
    rebuilt[phead] = pak.rebuild_phead(files[phead], headers)
    same(phead, rebuilt[phead], files[phead])
    print(f"{len(archives)} archives, {entries} entries ({textures} standalone GIMs) and phead.pak identical")
    if (len(listing), len(scripts), len(archives), entries, textures) != (7015, 57, 208, 1827, 710):
        raise ValueError("incomplete disc coverage")
    return rebuilt


def verify():
    check_rom.check()
    build.OUT.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=build.OUT.parent) as tmp:
        folder = Path(tmp)
        out = folder / "identity.iso"
        files = rebuild_files(folder)
        iso9660.patch(build.ROM, out, files, repack_all=True)
        digest = hashlib.sha1()
        with build.ROM.open("rb") as source, out.open("rb") as rebuilt:
            while block := source.read(1024 * 1024):
                same(f"ISO at {rebuilt.tell():#x}", rebuilt.read(len(block)), block)
                digest.update(block)
            if rebuilt.read(1):
                raise ValueError("extra bytes at end of ISO")
        print(f"7,015 files repacked, {out.stat().st_size:,} bytes identical, SHA-1 {digest.hexdigest()}")


if __name__ == "__main__":
    verify()
