"""Play movies to their end in the PPSSPP app (tools/ppsspp), which is stricter than the headless QA build.

    python -X utf8 tools/movieplay.py [--iso ISO] [NAME...]        default: build/narisokonai_en.iso, all five

In a copy of the disc each movie takes the place of the New Game movie, and the app plays a new game up to it and the
movie in real time; all at once, one window each (no keyboard focus, sound off). 90 s; with end_roll 6 minutes. Exit 1
when a window does not show the movie's own frames, in time, to the end. Sheets: work/qa/movieplay/NAME.png."""
import argparse
import ctypes
import ctypes.wintypes as wt
import shutil
import struct
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

import guikeys
import iso9660
import movie_draw
import movies
import pmf
from build import OUT as EN
from build import ROOT
from skill import SCRIPTS

sys.path.append(str(SCRIPTS))
import psp  # noqa: E402

OUT = ROOT / "work/qa/movieplay"
SLOT = "v7_op_m"
NEW_GAME = ("800 -;6 circle;200 -;6 circle;200 -;6 circle;300 -;6 circle;300 -;6 start;200 -;"
            "6 circle;150 -;6 circle;200 -;6 start;120 -;6 circle")
FPS, STEP, LOAD = 30000 / 1001, 3, 12         # LOAD: seconds from the last button to the movie's start, at most
SMALL = 60, 34
FAR = 25                                        # mean difference of a small picture that is not the movie's


def disc(iso, name, path):
    """Write a copy of the disc whose New Game movie is `name`; returns the movie."""
    shutil.copyfile(iso, path)
    with open(path, "r+b") as f:
        at = {p: (lba, size) for p, lba, size, _ in iso9660.listing(f)}
        old, new = (b"".join(struct.pack("<I", v) + struct.pack(">I", v) for v in at[movies.DISC.format(n)]) for n in (SLOT, name))
        f.seek(0)
        head = f.read(4 << 20)
        if head.count(old) != 1:
            raise SystemExit(f"{SLOT}: {head.count(old)} directory records")
        f.seek(head.index(old))
        f.write(new)
        lba, size = at[movies.DISC.format(name)]
        f.seek(lba * 2048)
        return f.read(size)


def start(name, iso):
    """(process, debugger port) of a PPSSPP with its own settings and memory stick."""
    app, port = OUT / name / "app", psp.free_port()
    shutil.rmtree(app, ignore_errors=True)
    shutil.copytree(ROOT / "tools/ppsspp", app, ignore=shutil.ignore_patterns("memstick"))
    system = app / "memstick/PSP/SYSTEM"
    system.mkdir(parents=True)
    (system / "ppsspp.ini").write_text(
        f"[General]\nFirstRun = False\nRemoteISOPort = {port}\nRemoteDebuggerOnStartup = True\nCheckForNewVersion = False\n"
        "[Sound]\nEnable = True\nGameVolume = 0\n")
    info = subprocess.STARTUPINFO()
    info.dwFlags, info.wShowWindow = 1, 4       # shown, not activated
    return subprocess.Popen([str(app / "PPSSPPWindows64.exe"), str(iso)], startupinfo=info, cwd=app), port


def connect(port):
    for _ in range(60):
        try:
            ws = psp.WS(port, timeout=10)
            break
        except OSError:
            time.sleep(0.5)
    else:
        raise SystemExit("PPSSPP's debugger does not answer")
    while not ws.call("game.status")["game"]:
        time.sleep(0.2)
    return ws


def picture(hwnd):
    """The client area of the window (the game's picture), small."""
    window, client, corner = wt.RECT(), wt.RECT(), wt.POINT(0, 0)
    guikeys.user32.GetWindowRect(wt.HWND(hwnd), ctypes.byref(window))
    guikeys.user32.GetClientRect(wt.HWND(hwnd), ctypes.byref(client))
    guikeys.user32.ClientToScreen(wt.HWND(hwnd), ctypes.byref(corner))
    x, y = corner.x - window.left, corner.y - window.top
    im = np.array(guikeys.grab(hwnd).convert("RGB"))[y:y + client.bottom, x:x + client.right, ::-1]
    return cv2.resize(im, (160, 90), interpolation=cv2.INTER_AREA)


def watch(name, iso):
    """(seconds after the last button, picture) of a run, and the movie it should have shown."""
    path = OUT / f"{name}.iso"
    movie = disc(iso, name, path)
    seconds = sum(pmf.contents(movie)[0]) / FPS
    process, port = start(name, path)
    shots = []
    try:
        ws = connect(port)
        hwnd, at, t0 = guikeys.window_of(process.pid), 0, time.time()
        for count, keys in psp.parse_route(NEW_GAME + ";1 -"):
            ws.call("input.buttons.send", buttons={k: k in keys for k in psp.BUTTONS})
            at += count
            time.sleep(max(0, t0 + at / 60 - time.time()))
        t0 = time.time()
        while time.time() - t0 < LOAD + seconds:
            shots.append((time.time() - t0, picture(hwnd)))
            time.sleep(0.4)
    finally:
        process.kill()
        process.wait()
        path.unlink()
    return movie, shots


def judge(name, movie, shots):
    """One line on the run, and whether the movie played to its end."""
    total = sum(pmf.contents(movie)[0])
    frames = pmf.decode(movie)[::STEP]
    wanted = np.stack([cv2.resize(movie_draw.to_bgr(f), SMALL, interpolation=cv2.INTER_AREA) for f in frames]).astype(np.float32)
    seen = [(t, cv2.resize(p, SMALL, interpolation=cv2.INTER_AREA).astype(np.float32)) for t, p in shots]

    def compare(begin):
        """[(movie's frame, difference)] of the shots, if the movie began at `begin`; a shot may be a second off."""
        pairs = [(round((t - begin) * FPS / STEP), p) for t, p in seen]
        return [(i * STEP, float(np.abs(wanted[max(0, i - 10):i + 11] - p).mean((1, 2, 3)).min()))
                for i, p in pairs if 0 <= i < len(wanted)]
    best = min((compare(b) for b in np.arange(0, LOAD, 0.1)), key=lambda c: np.mean([min(d, 2 * FAR) for _, d in c]))
    off = [f for f, d in best if d > FAR]
    lost = next((a for a, b, c in zip(off, off[1:], off[2:]) if c - a < 90), None)         # one shot in a fast scene may miss
    rows = [cv2.putText(p.copy(), f"{t:.0f}", (2, 86), 0, 0.4, (0, 255, 255), 1) for t, p in shots[::max(1, len(shots) // 144)]]
    rows += [np.zeros_like(rows[0])] * (-len(rows) % 12)
    cv2.imwrite(str(OUT / f"{name}.png"), np.vstack([np.hstack(rows[i:i + 12]) for i in range(0, len(rows), 12)]))
    say = f"plays to the end ({total} frames)" if lost is None else f"another picture from frame {lost} of {total} on"
    print(f"{name}: {say}; difference median {np.median([d for _, d in best]):.1f}, worst {max(d for _, d in best):.1f}", flush=True)
    return lost is None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", metavar="NAME", help=", ".join(movies.KINDS))
    ap.add_argument("--iso", default=EN)
    args = ap.parse_args()
    names = args.names or list(movies.KINDS)
    if set(names) - set(movies.KINDS):
        ap.error(f"movies: {', '.join(movies.KINDS)}")
    ctypes.windll.user32.SetProcessDPIAware()
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(len(names)) as pool:
        runs = [(n, pool.submit(watch, n, args.iso)) for n in names]
        good = [judge(n, *run.result()) for n, run in runs]
    return not all(good)


if __name__ == "__main__":
    sys.exit(main())
