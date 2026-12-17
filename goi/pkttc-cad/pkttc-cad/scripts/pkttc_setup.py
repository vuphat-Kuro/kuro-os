# -*- coding: utf-8 -*-
"""PKTTC CAD Standard: kiem tra trang thai, cai, cap nhat, nap nong va go plugin AutoCAD.
Chi dung thu vien chuan Python (Windows). Khong can quyen Admin.

    python pkttc_setup.py status                     kiem tra trang thai (chi doc)
    python pkttc_setup.py install [--no-fonts]       cai hoac cap nhat .bundle (hoan tac .old neu loi) + PKTTC.TextHub.bundle + nap kho font
    python pkttc_setup.py install --hot-shared       nap nhanh thu muc Shared/ (LISP/JSON/Templates/Fonts), khong dung DLL
    python pkttc_setup.py uninstall                  go ca 2 bundle (giu kho font, _backup)
    python pkttc_setup.py fonts-install              cai font TrueType Arial (4 TextStyle Arial chuan) tu kho cho nguoi dung hien tai (HKCU), thuong khong can
    python pkttc_setup.py fontstore [--set DIR]      xem hoac dat thu muc kho font (%LOCALAPPDATA%\\PKTTC\\fontstore.txt)

Goi gom 2 bundle cai cung luc: PKTTC.CAD.bundle (chuan PT-CAD, LISP, lenh PKCAD_*) va PKTTC.TextHub.bundle (Convert Font),
phan TextHub + kho font 360 tep nam o ../texthub-cad (texthub_setup.py). Thieu thu muc do thi chi cai/gop duoc phan PKTTC.CAD.
Tuy chon thu nghiem: --target THU_MUC (mac dinh %APPDATA%\\Autodesk\\ApplicationPlugins).
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAYLOAD = HERE.parent / "payload"
BUNDLE = "PKTTC.CAD.bundle"
OLD_BUNDLE = "PKTTC.CAD.old"
DLL_RELS = [
    Path("Contents") / "Win_net48" / "Pkttc.Cad.dll",
    Path("Contents") / "Win_net8" / "Pkttc.Cad.dll",
]
NAM = {"R22.0": 2018, "R23.0": 2019, "R23.1": 2020, "R24.0": 2021, "R24.1": 2022, "R24.2": 2023, "R24.3": 2024, "R25.0": 2025, "R25.1": 2026, "R26.0": 2027}


def default_target():
    return Path(os.environ.get("APPDATA", "")) / "Autodesk" / "ApplicationPlugins"


def series_key(s):
    m = re.fullmatch(r"R?(\d+)\.(\d+)", (s or "").strip())
    return (int(m.group(1)), int(m.group(2))) if m else None


def ver_key(v):
    try:
        return tuple(int(x) for x in re.findall(r"\d+", v or "")[:4])
    except ValueError:
        return ()


def bundle_info(bundle_dir):
    x = Path(bundle_dir) / "PackageContents.xml"
    if not x.is_file():
        return None
    root = ET.parse(str(x)).getroot()
    info = {"phien_ban": root.get("AppVersion", ""), "ho_tro": []}
    for comp in root.iter("Components"):
        rr = comp.find("RuntimeRequirements")
        if rr is None:
            continue
        lo, hi = series_key(rr.get("SeriesMin")), series_key(rr.get("SeriesMax"))
        if lo and hi:
            info["ho_tro"].append({
                "tu": rr.get("SeriesMin"),
                "den": rr.get("SeriesMax"),
                "nen_tang": rr.get("Platform", ""),
                "module": [e.get("ModuleName") for e in comp.iter("ComponentEntry")],
            })
    return info


def verify_manifest(bundle_dir, prefix=None):
    """Kiem SHA-256 theo MANIFEST.txt. Neu co prefix, chi kiem cac tep bat dau bang prefix."""
    bad = []
    mf = Path(bundle_dir) / "MANIFEST.txt"
    if not mf.is_file():
        return ["MANIFEST.txt"]
    for line in mf.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([0-9A-Fa-f]{64})\s+(.+)$", line)
        if not m:
            continue
        rel = m.group(2).strip()
        if prefix and not rel.startswith(prefix):
            continue
        f = Path(bundle_dir) / rel
        if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest().upper() != m.group(1).upper():
            bad.append(rel)
    return bad


def detect_autocad():
    found, seen = [], set()
    try:
        import winreg
    except ImportError:
        return found

    def val(k, name):
        try:
            return winreg.QueryValueEx(k, name)[0]
        except OSError:
            return ""

    for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
        try:
            root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Autodesk\AutoCAD", 0, winreg.KEY_READ | view)
        except OSError:
            continue
        i = 0
        while True:
            try:
                series = winreg.EnumKey(root, i)
            except OSError:
                break
            i += 1
            if not series_key(series):
                continue
            try:
                sk = winreg.OpenKey(root, series, 0, winreg.KEY_READ | view)
            except OSError:
                continue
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
                name, loc = val(pk, "ProductName"), val(pk, "AcadLocation")
                if not name or (series, loc) in seen:
                    continue
                seen.add((series, loc))
                found.append({
                    "series": series,
                    "nam": NAM.get(series),
                    "ten": name,
                    "thu_muc": loc,
                    "co_acad_exe": bool(loc) and (Path(loc) / "acad.exe").is_file(),
                })
    return found


def evaluate(cads, support):
    out = []
    # Ho tro .NET tu R23.1 (2020) tro len; R22.0 chi nap LISP
    dotnet_ranges = [s for s in support if any((m or "").lower().endswith(".dll") for m in s.get("module", []))]
    ranges = dotnet_ranges or support
    for c in cads:
        k = series_key(c["series"])
        ok = bool(k) and any(series_key(s["tu"]) <= k <= series_key(s["den"]) for s in ranges)
        ly_do = ""
        if " LT" in (c["ten"] or "") or c["ten"].startswith("AutoCAD LT"):
            ok, ly_do = False, "AutoCAD LT khong ho tro plugin .NET/AutoLISP mo rong."
        elif not ok:
            ly_do = "Chua ho tro .NET DLL cho %s (%s)." % (c["series"], c["ten"])
        d = dict(c)
        d["ho_tro"], d["ly_do"] = ok, ly_do
        out.append(d)
    return out


def acad_running():
    try:
        r = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq acad.exe", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=20,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return [int(m.group(1)) for m in re.finditer(r'"acad\.exe","(\d+)"', r.stdout, re.I)]
    except (OSError, subprocess.SubprocessError):
        return []


def dll_locked(bundle_dir):
    for rel in DLL_RELS:
        p = Path(bundle_dir) / rel
        if not p.is_file():
            continue
        try:
            with open(str(p), "r+b"):
                pass
        except PermissionError:
            return True
        except OSError:
            pass
    return False


def _rmtree(p):
    if not Path(p).exists():
        return

    def _w(fn, path, _exc):
        try:
            os.chmod(path, 0o700)
            fn(path)
        except OSError:
            pass

    shutil.rmtree(str(p), onerror=_w)


def _texthub():
    """Nap texthub_setup.py (TextHub + kho font, cung goi). Ban skill trong brain cung ke ben: ../texthub-cad/scripts."""
    c = HERE.parent.parent / "texthub-cad" / "scripts"
    if not (c / "texthub_setup.py").is_file():
        return None
    sys.path.insert(0, str(c))
    try:
        import texthub_setup
    except ImportError:
        return None
    return texthub_setup


def fonts_status(th):
    dirs = th.store_dirs()
    out = []
    for n in th.FONTS_NEEDED:
        f = th.find_font_file(n, dirs)
        out.append({"ten": n, "da_cai": th.font_installed(n), "co_trong_kho": bool(f), "tep_trong_kho": str(f) if f else ""})
    return out


NO_TEXTHUB = {"ok": False, "thong_bao": "Thieu thu muc texthub-cad canh pkttc-cad (phan Convert Font va kho font cua goi). Cap nhat Kuro bang cap-nhat.bat."}


def status(target):
    pay = bundle_info(PAYLOAD / BUNDLE)
    res = {
        "cong_cu": "PKTTC CAD Standard",
        "id": "pkttc-cad",
        "phien_ban_goi": pay["phien_ban"] if pay else "",
        "trang_thai": "loi",
        "thong_bao": "",
        "goi_y": [],
    }
    if not pay:
        res["thong_bao"] = "Goi hong: khong thay payload\\%s." % BUNDLE
        return res

    bad = verify_manifest(PAYLOAD / BUNDLE)
    res["ho_tro_series"] = pay["ho_tro"]
    cads = evaluate(detect_autocad(), pay["ho_tro"])
    res["autocad"] = cads

    target_p = Path(target)
    inst_dir = target_p / BUNDLE
    inst = bundle_info(inst_dir)
    res["cai_dat"] = {
        "thu_muc": str(inst_dir),
        "phien_ban": inst["phien_ban"] if inst else "",
        "co_ban_cu_de_hoan_tac": (target_p / OLD_BUNDLE).exists(),
    }
    pids = acad_running()
    locked = dll_locked(inst_dir) if inst else False
    res["autocad_dang_chay"] = pids
    res["dll_dang_bi_dung"] = locked
    th = _texthub()
    tst = th.status(target) if th else None
    res["texthub"] = ({k: tst.get(k) for k in ("trang_thai", "phien_ban_goi", "cai_dat", "thong_bao")} if tst
                      else {"trang_thai": "thieu_goi", "thong_bao": NO_TEXTHUB["thong_bao"]})
    if th:
        res["kho_font"] = th.fontstore_state()
        res["kho_font_da_cai"] = th.khofont_da_cai()
        res["font_can_thiet"] = fonts_status(th)
    else:
        res["kho_font"] = {"thu_muc": [], "ton_tai": []}
        res["font_can_thiet"] = []
        res["goi_y"].append("cai_texthub")

    if bad:
        res["thong_bao"] = "Goi nguon bi sua hoac thieu tep (MANIFEST khong khop): " + ", ".join(bad[:10])
        return res

    sup = [c for c in cads if c["ho_tro"]]
    if not cads:
        res["trang_thai"], res["thong_bao"] = "khong_co_autocad", "Khong thay AutoCAD day du tren may nay."
    elif not sup:
        res["trang_thai"] = "khong_ho_tro"
        res["thong_bao"] = "Cac ban AutoCAD tren may chua duoc ho tro: " + "; ".join(c["ly_do"] for c in cads if c["ly_do"])
    elif not inst:
        res["trang_thai"], res["thong_bao"] = "chua_cai", "Chua cai PKTTC.CAD.bundle vao AutoCAD."
        res["goi_y"].append("install")
    else:
        a, b = ver_key(inst["phien_ban"]), ver_key(pay["phien_ban"])
        if a < b:
            res["trang_thai"], res["thong_bao"] = "co_ban_moi", "Da cai %s, goi co ban moi %s." % (inst["phien_ban"], pay["phien_ban"])
            res["goi_y"].append("install")
        elif a == b:
            res["trang_thai"], res["thong_bao"] = "da_cai", "Da cai ban %s (83 AutoLISP + .NET 4.8/8.0)." % inst["phien_ban"]
        else:
            res["trang_thai"], res["thong_bao"] = "da_cai_ban_moi_hon", "May dang co ban %s moi hon goi (%s)." % (inst["phien_ban"], pay["phien_ban"])

    if tst and tst["trang_thai"] in ("chua_cai", "co_ban_moi") and res["trang_thai"] in ("da_cai", "co_ban_moi"):
        res["trang_thai"] = "co_ban_moi"
        res["thong_bao"] += " Phan Convert Font (TextHub): " + tst["thong_bao"]
        res["goi_y"].append("install")
    locked = locked or bool(tst and tst.get("dll_dang_bi_dung"))
    if res["goi_y"] and (pids and locked):
        res["can_dong_autocad_de_cai"] = True
        res["thong_bao"] += " AutoCAD dang mo va giu DLL: luu & dong AutoCAD roi cap nhat (hoac dung --hot-shared neu chi doi LISP/JSON)."
    if th and res["trang_thai"] in ("da_cai", "co_ban_moi"):
        if not res["kho_font_da_cai"]["da_cai"]:
            res["goi_y"].append("install")
        elif not res["kho_font"]["ton_tai"]:
            res["goi_y"].append("fontstore")
        if any(f["co_trong_kho"] and not f["da_cai"] for f in res["font_can_thiet"]):
            res["goi_y"].append("fonts-install")
    res["goi_y"] = list(dict.fromkeys(res["goi_y"]))
    return res


def _tu_choi_ha_cap(dst, pay, force):
    """Ban dang cai moi hon goi: tu choi (tru khi --force) de khong de mat ban moi. None = duoc cai."""
    cur = bundle_info(dst)
    if force or not cur or ver_key(cur["phien_ban"]) <= ver_key(pay["phien_ban"]):
        return None
    return {
        "ok": False,
        "ha_cap": True,
        "thong_bao": "May dang co ban %s moi hon goi (%s): khong cai de tranh ha cap. Them --force neu chu y ha cap." % (cur["phien_ban"], pay["phien_ban"]),
    }


def install_hot_shared(target, force=False):
    """Duong #3: Chi dong bo thu muc Contents/Shared/ + VERSION + MANIFEST, khong dung DLL dang bi khoa."""
    src_bundle = PAYLOAD / BUNDLE
    pay = bundle_info(src_bundle)
    if not pay:
        return {"ok": False, "thong_bao": "Goi hong: khong thay payload."}
    bad = verify_manifest(src_bundle, prefix="Contents/Shared/")
    if bad:
        return {"ok": False, "thong_bao": "Goi nguon loi Shared: " + ", ".join(bad[:10])}

    dst = Path(target) / BUNDLE
    if not dst.is_dir():
        return {"ok": False, "thong_bao": "Chua cai PKTTC.CAD.bundle nen khong the --hot-shared. Hay chay install day du truoc."}
    tu_choi = _tu_choi_ha_cap(dst, pay, force)
    if tu_choi:
        return tu_choi

    src_shared = src_bundle / "Contents" / "Shared"
    dst_shared = dst / "Contents" / "Shared"
    if dst_shared.exists():
        _rmtree(dst_shared)
    shutil.copytree(str(src_shared), str(dst_shared))
    for meta_file in ("VERSION", "MANIFEST.txt", "PackageContents.xml"):
        if (src_bundle / meta_file).is_file():
            shutil.copy2(str(src_bundle / meta_file), str(dst / meta_file))

    bad_shared = verify_manifest(dst, prefix="Contents/Shared/")
    if bad_shared:
        return {"ok": False, "thong_bao": "Shared sau khi chep khong khop SHA-256: " + ", ".join(bad_shared[:10])}

    return {
        "ok": True,
        "che_do": "hot_shared",
        "phien_ban": pay["phien_ban"],
        "thu_muc": str(dst),
        "thong_bao": "Da nap nong Shared (83 AutoLISP + JSON + Templates + SHX). Go PKCAD_RELOAD trong AutoCAD dang mo de nhan ngay.",
    }


def install(target, with_fonts=True, hot_shared=False, force=False):
    if hot_shared:
        return install_hot_shared(target, force)

    src_bundle = PAYLOAD / BUNDLE
    pay = bundle_info(src_bundle)
    if not pay:
        return {"ok": False, "thong_bao": "Goi hong: khong thay payload."}
    bad = verify_manifest(src_bundle)
    if bad:
        return {"ok": False, "thong_bao": "Goi nguon bi sua hoac thieu tep (MANIFEST khong khop): " + ", ".join(bad[:10])}

    cads = evaluate(detect_autocad(), pay["ho_tro"])
    if not any(c["ho_tro"] for c in cads) and Path(target) == default_target():
        return {"ok": False, "thong_bao": "Khong co ban AutoCAD ho tro (.NET R23.1+). " + " ".join(c["ly_do"] for c in cads if c["ly_do"])}

    target_p = Path(target)
    dst, old = target_p / BUNDLE, target_p / OLD_BUNDLE
    tu_choi = _tu_choi_ha_cap(dst, pay, force)
    if tu_choi:
        return tu_choi
    cur = bundle_info(dst)
    if cur and dll_locked(dst):
        return {
            "ok": False,
            "can_dong_autocad": True,
            "thong_bao": "AutoCAD dang giu Pkttc.Cad.dll. Hay luu & dong AutoCAD roi cai/cap nhat lai (hoac dung --hot-shared).",
        }

    target_p.mkdir(parents=True, exist_ok=True)
    moved = False
    try:
        if old.exists():
            _rmtree(old)
        if dst.exists():
            dst.rename(old)
            moved = True
        shutil.copytree(str(src_bundle), str(dst))
        bad2 = verify_manifest(dst)
        if bad2:
            raise RuntimeError("Tep sau khi chep khong khop SHA-256: " + ", ".join(bad2[:10]))
    except Exception as e:
        _rmtree(dst)
        if moved and old.exists():
            old.rename(dst)
        return {"ok": False, "thong_bao": "Loi khi cai: %s%s" % (e, ". Da khoi phuc ban cu." if moved else "")}

    out = {
        "ok": True,
        "phien_ban": pay["phien_ban"],
        "ban_cu": cur["phien_ban"] if cur else "",
        "thu_muc": str(dst),
        "thong_bao": "Da cai PKTTC CAD Standard %s. Mo lai AutoCAD de tu nap (go PKCAD_ABOUT hoac ??)." % pay["phien_ban"],
    }
    if target_p == default_target():
        try:
            src_marker = Path(os.environ.get("LOCALAPPDATA", "")) / "PKTTC" / "pkttc_cad_source.txt"
            src_marker.parent.mkdir(parents=True, exist_ok=True)
            src_marker.write_text(str(PAYLOAD) + "\n", encoding="utf-8")
        except OSError:
            pass
    th = _texthub()
    if not th:
        out["texthub"] = NO_TEXTHUB
        out["thong_bao"] += " " + NO_TEXTHUB["thong_bao"]
        return out
    r = th.install(target, with_fonts=with_fonts)       # PKTTC.TextHub.bundle + kho font (da co thi bo qua)
    out["texthub"] = {k: r.get(k) for k in ("ok", "phien_ban", "ban_cu", "thong_bao")}
    for k in ("kho_font", "font_chua_cai"):
        if k in r:
            out[k] = r[k]
    out["thong_bao"] += " " + (r.get("thong_bao") or "")
    if not r.get("ok"):
        out["ok"] = False
        out["can_dong_autocad"] = bool(r.get("can_dong_autocad"))
    return out


def uninstall(target):
    target_p = Path(target)
    dst, old = target_p / BUNDLE, target_p / OLD_BUNDLE
    if dst.exists() and dll_locked(dst):
        return {"ok": False, "can_dong_autocad": True, "thong_bao": "AutoCAD dang giu Pkttc.Cad.dll. Dong AutoCAD roi go."}
    _rmtree(dst)
    _rmtree(old)
    th = _texthub()
    r = th.uninstall(target) if th else {"ok": True}
    if not r.get("ok"):
        return r
    return {"ok": not dst.exists(), "thong_bao": "Da go PKTTC.CAD.bundle va PKTTC.TextHub.bundle (neu co). Giu lai: kho font, fontstore.txt va _backup."}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lenh", choices=["status", "install", "uninstall", "fontstore", "fonts-install"])
    ap.add_argument("--target", default=str(default_target()))
    ap.add_argument("--set", dest="set_dir", default=None)
    ap.add_argument("--no-fonts", action="store_true")
    ap.add_argument("--hot-shared", action="store_true")
    ap.add_argument("--force", action="store_true", help="cho phep cai de ban cu hon len ban dang cai")
    ap.add_argument("--font", action="append", default=None)
    a = ap.parse_args(argv)

    th = _texthub() if a.lenh in ("fontstore", "fonts-install") else None
    if a.lenh in ("fontstore", "fonts-install") and not th:
        r = NO_TEXTHUB
    elif a.lenh == "status":
        r = status(a.target)
    elif a.lenh == "install":
        r = install(a.target, with_fonts=not a.no_fonts, hot_shared=a.hot_shared, force=a.force)
    elif a.lenh == "uninstall":
        r = uninstall(a.target)
    elif a.lenh == "fonts-install":
        r = th.fonts_install(a.font)
    else:
        r = th.fontstore(a.set_dir)

    sys.stdout.buffer.write((json.dumps(r, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return 0 if r.get("ok", r.get("trang_thai") != "loi") else 1


if __name__ == "__main__":
    sys.exit(main())
