"""Writer tests with small synthetic files, independent of the UMD."""
import gzip
import io
from pathlib import Path
import struct
import sys

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import pak  # noqa: E402
import scr  # noqa: E402
import sol  # noqa: E402


def test_script_growth_preserves_aliases_and_file_order():
    table = (0,) * scr.OPS
    prefix = b"PRE"
    first = b"\xfe\xfeA\xfe\xfe"
    second = b"\x80\x80"
    # IDs 0 and 2 refer to the same event, which follows ID 1 on disc.
    data = b"".join(n.to_bytes(3, "little") for n in (3, 8, 3, 8)) + prefix + first + second
    assert scr.rebuild(data, table) == data
    result = scr.rebuild(data, table, {15: b"Longer"})
    assert scr.events(result) == [(0, 25, 27), (1, 15, 25), (2, 25, 27)]
    assert result[12:15] == prefix
    assert list(scr.lines(result, table)) == [(15, b"Longer")]
    with pytest.raises(ValueError, match="no text"):
        scr.rebuild(data, table, {16: b"wrong"})


def test_lengths_follow_name_bytes():
    tables = sol.Tables([b"abc", b"d"], b"records", (0,) * scr.OPS, b"tail")
    result = tables.pack()
    assert result[:11] == bytes.fromhex("0b0000 0200 03 616263 01 64")
    assert result[11:] == b"records" + bytes(2 * scr.OPS) + b"tail"


def test_pak_growth_updates_offset_padding_and_repeated_headers():
    # A run of five As followed by a stored entry in the next 16-byte slot.
    head = struct.pack("<II", 2, 0) + bytes.fromhex("010203 200000 0d00 040506 300000 0c00")
    data = head + bytes(8) + b"\x01\x34A" + bytes(13) + b"\0abc" + bytes(12)
    assert pak.rebuild(data) == data
    assert pak.decompress(pak.entries(data)[0][3]) == b"AAAAA"
    edited = pak.rebuild(data, {0: b"x" * 255})
    first, second = pak.entries(edited)
    assert first[1:3] == (32, 0)
    assert second[1:3] == (288, 12)
    assert pak.decompress(first[3]) == b"x" * 255
    assert pak.decompress(second[3]) == b"abc"
    assert pak.rebuild_phead(head * 2, {head: pak.header(edited)}) == pak.header(edited) * 2

    stream = io.BytesIO()
    with gzip.GzipFile("sample.pak", mode="wb", fileobj=stream, mtime=1) as archive:
        archive.write(data)
    original = stream.getvalue()
    assert pak.pack_gzip(original, data) == original
    assert gzip.decompress(pak.pack_gzip(original, edited)) == edited
