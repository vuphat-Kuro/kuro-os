# -*- coding: utf-8 -*-
"""HaTangBIM: status | install | uninstall.

Khac cac goi Craft: kho vuphat-Kuro/HaTangBIM la kho RIENG TU nen khong tai duoc tu GitHub khi khong dang nhap.
Cai tu tep zip nguoi dung da co san (xin qua Zalo, hoac tai o muc Releases cua kho khi da duoc moi): kiem SHA-256 da ghim
duoi day, giai nen (chan Zip Slip) vao %LOCALAPPDATA%\\Programs\\HaTangBIM. Khong goi mang.
Doi phien ban: sua ZIP, SHA256 va "tag" (lay SHA-256 o trang Releases cua kho, dong "sha256:" canh tep zip).
"""
import hashlib
import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "_chung"))
import cai_phan_mem as cp  # noqa: E402

ZIP = "HaTangBIM-1.0.0-pre.1-Windows.zip"
SHA256 = "3a72e5d04dd657524cbcc2583125997d71e583dc5a932c57c106d9d3df2913d2"
CFG = {
    "id": "hatangbim", "ten": "HaTangBIM", "repo": "vuphat-Kuro/HaTangBIM", "tag": "v1.0.0-pre.1", "tien_to": "HaTangBIM-",
    "exe": "hatangbim.exe", "cli": "hatangbim-cli.exe",
    "nhan_cai": "Cài HaTangBIM 1.0.0-pre.1 từ tệp zip", "nhan_go": "Gỡ HaTangBIM",
    "xac_nhan_go": "Gỡ HaTangBIM khỏi máy tính này? (tệp của bạn không bị xóa)",
}
CACH_LAY = (f"Để tệp {ZIP} vào thư mục Downloads (xin qua Zalo, hoặc tải ở mục Releases của kho github.com/{CFG['repo']} "
            "khi đã được mời) rồi bấm cài.")


def noi_tim():
    """Noi tim tep zip, theo thu tu: bien HATANGBIM_ZIP, Downloads, thu muc Zalo nhan tep, Desktop."""
    home = Path.home()
    env = os.environ.get("HATANGBIM_ZIP")
    return ([Path(env)] if env else []) + [home / "Downloads" / ZIP, home / "Documents" / "Zalo Received Files" / ZIP,
                                           home / "Desktop" / ZIP]


def cai_tu_zip(zp, dst, sha, exe):
    """Kiem SHA-256 cua tep zip, giai nen (chan Zip Slip), dua thu muc chua `exe` vao `dst`. Loi: RuntimeError."""
    h = hashlib.sha256()
    with open(zp, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    if h.hexdigest() != sha.lower():
        raise RuntimeError(f"SHA-256 của {Path(zp).name} không khớp bản đã ghim: tệp bị hỏng, bị thay, hoặc là phiên bản khác. Đã hủy.")
    tmp = Path(tempfile.mkdtemp(prefix="kuro-cai-"))
    try:
        ex = tmp / "x"
        with zipfile.ZipFile(zp) as z:
            for n in z.namelist():
                if not (ex / n).resolve().is_relative_to(ex.resolve()):
                    raise RuntimeError(f"Tệp zip có đường dẫn độc hại: {n}")
            z.extractall(ex)
        main = next(ex.rglob(exe), None)
        if not main:
            raise RuntimeError(f"Không thấy {exe} trong tệp zip.")
        dst = Path(dst)
        if dst.exists():
            shutil.rmtree(dst)   # loi neu app dang chay: bao nguoi dung dong app
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(main.parent), str(dst))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def trang_thai(extra=None):
    if cp.find_file(CFG, CFG["exe"]):
        cp.status(CFG, extra)
    cp.out({"ok": True, "phien_ban_goi": CFG["tag"].lstrip("vV"), "trang_thai": "chua_cai", "goi_y": ["install"],
            "thong_bao": "Chưa cài HaTangBIM. " + CACH_LAY + " Cài cho riêng bạn, không cần quyền admin, không gọi mạng.",
            **(extra or {})})


def cai():
    zp = next((p for p in noi_tim() if p.is_file()), None)
    if not zp:
        cp.out({"ok": False, "trang_thai": "loi", "goi_y": ["install"], "thong_bao": "Không thấy tệp zip để cài. " + CACH_LAY}, 1)
    try:
        cai_tu_zip(zp, cp.dest_dir(CFG), SHA256, CFG["exe"])
        (cp.dest_dir(CFG) / ".kuro-version").write_text(CFG["tag"].lstrip("vV"), encoding="utf-8")
    except PermissionError as e:
        cp.out({"ok": False, "trang_thai": "loi", "goi_y": ["install"],
                "thong_bao": f"Không ghi/xóa được thư mục cài (đóng HaTangBIM nếu đang mở rồi cài lại): {e}"}, 1)
    except (RuntimeError, OSError, zipfile.BadZipFile) as e:
        cp.out({"ok": False, "trang_thai": "loi", "goi_y": ["install"], "thong_bao": str(e)[:300]}, 1)
    trang_thai({"thong_bao": f"Đã cài HaTangBIM từ {zp} vào {cp.dest_dir(CFG)}."})


if __name__ == "__main__":
    cp.cfg_nhan.update({k: CFG[k] for k in ("nhan_cai", "nhan_go", "xac_nhan_go")})
    act = sys.argv[1] if len(sys.argv) > 1 else "status"
    if act == "status":
        trang_thai()
    elif act == "install":
        cai()
    else:
        cp.chay(CFG)   # uninstall va hanh dong la: dung chung
