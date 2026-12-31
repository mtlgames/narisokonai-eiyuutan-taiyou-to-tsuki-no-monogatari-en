"""Turn-by-turn PSP playtest controller without savestates (PPSSPP FontLib rejects game.state.load here).

    python -X utf8 tools/playtest.py SESSION --start boot|opening|field|SCRIPT:EVENT [--iso ISO] [--wait 60]
    python -X utf8 tools/playtest.py SESSION circle down "right*40" [--gap 20] [--wait 60] [--every 60]
    python -X utf8 tools/playtest.py SESSION --wait 180
    python -X utf8 tools/playtest.py SESSION --back N
    python -X utf8 tools/playtest.py SESSION --stop
    python -X utf8 tools/playtest.py SESSION --route [N]
    python -X utf8 tools/playtest.py SESSION --export REPORT.md [--bugs docs/bugs.md] [--to DIR]

Keeps one headless PPSSPP process per session behind a localhost TCP server (auto-exits after 300 s idle or on
--stop), so each turn runs in under a second with zero savestates. Every step is logged in SESSION/log.tsv, so
--back replays from --start cleanly and --route replays the session on the original ISO.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/debug"))

from skill import SCRIPTS  # noqa: E402

sys.path.append(str(SCRIPTS))
import psp  # noqa: E402
import sheet  # noqa: E402

DEFAULT_ISO = ROOT / "build/narisokonai_en.iso"
IDLE_SECONDS = 300


def parse_press(tok):
    m = re.fullmatch(r"([a-z0-9_+|-]+)(?:\*(\d+))?", tok.lower())
    if not m:
        raise ValueError(f"bad press token: {tok!r}")
    return m.group(1), int(m.group(2) or 6)


def to_route(presses, gap, wait):
    parts = []
    for i, tok in enumerate(presses):
        btn, hold = parse_press(tok)
        parts.append(f"{hold} {btn}")
        if i + 1 < len(presses) and gap > 0:
            parts.append(f"{gap} -")
    if wait > 0:
        parts.append(f"{wait} -")
    return ";".join(parts) if parts else "1 -"


def upscale_png(src, dst):
    w, h, _, rows = sheet.rgb(sheet.read_png(str(src)))
    if w <= 480:
        out_rows = []
        for r in rows:
            doubled = bytearray(w * 6)
            for x in range(w):
                px = r[x * 3:x * 3 + 3]
                doubled[x * 6:x * 6 + 3] = px
                doubled[x * 6 + 3:x * 6 + 6] = px
            b = bytes(doubled)
            out_rows.append(b)
            out_rows.append(b)
        sheet.write_png(str(dst), w * 2, h * 2, out_rows)
    else:
        shutil.copy2(src, dst)


def make_sheets(frames, sess, step_n):
    out_paths = []
    for chunk_i in range(0, len(frames), 12):
        batch = frames[chunk_i:chunk_i + 12]
        out_png = sess / f"{step_n:04d}_s{chunk_i // 12:02d}.png"
        cmd = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "sheet.py"),
               *[str(p) for _, p in batch], "--out", str(out_png), "--cols", "3", "--div", "1"]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            raise RuntimeError(f"sheet.py failed: {r.stderr or r.stdout}")
        fnums = " ".join(str(fn) for fn, _ in batch)
        out_paths.append(f"{out_png.as_posix()}  frames {fnums}")
    return out_paths


def run_step(game, sess, step_n, route, every):
    raw_dir = sess / "_frames" / f"{step_n:04d}"
    if raw_dir.exists():
        shutil.rmtree(raw_dir)
    sheets_out = []
    if every and every > 0:
        raw_dir.mkdir(parents=True, exist_ok=True)
        snaps = []
        elapsed = 0
        next_snap = every
        for n, keys in psp.parse_route(route):
            rem = n
            game.run.press(keys)
            while rem > 0:
                chunk = min(rem, max(1, next_snap - elapsed))
                game.frame += chunk
                game._run_to(game.frame)
                rem -= chunk
                elapsed += chunk
                if elapsed >= next_snap:
                    p = Path(game.shot(f"f{elapsed:05d}.png"))
                    dst = raw_dir / f"f{elapsed:05d}.png"
                    shutil.copy2(p, dst)
                    snaps.append((elapsed, dst))
                    next_snap += every
        if snaps:
            sheets_out = make_sheets(snaps, sess, step_n)
    else:
        game.play(route)
    raw = Path(game.shot(f"step_{step_n:04d}.png"))
    final_raw = sess / f"{step_n:04d}.raw.png"
    final_png = sess / f"{step_n:04d}.png"
    shutil.copy2(raw, final_raw)
    upscale_png(final_raw, final_png)
    return sheets_out, final_png.as_posix()


def serve(sess_path, iso_path, start, init_wait):
    import regen
    import warp

    sess = Path(sess_path).resolve()
    sess.mkdir(parents=True, exist_ok=True)
    emu_dir = sess / "_emu"

    def boot_game():
        g = warp.Game(str(iso_path), str(emu_dir))
        regen.reach(g, start)
        return g

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    port = srv.getsockname()[1]
    srv.listen(4)
    srv.settimeout(IDLE_SECONDS)

    game = None
    try:
        game = boot_game()
        init_route = f"{max(1, init_wait)} -"
        _, first_png = run_step(game, sess, 0, init_route, 0)
        (sess / "rom.txt").write_text(str(Path(iso_path).resolve()) + "\n", encoding="utf-8", newline="\n")
        (sess / "log.tsv").write_text(f"0\t{start}\t{init_route}\n", encoding="utf-8", newline="\n")
        info = {"port": port, "pid": os.getpid(), "iso": str(Path(iso_path).resolve()),
                "start": start, "first_png": first_png}
        (sess / "server.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8", newline="\n")
        step_n = 0

        while True:
            try:
                conn, _ = srv.accept()
            except socket.timeout:
                break
            with conn:
                conn.settimeout(600)
                buf = b""
                while b"\n" not in buf:
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    buf += chunk
                if not buf:
                    continue
                req = json.loads(buf.decode("utf-8"))
                op = req.get("op")
                try:
                    if op == "stop":
                        conn.sendall((json.dumps({"ok": True}) + "\n").encode("utf-8"))
                        break
                    if op == "step":
                        route = req["route"]
                        label = req["label"]
                        every = req.get("every", 0)
                        step_n += 1
                        sheets_out, png = run_step(game, sess, step_n, route, every)
                        with (sess / "log.tsv").open("a", encoding="utf-8", newline="\n") as f:
                            f.write(f"{step_n}\t{label}\t{route}\n")
                        conn.sendall((json.dumps({"ok": True, "step": step_n, "sheets": sheets_out, "png": png}) + "\n").encode("utf-8"))
                    elif op == "back":
                        back_n = int(req["n"])
                        rows = (sess / "log.tsv").read_text(encoding="utf-8").splitlines()
                        if back_n <= 0 or back_n >= len(rows):
                            raise ValueError(f"cannot undo {back_n} steps (have {len(rows) - 1})")
                        keep = rows[:-back_n]
                        game.close()
                        game = boot_game()
                        for r in keep:
                            _, _, r_route = r.split("\t")
                            game.play(r_route)
                        step_n = len(keep) - 1
                        (sess / "log.tsv").write_text("\n".join(keep) + "\n", encoding="utf-8", newline="\n")
                        png = (sess / f"{step_n:04d}.png").as_posix()
                        conn.sendall((json.dumps({"ok": True, "step": step_n, "png": png}) + "\n").encode("utf-8"))
                    else:
                        conn.sendall((json.dumps({"ok": False, "error": f"unknown op {op}"}) + "\n").encode("utf-8"))
                except Exception as exc:
                    conn.sendall((json.dumps({"ok": False, "error": str(exc)}) + "\n").encode("utf-8"))
                    if isinstance(exc, (psp.Hung, EOFError, ConnectionError, OSError)):
                        break
    finally:
        if game is not None:
            try:
                game.close()
            except Exception:
                pass
        srv.close()
        (sess / "server.json").unlink(missing_ok=True)


def rpc(sess, payload):
    meta_path = sess / "server.json"
    if not meta_path.exists():
        sys.exit(f"{sess}: no running session (start with --start <boot|opening|field|SCRIPT:EVENT>)")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    with socket.create_connection(("127.0.0.1", meta["port"]), timeout=600) as s:
        s.sendall((json.dumps(payload) + "\n").encode("utf-8"))
        buf = b""
        while b"\n" not in buf:
            chunk = s.recv(65536)
            if not chunk:
                break
            buf += chunk
    if not buf:
        sys.exit(f"{sess}: emulator session exited unexpectedly")
    res = json.loads(buf.decode("utf-8"))
    if not res.get("ok"):
        sys.exit(f"playtest error: {res.get('error', res)}")
    return res


def start_session(sess, iso, start, wait):
    if (sess / "server.json").exists():
        try:
            rpc(sess, {"op": "stop"})
            time.sleep(0.3)
        except Exception:
            (sess / "server.json").unlink(missing_ok=True)
    if sess.exists():
        shutil.rmtree(sess, ignore_errors=True)
    sess.mkdir(parents=True, exist_ok=True)
    log_path = sess / "server.log"
    cmd = [sys.executable, "-X", "utf8", str(Path(__file__).resolve()), "--_serve",
           str(sess), str(Path(iso).resolve()), start, str(wait)]
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
    with log_path.open("wb") as lf:
        p = subprocess.Popen(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT,
                             creationflags=flags)
    t0 = time.time()
    meta_path = sess / "server.json"
    while time.time() - t0 < 120:
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                print(meta["first_png"])
                return 0
            except Exception:
                pass
        if p.poll() is not None:
            err = log_path.read_text(encoding="utf-8", errors="replace").strip()
            sys.exit(f"playtest server failed to start (exit {p.returncode}):\n{err[-1500:]}")
        time.sleep(0.25)
    sys.exit(f"playtest server timed out starting (see {log_path})")


def export_report(sess, report_path, bugs_path, to_dir):
    text = Path(report_path).read_text(encoding="utf-8")
    issues = re.findall(r"(?m)^\s*-\s*\[ \]\s*step\s+(\d+)(?:-(\d+))?\s*-.*$", text)
    lines = [m.group(0).strip() for m in re.finditer(r"(?m)^\s*-\s*\[ \]\s*step\s+\d+(?:-\d+)?\s*-.*$", text)]
    iso_path = Path((sess / "rom.txt").read_text(encoding="utf-8").strip())
    h = hashlib.sha1()
    with iso_path.open("rb") as f:
        while chunk := f.read(1 << 22):
            h.update(chunk)
    sha1 = h.hexdigest()[:12]
    dest = Path(to_dir) if to_dir else (ROOT / "work/playtest" / (sess.name + "-bugs"))
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(report_path, dest / "report.md")
    if (sess / "log.tsv").exists():
        shutil.copy2(sess / "log.tsv", dest / "log.tsv")
    for a, b in issues:
        for s in {int(a), int(b or a)}:
            for p in sess.glob(f"{s:04d}*.png"):
                shutil.copy2(p, dest / p.name)
    bugs = Path(bugs_path)
    bugs.parent.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today().isoformat()
    header = f"\n## {today} - {sess.name} (ROM {sha1}, evidence `{dest.relative_to(ROOT).as_posix()}`)\n\n"
    body = "\n".join(lines) + "\n" if lines else "- (no issues reported)\n"
    if not bugs.exists():
        bugs.write_text("# Playtest bugs\n" + header + body, encoding="utf-8", newline="\n")
    else:
        with bugs.open("a", encoding="utf-8", newline="\n") as f:
            f.write(header + body)
    print(f"exported {len(lines)} issue(s) to {bugs} (evidence in {dest})")
    return 0


def print_route(sess, upto):
    rows = (sess / "log.tsv").read_text(encoding="utf-8").splitlines()
    picked = [r.split("\t")[2] for r in rows if upto is None or int(r.split("\t")[0]) <= upto]
    print(";".join(picked))
    return 0


def main(argv=None):
    if len(sys.argv) >= 2 and sys.argv[1] == "--_serve":
        serve(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]))
        return 0
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("session")
    ap.add_argument("presses", nargs="*")
    ap.add_argument("--start", help="start a new session at boot|opening|field|SCRIPT:EVENT")
    ap.add_argument("--iso", default=str(DEFAULT_ISO))
    ap.add_argument("--gap", type=int, default=20)
    ap.add_argument("--wait", type=int, default=60)
    ap.add_argument("--every", type=int, default=0)
    ap.add_argument("--back", type=int)
    ap.add_argument("--stop", action="store_true")
    ap.add_argument("--export", help="export report.md issues into docs/bugs.md")
    ap.add_argument("--bugs", default=str(ROOT / "docs/bugs.md"))
    ap.add_argument("--to")
    ap.add_argument("--route", nargs="?", const=-1, type=int)
    a = ap.parse_args(argv)
    sess = Path(a.session)
    if not sess.is_absolute():
        sess = ROOT / sess

    if a.start:
        return start_session(sess, a.iso, a.start, a.wait)
    if a.stop:
        if (sess / "server.json").exists():
            try:
                rpc(sess, {"op": "stop"})
            except Exception:
                pass
            t0 = time.time()
            while (sess / "server.json").exists() and time.time() - t0 < 10:
                time.sleep(0.1)
            print(f"{sess}: stopped")
        else:
            print(f"{sess}: not running")
        return 0
    if a.export:
        return export_report(sess, a.export, a.bugs, a.to)
    if a.route is not None:
        return print_route(sess, None if a.route < 0 else a.route)
    if a.back is not None:
        res = rpc(sess, {"op": "back", "n": a.back})
        print(res["png"])
        return 0
    route = to_route(a.presses, a.gap, a.wait)
    label = " ".join(a.presses) or f"wait:{a.wait}"
    res = rpc(sess, {"op": "step", "route": route, "label": label, "every": a.every})
    for sh in res.get("sheets", []):
        print(sh)
    print(res["png"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
