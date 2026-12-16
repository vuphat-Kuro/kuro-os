# -*- coding: utf-8 -*-
"""Kiem tra ket noi COM toi AutoCAD dang mo (chi doc, khong khoi chay AutoCAD, khong tao/sua ban ve)."""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SKILL_DIR = Path(__file__).resolve().parents[1]
if str(SKILL_DIR) not in sys.path:
    sys.path.insert(0, str(SKILL_DIR))


def _check_libs() -> dict[str, bool]:
    return {
        "win32com": importlib.util.find_spec("win32com") is not None,
        "openpyxl": importlib.util.find_spec("openpyxl") is not None,
        "shapely": importlib.util.find_spec("shapely") is not None,
    }


def _detect_autocad() -> list[dict]:
    """Doc registry Windows de tim cac ban AutoCAD da cai (chi doc)."""
    if sys.platform != "win32":
        return []
    try:
        import winreg
    except ImportError:
        return []

    def _val(k, name: str) -> str:
        try:
            return str(winreg.QueryValueEx(k, name)[0] or "")
        except OSError:
            return ""

    found: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
        try:
            root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Autodesk\AutoCAD", 0, winreg.KEY_READ | view)
        except OSError:
            continue
        with root:
            i = 0
            while True:
                try:
                    series = winreg.EnumKey(root, i)
                except OSError:
                    break
                i += 1
                if not re.fullmatch(r"R?\d+\.\d+", (series or "").strip()):
                    continue
                try:
                    sk = winreg.OpenKey(root, series, 0, winreg.KEY_READ | view)
                except OSError:
                    continue
                with sk:
                    j = 0
                    while True:
                        try:
                            prod = winreg.EnumKey(sk, j)
                        except OSError:
                            break
                        j += 1
                        try:
                            pk = winreg.OpenKey(sk, prod, 0, winreg.KEY_READ | view)
                        except OSError:
                            continue
                        with pk:
                            name = _val(pk, "ProductName")
                            loc = _val(pk, "AcadLocation")
                        if not name or (series, loc) in seen:
                            continue
                        seen.add((series, loc))
                        is_lt = " LT" in name or name.startswith("AutoCAD LT")
                        found.append({
                            "series": series,
                            "ten": name,
                            "thu_muc": loc,
                            "ho_tro_com": not is_lt,
                        })
    return found


def _autocad_running() -> bool:
    if sys.platform != "win32":
        return False
    try:
        r = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq acad.exe", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return bool(re.search(r'"acad\.exe","(\d+)"', r.stdout or "", re.I))
    except (OSError, subprocess.SubprocessError):
        return False


def main() -> int:
    libs = _check_libs()
    cads = _detect_autocad()
    running = _autocad_running()
    res: dict = {
        "ok": False,
        "nen_tang": sys.platform,
        "thu_vien": libs,
        "autocad_da_cai": cads,
        "autocad_dang_chay": running,
        "ket_noi_com": False,
        "ban_ve_dang_mo": [],
        "ban_ve_hien_hanh": "",
        "thong_bao": "",
    }

    if sys.platform != "win32":
        res["thong_bao"] = "AutoCAD COM chỉ hỗ trợ trên Windows."
        print(json.dumps(res, ensure_ascii=False))
        return 0

    thieu = [k for k, ok in libs.items() if not ok]
    if not libs["win32com"]:
        res["thong_bao"] = f"Thiếu thư viện Python: {', '.join(thieu)}. Cài bằng: pip install pywin32 openpyxl shapely."
        print(json.dumps(res, ensure_ascii=False))
        return 0

    if cads and not any(c["ho_tro_com"] for c in cads):
        res["thong_bao"] = "Máy chỉ có AutoCAD LT (không hỗ trợ điều khiển COM/ActiveX từ bên ngoài)."
        print(json.dumps(res, ensure_ascii=False))
        return 0

    try:
        from acadcom import Acad

        cad = Acad()
    except Exception as e:
        if running:
            res["thong_bao"] = (
                "Thấy AutoCAD đang chạy nhưng không kết nối được COM "
                f"({e}). Kiểm tra xem Python và AutoCAD có chạy khác quyền (Run as administrator) hoặc AutoCAD đang mở hộp thoại/chưa sẵn sàng."
            )
        elif not cads:
            res["thong_bao"] = "Chưa thấy AutoCAD bản đầy đủ được cài trong registry và không thấy acad.exe đang chạy."
        else:
            res["thong_bao"] = "AutoCAD chưa mở. Hãy mở AutoCAD bản đầy đủ trước khi chạy script COM."
        print(json.dumps(res, ensure_ascii=False))
        return 0

    res["ket_noi_com"] = True
    res["ok"] = True
    try:
        res["ban_ve_dang_mo"] = cad.drawings()
    except Exception:
        res["ban_ve_dang_mo"] = []

    try:
        doc = cad.active
        res["ban_ve_hien_hanh"] = str(getattr(doc, "Name", "") or "")
    except Exception:
        res["ban_ve_hien_hanh"] = ""

    suffix_lib = f" (Lưu ý thiếu thư viện phụ: {', '.join(thieu)})" if thieu else ""
    if not res["ban_ve_dang_mo"] or not res["ban_ve_hien_hanh"]:
        res["thong_bao"] = (
            "Đã kết nối AutoCAD COM nhưng chưa có bản vẽ đang mở (có thể đang ở màn hình Start). "
            "Hãy mở bản vẽ hoặc dùng cad.new_drawing()." + suffix_lib
        )
    else:
        res["thong_bao"] = (
            f"Đã kết nối AutoCAD COM: {len(res['ban_ve_dang_mo'])} bản vẽ đang mở "
            f"(hiện hành: {res['ban_ve_hien_hanh']})." + suffix_lib
        )

    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
