# -*- coding: utf-8 -*-
r"""Chuyển việc giữa các máy Kuro qua một thư mục trên ổ X (specs/010). Không cần máy chủ: mỗi việc là MỘT phiếu .md
(đường dẫn tệp + tóm tắt + cần kiểm + trạng thái + lịch sử); Kuro mỗi máy quét, pet báo.

- Thư mục chung cố định: NGHIA\99_TEMP\00_CHUYEN_VIEC. Mỗi người một thư mục con = tên đã khai, bỏ dấu (tự tạo khi khai
  tên hoặc khi ổ X nối lại). Phiếu gửi cho ai nằm trong thư mục người đó; tệp chép kèm ở <người nhận>\<mã phiếu>\.
- Danh tính: KURO_TEN (tự khai trong Cài đặt); so tên bỏ dấu, hoa thường, danh xưng ("anh Nghĩa" = "nghia").
- Trạng thái: cho_kiem -> dang_kiem -> duyet | tra_lai; người nhận đổi, người gửi "gửi lại" về cho_kiem.
- Chỉ ghi trong thư mục chung (thuộc thư mục ngoại lệ NGHIA). KHÔNG BAO GIỜ xoá phiếu hay tệp.
- Ổ mạng không vào được (ở nhà): kiểm tồn tại trong luồng phụ có hạn giờ, không treo Kuro.
"""
import json
import os
import re
import shutil
import threading
import unicodedata
import uuid
from datetime import datetime
from pathlib import Path

import config

MAC_DINH_DIR = r"\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\NGHIA\99_TEMP\00_CHUYEN_VIEC"
DANH_BA_FILE = "DANH_BA.md"
TRANG_THAI = {"cho_kiem": "Chờ kiểm", "dang_kiem": "Đang kiểm", "duyet": "Duyệt", "tra_lai": "Trả lại"}
TOI_DA_CHEP = 200 * 1024 * 1024
DANH_XUNG = {"anh", "chi", "em", "co", "chu", "bac", "ong", "ba", "a", "c", "e", "sep", "thay"}
DA_BAO = config.STATE / "giao-viec-da-bao.json"
THONG_BAO_DIR_NAME = "00_THONG_BAO"
DA_BAO_TB = config.STATE / "thong-bao-da-bao.json"
LICH_SU_TB = config.STATE / "lich-su-thong-bao.jsonl"
_TB_KHOI_DONG_DA_BAO = False
DESC = ("CHUYỂN VIỆC cho đồng nghiệp kiểm qua ổ X (phiếu chỉ chứa đường dẫn tệp). hanh_dong: "
        "danh_sach (liệt kê đúng tên thư mục chuẩn dùng dấu _ và danh bạ DANH_BA.md trên 00_CHUYEN_VIEC để không chuyển nhầm người) | "
        "gui (tieu_de, nguoi_nhan: đúng tên đồng nghiệp không phải mình, khớp thư mục/danh bạ trong 00_CHUYEN_VIEC, tep: danh sách đường dẫn tệp kết quả, tom_tat, can_kiem) | "
        "xem (hộp việc của tôi) | cap_nhat (id, trang_thai: dang_kiem|duyet|tra_lai, ghi_chu - chỉ người nhận) | "
        "gui_lai (id, ghi_chu - người gửi sửa xong gửi lại). Kiểm phiếu: đọc tệp phiếu + từng tệp trong mục Tệp, kiểm theo "
        "skill ngành, rồi cap_nhat duyet hoặc tra_lai kèm ghi chú cụ thể.")


class LoiGiaoViec(ValueError):
    pass


def thu_muc() -> Path:
    # KURO_GIAO_VIEC_DIR chỉ để test (thư mục tạm); Cài đặt không còn ô này
    return Path(os.getenv("KURO_GIAO_VIEC_DIR", "").strip().strip('"') or MAC_DINH_DIR)


def ten_toi() -> str:
    if os.getenv("KURO_MCP_RELOAD_ENV") == "1" and not os.getenv("KURO_GIAO_VIEC_DIR"):
        env_file = config.ROOT / ".env"
        if env_file.is_file():
            try:
                from dotenv import dotenv_values
                vals = dotenv_values(env_file)
                if "KURO_TEN" in vals:
                    return (vals.get("KURO_TEN") or "").strip()
            except Exception:
                pass
    return os.getenv("KURO_TEN", "").strip()


def chuan_ten(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower().replace("đ", "d"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    tu = re.findall(r"[a-z0-9]+", s)
    while len(tu) > 1 and tu[0] in DANH_XUNG:
        tu = tu[1:]
    return " ".join(tu)


def ten_thu_muc(ten: str) -> str:
    """Tên thư mục chuẩn của một người: không dấu, nối từ bằng '_' ("Nghĩa Kiều" -> "Nghia_Kieu")."""
    s = unicodedata.normalize("NFD", (ten or "").replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return "_".join(re.findall(r"[A-Za-z0-9]+", s))


def thu_muc_lam_viec(ten: str | None = None) -> Path | None:
    """Thư mục nháp/làm việc đồng nhất trong 99_TEMP\\<Ten_Chuan>\\ (fallback COMPUTERNAME nếu chưa khai tên)."""
    ten_chuan = ten_thu_muc((ten if ten is not None else ten_toi()) or os.getenv("COMPUTERNAME", ""))
    if not ten_chuan:
        return None
    return thu_muc().parent / ten_chuan


def cung_nguoi(a: str, b: str) -> bool:
    return bool(chuan_ten(a)) and chuan_ten(a) == chuan_ten(b)


def vao_duoc(p: Path, han: float = 3.0) -> bool:
    """p.is_dir() trong luồng phụ: ổ mạng không tới được thì Windows có thể treo hàng chục giây."""
    kq = []
    t = threading.Thread(target=lambda: kq.append(p.is_dir()), daemon=True)
    t.start()
    t.join(han)
    return bool(kq and kq[0])


def _la_o_mang(p: Path) -> bool:
    """Tệp đã nằm trên ổ mạng (UNC hoặc ổ map) thì người nhận mở được, không cần chép."""
    s = str(p)
    if s.startswith("\\\\"):
        return True
    o = os.path.splitdrive(s)[0]
    if os.name == "nt" and len(o) == 2:
        import ctypes
        return ctypes.windll.kernel32.GetDriveTypeW(o + "\\") == 4   # DRIVE_REMOTE
    return False


def _bay_gio() -> str:
    return f"{datetime.now():%Y-%m-%d %H:%M}"


def _mot_dong(s: str, n: int = 200) -> str:
    return " ".join(str(s or "").split())[:n]


# ---------- đọc / ghi phiếu ----------
def doc_phieu(p: Path) -> tuple[dict, str]:
    txt = p.read_text(encoding="utf-8", errors="replace")
    m = re.match(r"---\n(.*?)\n---\n?", txt, re.S)
    if not m:
        raise LoiGiaoViec(f"Phiếu hỏng: {p.name}")
    fm = dict(re.findall(r"^(\w+):[ \t]*(.*)$", m.group(1), re.M))
    return fm, txt[m.end():]


def _ghi_phieu(p: Path, fm: dict, than: str) -> None:
    dau = "\n".join(f"{k}: {_mot_dong(fm[k])}" for k in ("id", "tieu_de", "nguoi_gui", "nguoi_nhan", "trang_thai", "tao", "cap_nhat"))
    p.write_text(f"---\n{dau}\n---\n{than}", encoding="utf-8")


def _them_vao_muc(than: str, muc: str, dong: str) -> str:
    """Thêm 1 dòng vào cuối mục '## muc' (tạo mục nếu chưa có)."""
    i = than.find(f"\n## {muc}")
    if i < 0:
        return than.rstrip("\n") + f"\n\n## {muc}\n{dong}\n"
    j = than.find("\n## ", i + 1)
    j = len(than) if j < 0 else j
    return than[:j].rstrip("\n") + f"\n{dong}\n" + than[j:]


def _can_ten() -> str:
    me = ten_toi()
    if not me:
        raise LoiGiaoViec("Chưa khai tên: vào ⚙ Cài đặt, mục Chuyển việc, điền 'Tên của bạn' (vd Phát) rồi gửi lại.")
    return me


def _can_thu_muc(tao: bool = False) -> Path:
    d = thu_muc()
    if config.la_kho_mang(d):
        raise LoiGiaoViec(f"Thư mục giao việc nằm trong vùng kho mạng chỉ đọc: {d}. Dùng thư mục trong NGHIA.")
    if not vao_duoc(d):
        if tao and vao_duoc(d.parent):
            d.mkdir(exist_ok=True)
        else:
            raise LoiGiaoViec(f"Không vào được thư mục giao việc {d} (máy chưa nối mạng công ty / ổ X?).")
    return d


def _tach_cot_md(line: str) -> list[str]:
    raw = line.strip()
    if raw.startswith("|"):
        raw = raw[1:]
    if raw.endswith("|"):
        raw = raw[:-1]
    return [c.replace("\\|", "|").strip() for c in re.split(r"(?<!\\)\|", raw)]


def doc_danh_ba(d: Path) -> dict[str, dict]:
    """Đọc bảng danh bạ từ 00_CHUYEN_VIEC\\DANH_BA.md; trả về {thu_muc: info}."""
    f = d / DANH_BA_FILE
    if not f.is_file():
        return {}
    try:
        lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return {}
    out: dict[str, dict] = {}
    for line in lines:
        s = line.strip()
        if not s.startswith("|"):
            continue
        cols = _tach_cot_md(s)
        if len(cols) < 2:
            continue
        c0 = cols[0]
        if not c0 or c0.lower().startswith("thư mục") or set(c0) <= set("-: "):
            continue
        cols += [""] * (6 - len(cols))
        bd = [x.strip() for x in re.split(r"[,;]+", cols[2]) if x.strip()]
        out[c0] = {
            "thu_muc": c0,
            "ten_kuro": cols[1],
            "biet_danh": bd,
            "ma_may": cols[3],
            "ghi_chu": cols[4],
            "cap_nhat": cols[5],
        }
    return out


def _o_md(val: str) -> str:
    return " ".join(str(val or "").split()).replace("|", "\\|")


def cap_nhat_danh_ba(d: Path, ten_chuan: str = "", ten_kuro: str = "", ma_may: str = "",
                     biet_danh: list[str] | None = None, ghi_chu: str = "") -> Path:
    """Đồng bộ 00_CHUYEN_VIEC\\DANH_BA.md với các thư mục hiện có; giữ nguyên biệt danh & ghi chú đã điền tay."""
    db = doc_danh_ba(d)
    for fn in danh_sach_nguoi_nhan(d):
        db.setdefault(fn, {
            "thu_muc": fn,
            "ten_kuro": fn.replace("_", " "),
            "biet_danh": [],
            "ma_may": "",
            "ghi_chu": "",
            "cap_nhat": "",
        })
    if ten_chuan:
        cur = db.get(ten_chuan) or {
            "thu_muc": ten_chuan,
            "ten_kuro": "",
            "biet_danh": [],
            "ma_may": "",
            "ghi_chu": "",
            "cap_nhat": "",
        }
        if (ten_kuro or "").strip():
            cur["ten_kuro"] = ten_kuro.strip()
        elif not cur.get("ten_kuro"):
            cur["ten_kuro"] = ten_chuan.replace("_", " ")
        if (ma_may or "").strip():
            cur["ma_may"] = ma_may.strip()
        merged_bd: list[str] = []
        seen_bd: set[str] = set()
        for item in [*(cur.get("biet_danh") or []), *(biet_danh or [])]:
            t = str(item or "").strip()
            k = chuan_ten(t)
            if t and k not in seen_bd:
                seen_bd.add(k)
                merged_bd.append(t)
        cur["biet_danh"] = merged_bd
        if (ghi_chu or "").strip():
            cur["ghi_chu"] = ghi_chu.strip()
        cur["cap_nhat"] = datetime.now().strftime("%Y-%m-%d")
        db[ten_chuan] = cur

    header = [
        "# DANH BẠ CHUYỂN VIỆC & THƯ MỤC LÀM VIỆC (`99_TEMP`)",
        "",
        "- Mỗi người dùng **một tên thư mục chuẩn duy nhất** (không dấu, nối bằng `_`) cho cả `99_TEMP\\<Ten_Chuan>\\` (thư mục làm việc/nháp) và `99_TEMP\\00_CHUYEN_VIEC\\<Ten_Chuan>\\` (hộp chuyển việc).",
        "- Kuro tự thêm/cập nhật dòng của máy mình khi khai **Tên của bạn** hoặc bấm **Kiểm tra kết nối**. Có thể sửa tay cột `Tên gọi khác` (cách nhau bằng dấu phẩy) và `Vai trò / Ghi chú`; Kuro luôn giữ nguyên các nội dung bạn đã điền.",
        "",
        "| Thư mục chuẩn | Tên trong Kuro | Tên gọi khác | Mã máy | Vai trò / Ghi chú | Cập nhật |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    rows = []
    for key in sorted(db):
        r = db[key]
        rows.append(
            "| " + " | ".join([
                _o_md(r.get("thu_muc") or key),
                _o_md(r.get("ten_kuro") or ""),
                _o_md(", ".join(r.get("biet_danh") or [])),
                _o_md(r.get("ma_may") or ""),
                _o_md(r.get("ghi_chu") or ""),
                _o_md(r.get("cap_nhat") or ""),
            ]) + " |"
        )
    out_path = d / DANH_BA_FILE
    out_path.write_text("\n".join(header + rows) + "\n", encoding="utf-8")
    return out_path


def tep_nhan_su(d: Path | None = None) -> Path:
    """Đường dẫn NHAN_SU_KTTC.csv trong 00_QUY_TAC_CHUNG\\NHAN_SU_PHONG_KTTC (suy tương đối từ 00_CHUYEN_VIEC)."""
    base = d if d is not None else thu_muc()
    return base.parent.parent / "00_QUY_TAC_CHUNG" / "NHAN_SU_PHONG_KTTC" / "NHAN_SU_KTTC.csv"


def doc_nhan_su(d: Path | None = None) -> list[dict]:
    """Đọc danh sách nhân sự phòng KT-TC từ NHAN_SU_KTTC.csv (bỏ người đã nghỉ việc)."""
    import csv
    import io
    f = tep_nhan_su(d)
    if not vao_duoc(f.parent) or not f.is_file():
        return []
    out = []
    try:
        raw = f.read_bytes()
        try:
            txt = raw.decode("utf-8-sig")
        except UnicodeDecodeError:   # Excel lưu "CSV (Comma delimited)" = bảng mã ANSI cp1258 (dấu tổ hợp)
            txt = unicodedata.normalize("NFC", raw.decode("cp1258", errors="replace"))
        dau = txt.split("\n", 1)[0]   # Excel vùng Việt Nam lưu dấu phân cách ';'
        for r in csv.DictReader(io.StringIO(txt, newline=""), delimiter=";" if dau.count(";") > dau.count(",") else ","):
            tm = (r.get("thu_muc_kuro") or "").strip()
            ht = (r.get("ho_ten") or "").strip()
            tt = (r.get("trang_thai") or "DANG_LAM").strip().upper()
            if not tm or not ht or tt == "NGHI_VIEC":
                continue
            out.append({
                "ma_nv": (r.get("ma_nv") or "").strip(),
                "thu_muc_kuro": tm,
                "ho_ten": ht,
                "chuc_danh": (r.get("chuc_danh") or "").strip(),
                "to_chuyen_mon": (r.get("to_chuyen_mon") or "").strip(),
                "trang_thai": tt,
            })
    except (OSError, csv.Error):
        return []
    return out


def anh_xa_nhan_su(ten_nhap: str, d: Path | None = None) -> dict:
    """Đối chiếu tên nhập trong Cài đặt (KURO_TEN) với NHAN_SU_KTTC.csv theo 3 bậc."""
    raw = (ten_nhap or "").strip()
    if not raw:
        return {"trang_thai": "rong", "nhan_su": None, "ung_vien": [], "thu_muc_chuan": "", "thong_bao": "Chưa nhập Tên của bạn."}
    ds = doc_nhan_su(d)
    if not ds:
        tm = ten_thu_muc(raw)
        return {"trang_thai": "khong_co_ds", "nhan_su": None, "ung_vien": [], "thu_muc_chuan": tm, "thong_bao": ""}
    raw_up = raw.upper()
    k = chuan_ten(raw)
    k_tu = k.split()

    # Bac 1: Khop chinh xac ma_nv hoac thu_muc_kuro
    for r in ds:
        if (r["ma_nv"] and r["ma_nv"].upper() == raw_up) or chuan_ten(r["thu_muc_kuro"]) == k:
            return {
                "trang_thai": "khop", "nhan_su": r, "ung_vien": [r], "thu_muc_chuan": r["thu_muc_kuro"],
                "thong_bao": f"Đã xác nhận: {r['ho_ten']} ({r['ma_nv']} - {r['chuc_danh']}) -> thư mục {r['thu_muc_kuro']}",
            }
    # Bac 2: Khop chinh xac ho_ten khong dau (2 nguoi trung ho ten bo dau thi bao trung, khong lay nguoi dung truoc)
    khop = [r for r in ds if chuan_ten(r["ho_ten"]) == k]
    if len({r["thu_muc_kuro"] for r in khop}) == 1:
        r = khop[0]
        return {
            "trang_thai": "khop", "nhan_su": r, "ung_vien": [r], "thu_muc_chuan": r["thu_muc_kuro"],
            "thong_bao": f"Đã xác nhận: {r['ho_ten']} ({r['ma_nv']} - {r['chuc_danh']}) -> thư mục {r['thu_muc_kuro']}",
        }
    if khop:
        names = ", ".join(f"{c['ho_ten']} ({c['ma_nv']})" for c in khop[:5])
        return {
            "trang_thai": "trung", "nhan_su": None, "ung_vien": khop, "thu_muc_chuan": "",
            "thong_bao": f"Tên '{raw}' trùng {len(khop)} người trong phòng: {names}. Vui lòng nhập mã nhân viên của bạn.",
        }
    # Bac 3: Khop tap tu (ho tro dao ho ten nhu 'Nghia Kieu' hoac ten ngan)
    cands = []
    if k_tu:
        for r in ds:
            ht_tu = set(chuan_ten(r["ho_ten"]).split())
            tm_tu = set(chuan_ten(r["thu_muc_kuro"]).split())
            if set(k_tu) <= ht_tu or set(k_tu) <= tm_tu:
                cands.append(r)
    if len(cands) == 1:
        r = cands[0]
        return {
            "trang_thai": "khop", "nhan_su": r, "ung_vien": cands, "thu_muc_chuan": r["thu_muc_kuro"],
            "thong_bao": f"Đã xác nhận: {r['ho_ten']} ({r['ma_nv']} - {r['chuc_danh']}) -> thư mục {r['thu_muc_kuro']}",
        }
    if len(cands) > 1:
        names = ", ".join(f"{c['ho_ten']} ({c['ma_nv']})" for c in cands[:5])
        return {
            "trang_thai": "trung", "nhan_su": None, "ung_vien": cands, "thu_muc_chuan": "",
            "thong_bao": f"Tên '{raw}' trùng {len(cands)} người trong phòng: {names}. Vui lòng chọn đúng tên trong danh sách.",
        }
    tm = ten_thu_muc(raw)
    return {
        "trang_thai": "ngoai_ds", "nhan_su": None, "ung_vien": [], "thu_muc_chuan": tm,
        "thong_bao": f"'{raw}' chưa có trong NHAN_SU_KTTC.csv (đang dùng thư mục {tm}).",
    }


def ten_thu_muc_cua_toi(d: Path | None = None) -> str:
    """Trả thư mục chuẩn của người dùng hiện tại, ưu tiên ánh xạ từ NHAN_SU_KTTC.csv."""
    me = ten_toi()
    if not me:
        return ""
    ax = anh_xa_nhan_su(me, d)
    if ax["trang_thai"] == "trung":
        return ""
    return ax["thu_muc_chuan"] or ten_thu_muc(me)


def _toi() -> set[str]:
    """Các dạng tên (đã chuan_ten) chỉ 'tôi': KURO_TEN thô và tên thư mục ánh xạ từ NHAN_SU_KTTC.csv (phiếu ghi
    nguoi_nhan theo tên thư mục). Đọc CSV trên ổ mạng: gọi MỘT lần mỗi hàm, không gọi trong vòng lặp."""
    return {chuan_ten(ten_toi()), chuan_ten(ten_thu_muc_cua_toi())} - {""}


def dang_ky() -> Path | None:
    """Tạo thư mục chuẩn trong 00_CHUYEN_VIEC, 00_THONG_BAO, đồng bộ 99_TEMP và DANH_BA.md."""
    me = ten_toi()
    if not ten_thu_muc(me):
        return None
    try:
        goc = _can_thu_muc(tao=True)
        ax = anh_xa_nhan_su(me, goc)
        if ax["trang_thai"] == "trung":
            return None
        ten = ax["thu_muc_chuan"] or ten_thu_muc(me)
        if not ten:
            return None
        p = goc / ten
        p.mkdir(exist_ok=True)
        work = p.parent.parent / ten
        if not config.la_kho_mang(work):
            work.mkdir(exist_ok=True)
        tb_dir = thu_muc_thong_bao(p.parent) / ten
        if not config.la_kho_mang(tb_dir):
            tb_dir.mkdir(parents=True, exist_ok=True)
        ns = ax.get("nhan_su") or {}
        biet_danh = [ns["ho_ten"]] if ns.get("ho_ten") else None
        ghi_chu = f"{ns.get('chuc_danh', '')} - {ns.get('to_chuyen_mon', '')}".strip(" -") if ns else ""
        try:
            cap_nhat_danh_ba(
                p.parent,
                ten_chuan=ten,
                ten_kuro=ten_toi(),
                ma_may=os.getenv("COMPUTERNAME", "").strip(),
                biet_danh=biet_danh,
                ghi_chu=ghi_chu,
            )
        except OSError:
            pass
        return p
    except (LoiGiaoViec, OSError):
        return None


# Kết quả kiểm ổ X gần nhất (lúc mở Kuro / nút Kiểm tra kết nối). ok=False thì vòng nền không quét, để máy đi công tác
# không gõ ổ mạng mỗi 30 s; quét gặp ổ mất kết nối cũng đặt lại False.
KET_NOI = {"ok": False, "tin": "Chưa kiểm."}


def danh_sach_nguoi_nhan(d: Path | None = None) -> list[str]:
    """Liệt kê tên thư mục người nhận đang có trong 00_CHUYEN_VIEC."""
    if d is None:
        d = thu_muc()
        if config.la_kho_mang(d) or not vao_duoc(d):
            return []
    try:
        return sorted(p.name for p in d.iterdir() if p.is_dir())
    except OSError:
        return []


def kiem_tra() -> dict:
    """Kiểm vào được ổ X chưa; đối chiếu NHAN_SU_KTTC.csv và tạo thư mục chuẩn tên mình."""
    me = ten_toi()
    if not ten_thu_muc(me):
        KET_NOI.update(ok=False, tin="Chưa lưu Tên của bạn.", nguoi_nhan=[], thu_muc_lam_viec="", nhan_su_khop=None)
    else:
        ax = anh_xa_nhan_su(me)
        if ax["trang_thai"] == "trung":
            KET_NOI.update(ok=False, tin=ax["thong_bao"], nguoi_nhan=[], thu_muc_lam_viec="", nhan_su_khop=ax)
        elif p := dang_ky():
            work = p.parent.parent / p.name
            msg = ax["thong_bao"] if ax["thong_bao"] else f"Đã kết nối: {p} (nháp: {work})"
            KET_NOI.update(
                ok=True,
                tin=msg,
                nguoi_nhan=danh_sach_nguoi_nhan(p.parent),
                thu_muc_lam_viec=str(work),
                nhan_su_khop=ax,
            )
        else:
            KET_NOI.update(ok=False, tin=f"Chưa vào được {thu_muc()} (máy chưa nối mạng công ty / ổ X).", nguoi_nhan=[], thu_muc_lam_viec="", nhan_su_khop=ax)
    KET_NOI["luc"] = _bay_gio()
    return dict(KET_NOI)


def _mo_ta_nguoi(x: str, db: dict[str, dict] | None) -> str:
    gc = ((db or {}).get(x) or {}).get("ghi_chu", "").strip()
    return f"{x} ({gc})" if gc else x


def _khop_nguoi_nhan(ten: str, ds: list[str], yeu_cau_tu_cuoi: bool = False,
                     danh_ba: dict[str, dict] | None = None) -> list[str]:
    """Khớp tên nhập vào với danh sách thư mục + danh bạ DANH_BA.md theo 3 bậc ưu tiên."""
    k = chuan_ten(ten)
    if not k:
        return []
    k_tu = k.split()
    last_tu = ""
    if yeu_cau_tu_cuoi:
        cuoi_raw = (ten or "").strip().split()[-1]
        last_norm = unicodedata.normalize("NFD", cuoi_raw.lower().replace("đ", "d"))
        last_norm = "".join(c for c in last_norm if unicodedata.category(c) != "Mn")
        last_norm = re.sub(r"[^a-z0-9]+$", "", last_norm)
        last_parts = re.findall(r"[a-z0-9]+", last_norm)
        if not last_parts or not re.fullmatch(r"[a-z0-9]+(?:[_-][a-z0-9]+)*", last_norm):
            return []
        last_tu = last_parts[-1]

    def _aliases(x: str) -> tuple[list[str], list[str]]:
        info = (danh_ba or {}).get(x) or {}
        als = [x]
        if info.get("ten_kuro"):
            als.append(info["ten_kuro"])
        als.extend(info.get("biet_danh") or [])
        exact = list(als)
        if info.get("ma_may"):
            exact.append(info["ma_may"])
        return als, exact

    dung = [x for x in ds if any(chuan_ten(a) == k for a in _aliases(x)[1])]
    if dung:
        return dung
    dung = []
    for x in ds:
        for a in _aliases(x)[0]:
            a_tu = chuan_ten(a).split()
            if a_tu and set(k_tu) <= set(a_tu) and (not yeu_cau_tu_cuoi or last_tu in a_tu):
                dung.append(x)
                break
    if dung:
        return dung
    dung = []
    for x in ds:
        for a in _aliases(x)[0]:
            f_tu = chuan_ten(a).split()
            if (len(f_tu) >= 2 and set(f_tu) <= set(k_tu)
                    and k_tu[0] in f_tu and k_tu[-1] in f_tu
                    and (not yeu_cau_tu_cuoi or last_tu in f_tu)):
                dung.append(x)
                break
    return dung


def _nguoi_nhan(ten: str, d: Path) -> str:
    """Người nhận -> tên thư mục chuẩn: khớp tên/biệt danh/mã máy trong DANH_BA.md."""
    ds = danh_sach_nguoi_nhan(d)
    db = doc_danh_ba(d)
    dung = _khop_nguoi_nhan(ten, ds, yeu_cau_tu_cuoi=False, danh_ba=db)
    if len(dung) == 1:
        return dung[0]
    if dung:
        mo_ta = ", ".join(_mo_ta_nguoi(x, db) for x in sorted(dung))
        raise LoiGiaoViec(f"'{ten}' khớp nhiều người: {mo_ta}. Ghi rõ họ tên hơn.")
    co = ", ".join(_mo_ta_nguoi(x, db) for x in ds)
    raise LoiGiaoViec(f"Chưa có người nhận '{ten}' trong {d}. Đang có: {co or '(chưa ai)'}. "
                      "Người nhận cần mở Kuro và điền Tên của bạn trong ⚙ Cài đặt khi máy đã nối ổ X.")


def phan_tich_chuyen(arg: str, ds: list[str] | None = None, danh_ba: dict[str, dict] | None = None) -> dict:
    """Tách phần sau lệnh /chuyen thành (nguoi_nhan, noi_dung) khớp đúng thư mục & danh bạ trên ổ X."""
    me = ten_toi()
    if not me:
        return {"ok": False, "ly_do": "chua_khai_ten",
                "loi": "Chưa khai tên: vào ⚙ Cài đặt, mục Chuyển việc, điền 'Tên của bạn' (vd Phát) rồi gửi lại."}
    if ds is None:
        try:
            goc = _can_thu_muc()
        except LoiGiaoViec as e:
            return {"ok": False, "ly_do": "ket_noi", "loi": str(e)}
        ds = danh_sach_nguoi_nhan(goc)
        if danh_ba is None:
            danh_ba = doc_danh_ba(goc)
    else:
        ds = sorted(ds)
    db = danh_ba or {}
    toi = _toi()
    dong_nghiep = [x for x in ds if chuan_ten(x) not in toi]
    ds_hien = ", ".join(_mo_ta_nguoi(x, db) for x in dong_nghiep)
    tokens = list(re.finditer(r"\S+", arg or ""))
    if not tokens:
        return {"ok": False, "ly_do": "thieu_ten", "danh_sach": dong_nghiep,
                "loi": f"Chưa có tên người nhận. Đồng nghiệp sẵn sàng: {ds_hien or '(chưa có)'}."}
    trung = []
    for n in range(min(6, len(tokens)), 0, -1):
        cand = " ".join(tok.group(0) for tok in tokens[:n])
        dung = _khop_nguoi_nhan(cand, ds, yeu_cau_tu_cuoi=True, danh_ba=db)
        if len(dung) == 1:
            matched = dung[0]
            noi_dung = (arg or "")[tokens[n - 1].end():].lstrip(" \t:,-–—").strip()
            if chuan_ten(matched) in toi:
                return {
                    "ok": False, "ly_do": "tu_gui", "nguoi_nhan": matched, "danh_sach": dong_nghiep,
                    "loi": (f"Bạn đang chọn chuyển cho chính mình ({matched}). Vui lòng chọn đúng đồng nghiệp nhận việc. "
                            f"Đang có: {ds_hien or '(chưa có đồng nghiệp nào khác)'}."),
                }
            return {"ok": True, "nguoi_nhan": matched, "noi_dung": noi_dung, "tu_khop": cand}
        if len(dung) > 1 and not trung:
            trung = dung
    if trung:
        trung_hien = ", ".join(_mo_ta_nguoi(x, db) for x in trung)
        return {
            "ok": False, "ly_do": "nhieu", "ung_vien": trung, "danh_sach": dong_nghiep,
            "loi": f"Tên người nhận khớp nhiều người: {trung_hien}. Vui lòng ghi rõ họ tên hơn.",
        }
    return {
        "ok": False, "ly_do": "khong_thay", "danh_sach": dong_nghiep,
        "loi": (f"Không thấy người nhận phù hợp trên ổ X. Đang có: {ds_hien or '(chưa có)'}. "
                "Người nhận cần mở Kuro và điền 'Tên của bạn' trong ⚙ Cài đặt khi đã nối mạng công ty."),
    }


def _tim(id_: str) -> Path:
    d = _can_thu_muc()
    ds = [p for p in d.glob(f"*/*-{re.sub(r'[^a-z0-9]', '', (id_ or '').lower())}.md")] if id_ else []
    if len(ds) != 1:
        raise LoiGiaoViec(f"Không thấy phiếu '{id_}'. Gọi giao_viec xem để lấy mã phiếu.")
    return ds[0]


# ---------- hành động ----------
def gui(tieu_de: str, nguoi_nhan: str, tep: list, tom_tat: str = "", can_kiem: str = "") -> dict:
    me = _can_ten()
    tieu_de, nguoi_nhan = _mot_dong(tieu_de, 150), _mot_dong(nguoi_nhan, 60)
    if not tieu_de or not nguoi_nhan:
        raise LoiGiaoViec("Cần tieu_de và nguoi_nhan.")
    if isinstance(tep, (str, Path)):
        tep = [str(tep)]
    ds = [Path(str(x).strip().strip('"')) for x in (tep or []) if str(x).strip()]
    if not ds:
        raise LoiGiaoViec("Cần ít nhất một tệp kết quả (đường dẫn) để người nhận kiểm.")
    thieu = [str(p) for p in ds if not p.is_file()]
    if thieu:
        raise LoiGiaoViec("Không thấy tệp (hoặc là thư mục, chỉ gửi tệp): " + "; ".join(thieu))
    chep = [p for p in ds if not _la_o_mang(p)]
    if sum(p.stat().st_size for p in chep) > TOI_DA_CHEP:
        raise LoiGiaoViec("Tệp trên máy bạn vượt 200 MB: chép lên ổ X trước rồi gửi đường dẫn trên ổ X.")
    goc = _can_thu_muc(tao=True)
    dang_ky()   # người gửi cũng có thư mục, để người nhận trả việc / gửi lại được
    nguoi_nhan = _nguoi_nhan(nguoi_nhan, goc)
    toi = _toi()
    if chuan_ten(nguoi_nhan) in toi:
        dong_nghiep = [x for x in danh_sach_nguoi_nhan(goc) if chuan_ten(x) not in toi]
        raise LoiGiaoViec(
            f"Không thể tự chuyển việc cho chính mình ({nguoi_nhan}). Hãy ghi đúng tên đồng nghiệp nhận việc. "
            f"Đang có: {', '.join(dong_nghiep) or '(chưa có đồng nghiệp nào khác)'}."
        )
    d = goc / nguoi_nhan
    id_ = uuid.uuid4().hex[:6]
    slug = re.sub(r"[^a-z0-9]+", "-", chuan_ten(tieu_de))[:40].strip("-") or "viec"
    duong = []
    if chep:
        dich = d / id_
        dich.mkdir()
        for p in ds:
            if p in chep:
                q = dich / p.name
                k = 1
                while q.exists():   # 2 tệp trùng tên từ 2 thư mục khác nhau
                    q, k = dich / f"{p.stem}-{k}{p.suffix}", k + 1
                shutil.copy2(p, q)
                duong.append(str(q))
            else:
                duong.append(str(p))
    else:
        duong = [str(p) for p in ds]
    gio = _bay_gio()
    fm = {"id": id_, "tieu_de": tieu_de, "nguoi_gui": me, "nguoi_nhan": nguoi_nhan, "trang_thai": "cho_kiem",
          "tao": gio, "cap_nhat": gio}
    than = (f"\n# {tieu_de}\n\n## Tệp\n" + "".join(f"- {x}\n" for x in duong)
            + f"\n## Tóm tắt\n{(tom_tat or '').strip() or '(không có)'}\n\n## Cần kiểm\n{(can_kiem or '').strip() or '(theo quy trình kiểm thông thường)'}\n"
            + f"\n## Ghi chú kiểm\n\n## Lịch sử\n- {gio} · {me} · gửi cho {nguoi_nhan}\n")
    p = d / f"{datetime.now():%Y-%m-%d}-{slug}-{id_}.md"
    _ghi_phieu(p, fm, than)
    return {"id": id_, "nguoi_nhan": nguoi_nhan, "path": str(p), "tep": duong, "da_chep": [str(x) for x in chep]}


def cap_nhat(id_: str, trang_thai: str, ghi_chu: str = "") -> dict:
    me = _can_ten()
    if trang_thai not in ("dang_kiem", "duyet", "tra_lai"):
        raise LoiGiaoViec("trang_thai phải là dang_kiem, duyet hoặc tra_lai.")
    p = _tim(id_)
    fm, than = doc_phieu(p)
    if chuan_ten(fm.get("nguoi_nhan", "")) not in _toi():
        raise LoiGiaoViec(f"Chỉ người nhận ({fm.get('nguoi_nhan')}) mới đổi trạng thái phiếu này.")
    if trang_thai == "tra_lai" and not (ghi_chu or "").strip():
        raise LoiGiaoViec("Trả lại cần ghi chú cụ thể chỗ sai để người gửi sửa.")
    gio = _bay_gio()
    fm.update(trang_thai=trang_thai, cap_nhat=gio)
    if (ghi_chu or "").strip():
        than = _them_vao_muc(than, "Ghi chú kiểm", f"- {gio} · {me}: {ghi_chu.strip()}")
    than = _them_vao_muc(than, "Lịch sử", f"- {gio} · {me} · {TRANG_THAI[trang_thai]}")
    _ghi_phieu(p, fm, than)   # shortcut: 2 máy ghi cùng 1 phiếu trong cùng giây thì bản sau đè; hiếm, đủ cho nhóm nhỏ
    return {"id": fm["id"], "trang_thai": trang_thai, "path": str(p)}


def gui_lai(id_: str, ghi_chu: str = "") -> dict:
    me = _can_ten()
    p = _tim(id_)
    fm, than = doc_phieu(p)
    if chuan_ten(fm.get("nguoi_gui", "")) not in _toi():
        raise LoiGiaoViec(f"Chỉ người gửi ({fm.get('nguoi_gui')}) mới gửi lại phiếu này.")
    gio = _bay_gio()
    fm.update(trang_thai="cho_kiem", cap_nhat=gio)
    than = _them_vao_muc(than, "Lịch sử", f"- {gio} · {me} · gửi lại{': ' + _mot_dong(ghi_chu) if ghi_chu else ''}")
    _ghi_phieu(p, fm, than)
    return {"id": fm["id"], "trang_thai": "cho_kiem", "path": str(p)}


def _tat_ca(d: Path, toi_da: int = 500) -> list[tuple[Path, dict]]:
    out = []
    for p in sorted(d.glob("*/*.md"), key=lambda x: x.stat().st_mtime, reverse=True)[:toi_da]:
        try:
            out.append((p, doc_phieu(p)[0]))
        except (OSError, LoiGiaoViec):
            continue
    return out


def xem() -> dict:
    me = _can_ten()
    den, di = [], []
    toi = _toi()
    for p, fm in _tat_ca(_can_thu_muc()):
        x = {"id": fm.get("id"), "tieu_de": fm.get("tieu_de"), "trang_thai": TRANG_THAI.get(fm.get("trang_thai"), fm.get("trang_thai")),
             "nguoi_gui": fm.get("nguoi_gui"), "nguoi_nhan": fm.get("nguoi_nhan"), "cap_nhat": fm.get("cap_nhat"), "path": str(p)}
        if chuan_ten(fm.get("nguoi_nhan", "")) in toi:
            den.append(x)
        elif chuan_ten(fm.get("nguoi_gui", "")) in toi:
            di.append(x)
    return {"toi": me, "gui_den_toi": den, "toi_da_gui": di}


def quet() -> list[dict]:
    """Sự kiện mới cho pet: phiếu gửi đến tôi đang chờ kiểm; phiếu tôi gửi vừa đổi trạng thái. Mỗi việc báo 1 lần."""
    me = ten_toi()
    d = thu_muc()
    if not me:
        return []
    if not vao_duoc(d):
        KET_NOI.update(ok=False, tin=f"Mất kết nối {d}. Bấm Kiểm tra kết nối khi đã vào mạng công ty.", luc=_bay_gio())
        return []
    try:
        da = json.loads(DA_BAO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        da = {}
    lan_dau = not da
    out = []
    toi = _toi()
    for p, fm in _tat_ca(d):
        k = f"{fm.get('id')}:{fm.get('trang_thai')}:{p.stat().st_mtime_ns}"   # cap_nhat chỉ tới phút: gửi lại cùng phút bị nuốt
        if k in da:
            continue
        da[k] = 1
        tt = fm.get("trang_thai")
        nhan, gui_di = chuan_ten(fm.get("nguoi_nhan", "")) in toi, chuan_ten(fm.get("nguoi_gui", "")) in toi
        if nhan and tt == "cho_kiem":
            out.append({"loai": "moi", "id": fm.get("id"), "tieu_de": fm.get("tieu_de"), "ai": fm.get("nguoi_gui"), "path": str(p)})
        elif gui_di and tt in ("dang_kiem", "duyet", "tra_lai") and not lan_dau:
            out.append({"loai": tt, "id": fm.get("id"), "tieu_de": fm.get("tieu_de"), "ai": fm.get("nguoi_nhan"), "path": str(p)})
    DA_BAO.write_text(json.dumps(da), encoding="utf-8")
    return out


def thu_muc_thong_bao(d: Path | None = None) -> Path:
    """Thư mục kênh thông báo tự động tách riêng khỏi 00_CHUYEN_VIEC (99_TEMP\\00_THONG_BAO)."""
    base = d if d is not None else thu_muc()
    return base.parent / THONG_BAO_DIR_NAME


def quet_thong_bao() -> list[dict]:
    """Quét kênh 00_THONG_BAO\\<Ten_Chuan>\\*.md cho Kuro pet.
    - Thông báo mới hoặc vừa cập nhật (mtime đổi): báo ngay.
    - Lần quét đầu tiên sau khi mở Kuro: nếu phiếu có nhac_khi_mo: true và cập nhật trong ngày hôm nay thì báo lại 1 lần."""
    global _TB_KHOI_DONG_DA_BAO
    me = ten_toi()
    ten = ten_thu_muc_cua_toi()
    if not me or not ten:
        return []
    tb_root = thu_muc_thong_bao()
    if not vao_duoc(tb_root):
        return []
    tb_dir = tb_root / ten
    if not tb_dir.is_dir():
        try:
            cand = [p for p in tb_root.iterdir() if p.is_dir() and cung_nguoi(me, p.name)]
            if not cand:
                return []
            tb_dir = cand[0]
        except OSError:
            return []
    try:
        da = json.loads(DA_BAO_TB.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        da = {}
    hom_nay = datetime.now().strftime("%Y-%m-%d")
    lan_mo_kuro = not _TB_KHOI_DONG_DA_BAO
    out = []
    try:
        files = sorted(tb_dir.glob("*.md"), key=lambda x: x.stat().st_mtime, reverse=True)
    except OSError:
        return []
    for p in files[:50]:
        try:
            mtime_ns = p.stat().st_mtime_ns
            fm, _ = doc_phieu(p)
        except (OSError, LoiGiaoViec):
            continue
        if not fm:
            continue
        k = f"{fm.get('id') or p.stem}:{mtime_ns}"
        nhac_mo = str(fm.get("nhac_khi_mo", "")).strip().lower() in ("true", "1", "yes", "co")
        cap_nhat_hom_nay = str(fm.get("cap_nhat", "")).strip().startswith(hom_nay)
        if k in da and not (lan_mo_kuro and nhac_mo and cap_nhat_hom_nay):
            continue
        da[k] = 1
        out.append({
            "id": fm.get("id") or p.stem,
            "tieu_de": fm.get("tieu_de") or p.stem,
            "nguon": fm.get("nguon") or "Hệ thống",
            "muc_do": fm.get("muc_do") or "moi",
            "tom_tat": fm.get("tom_tat") or "",
            "lenh_goi_y": fm.get("lenh_goi_y") or "",
            "path": str(p),
        })
    _TB_KHOI_DONG_DA_BAO = True
    try:
        DA_BAO_TB.write_text(json.dumps(da), encoding="utf-8")
    except OSError:
        pass
    return out


def _doc_lich_su_tb() -> list[dict]:
    if not LICH_SU_TB.is_file():
        return []
    out = []
    try:
        for line in LICH_SU_TB.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    except OSError:
        return []
    return out


def _ghi_lich_su_tb_all(rows: list[dict]) -> None:
    try:
        LICH_SU_TB.parent.mkdir(parents=True, exist_ok=True)
        txt = "\n".join(json.dumps(r, ensure_ascii=False) for r in rows[-200:]) + ("\n" if rows else "")
        LICH_SU_TB.write_text(txt, encoding="utf-8")
    except OSError:
        pass


def ghi_lich_su_thong_bao(item: dict) -> dict:
    """Ghi 1 mục vào lịch sử thông báo của Pet (cục bộ state/lich-su-thong-bao.jsonl, tối đa 200 mục)."""
    import uuid
    uid = item.get("uid") or f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:6]}"
    rec = {
        "uid": uid,
        "loai": item.get("loai") or "thong_bao",
        "id": item.get("id") or uid,
        "tieu_de": item.get("tieu_de") or "Thông báo mới",
        "tom_tat": item.get("tom_tat") or "",
        "muc_do": item.get("muc_do") or "moi",
        "nguon": item.get("nguon") or "Hệ thống",
        "path": item.get("path") or "",
        "lenh_goi_y": item.get("lenh_goi_y") or "",
        "noi_dung": item.get("noi_dung") or "",
        "thoi_gian": item.get("thoi_gian") or _bay_gio(),
        "da_doc": bool(item.get("da_doc", False)),
    }
    rows = _doc_lich_su_tb()
    # Tránh nhân bản cùng 1 tệp + cùng mtime hoặc cùng tiêu đề trong vòng 1 phút
    for r in reversed(rows[-10:]):
        if r.get("path") and r.get("path") == rec["path"] and r.get("tieu_de") == rec["tieu_de"] and r.get("thoi_gian") == rec["thoi_gian"]:
            return r
    rows.append(rec)
    _ghi_lich_su_tb_all(rows)
    return rec


def danh_sach_thong_bao(toi_da: int = 100) -> dict:
    """Trả danh sách lịch sử thông báo (mới nhất lên đầu), tự bổ sung tệp hiện hành trong 00_THONG_BAO nếu chưa có."""
    rows = _doc_lich_su_tb()
    seen_paths = {r.get("path") for r in rows if r.get("path")}
    me = ten_toi()
    ten = ten_thu_muc_cua_toi()
    if me and ten:
        tb_root = thu_muc_thong_bao()
        if vao_duoc(tb_root):
            tb_dir = tb_root / ten
            if not tb_dir.is_dir():
                try:
                    cands = [p for p in tb_root.iterdir() if p.is_dir() and cung_nguoi(me, p.name)]
                    tb_dir = cands[0] if cands else tb_dir
                except OSError:
                    pass
            if tb_dir.is_dir():
                try:
                    for p in sorted(tb_dir.glob("*.md"), key=lambda x: x.stat().st_mtime, reverse=True)[:30]:
                        sp = str(p)
                        if sp in seen_paths:
                            continue
                        try:
                            fm, _ = doc_phieu(p)
                        except (OSError, LoiGiaoViec):
                            continue
                        rec = ghi_lich_su_thong_bao({
                            "loai": "thong_bao",
                            "id": fm.get("id") or p.stem,
                            "tieu_de": fm.get("tieu_de") or p.stem,
                            "tom_tat": fm.get("tom_tat") or "",
                            "muc_do": fm.get("muc_do") or "moi",
                            "nguon": fm.get("nguon") or "Hệ thống",
                            "path": sp,
                            "lenh_goi_y": fm.get("lenh_goi_y") or "",
                            "thoi_gian": fm.get("cap_nhat") or _bay_gio(),
                            "da_doc": False,
                        })
                        rows.append(rec)
                        seen_paths.add(sp)
                except OSError:
                    pass
    ds = list(reversed(rows))[:toi_da]
    chua_doc = sum(1 for r in ds if not r.get("da_doc"))
    return {"ds": ds, "chua_doc": chua_doc}


def chi_tiet_thong_bao(uid: str) -> dict | None:
    """Đọc nội dung đầy đủ (Markdown) của 1 thông báo theo uid và đánh dấu đã đọc."""
    rows = _doc_lich_su_tb()
    found = None
    changed = False
    for r in rows:
        if r.get("uid") == uid:
            found = dict(r)
            if not r.get("da_doc"):
                r["da_doc"] = True
                found["da_doc"] = True
                changed = True
            break
    if found is None:
        return None
    if changed:
        _ghi_lich_su_tb_all(rows)
    body = found.get("noi_dung") or ""
    p_str = found.get("path") or ""
    if p_str:
        p = Path(p_str)
        try:
            if p.is_file():
                try:
                    _, body = doc_phieu(p)
                except LoiGiaoViec:
                    body = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            pass
    if not body.strip():
        body = f"# {found.get('tieu_de')}\n\n{found.get('tom_tat') or '(Không có nội dung chi tiết)'}"
    found["noi_dung_md"] = body.strip()
    return found


def danh_dau_da_doc(uid: str | None = None) -> int:
    """Đánh dấu đã đọc 1 thông báo (theo uid) hoặc tất cả (uid=None/'all'). Trả số chưa đọc còn lại."""
    rows = _doc_lich_su_tb()
    for r in rows:
        if not uid or uid == "all" or r.get("uid") == uid:
            r["da_doc"] = True
    _ghi_lich_su_tb_all(rows)
    return sum(1 for r in rows if not r.get("da_doc"))


def tra_loi(hanh_dong: str, **kw) -> str:
    """Kết quả cho công cụ giao_viec (Claude + Codex + agy)."""
    try:
        if hanh_dong == "danh_sach":
            me = ten_toi()
            goc = _can_thu_muc()
            tat_ca = danh_sach_nguoi_nhan(goc)
            db = doc_danh_ba(goc)
            toi = _toi()
            nn = [x for x in tat_ca if chuan_ten(x) not in toi]
            return json.dumps({
                "toi": me,
                "thu_muc_lam_viec": str(thu_muc_lam_viec() or ""),
                "nguoi_nhan": nn,
                "tat_ca": tat_ca,
                "danh_ba": [db.get(x, {"thu_muc": x, "ten_kuro": x.replace("_", " "), "biet_danh": [], "ma_may": "", "ghi_chu": ""}) for x in nn],
            }, ensure_ascii=False, indent=1)
        if hanh_dong == "gui":
            kq = gui(kw.get("tieu_de", ""), kw.get("nguoi_nhan", ""), kw.get("tep") or [], kw.get("tom_tat", ""), kw.get("can_kiem", ""))
            them = f" Đã chép {len(kq['da_chep'])} tệp trên máy bạn lên ổ X để người nhận mở được." if kq["da_chep"] else ""
            return f"Đã gửi phiếu {kq['id']} cho {kq['nguoi_nhan']}: {kq['path']}.{them} Pet của người nhận sẽ báo trong khoảng 30 giây."
        if hanh_dong == "xem":
            return json.dumps(xem(), ensure_ascii=False, indent=1)
        if hanh_dong == "cap_nhat":
            kq = cap_nhat(kw.get("id", ""), kw.get("trang_thai", ""), kw.get("ghi_chu", ""))
            return f"Phiếu {kq['id']}: {TRANG_THAI[kq['trang_thai']]}. Pet người gửi sẽ báo."
        if hanh_dong == "gui_lai":
            kq = gui_lai(kw.get("id", ""), kw.get("ghi_chu", ""))
            return f"Đã gửi lại phiếu {kq['id']} (Chờ kiểm)."
        return "[LỖI] hanh_dong phải là danh_sach | gui | xem | cap_nhat | gui_lai."
    except (LoiGiaoViec, OSError) as e:
        return f"[LỖI] {e}"
