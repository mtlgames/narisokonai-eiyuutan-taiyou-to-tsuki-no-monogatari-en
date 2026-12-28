"""Build the indexed measurement disc, smoke it, collect probes and run the width gate."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import subprocess
import sys
from collections import defaultdict

import batches
import build
import extract
import insert
import iso9660
import scr
import windows
from skill import SCRIPTS
from textfields import BASE, elf_fields, require

ISO = build.ROOT / "build/markers.iso"
QA = build.ROOT / "work/qa/marker"
FILL = " The quick brown fox jumps over the lazy dog. 0123456789"


def code(n):
    alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return (code(n//36) if n >= 36 else "") + alphabet[n % 36]


def speakers(files):
    found = set()
    table = scr.arg_table(files["tables"])
    for name in sorted(k for k in files if k.startswith("sol")):
        data = files[name]
        for s, e in sorted({(s, e) for _, s, e in scr.events(data)}):
            prev = None
            for kind, pos, val, *_ in scr.tokens(data, s, e, table):
                if kind == "text" and prev == 0x8081:
                    found.add(f"{name}:{pos:06X}")
                prev = val
    return found


def label(row, tag, limit):
    jp = row["jp"]
    tokens = list(batches.TOKEN.finditer(jp))
    plain = batches.TOKEN.sub("", jp).strip()
    if not plain or row.get("kind") == "data" or row["box"] == "digits":
        return ""
    prefix, suffix = "", ""
    start = jp.find(plain[0])
    for token in tokens:
        if token.start() < start:
            prefix += token[0]
        else:
            suffix += token[0]
    n = limit - len(insert.encode(row, prefix+suffix))
    require(n > 0, row["id"])
    marker = ("["+tag+"]"+FILL)[:n] if n >= len(tag)+2 else tag[-n:]
    return prefix+marker.rstrip()+suffix


def make(write_index=False):
    files = extract.originals()
    rows = [row for _, _, entries in batches.docs() for row in entries]
    names = speakers(files)
    speaker_ids = sorted(row["id"] for row in rows if row["box"] == "dialogue" and
                         any(s in names for s in row["slots"]))
    if write_index:
        windows.SPEAKERS.parent.mkdir(parents=True, exist_ok=True)
        windows.SPEAKERS.write_text("\n".join(speaker_ids)+"\n", encoding="utf8", newline="\n")
    require(windows.speakers() == set(speaker_ids), "refresh speakers with --index")
    caps = {f"eboot:{BASE+f.pos:08X}": insert.capacity(f) for f in elf_fields(files["eboot"])}
    changes = {}
    groups = defaultdict(int)
    QA.mkdir(parents=True, exist_ok=True)
    with (QA/"index.tsv").open("w", encoding="utf8") as index:
        for row in rows:
            key, group = row["id"], row["box"]
            if group == "dialogue" and any(s in names for s in row["slots"]):
                group = "speaker"
            i = groups[group]
            groups[group] += 1
            n = {"speaker": 16, "choice": 28, "dialogue": 30, "name": 10, "item": 17, "help": 29,
                 "quest": 26, "quest_detail": 30, "place": 16, "message": 12, "party_comment": 27,
                 "battle_comment": 35, "disc_title": 40}.get(group, 22)
            if group == "message":
                n = min(52, max(len(row["jp"].encode("cp932")), 6))
            if group in ("dialogue", "choice", "battle_comment", "party_comment"):
                n = max(n, len("".join(batches.TOKEN.findall(row["jp"])))+6)
            if group == "speaker":
                n = max(n, len("".join(batches.TOKEN.findall(row["jp"])))+4)
            tag = code(i)
            value = label(row, tag, min(n, caps.get(key, 255)))
            if group == "name" and i in (134, 158):
                value = "[4E]Danish" if i == 158 else "[3Q]Danish"
            if value:
                changes[key] = value
            print(key, group, tag, row["jp"], value, sep="\t", file=index)
    out = insert.replacements(rows, changes, files)
    require(len(out) == 60 and len(changes) == 40759, "marker coverage changed")
    print(len(changes), "IDs,", len(out), "files,", {k.split("/")[-1]: len(v) for k,v in out.items() if "sol" in k})
    ISO.parent.mkdir(exist_ok=True)
    iso9660.patch(build.ROM, ISO, out)
    return rows


def export(rows):
    """Do not run fit checks on deliberate overruns in the stress image."""
    with (QA/"text.tsv").open("w", encoding="utf8", newline="\n") as out:
        for row in rows:
            if row.get("kind") == "data" or row["box"] == "digits":
                continue
            jp, en = [windows.display(row[k], batches.TOKEN).replace("\n", r"\n") for k in ("jp", "en")]
            if not jp.strip() and not en:
                continue
            for i, view in enumerate(windows.views(row), 1):
                print(row["id"] + (f"#{i}" if i>1 else ""), view, jp, en, sep="\t", file=out)
            if en:
                issues = windows.problems(row, row["en"], batches.TOKEN)
                require(not issues, f'{row["id"]}: {issues}')


def run(*command):
    subprocess.run([sys.executable, "-X", "utf8", *command], check=True, cwd=build.ROOT,
                   stdin=subprocess.DEVNULL)


def digest(path, algorithm="sha256"):
    with path.open("rb") as f:
        return hashlib.file_digest(f, algorithm).hexdigest()


def probe(name):
    run("tools/debug/measure.py", name)


def verify_shots():
    from PIL import Image
    # The Irem logo also passes a non-blank check. Look for the selected red
    # NewGame menu item, and measure the foreground in the three ruler rows.
    with Image.open(QA/"boot/final.png") as image:
        pixels = image.convert("RGB").load()
        red = sum(r>185 and r>1.6*g and r>1.6*b for y in range(130,154)
                  for x in range(190,290) for r,g,b in [pixels[x,y]])
        require(red > 280, "cold boot did not reach the NewGame highlight")
    with Image.open(QA/"choice_list/proof.png") as image:
        pixels = image.convert("RGB").load()
        blue = sum(b > r+70 and b > g+30 for y in range(31,161)
                   for x in range(230,450) for r,g,b in [pixels[x,y]])
        require(blue > 18000, "expected the four-row blue choice panel")
    for page, low in [(0,900), (1,390)]:
        with Image.open(QA/f"type/page{page}.png") as image:
            pixels = image.convert("RGB").load()
            for top in (204,224,244):
                white = sum(min(pixels[x,y])>210 for y in range(top,top+14) for x in range(50,420))
                require(white >= low, f"missing type probe on page {page}, row y={top}")


def check(rows, tour):
    export(rows)
    with ThreadPoolExecutor(1) as pool:
        audit = pool.submit(run, "tools/jp_scan.py", str(ISO))
        run(f"{SCRIPTS}/emu.py", str(ISO), "--out", str(QA/"boot"), "--route", "tools/routes/boot.txt",
            "--smoke", "--timeout", "600", "--stall", "240")
        audit.result()
    proofs = {line.split("\t")[3] for line in windows.BOXES.read_text(encoding="utf8").splitlines()
              if line and not line.startswith("#")}
    proofs.update(f"work/qa/marker/type/{name}.png" for name in ("page1","page2"))
    cache = QA/"measurements.json"
    stamp = {"iso":digest(ISO, "sha1"), "routes":digest(build.ROOT/"tools/debug/measure.py"),
             "warp":digest(build.ROOT/"tools/debug/warp.py")}
    previous = json.loads(cache.read_text()) if cache.exists() else {}
    if tour or previous.get("inputs") != stamp:
        previous = {}
    stale = {path.split("/")[-2] for path in proofs if not (build.ROOT/path).exists() or
             previous.get("shots",{}).get(path) != digest(build.ROOT/path)}
    if stale:
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(probe, sorted(stale)))
    verify_shots()
    run(f"{SCRIPTS}/boxes.py", str(QA/"text.tsv"), str(windows.BOXES))
    shots = [QA/p for p in ("type/prompt.png", "type/hero.png", "type/entry.png", "type/page0.png",
                             "type/page1.png", "type/page2.png", "boot/final.png")]
    require(len(set(map(digest, shots))) == len(shots), "boot or typography tour stalled")
    cache.write_text(json.dumps({"inputs":stamp,"shots":{p:digest(build.ROOT/p) for p in sorted(proofs)}},
                                indent=2)+"\n")
    print("Marker SHA-1", stamp["iso"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--index", action="store_true", help="regenerate speaker classification")
    ap.add_argument("--tour", action="store_true", help="regenerate the measurement shots")
    ap.add_argument("--build-only", action="store_true")
    args = ap.parse_args()
    rows = make(args.index)
    if not args.build_only:
        check(rows, args.tour)
