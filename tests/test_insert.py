"""Regression cases for the marker tour, without needing a running emulator."""
from pathlib import Path
import struct
import sys

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import condense
import insert
import scr
from textfields import BASE, Field
import windows


@pytest.mark.parametrize("op,skip", [(0x8135,3), (0x8136,4), (0x813A,3)])
def test_branch_across_event_boundary(op, skip):
    table = [0]*scr.OPS
    table[op-scr.FIRST_OP] = skip+1
    branch = struct.pack("<H",op) + bytes(skip-2) + b"\x08\0\0"
    # Target is the first opcode of event 1. Both the event table and the
    # conditional operand must move past the resized text.
    blob = b"\x02\0\0" + bytes(3) + (skip+8).to_bytes(3,"little") + branch + b"\xfe\xfeX\xfe\xfe\x4a\x81"
    assert scr.rebuild(blob, table) == blob
    result = scr.rebuild(blob, table, {9+len(branch):b"Longer"})
    p = 9 + skip
    assert p+int.from_bytes(result[p:p+3],"little") == scr.events(result)[1][1] == len(result)-2
    with pytest.raises(ValueError, match="non-token"):
        scr.rebuild(blob[:p]+b"\x07"+blob[p+1:], table)


def test_shared_slots_and_insert_safety():
    ellipsis = {"id":"eboot:088F7220", "box":"menu", "storage":"nul", "encoding":"cp932", "bytes":3}
    assert insert.encode(ellipsis, "...") == b"\x81\x63"
    assert not batches.width_problems(ellipsis, "...")
    assert batches.width_problems(ellipsis, "etc")
    assert insert.capacity(Field(0x8941820-BASE, b"", "battle", capacity=11)) == 3
    assert insert.capacity(Field(0x8941824-BASE, bytes(6), "battle", "suffix")) == 7
    with pytest.raises(ValueError, match="translate parent"):
        insert.executable(b"", {0x8941824-BASE:b"Power"})
    row = {"id":"niko:000100", "box":"party_comment", "slots":["niko:000100","niko0000:000102"], "en":"Yes"}
    assert insert.edits([row]) == {"niko":{256:b"Yes "},"niko0000":{258:b"Yes "}}
    with pytest.raises(ValueError, match="data edit"):
        insert.edits([{**row, "kind":"data"}])
    with pytest.raises(ValueError, match="staging"):
        insert.edits([{**row, "en":"x"*79}])


@pytest.mark.parametrize("key,group,text,marked", [
    # the game reads a nickname's "*" at byte 0 to put it before the name
    ("eboot:088F621C", "nickname", "*Droopy-Eyed", "*\x15Droopy-Eyed\x10"),
    ("eboot:088F621C", "nickname", "*1Droopy-Eyed", "*1\x15Droopy-Eyed\x10"),
    # what follows on the same line is at full width again
    ("eboot:088F6EBE", "month", "Twin Leaves", "\x15Twin Leaves\x10"),
    ("eboot:08944450", "command", "Team Skill", "\x18Team Skill\x10"),
    ("tables:0530FF", "slot", "Weapon %iMW", "\x15Weapon \x10%iMW\x10"),
    # a stat name goes into "%s's %s rose by %d!"
    ("eboot:08941820", "stat", "Magic Attack", "\x15Magic Attack\x10"),
    # every condensed line, whatever its group: a shorter one after it is not condensed
    ("eboot:0893FBC8", "bestiary", "Creeps up silently and%KYes", "\x18Creeps up silently and\x10%KYes"),
])
def test_condense_markers(monkeypatch, key, group, text, marked):
    monkeypatch.setattr(windows, "group", lambda row: group)
    monkeypatch.setattr(windows, "views", lambda row: [group])
    assert condense.mark({"id": key, "box": group}, text, batches.TOKEN) == marked


def test_limits_include_expansion_and_views():
    word = {"id":"sol00:0017EA", "jp":"%PN01です\\E", "box":"dialogue"}
    assert not batches.width_problems(word, "%PN01"+"x"*36+"\\E")
    assert batches.width_problems(word, "%PN01"+"x"*37+"\\E")
    assert windows.cells("AＢ") == 3
    assert windows.display("A%KB[0A]C",batches.TOKEN) == "A\nB\nC"
    quest = {"id":"tables:000001","box":"quest","jp":"依頼"}
    assert batches.limit_label(quest) == "29"
    assert not batches.width_problems(quest,"X"*29)
    # past the box's cells a line is drawn condensed (tools/condense.py), until no scale fits it
    assert condense.scale(29, "quest", 29) == 32
    assert condense.scale(30, "quest", 29) < 32
    assert batches.width_problems(quest,"X"*60)
    assert not batches.needs_english({"box":"digits","jp":"９"})
    assert "speaker" == windows.group({"id":next(iter(windows.speakers())), "box":"dialogue"})


def test_nested_links_validate_record_chain(monkeypatch):
    monkeypatch.setattr(insert,"SECTIONS",(13530,13547))
    data = bytearray(13547)
    for pos, target in ((13534,13540),(13541,13547)):
        data[pos:pos+3] = target.to_bytes(3, "little")
    assert list(insert.section_links(data)) == [(13530,13547),(13534,13540),(13541,13547)]
    data[13534:13537] = bytes(3)
    with pytest.raises(ValueError, match="nested link"):
        list(insert.section_links(data))
