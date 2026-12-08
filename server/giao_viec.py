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
TRANG_THAI = {"cho_kiem": "Chờ kiểm", "dang_kiem": "Đang kiểm", "duyet": "Duyệt", "tra_lai": "Trả lại"}
TOI_DA_CHEP = 200 * 1024 * 1024
DANH_XUNG = {"anh", "chi", "em", "co", "chu", "bac", "ong", "ba", "a", "c", "e", "sep", "thay"}
DA_BAO = config.STATE / "giao-viec-da-bao.json"
DESC = ("CHUYỂN VIỆC cho đồng nghiệp kiểm qua ổ X (phiếu chỉ chứa đường dẫn tệp). hanh_dong: "
        "danh_sach (liệt kê đúng tên thư mục đồng nghiệp trên 00_CHUYEN_VIEC để không chuyển nhầm người) | "
        "gui (tieu_de, nguoi_nhan: đúng tên đồng nghiệp không phải mình, khớp thư mục trong 00_CHUYEN_VIEC, tep: danh sách đường dẫn tệp kết quả, tom_tat, can_kiem) | "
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
    """Tên thư mục của một người: đúng tên đã khai, bỏ dấu ("Kiều Linh Nghĩa" -> "Kieu Linh Nghia")."""
    s = unicodedata.normalize("NFD", (ten or "").replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", s).split()).strip(". ")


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


def dang_ky() -> Path | None:
    """Tạo thư mục của người dùng máy này trong 00_CHUYEN_VIEC. Chưa khai tên / ổ X chưa nối -> None."""
    ten = ten_thu_muc(ten_toi())
    if not ten:
        return None
    try:
        p = _can_thu_muc(tao=True) / ten
        p.mkdir(exist_ok=True)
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
    """Kiểm vào được ổ X chưa; được thì tạo thư mục tên mình. Gọi lúc mở Kuro, lưu tên, bấm nút Kiểm tra kết nối."""
    if not ten_thu_muc(ten_toi()):
        KET_NOI.update(ok=False, tin="Chưa lưu Tên của bạn.", nguoi_nhan=[])
    elif p := dang_ky():
        KET_NOI.update(ok=True, tin=f"Đã kết nối: {p}", nguoi_nhan=danh_sach_nguoi_nhan(p.parent))
    else:
        KET_NOI.update(ok=False, tin=f"Chưa vào được {thu_muc()} (máy chưa nối mạng công ty / ổ X).", nguoi_nhan=[])
    KET_NOI["luc"] = _bay_gio()
    return dict(KET_NOI)


def _khop_nguoi_nhan(ten: str, ds: list[str], yeu_cau_tu_cuoi: bool = False) -> list[str]:
    """Khớp tên nhập vào với danh sách thư mục người nhận theo 3 bậc ưu tiên."""
    k = chuan_ten(ten)
    if not k:
        return []
    k_tu = k.split()
    last_tu = ""
    if yeu_cau_tu_cuoi:
        cuoi_raw = (ten or "").strip().split()[-1]
        last_norm = unicodedata.normalize("NFD", cuoi_raw.lower().replace("đ", "d"))
        last_norm = "".join(c for c in last_norm if unicodedata.category(c) != "Mn")
        last_tu = re.sub(r"[^a-z0-9]+$", "", last_norm)
        if not last_tu or not re.fullmatch(r"[a-z0-9]+", last_tu):
            return []
    dung = [x for x in ds if chuan_ten(x) == k]
    if dung:
        return dung
    dung = [
        x for x in ds
        if set(k_tu) <= set(chuan_ten(x).split())
        and (not yeu_cau_tu_cuoi or last_tu in chuan_ten(x).split())
    ]
    if dung:
        return dung
    dung = []
    for x in ds:
        f_tu = chuan_ten(x).split()
        if (len(f_tu) >= 2 and set(f_tu) <= set(k_tu)
                and k_tu[0] in f_tu and k_tu[-1] in f_tu
                and (not yeu_cau_tu_cuoi or last_tu in f_tu)):
            dung.append(x)
    return dung


def _nguoi_nhan(ten: str, d: Path) -> str:
    """Người nhận -> tên thư mục của họ: khớp đủ tên, không thì khớp các chữ đã gõ ("anh Nghĩa" -> "Nghia Kieu")."""
    ds = danh_sach_nguoi_nhan(d)
    dung = _khop_nguoi_nhan(ten, ds, yeu_cau_tu_cuoi=False)
    if len(dung) == 1:
        return dung[0]
    if dung:
        raise LoiGiaoViec(f"'{ten}' khớp nhiều người: {', '.join(sorted(dung))}. Ghi rõ họ tên hơn.")
    raise LoiGiaoViec(f"Chưa có người nhận '{ten}' trong {d}. Đang có: {', '.join(ds) or '(chưa ai)'}. "
                      "Người nhận cần mở Kuro và điền Tên của bạn trong ⚙ Cài đặt khi máy đã nối ổ X.")


def phan_tich_chuyen(arg: str, ds: list[str] | None = None) -> dict:
    """Tách phần sau lệnh /chuyen thành (nguoi_nhan, noi_dung) khớp đúng thư mục người nhận trên ổ X."""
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
    else:
        ds = sorted(ds)
    dong_nghiep = [x for x in ds if not cung_nguoi(me, x)]
    tokens = list(re.finditer(r"\S+", arg or ""))
    if not tokens:
        return {"ok": False, "ly_do": "thieu_ten", "danh_sach": dong_nghiep,
                "loi": f"Chưa có tên người nhận. Đồng nghiệp sẵn sàng: {', '.join(dong_nghiep) or '(chưa có)'}."}
    trung = []
    for n in range(min(6, len(tokens)), 0, -1):
        cand = " ".join(tok.group(0) for tok in tokens[:n])
        dung = _khop_nguoi_nhan(cand, ds, yeu_cau_tu_cuoi=True)
        if len(dung) == 1:
            matched = dung[0]
            noi_dung = (arg or "")[tokens[n - 1].end():].lstrip(" \t:,-–—").strip()
            if cung_nguoi(me, matched):
                return {
                    "ok": False, "ly_do": "tu_gui", "nguoi_nhan": matched, "danh_sach": dong_nghiep,
                    "loi": (f"Bạn đang chọn chuyển cho chính mình ({matched}). Vui lòng chọn đúng đồng nghiệp nhận việc. "
                            f"Đang có: {', '.join(dong_nghiep) or '(chưa có đồng nghiệp nào khác)'}."),
                }
            return {"ok": True, "nguoi_nhan": matched, "noi_dung": noi_dung, "tu_khop": cand}
        if len(dung) > 1 and not trung:
            trung = dung
    if trung:
        return {
            "ok": False, "ly_do": "nhieu", "ung_vien": trung, "danh_sach": dong_nghiep,
            "loi": f"Tên người nhận khớp nhiều người: {', '.join(trung)}. Vui lòng ghi rõ họ tên hơn.",
        }
    return {
        "ok": False, "ly_do": "khong_thay", "danh_sach": dong_nghiep,
        "loi": (f"Không thấy người nhận phù hợp trên ổ X. Đang có: {', '.join(dong_nghiep) or '(chưa có)'}. "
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
    if cung_nguoi(me, nguoi_nhan):
        dong_nghiep = [x for x in danh_sach_nguoi_nhan(goc) if not cung_nguoi(me, x)]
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
    if not cung_nguoi(me, fm.get("nguoi_nhan", "")):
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
    if not cung_nguoi(me, fm.get("nguoi_gui", "")):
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
    for p, fm in _tat_ca(_can_thu_muc()):
        x = {"id": fm.get("id"), "tieu_de": fm.get("tieu_de"), "trang_thai": TRANG_THAI.get(fm.get("trang_thai"), fm.get("trang_thai")),
             "nguoi_gui": fm.get("nguoi_gui"), "nguoi_nhan": fm.get("nguoi_nhan"), "cap_nhat": fm.get("cap_nhat"), "path": str(p)}
        if cung_nguoi(me, fm.get("nguoi_nhan", "")):
            den.append(x)
        elif cung_nguoi(me, fm.get("nguoi_gui", "")):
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
    for p, fm in _tat_ca(d):
        k = f"{fm.get('id')}:{fm.get('trang_thai')}:{p.stat().st_mtime_ns}"   # cap_nhat chỉ tới phút: gửi lại cùng phút bị nuốt
        if k in da:
            continue
        da[k] = 1
        tt = fm.get("trang_thai")
        nhan, gui_di = cung_nguoi(me, fm.get("nguoi_nhan", "")), cung_nguoi(me, fm.get("nguoi_gui", ""))
        if nhan and tt == "cho_kiem":
            out.append({"loai": "moi", "id": fm.get("id"), "tieu_de": fm.get("tieu_de"), "ai": fm.get("nguoi_gui"), "path": str(p)})
        elif gui_di and tt in ("dang_kiem", "duyet", "tra_lai") and not lan_dau:
            out.append({"loai": tt, "id": fm.get("id"), "tieu_de": fm.get("tieu_de"), "ai": fm.get("nguoi_nhan"), "path": str(p)})
    DA_BAO.write_text(json.dumps(da), encoding="utf-8")
    return out


def tra_loi(hanh_dong: str, **kw) -> str:
    """Kết quả cho công cụ giao_viec (Claude + Codex + agy)."""
    try:
        if hanh_dong == "danh_sach":
            me = ten_toi()
            tat_ca = danh_sach_nguoi_nhan(_can_thu_muc())
            return json.dumps({
                "toi": me,
                "nguoi_nhan": [x for x in tat_ca if not cung_nguoi(me, x)],
                "tat_ca": tat_ca,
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
