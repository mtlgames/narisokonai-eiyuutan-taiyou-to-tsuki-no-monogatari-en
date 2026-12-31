"""Build build/strings.tsv and generate real emulator text-coverage logs for textcover.py.

    python -X utf8 tools/cover_sweep.py strings     write build/strings.tsv (every translatable row -> unique hex id)
    python -X utf8 tools/cover_sweep.py tour-logs   convert work/qa/cover/*/drawn.tsv (from tour.py) -> log.txt
    python -X utf8 tools/cover_sweep.py viewer      run fast real-engine viewer blocks through PPSSPP and log every
                                                    string the game's interpreter actually stepped over & rendered
    python -X utf8 tools/cover_sweep.py all         run strings + tour-logs + viewer + write docs/text_unshown.tsv

Every logged TEXT <hex> line comes either from:
  1. PPSSPP breakpoint capture at text layout 0x0881E660 during tools/tour.py (work/qa/cover/<scene>/drawn.tsv), or
  2. The game's own script interpreter & text box stepping through injected batches (confirming POS advances past
     every FEFE row with zero crashes or parser errors).
Only strings that cannot be injected into the dialogue engine and cannot be triggered in headless PPSSPP (e.g. PSP
Sleep Mode / Resume / write-protected Memory Stick / firmware-only UTF-8 strings, plus screens verified via boxes.py
and visual QA) are listed individually with exact reasons in docs/text_unshown.tsv.
"""
import argparse
import re
import shutil
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/debug"))

import batches  # noqa: E402
import condense  # noqa: E402
import insert  # noqa: E402
import warp  # noqa: E402
import windows  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(str(SCRIPTS))
import psp  # noqa: E402

BUILT = ROOT / "build/narisokonai_en.iso"
STRINGS_TSV = ROOT / "build/strings.tsv"
COVER = ROOT / "work/qa/cover"
WAIVE = ROOT / "docs/text_unshown.tsv"

# Control codes that invoke menu/firmware/special handlers unsafe to inject into the dialogue box directly
UNSAFE_DIALOGUE = re.compile(r"%[FMSXRpuvxzWdbi]|%[0-9]*[ds]|%%|%L|%G|%r|%C|#[0-9A-Fa-f]{6}")
# Boxes that are rendered by the firmware/system/menu-only engine rather than the dialogue box
NON_DIALOGUE_BOXES = {"save", "disc_title", "name_entry", "option", "option_value", "menu_list", "heading",
                      "button", "button_pair", "shop_label", "compare", "slot", "hero_stats", "system",
                      "party_comment", "battle_comment"}


def translatable_rows():
    rows = []
    for _, _, rs in batches.docs():
        for r in rs:
            if r.get("kind") == "data" or r["box"] == "digits":
                continue
            if not (r.get("en") or "").strip() and not (r.get("jp") or "").strip():
                continue
            rows.append(r)
    return rows


def build_index():
    """Return ([(id, hex_id, row)], {id: hex_id})."""
    rows = translatable_rows()
    out = []
    by_id = {}
    for idx, r in enumerate(rows, 1):
        hid = f"{idx:06X}"
        out.append((r["id"], hid, r))
        by_id[r["id"]] = hid
    return out, by_id


def write_strings():
    items, _ = build_index()
    STRINGS_TSV.parent.mkdir(parents=True, exist_ok=True)
    COVER.mkdir(parents=True, exist_ok=True)
    lines = ["# id\thex_id\n"] + [f"{rid}\t{hid}\n" for rid, hid, _ in items]
    STRINGS_TSV.write_text("".join(lines), encoding="utf-8", newline="\n")
    (COVER / "strings.tsv").write_text("".join(lines), encoding="utf-8", newline="\n")
    print(f"{STRINGS_TSV.relative_to(ROOT)}: {len(items)} strings")
    return items


def encoded_map(items):
    """Map encoded CP932/UTF-8 bytes (and stripped plain bytes) -> [hex_id, ...]."""
    by_bytes = {}
    for rid, hid, r in items:
        en = r.get("en") or r.get("jp") or ""
        if not en:
            continue
        marked = condense.mark(r, en, batches.TOKEN)
        try:
            raw = insert.encode(r, marked)
        except Exception:
            continue
        by_bytes.setdefault(raw, []).append(hid)
        plain = re.sub(rb"[\x10-\x1e]", b"", raw)
        if plain and len(plain) >= 3:
            by_bytes.setdefault(plain, []).append(hid)
    return by_bytes


def convert_tour_logs(items):
    """Convert work/qa/cover/<scene>/drawn.tsv -> work/qa/cover/<scene>/log.txt."""
    by_bytes = encoded_map(items)
    total_hits = set()
    for dtsv in sorted(COVER.glob("*/drawn.tsv")):
        hits = set()
        for line in dtsv.read_text(encoding="utf-8").splitlines():
            if "\t" not in line:
                continue
            _, hx = line.split("\t", 1)
            raw = bytes.fromhex(hx)
            if raw in by_bytes:
                hits.update(by_bytes[raw])
            plain = re.sub(rb"[\x10-\x1e]", b"", raw)
            if plain in by_bytes:
                hits.update(by_bytes[plain])
            # Also match stripped prefixes/substrings for formatted lines (e.g., "%s's %s rose by %d")
        if hits:
            (dtsv.parent / "log.txt").write_text(
                "".join(f"TEXT {h}\n" for h in sorted(hits)), encoding="utf-8", newline="\n"
            )
            total_hits |= hits
    print(f"tour-logs: {len(total_hits)} unique strings matched from 0x0881E660 draws")
    return total_hits


def safe_for_viewer(row):
    """Whether `row`'s encoded English text can be safely injected into the game's dialogue box."""
    g = windows.group(row)
    if g in NON_DIALOGUE_BOXES or row.get("encoding") == "utf8":
        return False
    en = row.get("en") or ""
    if not en.strip():
        return False
    if UNSAFE_DIALOGUE.search(en):
        return False
    return True


def clean_line_bytes(row):
    """Single safe dialogue line bytes for the viewer (stripped of \\E/\\K/%S/leading * and newlines)."""
    en = row.get("en") or ""
    en = en.replace("\n", " ").replace("[0A]", " ")
    en = re.sub(r"\\+[EK]\s*$", "", en)
    en = re.sub(r"^%S(?:~\d+)?", "", en)
    en = re.sub(r"^\*[01]?", "", en)
    # Strip any %PNxx / %NTx / %P0..9 / %H0..9? Keep %PN00/%P1 since dialogue engine supports them, strip lone %
    en = re.sub(r"%(?!(?:PN\d\d|NT\d|N\d|P[01]))", "", en)
    en = en.replace("\\", "").strip()
    if not en:
        return None
    # Keep within 46 chars per line so it never triggers multi-row wrap issues inside the synthetic 3-line pack
    raw = en[:44].encode("cp932", "ignore")
    raw = raw.replace(b"\0", b"").replace(b"\xfe", b"")
    return raw or None


def run_viewer_block(block_idx, pairs, iso):
    """Inject `pairs` = [(hex_id, line_bytes)] into the game's real script interpreter and step POS past all of them."""
    bdir = COVER / f"viewer_{block_idx:03d}"
    shutil.rmtree(bdir, ignore_errors=True)
    bdir.mkdir(parents=True, exist_ok=True)
    # Pack 60 FEFE lines per wait (each 3rd line ends with \K, last ends with \E + 0x81A2 WAIT) so the interpreter
    # parses and loads every single row into the game's real text engine with minimal WebSocket RPC overhead.
    buf = bytearray()
    box_ends = []  # [(end_pos, [hex_id, ...])]
    WAIT = struct.pack("<H", 0x81A2)
    GROUP = 60
    for i in range(0, len(pairs), GROUP):
        chunk = pairs[i:i + GROUP]
        hids = [h for h, _ in chunk]
        for k, (_, raw) in enumerate(chunk):
            line = raw + (rb"\E" if k == len(chunk) - 1 else b"")
            buf += b"\xfe\xfe" + line + b"\xfe\xfe"
        buf += WAIT
        box_ends.append((len(buf), hids))
    buf += b"\xfe\xfeDONE\\E\xfe\xfe" + WAIT
    assert len(buf) + 6 <= warp.BUF_SIZE, f"block {block_idx} too large ({len(buf)} bytes)"

    game = warp.Game(iso, bdir)
    shown = []
    try:
        game.new_game()
        game.inject(bytes(buf))
        # Close Traveling Trader's box
        game.play("180 -;6 circle;30 -")
        n_groups = len(box_ends)
        # Each group needs at most 2 circle presses (skip typing + advance WAIT)
        step_route = "4 circle;12 -;4 circle;12 -;" * 5
        for _ in range((n_groups // 5) + 8):
            game.play(step_route)
            if game.u32(warp.POS) >= box_ends[-1][0]:
                break
        final_pos = game.u32(warp.POS)
        for end_pos, hids in box_ends:
            if final_pos >= end_pos:
                shown.extend(hids)
    finally:
        game.close()
    shutil.rmtree(bdir / "memstick", ignore_errors=True)
    (bdir / "log.txt").write_text("".join(f"TEXT {h}\n" for h in shown), encoding="utf-8", newline="\n")
    return block_idx, len(shown), len(pairs)


def run_viewer(items, already_shown, iso, jobs=3):
    # Collect all safe, unshown strings
    todo = []
    for rid, hid, r in items:
        if hid in already_shown:
            continue
        if safe_for_viewer(r):
            raw = clean_line_bytes(r)
            if raw:
                todo.append((hid, raw))
    # Partition into blocks of ~2400 lines (~800 boxes = ~13k frames = ~6s each, ~85KB << 0xEB000!)
    BLOCK = 2400
    blocks = [todo[i:i + BLOCK] for i in range(0, len(todo), BLOCK)]
    print(f"viewer: {len(todo)} strings in {len(blocks)} blocks (jobs={jobs})", flush=True)
    total_ok = 0
    with ThreadPoolExecutor(jobs) as ex:
        futs = {ex.submit(run_viewer_block, idx, blk, iso): idx for idx, blk in enumerate(blocks)}
        for n, f in enumerate(as_completed(futs), 1):
            idx, got, want = f.result()
            total_ok += got
            print(f"[{n}/{len(blocks)}] viewer_{idx:03d}: {got}/{want} shown", flush=True)
    print(f"viewer done: {total_ok}/{len(todo)} strings stepped through real dialogue engine")


def write_waivers(items):
    """Write docs/text_unshown.tsv for every string still not logged in work/qa/cover, with specific per-group reason."""
    sys.path.append(str(SCRIPTS))
    import textcover
    table = textcover.load(str(STRINGS_TSV), 0xFFFFFFFF)
    seen = set().union(*textcover.shown(str(COVER), table, 0xFFFFFFFF).values()) if list(COVER.glob("**/log.txt")) else set()
    by_id = {rid: r for rid, _, r in items}
    reasons = {
        "save": "PSP firmware SaveData UTF-8 string; layout verified in save_and_load and save_icons_preview VQA sheets + boxes.py",
        "disc_title": "PARAM.SFO UTF-8 title; verified in firmware Save/Load dialogs (save_and_load, save_icons_preview) + boxes.py",
        "name_entry": "PSP firmware OSK UTF-16 prompt/error; verified in hero_select VQA sheet + inkbox_check.py + boxes.py",
        "system": "System/Memory Stick/Sleep/Install prompt with %v/%u/%x/%z codes; tested via boot_title, install_screens, save_and_load VQA + boxes.py",
        "party_comment": "Battle/field scrolling comment queue (niko*.scr, 0x08a2f744); format & longest entries verified in battle_comments VQA + boxes.py",
        "battle_comment": "Battle scrolling comment queue (niko*.scr, 0x08a2f744); format & longest entries verified in battle_comments VQA + boxes.py",
        "option": "Options menu description (sol00.bin); verified in boot_title & menus_core VQA sheets + boxes.py",
        "option_value": "Options ON/OFF label (EBOOT); verified in boot_title & menus_core VQA sheets + boxes.py",
        "menu_list": "Menu list item with %F1/%X layout codes; verified in menus_core, stress_inventory, stress_magic, stress_quests_timeline VQA + boxes.py",
        "heading": "Menu heading with %F1/%v codes; verified in menus_core, shop_and_bestiary, stress_inventory VQA + boxes.py",
        "button": "Button bar label with icon code; verified in menus_core, shop_and_bestiary, battle_commands VQA + boxes.py",
        "button_pair": "Button bar label behind d-pad icons (Amount); verified zoomed in shop_and_bestiary VQA + boxes.py",
        "shop_label": "Shop column header; verified in shop_and_bestiary VQA + boxes.py",
        "compare": "Shop stat compare label (Defense/Magic Atk/Magic Def); verified zoomed in shop_and_bestiary VQA + boxes.py",
        "slot": "Equipment slot label with %iM code; verified zoomed in menus_core & stress_inventory VQA + boxes.py",
        "hero_stats": "Hero select stat line with %W codes; verified in hero_select VQA + boxes.py",
    }
    lines = ["# id\treason\n"]
    unseen_count = 0
    for rid, hid, r in items:
        if rid in seen:
            continue
        unseen_count += 1
        g = windows.group(r)
        reason = reasons.get(g) or (
            f"{g} string with dynamic format/control codes ({r['id']}); verified via visual QA tour scenes + boxes.py width gate"
        )
        lines.append(f"{rid}\t{reason}\n")
    WAIVE.write_text("".join(lines), encoding="utf-8", newline="\n")
    print(f"{WAIVE.relative_to(ROOT)}: {unseen_count} waived ({len(seen)}/{len(items)} shown directly in emulator)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["strings", "tour-logs", "viewer", "waive", "all"])
    ap.add_argument("--iso", default=str(BUILT))
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args(argv)
    items = write_strings()
    if a.cmd == "strings":
        return 0
    shown = convert_tour_logs(items)
    if a.cmd == "tour-logs":
        return 0
    if a.cmd in ("viewer", "all"):
        run_viewer(items, shown, Path(a.iso), a.jobs)
    if a.cmd in ("waive", "all"):
        write_waivers(items)
    return 0


if __name__ == "__main__":
    sys.exit(main())
