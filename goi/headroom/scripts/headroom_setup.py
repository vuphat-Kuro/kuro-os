# -*- coding: utf-8 -*-
"""Headroom (proxy nén ngữ cảnh): kiểm tra, cài, gỡ bằng `uv tool`. Chỉ dùng thư viện chuẩn.

    python headroom_setup.py status | install | uninstall
In MỘT đối tượng JSON (UTF-8); thoát 0 nếu thành công. Giao thức giống librecad_setup.py (server/goi.py gọi).
Kuro mở proxy và tắt beacon ẩn danh trong server/tiet_kiem.py; gói này chỉ cài/gỡ chương trình.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

GOI = "headroom-ai[proxy]==0.40.0"   # bản đã thử với Kuro 01/12/2026 (tài khoản Claude qua proxy chạy được)
NHAN = {"nhan_cai": "Cài Headroom (uv)", "nhan_go": "Gỡ Headroom",
        "xac_nhan_go": "Gỡ Headroom? Kuro vẫn chạy bình thường, chỉ không nén ngữ cảnh nữa."}


def out(d, code=0):
    print(json.dumps({**NHAN, **d}, ensure_ascii=False))
    sys.exit(code)


def exe() -> str | None:
    p = shutil.which("headroom") or Path.home() / ".local" / "bin" / "headroom.exe"
    return str(p) if p and Path(p).is_file() else None


def chay(args, timeout=900):
    try:
        r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        out({"ok": False, "trang_thai": "loi", "thong_bao": "Quá thời gian khi chạy uv. Thử lại."}, 1)
    dong = [x.strip() for x in (r.stdout + r.stderr).splitlines() if x.strip()]
    return r.returncode, (dong or [""])[-1]


def status(them: str = ""):
    e = exe()
    if not e:
        out({"ok": True, "trang_thai": "chua_cai", "goi_y": ["install"],
             "thong_bao": "Chưa cài Headroom. Bấm cài (dùng uv, tải khoảng vài chục MB)." + them})
    _, ver = chay([e, "--version"], timeout=60)
    out({"ok": True, "trang_thai": "da_cai", "goi_y": [], "cai_dat": {"phien_ban": ver, "duong_dan": e},
         "thong_bao": f"{ver} có tại {e}. Kuro tự mở proxy, mọi bộ não trừ agy đi qua (tắt: KURO_HEADROOM=0)." + them})


def main():
    act = sys.argv[1] if len(sys.argv) > 1 else "status"
    uv = shutil.which("uv")
    if act == "status":
        status()
    elif act in ("install", "uninstall") and not uv:
        out({"ok": False, "trang_thai": "loi", "thong_bao": "Cần uv để cài Headroom: mở PowerShell gõ "
             "winget install astral-sh.uv rồi bấm cài lại."}, 1)
    elif act == "install":
        rc, tail = chay([uv, "tool", "install", "--python", "3.13", GOI])
        if not exe():
            out({"ok": False, "trang_thai": "loi", "thong_bao": f"uv mã {rc}: {tail}"}, 1)
        status(" Đã cài xong; khởi động lại Kuro để bật.")
    elif act == "uninstall":
        rc, tail = chay([uv, "tool", "uninstall", "headroom-ai"])
        if exe():
            out({"ok": False, "trang_thai": "loi", "thong_bao": f"uv mã {rc}: {tail}"}, 1)
        out({"ok": True, "trang_thai": "chua_cai", "goi_y": ["install"], "thong_bao": "Đã gỡ Headroom."})
    else:
        out({"ok": False, "trang_thai": "loi", "thong_bao": f"Hành động không hỗ trợ: {act}"}, 1)


if __name__ == "__main__":
    main()
