"""Text extraction and control-code checks independent of the ISO."""
import json
from pathlib import Path
import sys

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import batches  # noqa: E402
import extract  # noqa: E402
import scr  # noqa: E402
from textfields import fixed  # noqa: E402


def test_codecs_preserve_spaces_and_noncanonical_bytes():
    table = extract.sjis_table()
    raw = " ﾋﾟｰﾀｰ　".encode("cp932") + b"\x00\x0a"
    jp, used = table.decode(raw, length=len(raw))
    assert jp == " ﾋﾟｰﾀｰ　[00][0A]"
    assert used == len(raw) and table.encode(jp) == raw
    assert fixed(b"a \0\0", 0, 4, "place").raw == b"a "
    with pytest.raises(ValueError, match="padding"):
        fixed(b"a\0b\0", 0, 4, "place")


def test_message_context_and_delimiters():
    def line(s):
        return b"\xfe\xfe" + s.encode("cp932") + b"\xfe\xfe"

    # Two event numbers share a single physical block.
    blob = b"\2" + bytes(8) + b"".join(map(line, ["この", "話\\E", "%S…", ""]))
    table = (0,) * scr.OPS
    groups = list(extract.messages(blob, table, "niko"))
    assert len(groups) == 4
    assert groups[0][2] == [(9, "この".encode("cp932"))]
    assert groups[-1][2][0][1] == b""
    blob = blob[:3] + (1511).to_bytes(3, "little") * 2 + bytes(1511) + blob[9:]
    groups = list(extract.messages(blob, table, "sol00"))
    assert [(box, len(rows)) for _, box, rows in groups] == [("dialogue", 2), ("choice", 1), ("dialogue", 1)]
    with pytest.raises(ValueError, match="delimiter coverage"):
        list(extract.messages(blob[:9] + b"\xfe\xfe" + blob[11:], table, "sol00"))


def test_dump_preserves_edits_and_check_rejects_missing_slots(tmp_path):
    docs = {"demo": [{"id": "demo:000009", "slots": ["demo:000009"], "jp": "？", "en": ""}]}
    extract.dump(docs, tmp_path)
    edited = [dict(docs["demo"][0], en="?", slots=[])]
    path = tmp_path / "demo.json"
    path.write_text(json.dumps(edited), encoding="utf8")
    extract.dump(docs, tmp_path)
    assert json.loads(path.read_text(encoding="utf8")) == edited
    with pytest.raises(ValueError, match="changed slots"):
        extract.verify(docs, tmp_path, "en")


def test_translation_targets_and_controls():
    assert batches.needs_english({"jp": "…\\E"})
    assert batches.needs_english({"jp": "ﾋﾟｰﾀｰ"})
    assert not batches.needs_english({"jp": "○×△□", "kind": "data"})
    assert not batches.needs_english({"jp": "%S%PN01"})
    assert batches.TOKEN.findall("#6633CC,1,2,%H2%NT1%H9！") == ["#6633CC,1,2,", "%H2", "%NT1", "%H9"]
    assert batches.TOKEN.sub("", "%S~01%L0300000%P11000 SOL%P0\\E") == "1000 SOL"
    assert batches.TOKEN.sub("", "%%v職業が[%s]になりました") == "職業が[]になりました"
    assert batches.TOKEN.sub("", "%F1s3%p6%X4p0ステータス") == "ステータス"
    assert batches.TOKEN.sub("", "%2d:%02d[0A]%s Lv.%d") == ": Lv."
    assert batches.problems({"jp": "%PN01です\\E"}, "It's %PN01!\\E", []) == []
    assert batches.problems({"jp": "%PN01です\\E"}, "It's %PN02!\\E", [])
