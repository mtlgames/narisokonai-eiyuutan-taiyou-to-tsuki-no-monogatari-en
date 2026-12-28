"""The dump in rom/ is the disc this project was written against (skips when the ISO is absent)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import extract  # noqa: E402
import iso9660  # noqa: E402
import identity  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")


def test_identity():
    identity.verify()


def test_original_text():
    extract.verify(extract.catalogue(extract.originals()), extract.SCRIPT, "en")


def test_layout():
    with open(build.ROM, "rb") as f:
        files = {p: (lba, size) for p, lba, size, _ in iso9660.listing(f)}
        assert len(files) == 7015
        f.seek(files["/PSP_GAME/PARAM.SFO"][0] * 2048)
        assert b"ULJS00177" in f.read(files["/PSP_GAME/PARAM.SFO"][1])


def test_replacements_exist_on_the_disc():
    with open(build.ROM, "rb") as f:
        names = {p.lstrip("/") for p, *_ in iso9660.listing(f)}
    assert {p.lstrip("/") for p in build.replacements()} <= names
