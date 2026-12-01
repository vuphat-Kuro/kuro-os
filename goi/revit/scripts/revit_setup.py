# -*- coding: utf-8 -*-
"""Revit MCP cho Kuro: status | mcp-install | mcp-uninstall (in JSON cho server/goi.py).

Plugin: mcp-servers-for-revit v1.0.0 (MIT, github.com/mcp-servers-for-revit/mcp-servers-for-revit), mỗi bản Revit một tệp
zip; tải từ GitHub, kiểm SHA-256 (digest của GitHub), chép vào %APPDATA%\\Autodesk\\Revit\\Addins\\<năm> (cho riêng người
dùng, không cần quyền admin). Máy chủ MCP: gói npm mcp-server-for-revit@1.0.0 cài vào state/goi/revit-mcp, chạy bằng node
(không dùng npx: mỗi lần mở phải lên mạng tra gói, bộ đệm _npx hỏng là treo - gặp 30/11/2026), nối plugin qua cổng 8080 khi
người dùng bật "MCP Switch" trong Revit.
"""
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

REPO, TAG = "mcp-servers-for-revit/mcp-servers-for-revit", "v1.0.0"
UA = {"User-Agent": "kuro-os"}
ADDINS = Path(os.environ.get("APPDATA", "")) / "Autodesk" / "Revit" / "Addins"
NPM_GOI = "mcp-server-for-revit@1.0.0"
MAY_CHU_DIR = Path(__file__).resolve().parents[3] / "state" / "goi" / "revit-mcp"
MAY_CHU = MAY_CHU_DIR / "node_modules" / "mcp-server-for-revit" / "build" / "index.js"   # = args trong goi.json
NHAN = {"nhan_cai": "Cài plugin Revit MCP", "nhan_go": "Tắt Revit MCP", "xac_nhan_go": ""}


def out(d, code=0):
    print(json.dumps({**NHAN, **d}, ensure_ascii=False))
    sys.exit(code)


def ban_revit() -> list[str]:
    """Các bản Revit 20xx cài trên máy (Program Files\\Autodesk\\Revit 20xx\\Revit.exe)."""
    s = set()
    for goc in {os.environ.get("ProgramW6432"), os.environ.get("ProgramFiles")}:
        if goc:
            s |= {p.parent.name[-4:] for p in Path(goc, "Autodesk").glob("Revit 20[0-9][0-9]/Revit.exe")}
    return sorted(v for v in s if "2020" <= v <= "2026")   # bản phát hành v1.0.0 có plugin 2020-2026


def co_plugin(v: str) -> bool:
    d = ADDINS / v
    return (d / "mcp-servers-for-revit.addin").is_file() or (d / "revit-mcp.addin").is_file()


TU_BAT = Path(__file__).resolve().parents[1] / "tu-bat"   # add-in tự bật dịch vụ MCP khi mở Revit (mã nguồn cùng thư mục)
TU_BAT_ADDIN = r"""<?xml version="1.0" encoding="utf-8"?>
<RevitAddIns>
  <AddIn Type="Application">
    <Name>Kuro - tu bat Revit MCP</Name>
    <Assembly>KuroRevitMcp\KuroRevitMcp.dll</Assembly>
    <FullClassName>KuroRevitMcp.TuBat</FullClassName>
    <ClientId>6f1c2b7e-4a0d-4c1e-9b8a-6b7c1d2e3f40</ClientId>
    <VendorId>KuroOS</VendorId>
    <VendorDescription>Kuro OS - tro ly ky su ha tang</VendorDescription>
  </AddIn>
</RevitAddIns>
"""


def co_tu_bat(v: str) -> bool:
    return (ADDINS / v / "KuroRevitMcp.addin").is_file()


def cai_tu_bat(v: str) -> bool:
    """Chép add-in tự bật cho bản Revit v (có DLL dựng sẵn trong tu-bat/<v>); không có thì người dùng bấm MCP Switch."""
    dll = TU_BAT / v / "KuroRevitMcp.dll"
    if not dll.is_file():
        return False
    d = ADDINS / v / "KuroRevitMcp"
    d.mkdir(parents=True, exist_ok=True)
    shutil.copy2(dll, d / dll.name)
    (ADDINS / v / "KuroRevitMcp.addin").write_text(TU_BAT_ADDIN, encoding="utf-8")
    return True


def co_node() -> bool:
    return bool(shutil.which("node") and shutil.which("npm"))


def cai_may_chu() -> None:
    MAY_CHU_DIR.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([shutil.which("npm"), "install", "--prefix", str(MAY_CHU_DIR), NPM_GOI, "--no-audit", "--no-fund"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode or not MAY_CHU.is_file():
        dong = (r.stderr or r.stdout or "npm lỗi").strip().splitlines()[-1:]
        raise RuntimeError(f"Không cài được máy chủ MCP ({NPM_GOI}, kiểm tra mạng): {' '.join(dong)}")


def status(them: str = ""):
    bv = ban_revit()
    if not bv:
        out({"ok": True, "trang_thai": "chua_cai", "goi_y": [],
             "thong_bao": "Máy này chưa cài Revit 2020-2026: cài Revit trước rồi bấm Làm mới." + them})
    thieu = [v for v in bv if not co_plugin(v)]
    tt = f"Revit {', '.join(bv)}: plugin MCP " + ("đã có" if not thieu else f"chưa có cho {', '.join(thieu)}")
    tt += "; Node.js: có" if co_node() else "; THIẾU Node.js: cài bản LTS từ nodejs.org rồi bấm Làm mới"
    tt += "; máy chủ MCP: có" if MAY_CHU.is_file() else "; máy chủ MCP: chưa cài"
    tu = [v for v in bv if co_tu_bat(v)]
    co_the = [v for v in bv if not co_tu_bat(v) and (TU_BAT / v / "KuroRevitMcp.dll").is_file()]
    tt += (f"; tự bật MCP khi mở Revit {', '.join(tu)}" if tu else "") + "."
    xong = not thieu and co_node() and MAY_CHU.is_file() and not co_the
    out({"ok": True, "trang_thai": "da_cai" if xong else "chua_cai", "goi_y": [] if xong else ["mcp-install"],
         "thong_bao": tt + ((" Mở lại Revit, chọn 'Always Load' cho add-in Kuro nếu Revit hỏi." if tu else
                             " Trong Revit: tab Add-ins > bấm Revit MCP Switch rồi nhờ Kuro.") if xong else "") + them})


def cai_plugin(v: str) -> None:
    rel = json.load(urllib.request.urlopen(urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}", headers=UA), timeout=30))
    ten = f"mcp-servers-for-revit-{TAG}-Revit{v}.zip"
    a = next((a for a in rel["assets"] if a["name"] == ten), None)
    if not a:
        raise RuntimeError(f"Bản {TAG} không có plugin cho Revit {v}.")
    muon = (a.get("digest") or "").removeprefix("sha256:").lower()
    if not muon:
        raise RuntimeError("GitHub không cho mã SHA-256 của tệp plugin: từ chối cài.")
    du_lieu = urllib.request.urlopen(urllib.request.Request(a["browser_download_url"], headers=UA), timeout=180).read()
    if hashlib.sha256(du_lieu).hexdigest() != muon:
        raise RuntimeError("SHA-256 không khớp: tệp tải về bị hỏng hoặc bị thay. Đã huỷ.")
    with tempfile.TemporaryDirectory(prefix="kuro-revit-") as tmp:
        with zipfile.ZipFile(io.BytesIO(du_lieu)) as z:
            for n in z.namelist():
                if not (Path(tmp) / n).resolve().is_relative_to(Path(tmp).resolve()):
                    raise RuntimeError(f"Tệp zip có đường dẫn độc hại: {n}")
            z.extractall(tmp)
        addin = next(Path(tmp).rglob("*.addin"), None)
        if not addin:
            raise RuntimeError("Gói plugin không có tệp .addin.")
        dich = ADDINS / v
        dich.mkdir(parents=True, exist_ok=True)
        for muc in addin.parent.iterdir():   # thư mục chứa .addin = gốc plugin (tệp .addin + thư mục dll)
            if muc.is_dir():
                shutil.copytree(muc, dich / muc.name, dirs_exist_ok=True)
            else:
                shutil.copy2(muc, dich / muc.name)


def main():
    act = sys.argv[1] if len(sys.argv) > 1 else "status"
    if act == "status":
        status()
    elif act == "mcp-install":
        if not co_node():
            out({"ok": False, "trang_thai": "loi", "thong_bao": "Cần Node.js để chạy máy chủ Revit MCP: cài bản LTS từ "
                 "nodejs.org (bấm Next đến hết) rồi cài lại gói này."}, 1)
        bv = ban_revit()
        if not bv:
            out({"ok": False, "trang_thai": "loi", "thong_bao": "Máy này chưa cài Revit 2020-2026."}, 1)
        try:
            da = [v for v in bv if not co_plugin(v)]
            for v in da:
                cai_plugin(v)
            if not MAY_CHU.is_file():
                cai_may_chu()
            tu = [v for v in bv if not co_tu_bat(v) and cai_tu_bat(v)]
        except PermissionError as e:
            out({"ok": False, "trang_thai": "loi", "thong_bao": f"Không chép được plugin (đóng Revit rồi cài lại): {e}"}, 1)
        except Exception as e:  # noqa: BLE001 - báo nguyên nhân cho người dùng
            out({"ok": False, "trang_thai": "loi", "thong_bao": f"Cài plugin Revit MCP lỗi: {str(e)[:300]}"}, 1)
        them = (f" Đã cài plugin cho Revit {', '.join(da)}." if da else "") + (
            f" Đã cài add-in tự bật MCP cho Revit {', '.join(tu)}." if tu else "")
        status(them + (" Mở lại Revit để có hiệu lực." if them else ""))
    elif act == "mcp-uninstall":
        out({"ok": True, "trang_thai": "chua_cai", "goi_y": [],
             "thong_bao": "Đã tắt Revit MCP trong Kuro. Plugin trong Revit giữ nguyên (gỡ tay ở thư mục Addins nếu muốn)."})
    else:
        out({"ok": False, "trang_thai": "loi", "thong_bao": f"Hành động không hỗ trợ: {act}"}, 1)


if __name__ == "__main__":
    main()
