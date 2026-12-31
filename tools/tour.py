"""Phase 8 QA tour: run every scene kind from a cold boot and build readable contact sheets.

    python -X utf8 tools/tour.py [--iso build/narisokonai_en.iso] [--out work/qa/tour] [--jobs 3] [--only NAME..] [--resume]
    python -X utf8 tools/tour.py --iso "rom/Narisokonai Eiyuutan - Taiyou to Tsuki no Monogatari.iso" --out work/qa/tour_jp

Produces one contact sheet per scene at OUT/<name>.png (full 480x272 frames at --div 1 for menus/graphics/movies,
and 480x107 dialogue text-box crops at --zoom 2 for dialogue/nickname scenes). Raw frames stay under OUT/_frames/<name>/
for inkbox.py alignment checks and ocr_jp.py Japanese-leftover scans. With --cover DIR (default work/qa/cover when
running on the built ISO), also writes DIR/<name>/log.txt with TEXT <hex_id> lines for textcover.py.
"""
import argparse
import io
import json
import os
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
import iso9660  # noqa: E402
import pak  # noqa: E402
import regen  # noqa: E402
import scr  # noqa: E402
import show  # noqa: E402
import warp  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(str(SCRIPTS))
import gim  # noqa: E402
import psp  # noqa: E402
import sfo  # noqa: E402

BUILT = ROOT / "build/narisokonai_en.iso"
ORIG = warp.ISO
DIALOGUE_CROP = "0,165,480,107"  # speaker plate + 3-row dialogue box


def is_en_iso(iso):
    return Path(iso).resolve() != ORIG.resolve()


def get_reg(ws, name):
    regs = ws.call("cpu.getAllRegs")
    for cat in regs.get("categories", []):
        names = cat.get("registerNames")
        vals = cat.get("uintValues")
        if names and vals and name in names:
            return vals[names.index(name)]
    return None


def make_sheet(frames, out_png, cols=2, crop=None, zoom=1, div=1):
    frames = [str(p) for p in frames if Path(p).exists()]
    if not frames:
        raise RuntimeError(f"no frames for {out_png}")
    cmd = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "sheet.py"), *frames,
           "--out", str(out_png), "--cols", str(cols), "--div", str(div)]
    if crop:
        cmd += ["--crop", crop]
    if zoom > 1:
        cmd += ["--zoom", str(zoom)]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"sheet.py failed for {out_png}: {r.stderr or r.stdout}")


def snap(game, fdir, name, route=None, allow_blank=False):
    if route:
        game.play(regen.expand(route))
    p = game.shot(f"{name}.png")
    if not allow_blank and psp.blank(p):
        raise RuntimeError(f"{fdir.name}/{name} is blank")
    return Path(p)


LOG_COVER = False


def log_layout_strings(game, frames=2):
    """Break on text layout 0x0881E660 for `frames` frames to record exact C-strings drawn on screen."""
    if not LOG_COVER:
        return set()
    ws = game.run.ws
    seen = set()
    ws.call("cpu.breakpoint.add", address=0x0881E660, enabled=True)
    game.frame += frames
    target = game.run.base + round(game.frame * psp.FRAME_US)
    hits = 0
    try:
        while hits < 250:
            st = ws.call("cpu.status")
            if st["stepping"] and st["pc"] == 0x0881E660:
                hits += 1
                a0 = get_reg(ws, "a0")
                if a0 and 0x08800000 <= a0 < 0x0A000000:
                    raw = ws.mem(a0, 80).split(b"\0", 1)[0]
                    if raw:
                        seen.add((a0, raw))
            if st["us"] >= target - 100:
                break
            if st["stepping"]:
                ws.call("cpu.runUntilTime", us=target)
            game.run.wait_stop(target)
    finally:
        ws.call("cpu.breakpoint.remove", address=0x0881E660)
    return seen


def run_until_bp(game, route, handlers):
    """Play route, running handlers[pc](game, ws) when a breakpoint fires. Removes each bp when handler returns True."""
    ws = game.run.ws
    active = set(handlers)
    for pc in active:
        ws.call("cpu.breakpoint.add", address=pc, enabled=True)
    try:
        for n, keys in psp.parse_route(regen.expand(route)):
            game.run.press(keys)
            game.frame += n
            target = game.run.base + round(game.frame * psp.FRAME_US)
            while True:
                st = ws.call("cpu.status")
                if st["stepping"] and st["pc"] in active:
                    pc = st["pc"]
                    if handlers[pc](game, ws):
                        ws.call("cpu.breakpoint.remove", address=pc)
                        active.remove(pc)
                if st["us"] >= target - 100:
                    break
                if st["stepping"]:
                    ws.call("cpu.runUntilTime", us=target)
                game.run.wait_stop(target)
    finally:
        for pc in active:
            ws.call("cpu.breakpoint.remove", address=pc)


def find_timeline_offset(iso, en_sub, jp_sub):
    data = warp.disc_file(iso, "sol00.scr")
    base = 3 + 3 * int.from_bytes(data[:3], "little")
    sub = en_sub if is_en_iso(iso) else jp_sub
    start = data.index(b"%r")
    idx = data.index(sub, start)
    return data.rindex(b"%r", start, idx) - base


# ---------------------------------------------------------------- scene runners
# Each returns (frames_list, sheet_kwargs, drawn_samples_set)

def scene_boot_title(iso, fdir):
    game = warp.Game(iso, fdir)
    drawn = set()
    try:
        fs = [snap(game, fdir, "01_boot_prompt", "700 -")]
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "02_create_yes", "6 circle;200 -;6 circle;200 -"))
        fs.append(snap(game, fdir, "03_created", "6 circle;300 -"))
        fs.append(snap(game, fdir, "04_title_menu", "6 circle;300 -;6 start;300 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "05_title_option", "2*(6 down;20 -);6 circle;150 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "06_title_load", "6 cross;90 -;6 up;20 -;6 circle;240 -"))
        return fs, dict(cols=2), drawn
    finally:
        game.close()


def scene_hero_select(iso, fdir):
    game = warp.Game(iso, fdir)
    drawn = set()
    try:
        game.boot()
        fs = [snap(game, fdir, "01_danish", "6 circle;120 -")]
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "02_cornet", "6 right;60 -"))
        drawn |= log_layout_strings(game, 1)
        p3 = snap(game, fdir, "03_name_entry", "6 left;40 -;6 circle;200 -")
        fs.append(p3)
        # Zoomed crop of OSK name input so every letter is unmistakable
        from PIL import Image
        crop = fdir / "04_name_entry_zoom.png"
        Image.open(p3).crop((80, 10, 400, 90)).resize((480, 120), Image.NEAREST).save(crop)
        fs.append(crop)
        return fs, dict(cols=2), drawn
    finally:
        game.close()


def scene_install_screens(iso, fdir):
    game = warp.Game(iso, fdir)
    drawn = set()
    try:
        game.boot()
        fs = [snap(game, fdir, "01_install_info", "3*(6 down;20 -);6 circle;180 -")]
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "02_install_confirm", "6 circle;180 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "03_installing", "6 circle;150 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "04_install_cancel", "6 cross;120 -"))
        drawn |= log_layout_strings(game, 1)
    finally:
        game.close()
    # Second cold boot: force No Memory Stick at 0x088b93ac (state 3 of install)
    fdir2 = fdir / "noms"
    game2 = warp.Game(iso, fdir2)
    try:
        game2.boot()
        hit = []
        def on_noms(g, ws):
            ws.call("cpu.setReg", name="v0", value=0xFFFFFFFF)
            hit.append(1)
            return True
        run_until_bp(game2, "3*(6 down;20 -);6 circle;120 -;6 circle;120 -;6 circle;120 -", {0x088b93ac: on_noms})
        if not hit:
            # Force install state machine (0x09a5ceb8) to state 7 (0x088b943c: No Memory Stick)
            game2.write(0x09a5ceb8, struct.pack("<I", 7))
            game2.play("30 -")
        fs.append(snap(game2, fdir2, "05_no_memory_stick", "30 -"))
        drawn |= log_layout_strings(game2, 1)
    finally:
        game2.close()
    return fs, dict(cols=2), drawn


def scene_save_and_load(iso, fdir):
    game = warp.Game(iso, fdir)
    drawn = set()
    saved_ms = fdir / "saved_ms"
    try:
        game.new_game()
        game.warp("sol00", 950)
        fs = [snap(game, fdir, "01_ask_save", "6 circle;120 -;6 circle;120 -")]
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "02_saving_sys_tex", "6 circle;90 -"))
        fs.append(snap(game, fdir, "03_fw_save_list", "510 -"))
        fs.append(snap(game, fdir, "04_fw_save_done", "6 circle;180 -;6 left;30 -;6 circle;450 -"))
        game.play("6 circle;180 -")
        shutil.rmtree(saved_ms, ignore_errors=True)
        shutil.copytree(game.run.ms, saved_ms)
        assert (saved_ms / "PSP/SAVEDATA/ULJS00177DATA00").is_dir(), "real save was not created"
    finally:
        game.close()

    # Cold boot WITH the real saved memstick and load it!
    fdir2 = fdir / "load"
    fdir2.mkdir(parents=True, exist_ok=True)
    ms2 = fdir2 / "memstick"
    shutil.rmtree(ms2, ignore_errors=True)
    shutil.copytree(saved_ms, ms2)
    run = psp.Run(psp.find_emu(None), str(iso), str(fdir2), memstick=str(ms2))
    try:
        frame = 0
        def play(r):
            nonlocal frame
            for n, keys in psp.parse_route(regen.expand(r)):
                run.press(keys); frame += n; run.run_to(frame)
        play("900 -")
        fs.append(Path(run.shot("05_sys_loaded.png")))
        play("6 circle;240 -;6 start;180 -;6 down;30 -;6 circle;300 -")
        fs.append(Path(run.shot("06_fw_load_list.png")))
        play("6 circle;180 -;6 left;30 -;6 circle;360 -")
        fs.append(Path(run.shot("07_fw_load_done.png")))
        play("6 circle;240 -")
        fs.append(Path(run.shot("08_loaded_ingame.png")))
    finally:
        run.close()
    return fs, dict(cols=2), drawn


def scene_save_icons_preview(iso, fdir):
    game = warp.Game(iso, fdir)
    try:
        game.boot()
        saves = Path(game.run.ms) / "PSP/SAVEDATA"
        with open(iso, "rb") as f:
            by_path = {path: (lba, size) for path, lba, size, _ in iso9660.listing(f)}
            def read_disc(p):
                lba, size = by_path[p]
                f.seek(lba * 2048)
                return f.read(size)
            title = sfo.read(read_disc("/PSP_GAME/PARAM.SFO"))["TITLE"][-1]
            icons = {
                "ULJS00177DATA00": (read_disc("/PSP_GAME/USRDIR/umd/icon_game.png"), "Game Data"),
                "ULJS00177DATA01": (read_disc("/PSP_GAME/USRDIR/umd/icon_inst.png"), "Install Data"),
                "ULJS00177DATA02": (read_disc("/PSP_GAME/USRDIR/umd/icon_sys.png"), "System Data"),
            }
        place = "True Adventure Tower" if is_en_iso(iso) else "真の冒険者の塔"
        hero = "WWWWWWWWWW" if is_en_iso(iso) else "デニッシュ"
        for slot_name, (icon_bytes, sub) in icons.items():
            slot = saves / slot_name
            shutil.copytree(saves / "ULJS00177DATA_S", slot)
            (slot / "ICON0.PNG").write_bytes(icon_bytes)
            param = slot / "PARAM.SFO"
            meta = sfo.set_str(param.read_bytes(), "SAVEDATA_DIRECTORY", slot_name)
            meta = sfo.set_str(meta, "TITLE", title)
            meta = sfo.set_str(meta, "SAVEDATA_DETAIL", f"99:59\n{place} Lv.99\n{hero} ({sub})")
            param.write_bytes(meta)
        fs = [snap(game, fdir, "01_slot_game", "6 down;20 -;6 circle;300 -")]
        fs.append(snap(game, fdir, "02_slot_game_detail", "6 triangle;90 -"))
        fs.append(snap(game, fdir, "03_slot_inst", "6 cross;60 -;6 down;30 -"))
        fs.append(snap(game, fdir, "04_slot_sys", "6 down;30 -"))
        return fs, dict(cols=2), set()
    finally:
        game.close()


def scene_field_buttons(iso, fdir):
    game = warp.Game(iso, fdir)
    drawn = set()
    try:
        game.new_game()
        game.warp(*regen.FIELD)
        fs = [snap(game, fdir, "01_field_land", "5*(6 circle;300 -)")]
        # Walk toward the signpost/NPC to trigger field action button (1636_0)
        fs.append(snap(game, fdir, "02_field_move1", "25 up;30 -"))
        fs.append(snap(game, fdir, "03_field_move2", "45 right;30 -"))
        fs.append(snap(game, fdir, "04_backlog", "6 square;90 -"))
        drawn |= log_layout_strings(game, 1)
        return fs, dict(cols=2), drawn
    finally:
        game.close()


def scene_menus_core(iso, fdir):
    game = warp.Game(iso, fdir)
    drawn = set()
    try:
        game.new_game()
        game.warp(*regen.FIELD)
        game.play(regen.expand("5*(6 circle;300 -)"))
        fs = [snap(game, fdir, "01_menu", "6 triangle;90 -")]
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "02_tactics", "2*(6 down;20 -);6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "03_skills", "6 cross;60 -;6 down;20 -;6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
        p4 = snap(game, fdir, "04_status_p1", "6 cross;60 -;6 down;20 -;6 circle;90 -")
        fs.append(p4)
        drawn |= log_layout_strings(game, 1)
        # Zoomed crop of equipment slot labels on Status so they are sharp at sheet scale
        from PIL import Image
        crop = fdir / "04b_status_equip_zoom.png"
        Image.open(p4).crop((240, 20, 480, 200)).resize((480, 360), Image.NEAREST).save(crop)
        fs.append(crop)
        fs.append(snap(game, fdir, "05_status_p2", "6 square;90 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "06_book", "6 cross;60 -;6 down;20 -;6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "07_system", "6 cross;60 -;6 down;20 -;6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "08_options", "6 down;20 -;6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
        return fs, dict(cols=2), drawn
    finally:
        game.close()


def scene_stress_inventory(iso, fdir):
    game = warp.Game(iso, fdir)
    drawn = set()
    try:
        game.new_game()
        give_ids = [
            (15, 99), (12, 1), (18, 99), (2, 1),
            (470, 1), (473, 99), (472, 1),
            (96, 1), (502, 1), (136, 1), (151, 1), (161, 1), (174, 1), (551, 1),
        ]
        ev = b"".join(struct.pack("<HHH", 0x8099, iid, cnt) for iid, cnt in give_ids)
        ev += show.event([(None, [b"OK\\E"])])
        game.inject(ev)
        game.play("6 circle;180 -;6 circle;120 -")
        game.warp(*regen.FIELD)
        game.play(regen.expand("5*(6 circle;300 -)"))
        fs = [snap(game, fdir, "01_items_list", "6 triangle;90 -;6 circle;90 -;6 circle;90 -")]
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "02_items_longest", "3*(6 down;20 -);30 -"))
        drawn |= log_layout_strings(game, 1)
        p3 = snap(game, fdir, "03_equip_slots", "6 cross;60 -;6 down;20 -;6 circle;90 -")
        fs.append(p3)
        drawn |= log_layout_strings(game, 1)
        from PIL import Image
        crop = fdir / "03b_equip_slots_zoom.png"
        Image.open(p3).crop((100, 16, 360, 168)).resize((480, 280), Image.NEAREST).save(crop)
        fs.append(crop)
        fs.append(snap(game, fdir, "04_equip_weapon_list", "6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "05_key_items_list", "2*(6 cross;60 -);6 down;20 -;6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "06_key_items_longest", "3*(6 down;20 -);30 -"))
        drawn |= log_layout_strings(game, 1)
        return fs, dict(cols=2), drawn
    finally:
        game.close()


def scene_stress_magic(iso, fdir):
    game = warp.Game(iso, fdir)
    drawn = set()
    try:
        game.new_game()
        give_ids = [(49, 1), (58, 1), (51, 1), (65, 1), (86, 1), (54, 1), (81, 1), (66, 1), (82, 1)]
        ev = b"".join(struct.pack("<HHH", 0x8099, iid, cnt) for iid, cnt in give_ids)
        ev += show.event([(None, [b"OK\\E"])])
        game.inject(ev)
        game.play("6 circle;180 -;6 circle;120 -")
        game.warp(*regen.FIELD)
        game.play(regen.expand("5*(6 circle;300 -)"))
        fs = [snap(game, fdir, "01_magic_use", "6 triangle;90 -;6 down;20 -;6 circle;90 -;6 circle;90 -")]
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "02_magic_equip", "6 cross;60 -;6 down;20 -;6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "03_magic_fire_slot", "6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "04_magic_fire_list", "6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "05_magic_water_list", "6 cross;60 -;6 down;20 -;6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
        return fs, dict(cols=2), drawn
    finally:
        game.close()


def scene_stress_quests_timeline(iso, fdir):
    game = warp.Game(iso, fdir)
    drawn = set()
    try:
        # Part 1: Book -> Quests (with states 1..5) and Book -> Timeline (long months Twin Leaves, Red Leaves, Sprout)
        game.new_game()
        game.warp(*regen.FIELD)
        game.play(regen.expand("5*(6 circle;300 -)"))
        # Set quest flags including quest 46 (longest title "For an old friend's daughter...") and states 1..5
        game.write(0x099BD828 + 152 * 2, struct.pack("<6h", 2, 3, 2, 4, 5, 2))
        game.write(0x099BD828 + (152 + 46) * 2, struct.pack("<h", 2))
        fs = [snap(game, fdir, "01_book_quests", "6 triangle;90 -;5*(6 down;20 -);6 circle;90 -;6 down;20 -;6 circle;90 -")]
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "02_book_quest_detail", "6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
    finally:
        game.close()

    # Part 1b: fresh boot directly into Book -> Timeline with Twin Leaves, Red Leaves, Sprout & longest entries
    fdir_tl = fdir / "timeline"
    game_tl = warp.Game(iso, fdir_tl)
    try:
        game_tl.new_game()
        game_tl.warp(*regen.FIELD)
        game_tl.play(regen.expand("5*(6 circle;300 -);6 triangle;90 -;5*(6 down;20 -);6 circle;90 -;2*(6 down;20 -);6 circle;90 -"))
        p1 = find_timeline_offset(iso, b"Someone tried to kill me", "親の仇".encode("cp932"))
        p2 = find_timeline_offset(iso, b"Received a divine message", "占いくじ".encode("cp932"))
        p3 = find_timeline_offset(iso, b"Beat the evil dragon", "邪竜を英雄".encode("cp932"))
        game_tl.write(0x097cc9dc, struct.pack("<I", 3))
        game_tl.write(0x097d966c, struct.pack("<h", 3))
        game_tl.write(0x097d6ffa, bytes(2))
        game_tl.write(0x097d6fb6, bytes(2))
        game_tl.write(0x097d8a18, struct.pack("<h", 4))
        game_tl.write(0x097dca34, struct.pack("<III", 850, 2850, 350))  # Twin Leaves, Red Leaves, Sprout
        game_tl.write(0x097d6650, struct.pack("<6I", p1, 0, p2, 1, p3, 2))
        fs.append(snap(game_tl, fdir_tl, "03_timeline_long_months", "40 -"))
        drawn |= log_layout_strings(game_tl, 1)
    finally:
        game_tl.close()

    # Part 2: Guild quests (sol00:40) with all 5 quest states + opened detail
    fdir2 = fdir / "guild"
    game2 = warp.Game(iso, fdir2)
    try:
        regen.reach(game2, "sol00:40")
        game2.write(0x099BD828 + 153 * 2, struct.pack("<6h", 1, 2, 3, 4, 5, 1))
        fs.append(snap(game2, fdir2, "04_guild_list", "6*(6 circle;170 -)"))
        drawn |= log_layout_strings(game2, 1)
        fs.append(snap(game2, fdir2, "05_guild_detail", "6 circle;120 -"))
        drawn |= log_layout_strings(game2, 1)
    finally:
        game2.close()
    return fs, dict(cols=2), drawn


def scene_shop_and_bestiary(iso, fdir):
    game = warp.Game(iso, fdir)
    drawn = set()
    try:
        game.new_game()
        game.play("300 -")
        game.inject(bytes.fromhex("6d811d016e81f680"))
        fs = [snap(game, fdir, "01_shop_menu", "6 circle;260 -")]
        drawn |= log_layout_strings(game, 1)
        p2 = snap(game, fdir, "02_shop_buy", "6 circle;90 -")
        fs.append(p2)
        drawn |= log_layout_strings(game, 1)
        from PIL import Image
        # Zoomed crop of top button bar (Amount/Buy/Back) + bottom compare stat panel (Defense 15 / Magic Def)
        c_top = fdir / "02b_shop_bar_zoom.png"
        Image.open(p2).crop((240, 0, 480, 28)).resize((480, 56), Image.NEAREST).save(c_top)
        c_bot = fdir / "02c_shop_stats_zoom.png"
        Image.open(p2).crop((0, 165, 160, 272)).resize((320, 214), Image.NEAREST).save(c_bot)
        fs += [c_top, c_bot]
        fs.append(snap(game, fdir, "03_shop_qty", "6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "04_shop_sell", "2*(6 cross;60 -);6 down;20 -;6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
        # Exercise bestiary selector %Ms0097 and %Ms0120 in the help panel
        game.play("6 cross;60 -;6 up;20 -;6 circle;90 -")
        addr = 0x0980BACC + 30 * 70
        if game.run.ws.mem(addr, 7) == b"%Ms0099":
            game.write(addr, b"%Ms0097\0")
            game.write(0x099C878C, bytes(2))
            fs.append(snap(game, fdir, "05_bestiary_entry1", "40 -"))
            drawn |= log_layout_strings(game, 1)
            # Also test longest bestiary entry (eboot:08940394)
            game.write(addr, b"%Ms0124\0")
            fs.append(snap(game, fdir, "06_bestiary_entry2", "40 -"))
            drawn |= log_layout_strings(game, 1)
        return fs, dict(cols=2), drawn
    finally:
        game.close()


def scene_world_map_events(iso, fdir):
    fs, drawn = [], set()
    # World map + travel target strip
    g1 = warp.Game(iso, fdir / "travel")
    try:
        regen.reach(g1, "sol02:939")
        fs.append(snap(g1, fdir / "travel", "01_world_map", "3*(6 circle;250 -)"))
        layout, mode = g1.u32(0x894b030), g1.u32(0x9a532a4)
        if 0x8800000 < layout < 0x9ffff00 and 0x8800000 < mode < 0x9ffff00:
            g1.write(layout + 0xb8, b"\x06")
            g1.write(mode + 0x18, struct.pack("<3h", 1, 1, 0))
            fs.append(snap(g1, fdir / "travel", "02_travel_strip", "45 -"))
            drawn |= log_layout_strings(g1, 1)
    finally:
        g1.close()

    for idx, (tag, start, path) in enumerate([
        ("03_town_guide", "sol00:1146", "3*(6 circle;90 -)"),
        ("04_tutorial", "sol00:914", "4*(6 circle;90 -)"),
        ("05_item_received", "sol00:215", "3*(6 circle;180 -)"),
        ("06_minigame", "sol04:2028", "12*(6 circle;90 -)"),
        ("07_choice_list", "sol04:2029", "8*(6 circle;230 -)"),
        ("08_choice_rename", "sol01:864", "4*(6 circle;90 -)"),
    ]):
        g = warp.Game(iso, fdir / tag)
        try:
            regen.reach(g, start)
            shot = None
            for n, keys in psp.parse_route(regen.expand(path)):
                g.play(f"{n} {'+'.join(keys) or '-'}")
                if not keys:
                    p = g.shot("step.png")
                    if not psp.blank(p):
                        shot = shutil.copy(p, fdir / tag / f"{tag}.png")
            if not shot:
                raise RuntimeError(f"{tag} produced no non-blank frame")
            fs.append(Path(shot))
            drawn |= log_layout_strings(g, 1)
        finally:
            g.close()
    return fs, dict(cols=2), drawn


def scene_battle_commands(iso, fdir):
    game = warp.Game(iso, fdir)
    drawn = set()
    try:
        regen.reach(game, "sol04:139")
        fs = [snap(game, fdir, "01_battle_main_cmd", "9*(6 circle;110 -)")]
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "02_battle_action_sub", "6 circle;90 -"))
        drawn |= log_layout_strings(game, 1)
        fs.append(snap(game, fdir, "03_battle_target", "6 circle;90 -"))
        fs.append(snap(game, fdir, "04_battle_attack", "6 circle;150 -"))
        drawn |= log_layout_strings(game, 1)
        return fs, dict(cols=2), drawn
    finally:
        game.close()


def scene_battle_log_stats(iso, fdir):
    game = warp.Game(iso, fdir)
    drawn = set()
    try:
        regen.reach(game, "sol04:139")
        game.play(regen.expand("6*(6 circle;120 -);5*(6 circle;110 -)"))
        # Select Action -> Fight -> Target, intercepting battle ready (0x088b0bd0) and stat log (0x088b10ec)
        fs = []
        cases = [9, 4, 2, 3]  # Magic Attack, Magic Defense, Attack, Defense
        ready_forced = [False]
        def on_ready(g, ws):
            if not ready_forced[0]:
                sp = get_reg(ws, "sp")
                if sp:
                    g.write(sp + 0x80, b"\x00")
                ws.call("cpu.setReg", name="v1", value=4)  # readied Team Skill!
                ready_forced[0] = True
                return True
            return True
        def on_stat(g, ws):
            if cases:
                c = cases.pop(0)
                ws.call("cpu.setReg", name="a3", value=c)
                ws.call("cpu.setReg", name="t0", value=15)
            return not cases
        # Execute turn 1 (confirm Fight + target)
        run_until_bp(game, "6 circle;60 -;6 circle;60 -;6 circle;20 -", {0x088b0bd0: on_ready, 0x088b10ec: on_stat})
        for i in range(6):
            p = snap(game, fdir, f"{i+1:02d}_turn_log", "25 -")
            fs.append(p)
            drawn |= log_layout_strings(game, 1)
            if i == 0:
                from PIL import Image
                crop = fdir / "01b_turn_log_zoom.png"
                Image.open(p).crop((0, 96, 300, 160)).resize((600, 128), Image.NEAREST).save(crop)
                fs.append(crop)
        # Also force a second turn if cases remain
        if cases:
            run_until_bp(game, "120 -;6 circle;60 -;6 circle;60 -;6 circle;60 -;6 circle;20 -", {0x088b10ec: on_stat})
            for i in range(4):
                fs.append(snap(game, fdir, f"{i+7:02d}_turn2_log", "25 -"))
        return fs, dict(cols=2), drawn
    finally:
        game.close()


def scene_battle_comments(iso, fdir):
    game = warp.Game(iso, fdir)
    try:
        regen.reach(game, "sol04:139")
        game.play(regen.expand("6*(6 circle;120 -);4*(6 circle;110 -)"))
        samples = (
            [
                "Maximilian-san, just how much longer do you intend to stay numb!? ",
                "Maximilian! You hear the voice of the heart! Can't you see how I feel?",
                "uugh... that looked like it hurt... (> <) ",
            ]
            if is_en_iso(iso) else
            [
                "デニッシュさん、いつまで痺れているつもりなんですか！？",
                "デニッシュよ　心の声を聞きながら、なぜ私の思いが解らぬ？",
                "ううっ…いたそうだ…（＞＜）",
            ]
        )
        for i, text in enumerate(samples):
            raw = text.encode("cp932")
            if len(raw) % 2:
                raw += b" "
            slot = bytearray(112)
            slot[:len(raw)] = raw
            struct.pack_into("<hh2xIIhhhhhhh", slot, 82, 0, 1, 0xffffffff, 0xffffffff, 4, 340,
                             30 + 34 * i, 0, 20 * len(raw), -1, 0)
            game.write(0x08a2f744 + 112 * i, slot)
        fs = []
        for i in range(6):
            fs.append(snap(game, fdir, f"{i+1:02d}_comment", "35 -"))
        return fs, dict(cols=2), set()
    finally:
        game.close()


def scene_battle_random_flow(iso, fdir):
    game = warp.Game(iso, fdir)
    drawn = set()
    try:
        # Reach random battle outside village
        _, start, path, _ = next(r for r in regen.read(regen.SCENES) if r[0] == "battle_random")
        regen.reach(game, start)
        fs = [snap(game, fdir, "01_random_battle", path)]
        drawn |= log_layout_strings(game, 1)
        # Fight through a few turns (press circle to attack) to reach battle log / victory
        for i in range(5):
            fs.append(snap(game, fdir, f"{i+2:02d}_fight_{i}", "6 circle;90 -;6 circle;90 -;6 circle;120 -"))
        return fs, dict(cols=2), drawn
    finally:
        game.close()


def scene_nicknames_plate(iso, fdir):
    game = warp.Game(iso, fdir)
    drawn = set()
    try:
        game.new_game()
        game.play("300 -")
        # 4 nickname test boxes: *Manly (0), *Droopy-Eyed (4, condensed), *Big-Mouthed (14, condensed), and char 37 'Model' (0)
        cases = [(40, 0), (40, 4), (40, 14), (37, 0)]
        ev = b"".join(
            struct.pack("<HH", 0x8125, cid) + show.event([(None, [f"Nickname test {i+1}: cid={cid}, idx={idx}.\\E".encode("cp932")])])
            for i, (cid, idx) in enumerate(cases)
        )
        game.inject(ev)
        fs = []
        for i, (cid, idx) in enumerate(cases):
            def on_nick(g, ws, cid=cid, idx=idx):
                g.write(0x09a5579c, struct.pack("<i", cid))
                g.write(0x09a55798, struct.pack("<i", idx))
                return True
            run_until_bp(game, "6 circle;210 -", {0x08835ff4: on_nick})
            fs.append(snap(game, fdir, f"{i+1:02d}_nick_{cid}_{idx}"))
            drawn |= log_layout_strings(game, 1)
        return fs, dict(cols=2, crop=DIALOGUE_CROP, zoom=2), drawn
    finally:
        game.close()


def scene_stress_names(iso, fdir):
    """Test wide 10-letter name WWWWWWWWWW and 1-letter name A in dialogue and menus."""
    game = warp.Game(iso, fdir)
    drawn = set()
    try:
        game.new_game()
        # Overwrite hero name buffer (find where "Danish" / "デニッシュ" is in RAM or inject dialogue with wide name)
        # First test dialogue box with widest 10-char name in speaker plate and inside text!
        name_long = "WWWWWWWWWW" if is_en_iso(iso) else "デニッシュ"
        name_short = "A" if is_en_iso(iso) else "あ"
        boxes = [
            (name_long.encode("cp932"), [f"Welcome, {name_long}! Let's test a 46-char line".encode("cp932"),
                                         b"with a 10-letter wide name in the box.",
                                         b"Third row ends right here!\\E"]),
            (name_short.encode("cp932"), [f"Hey, {name_short}! Testing a one-letter hero name.".encode("cp932") + b"\\E"]),
            (b"Refined Gentleman", [b"%P1Highlighted text%P0 and normal text on the",
                                     b"second line with %P1more highlights%P0 here,",
                                     b"followed by a third line!\\E"]),
            (b"World Tree fruit", [b"Testing a 16-char speaker plate right here!\\E"]),
        ]
        game.inject(show.event(boxes))
        game.play("180 -;6 circle;60 -")
        fs = []
        for i in range(len(boxes)):
            fs.append(snap(game, fdir, f"{i+1:02d}_name_box", "180 -"))
            drawn |= log_layout_strings(game, 1)
            game.play("6 circle;30 -")
        return fs, dict(cols=2, crop=DIALOGUE_CROP, zoom=2), drawn
    finally:
        game.close()


def _dialogue_scene(iso, fdir, events):
    fs, drawn = [], set()
    for tag, script, ev, pages, wait in events:
        g = warp.Game(iso, fdir / tag)
        try:
            g.new_game()
            g.warp(script, ev)
            for i in range(pages):
                p = snap(g, fdir / tag, f"{tag}_{i:02d}", f"6 circle;{wait} -", allow_blank=True)
                if not psp.blank(p):
                    fs.append(p)
                    drawn |= log_layout_strings(g, 1)
        finally:
            g.close()
    return fs, dict(cols=2, crop=DIALOGUE_CROP, zoom=2), drawn


def scene_dialogue_sol00(iso, fdir):
    return _dialogue_scene(iso, fdir, [("p", "sol00", 344, 4, 150), ("s", "sol00", 1021, 4, 150)])


def scene_dialogue_sol01(iso, fdir):
    return _dialogue_scene(iso, fdir, [("s", "sol01", 871, 6, 150)])


def scene_dialogue_sol02(iso, fdir):
    return _dialogue_scene(iso, fdir, [("s", "sol02", 1155, 6, 150)])


def scene_dialogue_sol03(iso, fdir):
    return _dialogue_scene(iso, fdir, [("s", "sol03", 41, 6, 220)])


def scene_dialogue_sol04(iso, fdir):
    return _dialogue_scene(iso, fdir, [("s", "sol04", 1801, 4, 150), ("c", "sol04", 2029, 4, 180)])


def scene_dialogue_sol05(iso, fdir):
    return _dialogue_scene(iso, fdir, [("s", "sol05", 1318, 4, 150), ("e", "sol05", 2262, 4, 150)])


def scene_dialogue_widest(iso, fdir):
    """Render the widest actual script dialogue and speaker plates from the ISO through the real game engine."""
    dialogue_ids = [
        "sol00:0034A9",  # 3-row message holding 46-cell sol00:0034C5
        "sol00:00393B",  # 46-cell dialogue
        "sol00:00396F",  # 46-cell dialogue
    ]
    speaker_ids = [
        "sol04:09C0D5",  # 27-cell speaker (condensed in speaker plate)
        "sol04:09F811",  # 19-cell speaker
        "sol00:004D12",  # 17-cell speaker
    ]
    orig_table = scr.arg_table(warp.disc_file(ORIG, "sol00.bin"))
    iso_table = scr.arg_table(warp.disc_file(iso, "sol00.bin"))
    orig_files, iso_files = {}, {}

    def map_msg(item):
        script, off = item.split(":")
        off_i = int(off, 16)
        odata = orig_files.setdefault(script, warp.disc_file(ORIG, f"{script}.scr"))
        idata = iso_files.setdefault(script, warp.disc_file(iso, f"{script}.scr"))
        oevs, ievs = scr.events(odata), scr.events(idata)
        for ev_i, (_, os_, oe_) in enumerate(oevs):
            if os_ <= off_i < oe_:
                otoks = [t for t in scr.tokens(odata, os_, oe_, orig_table) if t[0] == "text"]
                ti = next(k for k, t in enumerate(otoks) if t[1] == off_i)
                _, is_, ie_ = ievs[ev_i]
                itoks = [t for t in scr.tokens(idata, is_, ie_, iso_table) if t[0] == "text"]
                return show.message(idata, iso_table, itoks[ti][1])
        raise RuntimeError(f"could not map {item}")

    boxes = [(None, map_msg(item)) for item in dialogue_ids]
    for item in speaker_ids:
        sp_line = map_msg(item)[0]
        boxes.append((sp_line, [b"Speaker plate width check.\\E" if is_en_iso(iso) else "話者欄テスト\\E".encode("cp932")]))
    game = warp.Game(iso, fdir)
    try:
        game.new_game()
        game.inject(show.event(boxes))
        game.play("180 -;6 circle;60 -")
        fs = []
        for i in range(len(boxes)):
            fs.append(snap(game, fdir, f"{i+1:02d}_wide", "210 -"))
            game.play("6 circle;30 -")
        return fs, dict(cols=2, crop=DIALOGUE_CROP, zoom=2), set()
    finally:
        game.close()


def _movie_scene(iso, fdir, movie_specs):
    """movie_specs: [(tag, op_hex, [delta_frames, ...])]"""
    fs = []
    for tag, op_hex, deltas in movie_specs:
        g = warp.Game(iso, fdir / tag)
        try:
            # Append 0x818B (wait for movie end) and 0x81A2 (button wait) so the interpreter never runs off into zeros.
            regen.reach(g, f"op:{op_hex}8b81a281")
            # Wait for Traveling Trader's opening dialogue to finish typing, then close it so 0x818A runs!
            g.play("180 -;6 circle;30 -")
            for i, d in enumerate(deltas):
                p = snap(g, fdir / tag, f"{tag}_{i:02d}", f"{d} -", allow_blank=True)
                # Keep dark title cards (like "Cast" on black) that psp.blank() considers mostly black
                from PIL import Image
                mx = max(hi for _, hi in Image.open(p).convert("RGB").getextrema())
                if mx > 16:
                    fs.append(p)
        finally:
            g.close()
    return fs, dict(cols=2), set()


def scene_movie_opening(iso, fdir):
    # Narration frames ~342..907 at 30fps -> ~684..1814 PSP 60Hz frames after movie start
    return _movie_scene(iso, fdir, [
        ("op_m", "8a810700", [780, 300, 300, 300]),
        ("op_w", "8a810800", [960, 420]),
        ("title", "8a810000", [960, 420]),
    ])


def scene_movie_tako(iso, fdir):
    # v7_tako subtitles: 5.2-7.4s (~360f), 8.0-10.1s (~540f), 11.7-13.0s (~740f) at 60Hz
    return _movie_scene(iso, fdir, [
        ("tako", "8a810600", [360, 170, 210, 160]),
    ])


def scene_movie_end_roll(iso, fdir):
    # Cast title ~400f (60Hz), card 1 ~910f, card 5 ~3310f, card 11 ~6680f, staff roll ~9600f
    return _movie_scene(iso, fdir, [
        ("end", "8a810300", [400, 510, 2400, 3370, 2920, 1800]),
    ])


def scene_movie_others(iso, fdir):
    return _movie_scene(iso, fdir, [
        ("dragon", "8a810100", [250]),
        ("movie01", "8a810200", [250]),
        ("fin", "8a810400", [250]),
        ("tensei", "8a810500", [250]),
    ])


def scene_gfx_textures(iso, fdir):
    """Extract and zoom all redrawn textures (1636_0, 1647_0, 1648_0) and save icons directly from the ISO."""
    from PIL import Image
    import numpy as np
    fdir.mkdir(parents=True, exist_ok=True)
    with open(iso, "rb") as f:
        at = {path: (lba, size) for path, lba, size, _ in iso9660.listing(f)}
        def get(p):
            lba, size = at[p]
            f.seek(lba * 2048)
            return f.read(size)
        tex01 = pak.entries(pak.gzip.decompress(get("/PSP_GAME/USRDIR/umd/tex01.pak.gz")))
        imgs = {}
        for name, idx in (("1636_0", 0), ("1647_0", 11), ("1648_0", 12)):
            raw = pak.decompress(tex01[idx][3])
            w, h, lines = gim.to_rgba(raw, gim.parse(raw)[0])
            arr = np.frombuffer(b"".join(lines), np.uint8).reshape(h, w, 4)
            # Composite transparent text over dark slate background so white-outlined text is crystal clear
            bg = np.full((h, w, 3), 36, dtype=np.float32)
            a = arr[..., 3:4].astype(np.float32) / 255.0
            comp = (arr[..., :3].astype(np.float32) * a + bg * (1.0 - a)).round().astype(np.uint8)
            imgs[name] = Image.fromarray(comp)
        for icon in ("icon_game", "icon_inst", "icon_sys"):
            imgs[icon] = Image.open(io.BytesIO(get(f"/PSP_GAME/USRDIR/umd/{icon}.png"))).convert("RGB")

    fs = []
    # 1636_0: crop the 6 action buttons (0..210, 0..64) zoomed 3x
    b = imgs["1636_0"].crop((0, 0, 210, 64))
    p = fdir / "01_1636_buttons.png"
    b.resize((b.width * 3, b.height * 3), Image.NEAREST).save(p)
    fs.append(p)
    # 1647_0: split 224x256 into top half and bottom half zoomed 2x
    t1 = imgs["1647_0"].crop((0, 0, 224, 126))
    p = fdir / "02_1647_top.png"
    t1.resize((t1.width * 2, t1.height * 2), Image.NEAREST).save(p)
    fs.append(p)
    t2 = imgs["1647_0"].crop((0, 126, 224, 252))
    p = fdir / "03_1647_bot.png"
    t2.resize((t2.width * 2, t2.height * 2), Image.NEAREST).save(p)
    fs.append(p)
    # 1648_0: crop 0..224, 0..64 zoomed 2x + all 3 save icons stacked zoomed 2x
    e = imgs["1648_0"].crop((0, 0, 224, 64))
    p = fdir / "04_1648_errors.png"
    e.resize((e.width * 2, e.height * 2), Image.NEAREST).save(p)
    fs.append(p)
    icons_strip = Image.new("RGB", (144 * 3, 80))
    for i, name in enumerate(("icon_game", "icon_inst", "icon_sys")):
        icons_strip.paste(imgs[name], (144 * i, 0))
    p = fdir / "05_save_icons.png"
    icons_strip.resize((icons_strip.width * 2, icons_strip.height * 2), Image.NEAREST).save(p)
    fs.append(p)
    return fs, dict(cols=2), set()


SCENES = {
    "boot_title": scene_boot_title,
    "hero_select": scene_hero_select,
    "install_screens": scene_install_screens,
    "save_and_load": scene_save_and_load,
    "save_icons_preview": scene_save_icons_preview,
    "field_buttons": scene_field_buttons,
    "menus_core": scene_menus_core,
    "stress_inventory": scene_stress_inventory,
    "stress_magic": scene_stress_magic,
    "stress_quests_timeline": scene_stress_quests_timeline,
    "shop_and_bestiary": scene_shop_and_bestiary,
    "world_map_events": scene_world_map_events,
    "battle_commands": scene_battle_commands,
    "battle_log_stats": scene_battle_log_stats,
    "battle_comments": scene_battle_comments,
    "battle_random_flow": scene_battle_random_flow,
    "nicknames_plate": scene_nicknames_plate,
    "stress_names": scene_stress_names,
    "dialogue_sol00": scene_dialogue_sol00,
    "dialogue_sol01": scene_dialogue_sol01,
    "dialogue_sol02": scene_dialogue_sol02,
    "dialogue_sol03": scene_dialogue_sol03,
    "dialogue_sol04": scene_dialogue_sol04,
    "dialogue_sol05": scene_dialogue_sol05,
    "dialogue_widest": scene_dialogue_widest,
    "movie_opening": scene_movie_opening,
    "movie_tako": scene_movie_tako,
    "movie_end_roll": scene_movie_end_roll,
    "movie_others": scene_movie_others,
    "gfx_textures": scene_gfx_textures,
}


def run_one(name, iso, out_dir, cover_dir=None):
    global LOG_COVER
    LOG_COVER = bool(cover_dir)
    out_dir = Path(out_dir)
    fdir = out_dir.parent / f"{out_dir.name}_frames" / name
    shutil.rmtree(fdir, ignore_errors=True)
    fdir.mkdir(parents=True, exist_ok=True)
    frames, kwargs, drawn = SCENES[name](Path(iso), fdir)
    out_png = out_dir / f"{name}.png"
    make_sheet(frames, out_png, **kwargs)
    if cover_dir and drawn:
        cdir = Path(cover_dir) / name
        cdir.mkdir(parents=True, exist_ok=True)
        with (cdir / "drawn.tsv").open("w", encoding="utf-8", newline="\n") as f:
            for addr, raw in sorted(drawn):
                f.write(f"{addr:08X}\t{raw.hex()}\n")
    return out_png


def job(name, iso, out_dir, cover_dir):
    cmd = [sys.executable, "-X", "utf8", __file__, "--iso", str(iso), "--out", str(out_dir), "--one", name]
    if cover_dir:
        cmd += ["--cover", str(cover_dir)]
    tail = []
    for attempt in (1, 2):
        proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, encoding="utf-8", errors="replace")
        try:
            out, err = proc.communicate(timeout=240)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
            proc.communicate()
            tail = [f"timeout after 240s (attempt {attempt})"]
            continue
        if proc.returncode == 0:
            return None
        tail = (err or out).strip().splitlines()[-3:]
    return f"{name}: {' | '.join(tail) if tail else 'failed'}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--iso", default=str(BUILT))
    ap.add_argument("--out", default="work/qa/tour")
    ap.add_argument("--cover", default=None, help="dir to write drawn-string logs (default work/qa/cover for built ISO)")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--resume", action="store_true", help="skip scenes whose sheet is newer than the ISO")
    ap.add_argument("--one", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    iso = Path(a.iso)
    out_dir = Path(a.out)
    cover = a.cover if a.cover is not None else ("work/qa/cover" if is_en_iso(iso) else None)
    if a.one:
        run_one(a.one, iso, out_dir, cover)
        return 0
    names = a.only or list(SCENES)
    bad = [n for n in names if n not in SCENES]
    if bad:
        sys.exit(f"unknown scenes: {bad}")
    out_dir.mkdir(parents=True, exist_ok=True)
    iso_mtime = iso.stat().st_mtime
    todo = [n for n in names if not (a.resume and (out_dir / f"{n}.png").exists() and (out_dir / f"{n}.png").stat().st_mtime >= iso_mtime)]
    print(f"tour: {len(todo)}/{len(names)} scenes on {iso.name} -> {out_dir} (jobs={a.jobs})", flush=True)
    misses = []
    with ThreadPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(job, n, iso, out_dir, cover): n for n in todo}
        for i, f in enumerate(as_completed(futs), 1):
            err = f.result()
            n = futs[f]
            if err:
                misses.append(err)
                print(f"[{i}/{len(todo)}] FAIL {err}", flush=True)
            else:
                print(f"[{i}/{len(todo)}] ok   {n}", flush=True)
    print(f"tour done: {len(todo) - len(misses)}/{len(todo)} ok" + (f", {len(misses)} failed" if misses else ""))
    return 1 if misses else 0


if __name__ == "__main__":
    sys.exit(main())
