"""Đo hai vỏ cửa sổ Kuro (specs/016): lúc thấy cửa sổ, lúc màn hình chờ vẽ xong (chỉ vỏ Rust), lúc trang dùng được,
bộ nhớ vỏ và máy chủ (MB riêng, không tính AI con; WebView2 tính riêng), tiến trình sót sau khi đóng.

    .venv/Scripts/python vo/do_vo.py python rust --lan 5

Chạy trên cổng 7799 với thư mục state tạm, xen kẽ các vỏ. Vị trí cửa sổ và màu của người dùng được cất rồi trả lại.
"""
import argparse
import asyncio
import ctypes
import json
import os
import shutil
import statistics
import subprocess
import tempfile
import time
import urllib.request
from ctypes import wintypes
from pathlib import Path

import psutil
import websockets

ROOT = Path(__file__).resolve().parent.parent
CONG, CONG_SOI = 7799, 9333
GIU = [ROOT / "state" / t for t in ("floating_window.json", "ui_theme.txt")]   # tệp vỏ Python luôn ghi vào state thật
LENH = [str(ROOT / ".venv/Scripts/pythonw.exe"), str(ROOT / "app_desktop.py")]    # mở như người dùng, KURO_VO chọn vỏ
u32 = ctypes.WinDLL("user32")


def cua_so(pids: set[int]) -> list[int]:
    """Cửa sổ Kuro đang hiện của các tiến trình này."""
    ra = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def xet(h, _):
        pid, ten = wintypes.DWORD(), ctypes.create_unicode_buffer(200)
        u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value in pids and u32.IsWindowVisible(h):
            u32.GetWindowTextW(h, ten, 200)
            if ten.value.startswith("Kuro OS"):
                ra.append(h)
        return True
    u32.EnumWindows(xet, 0)
    return ra


def cay(p: psutil.Process) -> list[psutil.Process]:
    try:
        return [p, *p.children(recursive=True)]
    except psutil.Error:
        return []


async def js(ma: str, dau: str | tuple = f"http://127.0.0.1:{CONG}/"):
    """Chạy JS trong trang có địa chỉ bắt đầu bằng `dau`, qua cổng soi lỗi của WebView2; trang chưa có thì None."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{CONG_SOI}/json", timeout=0.5) as r:
            trang = [t for t in json.load(r) if t["type"] == "page" and t["url"].startswith(dau)]
        if not trang:
            return None
        async with websockets.connect(trang[0]["webSocketDebuggerUrl"], max_size=None) as w:
            await w.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": ma, "returnByValue": True}}))
            return json.loads(await asyncio.wait_for(w.recv(), 3))["result"]["result"].get("value")
    except Exception:
        return None


def cua_phep_do(p: psutil.Process) -> bool:
    """Vỏ Rust do phép đo mở, không phải Kuro người dùng đang mở."""
    try:
        return p.name().startswith("kuro-vo-") and p.environ().get("KURO_PORT") == str(CONG)
    except psutil.Error:
        return False


def mo(vo: str, state: str):
    env = {**os.environ, "KURO_PORT": str(CONG), "KURO_STATE_DIR": state, "TELEGRAM_BOT_TOKEN": "", "PYTHONUTF8": "1", "KURO_VO": vo,
           "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS": f"--remote-debugging-port={CONG_SOI}"}
    t0 = time.perf_counter()
    p = psutil.Process(subprocess.Popen(LENH, cwd=ROOT, env=env).pid)
    thay = cho = xong = None
    while time.perf_counter() - t0 < 40 and not (thay and xong):
        if vo == "rust" and not p.name().startswith("kuro-vo"):    # lớp chọn vỏ thoát ngay sau khi vỏ hiện
            p = next((x for x in psutil.process_iter() if cua_phep_do(x)), p)
        if not thay and cua_so({x.pid for x in cay(p)}):
            thay = time.perf_counter() - t0
        if thay and not cho and vo == "rust" and asyncio.run(js("!!document.querySelector('i')", ("data:", "about:"))):
            cho = time.perf_counter() - t0
        if thay and asyncio.run(js("document.readyState==='complete' && !!document.getElementById('q')")):
            xong = time.perf_counter() - t0
        time.sleep(0.02)
    return p, thay, cho, xong


def dong(p: psutil.Process, dot_ngot: bool = False) -> int:
    """Đóng bằng nút X (hoặc giết tiến trình giữ cửa sổ), trả về số tiến trình còn sót sau tối đa 5 giây."""
    ds = cay(p)
    for h in cua_so({x.pid for x in ds}):
        pid = wintypes.DWORD()
        u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        psutil.Process(pid.value).kill() if dot_ngot else u32.PostMessageW(h, 0x0010, 0, 0)   # WM_CLOSE
    _, sot = psutil.wait_procs(ds, timeout=5)
    for x in sot:
        try:
            print("   sót:", x.pid, x.name(), " ".join(x.cmdline())[-90:])
            x.kill()
        except psutil.Error:
            pass
    return len(sot)


def mot_lan(vo: str, dot_ngot: bool) -> dict:
    state = tempfile.mkdtemp(prefix="kuro-do-")
    try:
        p, thay, cho, xong = mo(vo, state)
        time.sleep(4)   # chờ bộ nhớ ổn định
        web = rieng = 0
        for x in cay(p):
            try:
                b = x.memory_full_info().private / 1e6
                if "webview2" in x.name().lower():
                    web += b
                elif x.name().startswith("kuro-vo-") or any(t in " ".join(x.cmdline()) for t in ("app_desktop.py", "server/main.py")):
                    rieng += b     # bỏ AI con: lúc mở Kuro có agy chạy tạm hỏi hạn mức, ăn 200-500 MB rồi tắt
            except psutil.Error:
                pass
        return {"thay": thay, "cho": cho, "xong": xong, "mb": rieng, "mb_web": web, "sot": dong(p, dot_ngot)}
    finally:
        shutil.rmtree(state, ignore_errors=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("vo", nargs="+", choices=("python", "rust"))
    a.add_argument("--lan", type=int, default=5)
    a.add_argument("--dot-ngot", action="store_true", help="giết vỏ như Task Manager thay vì bấm X")
    a = a.parse_args()
    cu = {f: f.read_bytes() for f in GIU if f.is_file()}
    kq = {v: [] for v in a.vo}
    try:
        for i in range(a.lan):
            for v in a.vo:
                r = mot_lan(v, a.dot_ngot)
                kq[v].append(r)
                print(i + 1, v, {k: round(x, 2) if isinstance(x, float) else x for k, x in r.items()}, flush=True)
    finally:
        for f, b in cu.items():
            f.write_bytes(b)
    for v, ds in kq.items():
        for k in ("thay", "cho", "xong", "mb", "mb_web", "sot"):
            x = [d[k] for d in ds if d[k] is not None]
            print(f"{v:7} {k:7} trung vị {statistics.median(x):7.2f} | cao nhất {max(x):7.2f} | {len(x)}/{len(ds)} lần" if x else f"{v} {k} không đo được")


if __name__ == "__main__":
    main()
