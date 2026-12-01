# -*- coding: utf-8 -*-
"""FreeLLMAPI (bộ não AI miễn phí trên máy): kiểm tra, cài, gỡ bằng winget. Chỉ dùng thư viện chuẩn (Windows).

    python freellmapi_setup.py status | install | uninstall
In MỘT đối tượng JSON (UTF-8); thoát 0 nếu thành công. Giao thức giống librecad_setup.py (server/goi.py gọi).
winget id TashfeenAhmed.FreeLLMAPI (kho winget cộng đồng, winget kiểm SHA-256 theo manifest). Nguồn msstore lỗi chứng chỉ
trên máy công ty (0x8a15005e, đo 01/12/2026) nên không dùng.
"""
import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

WINGET_ID = "TashfeenAhmed.FreeLLMAPI"
URL = "http://127.0.0.1:31415"   # app desktop; bản Docker/mã nguồn dùng 3001 (sửa Base URL trong Cài đặt)
NHAN = {"nhan_cai": "Cài FreeLLMAPI (winget)", "nhan_go": "Gỡ FreeLLMAPI",
        "xac_nhan_go": "Gỡ FreeLLMAPI khỏi máy? Kuro sẽ không dùng được bộ não FreeLLMAPI nữa."}
UNINSTALL = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"


def out(d, code=0):
    print(json.dumps({**NHAN, **d}, ensure_ascii=False))
    sys.exit(code)


def da_cai() -> str:
    """Phiên bản FreeLLMAPI đã cài (registry Uninstall), rỗng nếu chưa cài."""
    import winreg
    for hive, sub in ((winreg.HKEY_CURRENT_USER, UNINSTALL), (winreg.HKEY_LOCAL_MACHINE, UNINSTALL),
                      (winreg.HKEY_LOCAL_MACHINE, UNINSTALL.replace("SOFTWARE", r"SOFTWARE\WOW6432Node"))):
        try:
            with winreg.OpenKey(hive, sub) as k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    try:
                        with winreg.OpenKey(k, winreg.EnumKey(k, i)) as s:
                            if str(winreg.QueryValueEx(s, "DisplayName")[0]).lower().startswith("freellmapi"):
                                try:
                                    return str(winreg.QueryValueEx(s, "DisplayVersion")[0]) or "?"
                                except OSError:
                                    return "?"
                    except OSError:
                        continue
        except OSError:
            continue
    return ""


def dang_chay() -> bool:
    """Máy chủ FreeLLMAPI trả lời ở localhost:3001 (mã HTTP nào cũng được, chỉ cần có máy chủ)."""
    try:
        urllib.request.urlopen(URL, timeout=3)
        return True
    except urllib.error.HTTPError:
        return True
    except OSError:
        return False


def winget(args, timeout=540):   # < 600 s của goi.cai_dat_may
    w = shutil.which("winget")
    if not w:
        out({"ok": False, "trang_thai": "loi", "thong_bao": "Máy không có winget. Tải FreeLLMAPI-Setup-*.exe ở "
             "github.com/tashfeenahmed/freellmapi/releases rồi cài."}, 1)
    try:
        r = subprocess.run([w, *args, "-e", "--id", WINGET_ID, "-s", "winget", "--silent", "--disable-interactivity",
                            "--accept-source-agreements", "--accept-package-agreements"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        out({"ok": False, "trang_thai": "loi", "thong_bao": "winget quá thời gian (tệp cài ~115 MB). Thử lại."}, 1)
    dong = [x.strip() for x in (r.stdout + r.stderr).splitlines() if x.strip() and x.strip() not in "-\\|/"]
    return r.returncode, (dong or [""])[-1]


def status(them: str = ""):
    ver = da_cai()
    if not ver:
        out({"ok": True, "trang_thai": "chua_cai", "goi_y": ["install"],
             "thong_bao": "Chưa cài FreeLLMAPI. Bấm cài (winget, ~115 MB)." + them})
    chay = dang_chay()
    tt = f"FreeLLMAPI {ver} đã cài; " + ("đang chạy ở " + URL if chay else
                                          "CHƯA CHẠY: mở FreeLLMAPI từ menu Start (hiện biểu tượng ở khay hệ thống)")
    out({"ok": True, "trang_thai": "da_cai", "goi_y": [], "cai_dat": {"phien_ban": ver, "dia_chi": URL},
         "thong_bao": tt + ". Tiếp theo: trong app thêm key miễn phí ở trang Keys, chép unified key (freellmapi-...) "
                           "vào ⚙ Cài đặt > AI > FreeLLMAPI, bật lên rồi chọn ở thanh chọn AI." + them})


def main():
    act = sys.argv[1] if len(sys.argv) > 1 else "status"
    if act == "status":
        status()
    elif act == "install":
        rc, tail = winget(["install"])
        if not da_cai():
            out({"ok": False, "trang_thai": "loi", "thong_bao": f"winget mã {rc}: {tail}. Nếu Windows chặn app chưa ký "
                 "(Smart App Control), cài bản Microsoft Store: apps.microsoft.com/detail/9PBN6G8K2B7F"}, 1)
        status(" Đã cài xong.")
    elif act == "uninstall":
        rc, tail = winget(["uninstall"])
        if da_cai():
            out({"ok": False, "trang_thai": "loi", "thong_bao": f"winget mã {rc}: {tail}"}, 1)
        out({"ok": True, "trang_thai": "chua_cai", "goi_y": ["install"], "thong_bao": "Đã gỡ FreeLLMAPI."})
    else:
        out({"ok": False, "trang_thai": "loi", "thong_bao": f"Hành động không hỗ trợ: {act}"}, 1)


if __name__ == "__main__":
    main()
