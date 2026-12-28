"""Contact sheets for the graphics-text survey:  python -X utf8 tools/survey.py

Reads work/gim/ (gim.py scan) and the loose pictures under work/unpacked, writes work/survey/sheet_NN.png with each
picture labelled by id, and work/survey/index.tsv (id, width, height, source files)."""
import sys
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFile

from skill import SCRIPTS

ImageFile.LOAD_TRUNCATED_IMAGES = True  # one of the game's BMPs is 970 bytes short

sys.path.append(str(SCRIPTS))
import gim  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
UMD = ROOT / "work/unpacked/PSP_GAME"
OUT = ROOT / "work/survey"
PAGE_W, PAGE_H, LABEL = 1600, 1600, 14


def pictures():
    """(id, image, [source names]) for every unique GIM, then every loose BMP/PNG."""
    sources = defaultdict(set)
    for line in (ROOT / "work/gim/index.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        _, source, _, _, _, copy_of = line.split("\t")
        sources[copy_of].add(Path(source.replace("\\", "/")).name)
    for key in sorted(sources):
        data = (ROOT / f"work/gim/{key}.gim").read_bytes()
        w, h, rows = gim.to_rgba(data, gim.parse(data)[0])
        yield key, Image.frombytes("RGBA", (w, h), b"".join(rows)), sorted(sources[key])
    for path in sorted(UMD.rglob("*")):
        head = path.open("rb").read(4) if path.is_file() else b""
        if head[:2] == b"BM" or head == b"\x89PNG":
            yield path.name, Image.open(path).convert("RGBA"), [path.name]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("sheet_*.png"):
        old.unlink()
    pages, index = [], ["id\twidth\theight\tsources"]
    x = y = row_h = 0
    page = None
    for key, image, names in pictures():
        index.append(f"{key}\t{image.width}\t{image.height}\t{','.join(names[:8])}")
        if image.width > 512 or image.height > 512:
            image = image.copy()
            image.thumbnail((512, 512))
        w, h = max(image.width, 90), image.height + LABEL
        if x + w > PAGE_W:
            x, y, row_h = 0, y + row_h + 6, 0
        if page is None or y + h > PAGE_H:
            page = Image.new("RGB", (PAGE_W, PAGE_H), (70, 90, 110))
            pages.append(page)
            x = y = row_h = 0
        draw = ImageDraw.Draw(page)
        draw.text((x + 1, y), key, fill=(255, 255, 0))
        page.paste(image, (x, y + LABEL), image)
        x, row_h = x + w + 6, max(row_h, h)
    for n, p in enumerate(pages):
        p.save(OUT / f"sheet_{n:02}.png")
    (OUT / "index.tsv").write_text("\n".join(index) + "\n", encoding="utf-8")
    print(f"{len(index) - 1} pictures on {len(pages)} sheets in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
