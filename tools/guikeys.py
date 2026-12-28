"""Prove that this repo's PPSSPP window takes keyboard input: python -X utf8 tools/guikeys.py [ISO]

Opens tools/ppsspp on the ISO (default: the original), presses X (Circle) on the "no system data" prompt and saves the
window before and after to work/qa/guikeys/. Exit 0 when the picture changed. A key goes out only while that window is
in the foreground, and only the process started here is stopped."""
import ctypes
import ctypes.wintypes as wt
import subprocess
import sys
import time

from PIL import Image, ImageChops

from build import ROM, ROOT

EXE = ROOT / "tools/ppsspp/PPSSPPWindows64.exe"
OUT = ROOT / "work/qa/guikeys"
SCAN_X = 0x2D  # keyboard X = Circle in PPSSPP's default map
user32, gdi32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
for fn, res, args in ((user32.GetWindowDC, wt.HDC, [wt.HWND]), (user32.ReleaseDC, ctypes.c_int, [wt.HWND, wt.HDC]),
                      (user32.PrintWindow, wt.BOOL, [wt.HWND, wt.HDC, wt.UINT]),
                      (user32.GetForegroundWindow, wt.HWND, []), (user32.SetForegroundWindow, wt.BOOL, [wt.HWND]),
                      (gdi32.CreateCompatibleDC, wt.HDC, [wt.HDC]), (gdi32.DeleteDC, wt.BOOL, [wt.HDC]),
                      (gdi32.CreateCompatibleBitmap, wt.HBITMAP, [wt.HDC, ctypes.c_int, ctypes.c_int]),
                      (gdi32.SelectObject, wt.HGDIOBJ, [wt.HDC, wt.HGDIOBJ]), (gdi32.DeleteObject, wt.BOOL, [wt.HGDIOBJ]),
                      (gdi32.GetDIBits, ctypes.c_int, [wt.HDC, wt.HBITMAP, wt.UINT, wt.UINT, ctypes.c_void_p,
                                                       ctypes.c_void_p, wt.UINT])):
    fn.restype, fn.argtypes = res, args


class KeyInput(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("pad", wt.DWORD), ("vk", wt.WORD), ("scan", wt.WORD), ("flags", wt.DWORD),
                ("time", wt.DWORD), ("extra", ctypes.c_size_t), ("tail", ctypes.c_byte * 8)]


def window_of(pid):
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def each(hwnd, _):
        owner = wt.DWORD()
        user32.GetWindowThreadProcessId(wt.HWND(hwnd), ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(wt.HWND(hwnd)):
            found.append(hwnd)
        return True
    user32.EnumWindows(each, 0)
    return found[0] if found else None


def grab(hwnd):
    r = wt.RECT()
    user32.GetWindowRect(wt.HWND(hwnd), ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    dc = user32.GetWindowDC(hwnd)
    mem, bmp = gdi32.CreateCompatibleDC(dc), gdi32.CreateCompatibleBitmap(dc, w, h)
    old = gdi32.SelectObject(mem, bmp)
    user32.PrintWindow(hwnd, mem, 2)
    gdi32.SelectObject(mem, old)
    head = (ctypes.c_uint32 * 10)(40, w, (-h) & 0xFFFFFFFF, 1 | 32 << 16)
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mem, bmp, 0, h, buf, head, 0)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem)
    user32.ReleaseDC(hwnd, dc)
    return Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1).copy()


def focus(hwnd):
    """Windows gives the foreground only to a thread that shares input with the current one: attach for the call."""
    other = user32.GetWindowThreadProcessId(wt.HWND(user32.GetForegroundWindow()), None)
    me = ctypes.windll.kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(me, other, True)
    user32.BringWindowToTop(wt.HWND(hwnd))
    ok = user32.SetForegroundWindow(hwnd)
    user32.AttachThreadInput(me, other, False)
    if not ok:
        user32.SwitchToThisWindow(wt.HWND(hwnd), True)
    time.sleep(0.3)
    return user32.GetForegroundWindow() == hwnd


def press(hwnd, scan):
    if not any(focus(hwnd) for _ in range(10)):
        sys.exit("the PPSSPP window never got the foreground: no key sent")
    for flags in (8, 8 | 2):  # scancode down, then up
        ev = KeyInput(type=1, scan=scan, flags=flags)
        if user32.SendInput(1, ctypes.byref(ev), ctypes.sizeof(ev)) != 1:
            sys.exit("SendInput refused the key")
        time.sleep(0.15)


def is_prompt(im):
    """The green box of the memory stick prompt fills the middle of the window (its size depends on the DPI)."""
    r, g, b = im.crop((im.width * 2 // 5, im.height * 2 // 5, im.width * 3 // 5, im.height // 2)).resize((1, 1)).getpixel((0, 0))
    return g > r * 2 and g > 90


def wait_prompt(pid, limit=40):
    end = time.monotonic() + limit
    while time.monotonic() < end:
        hwnd = window_of(pid)
        if hwnd and is_prompt(grab(hwnd)):
            return hwnd
        time.sleep(0.5)
    sys.exit(f"no memory stick prompt after {limit} s")


def main(iso):
    OUT.mkdir(parents=True, exist_ok=True)
    user32.SetProcessDPIAware()
    was = user32.GetForegroundWindow()
    p = subprocess.Popen([str(EXE), str(iso)], cwd=EXE.parent, stdin=subprocess.DEVNULL)
    print(f"PPSSPP pid {p.pid}")
    try:
        hwnd = wait_prompt(p.pid)
        time.sleep(1)
        before = grab(hwnd)
        before.save(OUT / "before.png")
        press(hwnd, SCAN_X)
        time.sleep(2)
        after = grab(hwnd)
        after.save(OUT / "after.png")
        if was:
            focus(was)
    finally:
        p.terminate()
        p.wait()
    if before.size != after.size:
        sys.exit("the window changed size: compare the shots by eye")
    changed = sum(v > 40 for v in ImageChops.difference(before, after).convert("L").tobytes())
    share = changed / (after.width * after.height)
    print(f"{share:.1%} of the window changed after the key")
    return share < 0.02


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ROM))
