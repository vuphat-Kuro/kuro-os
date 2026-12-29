# -*- coding: utf-8 -*-
"""MCP `bando`: Kuro làm việc với nền tảng Bản đồ Cầu Đường bằng tài khoản riêng của người dùng (đặc tả 006 của nền tảng).
Công cụ xem trả NGUYÊN số của nền tảng (không tự tính lại), kèm ngày tính, đơn vị, đường dẫn mở trên nền tảng.
Hợp đồng công cụ: specs/006-ket-noi-kuro-os/contracts/mcp-tools.md (kho nền tảng)."""
from __future__ import annotations

import datetime as dt
import json
import math
import re
import secrets
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ket_noi as kn  # noqa: E402

TT_VAN_DE = {"mo": "Mở", "dang_xu_ly": "Đang xử lý", "cho_dong": "Chờ đóng", "da_dong": "Đã đóng"}
LOAI_VAN_DE = {"lam_ro": "Yêu cầu làm rõ (RFI)", "sai_sot": "Sai sót", "an_toan": "An toàn", "chat_luong": "Chất lượng"}
TT_HO_SO = {"dang_lam": "Đang làm", "chia_se": "Chia sẻ", "cho_duyet": "Chờ duyệt", "phat_hanh": "Phát hành", "luu_tru": "Lưu trữ"}
VAI_TRO = {"admin": "Quản trị", "chi_huy": "Trưởng nhóm", "ky_thuat": "Nhân viên", "xem": "Xem", "van_hanh": "Vận hành"}


def bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s or "")).replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def _khop(q: str, s: str) -> bool:
    c = bo_dau(s)
    return all(w in c for w in re.findall(r"[a-z0-9]+", bo_dau(q)))


def _loi(e: Exception) -> dict:
    if isinstance(e, kn.LoiNenTang):
        khai = "Nhờ người dùng vào Cài đặt › Plugins › Bản đồ Cầu Đường › Khai kết nối. KHÔNG hỏi mật khẩu trong khung chat."
        goi_y = {"chua_khai": khai, "da_chuyen": khai,
                 "sai_mat_khau": "Mật khẩu đã đổi? Nhờ người dùng Ngắt kết nối rồi Khai kết nối lại trong Cài đặt › Plugins.",
                 "khong_quyen": "Tài khoản của người dùng không có quyền việc này trên nền tảng; không thử cách khác."}.get(e.ma)
        return {"loi": e.thong_bao, "ma": e.ma, **({"goi_y": goi_y} if goi_y else {})}
    return {"loi": str(e), "ma": "loi"}


# ---- Phần xử lý (hàm thường, nhận đối tượng NenTang: kiểm thử được không cần MCP) ----
def trang_thai_ket_noi(nt_moi) -> dict:
    try:
        kq = nt_moi().kiem_tra()
        return {"da_ket_noi": True, **kq}
    except (kn.LoiNenTang, OSError) as e:
        return {"da_ket_noi": False, **_loi(e)}


def tim_du_an(nt, du_an) -> tuple[dict | None, dict | None]:
    """(dự án, None) khi xác định được duy nhất; (None, kết quả trả trợ lý) khi không có hoặc khớp nhiều."""
    ds = nt.goi("GET", "/api/projects") or []
    s = str(du_an or "").strip()
    if s.isdigit():
        hit = [p for p in ds if p["id"] == int(s)]
    else:
        hit = [p for p in ds if _khop(s, p["name"])]
    if len(hit) == 1:
        return hit[0], None
    if not hit:
        return None, {"loi": f"Không có dự án nào khớp '{s}' trong các dự án bạn được vào.", "du_an_duoc_vao": [p["name"] for p in ds]}
    return None, {"can_chon": [{"id": p["id"], "ten": p["name"]} for p in hit], "loi": "Khớp nhiều dự án: hỏi người dùng chọn một."}


def danh_sach_du_an(nt) -> dict:
    ds = nt.goi("GET", "/api/projects") or []
    return {"du_an": [{"id": p["id"], "ten": p["name"], "vai_tro": VAI_TRO.get(p.get("role"), p.get("role")),
                       "phan_tram_hoan_thanh": p.get("percent"), "duong_dan": nt.duong_dan(f"/du-an/{p['id']}")} for p in ds]}


def _tong_quan(nt, p, den):
    tq = nt.goi("GET", f"/api/projects/{p['id']}/tong-quan", params={"den": den} if den else None)
    for x in [tq["du_an"], *tq.get("hang_muc", [])]:
        x["duong_dan"] = nt.duong_dan(x.get("duong_dan"))
    return tq


def tong_quan_du_an(nt, du_an, den=None) -> dict:
    p, tra = tim_du_an(nt, du_an)
    if tra:
        return tra
    tq = _tong_quan(nt, p, den)
    return {"du_an": tq["du_an"], "theo_thang": tq["theo_thang"], "ke_hoach_da_ghep": tq["ke_hoach_da_ghep"],
            "don_vi": "tiền: đồng; phan_tram: %", "ghi_chu": "Số do nền tảng tính, tính đến ngày du_an.den."}


def gia_tri_hang_muc(nt, du_an, den=None) -> dict:
    p, tra = tim_du_an(nt, du_an)
    if tra:
        return tra
    tq = _tong_quan(nt, p, den)
    return {"den": tq["du_an"]["den"], "hang_muc": tq["hang_muc"], "doan": tq.get("doan", []), "ke_hoach_da_ghep": tq["ke_hoach_da_ghep"],
            "don_vi": "tiền: đồng; phan_tram: %",
            "ghi_chu": "Hạng mục có lay_theo tính % và tiền theo các hạng mục nguồn: KHÔNG cộng nó vào tổng cùng các hạng mục nguồn. "
                       "Tổng cả dự án lấy ở du_an_tong_quan."}


def tim_cong_viec(nt, du_an, tu_khoa, hang_muc=None) -> dict:
    p, tra = tim_du_an(nt, du_an)
    if tra:
        return tra
    q = " ".join(x for x in [tu_khoa, hang_muc] if x)
    kq = nt.goi("GET", f"/api/projects/{p['id']}/cong-viec", params={"q": q})
    for c in kq["cong_viec"]:
        c["duong_dan"] = nt.duong_dan(c["duong_dan"])
    if kq["tong_so"] > len(kq["cong_viec"]):
        kq["ghi_chu"] = f"Có {kq['tong_so']} công việc khớp, chỉ trả {len(kq['cong_viec'])}: hỏi người dùng thêm chi tiết (hạng mục, vị trí trụ, mã hiệu)."
    return {"du_an": p["name"], **kq}


def danh_sach_ho_so(nt, du_an, tu_khoa=None, trang_thai=None) -> dict:
    p, tra = tim_du_an(nt, du_an)
    if tra:
        return tra
    kq = nt.goi("GET", f"/api/projects/{p['id']}/ho-so", params={k: v for k, v in {"q": tu_khoa, "trang_thai": trang_thai}.items() if v})
    for f in kq["ho_so"]:
        f["duong_dan"] = nt.duong_dan(f["duong_dan"])
        f["trang_thai_ten"] = TT_HO_SO.get(f["trang_thai"], f["trang_thai"])
    return {"du_an": p["name"], **kq}


def _van_de_gon(nt, pid, v) -> dict:
    return {"id": v["id"], "so": v["so"], "loai": LOAI_VAN_DE.get(v["kind"], v["kind"]), "tieu_de": v["title"],
            "trang_thai": TT_VAN_DE.get(v["status"], v["status"]), "nguoi_tao": v.get("nguoi_tao"), "nguoi_xu_ly": v.get("nguoi_xu_ly"),
            "han": v.get("due_date"), "qua_han": v.get("qua_han"), "so_tra_loi": v.get("so_tra_loi"), "duong_dan": nt.duong_dan(f"/du-an/{pid}#van-de-{v['id']}")}


def danh_sach_van_de(nt, du_an, trang_thai=None, qua_han=False, giao_cho_toi=False) -> dict:
    p, tra = tim_du_an(nt, du_an)
    if tra:
        return tra
    tham_so = {"status": trang_thai} if trang_thai else {}
    if qua_han:
        tham_so["qua_han"] = 1
    if giao_cho_toi:
        tham_so["assignee_id"] = nt.goi("GET", "/api/me")["user"]["id"]
    ds = nt.goi("GET", f"/api/projects/{p['id']}/issues", params=tham_so or None) or []
    return {"du_an": p["name"], "so_luong": len(ds), "van_de": [_van_de_gon(nt, p["id"], v) for v in ds]}


def _tim_van_de(nt, p, so) -> dict | None:
    ma = str(so or "").strip().upper()
    ds = nt.goi("GET", f"/api/projects/{p['id']}/issues") or []
    so_cua = lambda x: re.sub(r"\D", "", str(x)).lstrip("0")  # VD-012, 12, vd12 cùng là vấn đề số 12
    hit = [v for v in ds if v["so"] == ma or so_cua(v["so"]) == so_cua(ma)]
    return hit[0] if len(hit) == 1 else None


def chi_tiet_van_de(nt, du_an, so) -> dict:
    p, tra = tim_du_an(nt, du_an)
    if tra:
        return tra
    hit = _tim_van_de(nt, p, so)
    if not hit:
        return {"loi": f"Không thấy vấn đề '{so}' trong dự án {p['name']}."}
    v = nt.goi("GET", f"/api/projects/{p['id']}/issues/{hit['id']}")
    return {**_van_de_gon(nt, p["id"], v), "noi_dung": v.get("body"),
            "tra_loi": [{"nguoi": x.get("nguoi"), "luc": x.get("at"), "noi_dung": x.get("body"), "doi_trang_thai": TT_VAN_DE.get(x.get("status_to")) if x.get("status_to") else None}
                        for x in v.get("replies", [])]}


# ---- Ghi hai bước (DM: ban_cho). Lần 1 chỉ đọc, trả câu đọc lại + mã; lần 2 cùng tham số + mã mới ghi, mã làm client_id ----
HAN_CHO = 600  # giây: mã xác nhận sống 10 phút
BAN_CHO: dict[str, dict] = {}
GHI_SL = {"admin", "chi_huy", "ky_thuat"}            # nền tảng: POST …/progress cần Nhân viên trở lên
GHI_VD = GHI_SL | {"van_hanh"}                       # vấn đề: thêm vai trò Vận hành


def _gio() -> float:
    return time.time()


def _so(x) -> str:
    """Số kiểu Việt Nam: 1.185,5"""
    s = f"{x:,.3f}".rstrip("0").rstrip(".")
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def _ngay_vn(iso: str) -> str:
    return dt.date.fromisoformat(iso).strftime("%d/%m/%Y")


def _don_vi(s) -> str:
    """Cùng một đơn vị viết khác nhau (m3, m³, M3): KHÔNG quy đổi giữa các đơn vị khác nhau."""
    return re.sub(r"[\s.]", "", unicodedata.normalize("NFKC", str(s or ""))).lower()


def _ngay(s, ten="Ngày") -> str | dict:
    try:
        return dt.date.fromisoformat(str(s).strip()).isoformat()
    except ValueError:
        return {"loi": f"{ten} '{s}' không hợp lệ: cần dạng YYYY-MM-DD. Hỏi lại người dùng ngày cụ thể."}


def _tao_cho(cong_cu: str, tham_so: dict, doc_lai: str, them: dict, canh_bao=()) -> dict:
    bay_gio = _gio()
    for k in [k for k, b in BAN_CHO.items() if b["het_han"] < bay_gio - 3600]:
        del BAN_CHO[k]
    ma = "k-" + secrets.token_hex(8)
    BAN_CHO[ma] = {"cong_cu": cong_cu, "tham_so": tham_so, "doc_lai": doc_lai, "het_han": bay_gio + HAN_CHO, **them}
    return {"can_xac_nhan": True, "ma_xac_nhan": ma, "doc_lai": doc_lai, "canh_bao": list(canh_bao),
            "huong_dan": "Đọc NGUYÊN câu doc_lai cho người dùng và hỏi có đồng ý không. Chỉ khi người dùng nói đồng ý thì gọi lại "
                         "công cụ này với ĐÚNG các tham số trên kèm ma_xac_nhan (mã sống 10 phút)."}


def _lay_cho(ma: str, cong_cu: str, tham_so: dict) -> tuple[dict | None, dict | None]:
    b = BAN_CHO.get(ma)
    if not b or b["cong_cu"] != cong_cu:
        return None, {"loi": "Mã xác nhận không có (hoặc của việc khác). Gọi lại lần 1 không kèm mã để đọc lại cho người dùng."}
    if _gio() > b["het_han"]:
        return None, {"loi": "Mã xác nhận đã quá 10 phút. Gọi lại lần 1 để đọc lại và hỏi người dùng lần nữa."}
    if b["tham_so"] != tham_so:
        return None, {"loi": "Tham số khác với lần đọc lại. Gọi lại lần 1 với tham số mới để đọc lại cho người dùng."}
    return b, None


def _khong_quyen(p, viec) -> dict:
    return {"loi": f"Vai trò của bạn ở dự án {p['name']} là {VAI_TRO.get(p.get('role'), p.get('role'))}: không được {viec}.", "ma": "khong_quyen"}


def ghi_san_luong(nt, du_an, cong_viec_id, ngay, khoi_luong, don_vi, ghi_chu=None, ma_xac_nhan=None) -> dict:
    ts = {"du_an": str(du_an).strip(), "cong_viec_id": str(cong_viec_id).strip(), "ngay": str(ngay).strip(),
          "khoi_luong": str(khoi_luong).strip(), "don_vi": str(don_vi).strip(), "ghi_chu": str(ghi_chu or "").strip()}
    if ma_xac_nhan:
        b, loi = _lay_cho(ma_xac_nhan, "ghi_san_luong", ts)
        if loi:
            return loi
        kq = nt.goi("POST", f"/api/projects/{b['pid']}/progress",
                    json={"work_item_id": b["work_id"], "date": b["ngay"], "qty": b["qty"], "note": ts["ghi_chu"] or None,
                          "client_id": ma_xac_nhan, "confirm_over": b["vuot"]})
        return {"da_ghi": True, "lan_nhap_id": kq["id"], "luy_ke": kq.get("luy_ke"), "thiet_ke": b["thiet_ke"], "don_vi": b["don_vi"],
                "cong_viec": b["ten"], "duong_dan": nt.duong_dan(f"/du-an/{b['pid']}#cong-viec-{b['work_id']}")}
    # Lần 1: kiểm, không ghi gì
    try:
        qty = float(str(khoi_luong).replace(",", "."))
    except ValueError:
        qty = float("nan")
    if not math.isfinite(qty) or qty == 0:
        return {"loi": f"Khối lượng '{khoi_luong}' không hợp lệ (phải là số khác 0). Hỏi lại người dùng."}
    if qty < 0 and not ts["ghi_chu"]:
        return {"loi": "Số âm là điều chỉnh giảm: nền tảng bắt buộc ghi chú lý do. Hỏi người dùng lý do."}
    d = _ngay(ngay)
    if isinstance(d, dict):
        return d
    if d > dt.date.today().isoformat():
        return {"loi": f"Ngày {_ngay_vn(d)} ở tương lai: không ghi sản lượng trước."}
    p, tra = tim_du_an(nt, du_an)
    if tra:
        return tra
    if p.get("role") not in GHI_SL:
        return _khong_quyen(p, "ghi sản lượng")
    ct = nt.goi("GET", f"/api/projects/{p['id']}")
    w = next((x for x in ct.get("work_items", []) if str(x["id"]) == ts["cong_viec_id"]), None)
    if not w:
        return {"loi": f"Công việc mã {cong_viec_id} không thuộc dự án {p['name']}. Dùng cong_viec_tim để lấy đúng mã."}
    if _don_vi(don_vi) != _don_vi(w["unit"]):
        return {"loi": f"Đơn vị '{don_vi}' khác đơn vị của công việc ({w['unit']}). Không quy đổi: hỏi lại người dùng khối lượng theo {w['unit']}."}
    da_lam = sum(x["done"] for x in ct.get("progress", []) if x["work_item_id"] == w["id"])
    sau, tk = da_lam + qty, w["design_qty"]
    if sau < 0:
        return {"loi": f"Sau điều chỉnh lũy kế bị âm (hiện có {_so(da_lam)} {w['unit']})."}
    vuot = qty > 0 and sau > tk
    hm = next((i["name"] for i in ct.get("items", []) if i["id"] == w.get("item_id")), None)
    ten = f"{hm} › {w['name']}" if hm else w["name"]
    doc_lai = (f"Ghi {_so(qty)} {w['unit']} cho «{ten}», ngày {_ngay_vn(d)}, dự án «{p['name']}»"
               + (f", ghi chú «{ts['ghi_chu']}»" if ts["ghi_chu"] else "")
               + f". Lũy kế sau khi ghi {_so(sau)}/{_so(tk)} {w['unit']}" + (" (VƯỢT thiết kế)." if vuot else "."))
    return _tao_cho("ghi_san_luong", ts, doc_lai, {"pid": p["id"], "work_id": w["id"], "ngay": d, "qty": qty, "vuot": vuot,
                                                   "thiet_ke": tk, "don_vi": w["unit"], "ten": ten},
                    ["vuot_thiet_ke"] if vuot else [])


def _chon(q, ds, ten_cua, loai) -> tuple[dict | None, dict | None]:
    """Chọn một mục theo mã số hoặc tên (bỏ dấu, khớp mọi từ); không có hoặc khớp nhiều thì trả cho trợ lý hỏi lại."""
    s = str(q).strip()
    hit = [x for x in ds if str(x.get("id")) == s] or [x for x in ds if _khop(s, ten_cua(x))]
    if len(hit) == 1:
        return hit[0], None
    if not hit:
        return None, {"loi": f"Không có {loai} nào khớp '{s}'."}
    return None, {"can_chon": [{"id": x.get("id"), "ten": ten_cua(x)} for x in hit[:20]], "loi": f"Khớp nhiều {loai}: hỏi người dùng chọn một."}


def tao_van_de(nt, du_an, loai, tieu_de, hang_muc, noi_dung=None, giao_cho=None, han=None, ma_xac_nhan=None) -> dict:
    ts = {k: str(v or "").strip() for k, v in {"du_an": du_an, "loai": loai, "tieu_de": tieu_de, "hang_muc": hang_muc,
                                               "noi_dung": noi_dung, "giao_cho": giao_cho, "han": han}.items()}
    if ma_xac_nhan:
        b, loi = _lay_cho(ma_xac_nhan, "tao_van_de", ts)
        if loi:
            return loi
        v = nt.goi("POST", f"/api/projects/{b['pid']}/issues", json={**b["than"], "client_id": ma_xac_nhan})
        return {"da_ghi": True, "so": v.get("so"), "tieu_de": v.get("title"), "duong_dan": nt.duong_dan(f"/du-an/{b['pid']}#van-de-{v['id']}")}
    if not ts["tieu_de"]:
        return {"loi": "Cần tiêu đề vấn đề."}
    if not ts["hang_muc"]:
        return {"loi": "Vấn đề cần gắn với một hạng mục (vị trí): hỏi người dùng hạng mục nào."}
    k_loai = [k for k, ten in LOAI_VAN_DE.items() if ts["loai"] == k or _khop(ts["loai"], f"{ten} {k.replace('_', ' ')}")]
    if len(k_loai) != 1:
        return {"loi": f"Loại vấn đề '{loai}' không rõ. Chọn một: " + ", ".join(LOAI_VAN_DE.values())}
    d_han = None
    if ts["han"]:
        d_han = _ngay(ts["han"], "Hạn trả lời")
        if isinstance(d_han, dict):
            return d_han
    p, tra = tim_du_an(nt, du_an)
    if tra:
        return tra
    if p.get("role") not in GHI_VD:
        return _khong_quyen(p, "tạo vấn đề")
    ct = nt.goi("GET", f"/api/projects/{p['id']}")
    hm, tra = _chon(ts["hang_muc"], ct.get("items", []), lambda x: x["name"], "hạng mục")
    if tra:
        return tra
    nguoi = None
    if ts["giao_cho"]:
        nguoi, tra = _chon(ts["giao_cho"], [{**m, "id": m["user_id"]} for m in nt.goi("GET", f"/api/projects/{p['id']}/members") or []],
                           lambda x: f"{x.get('full_name') or ''} ({x['username']})", "thành viên dự án")
        if tra:
            return tra
    than = {"kind": k_loai[0], "title": ts["tieu_de"], "body": ts["noi_dung"] or None, "item_id": hm["id"],
            "assignee_id": nguoi["id"] if nguoi else None, "due_date": d_han}
    doc_lai = (f"Tạo vấn đề «{LOAI_VAN_DE[k_loai[0]]}» «{ts['tieu_de']}» tại hạng mục «{hm['name']}», dự án «{p['name']}»"
               + (f"; giao cho {nguoi.get('full_name') or nguoi['username']}" if nguoi else "")
               + (f"; hạn trả lời {_ngay_vn(d_han)}" if d_han else "")
               + (f"; nội dung: «{ts['noi_dung']}»" if ts["noi_dung"] else "") + ".")
    return _tao_cho("tao_van_de", ts, doc_lai, {"pid": p["id"], "than": than})


def tra_loi_van_de(nt, du_an, so, noi_dung=None, trang_thai_moi=None, ma_xac_nhan=None) -> dict:
    ts = {k: str(v or "").strip() for k, v in {"du_an": du_an, "so": so, "noi_dung": noi_dung, "trang_thai_moi": trang_thai_moi}.items()}
    if ma_xac_nhan:
        b, loi = _lay_cho(ma_xac_nhan, "tra_loi_van_de", ts)
        if loi:
            return loi
        nt.goi("POST", f"/api/projects/{b['pid']}/issues/{b['vid']}/replies",
               json={"body": ts["noi_dung"] or None, "status_to": b["tt"], "client_id": ma_xac_nhan})
        return {"da_ghi": True, "so": b["so"], "duong_dan": nt.duong_dan(f"/du-an/{b['pid']}#van-de-{b['vid']}")}
    tt = None
    if ts["trang_thai_moi"]:
        hit = [k for k, ten in TT_VAN_DE.items() if ts["trang_thai_moi"] == k or bo_dau(ts["trang_thai_moi"]) == bo_dau(ten)]
        if len(hit) != 1:
            return {"loi": f"Trạng thái '{trang_thai_moi}' không rõ. Chọn một: " + ", ".join(TT_VAN_DE.values())}
        tt = hit[0]
    if not ts["noi_dung"] and not tt:
        return {"loi": "Cần nội dung trả lời (hoặc trạng thái mới)."}
    p, tra = tim_du_an(nt, du_an)
    if tra:
        return tra
    if p.get("role") not in GHI_VD:
        return _khong_quyen(p, "trả lời vấn đề")
    v = _tim_van_de(nt, p, so)
    if not v:
        return {"loi": f"Không thấy vấn đề '{so}' trong dự án {p['name']}."}
    if tt in ("da_dong", "mo") and v.get("created_by") != nt.goi("GET", "/api/me")["user"]["id"]:
        return {"loi": f"Chỉ người tạo vấn đề ({v.get('nguoi_tao')}) mới đóng hoặc mở lại được. Có thể chuyển «Chờ đóng» để người tạo đóng.",
                "ma": "khong_quyen"}
    doc_lai = (f"Trả lời vấn đề {v['so']} «{v['title']}», dự án «{p['name']}»"
               + (f": «{ts['noi_dung']}»" if ts["noi_dung"] else "")
               + (f"; chuyển trạng thái «{TT_VAN_DE[v['status']]}» → «{TT_VAN_DE[tt]}»" if tt else "") + ".")
    return _tao_cho("tra_loi_van_de", ts, doc_lai, {"pid": p["id"], "vid": v["id"], "so": v["so"], "tt": tt})


NHOM_VIEC = {"ho_so": "Hồ sơ chờ bạn duyệt", "nghiem_thu": "Nghiệm thu chờ bạn duyệt", "phat_sinh": "Phát sinh chờ bạn duyệt",
             "van_de": "Vấn đề chờ bạn xử lý", "kiem_tra": "Kiểm tra vận hành đến hạn"}


def cho_toi_xu_ly(nt) -> dict:
    todo = nt.goi("GET", "/api/me/todo") or {}
    nhom = []
    for k, ten in NHOM_VIEC.items():
        ds = todo.get(k) or []
        if not ds:
            continue
        neo = {"ho_so": "ho-so", "van_de": "van-de"}.get(k)
        viec = [{**x, "duong_dan": nt.duong_dan(f"/du-an/{x['project_id']}" + (f"#{neo}-{x['id']}" if neo and x.get("id") else ""))} for x in ds]
        nhom.append({"loai": ten, "so_luong": len(viec), "viec": viec})
    tong = sum(n["so_luong"] for n in nhom)
    return {"tong_so": tong, "nhom": nhom, **({} if tong else {"ghi_chu": "Không có việc nào đang chờ bạn trên nền tảng."})}


# ---- MCP ----
_phien = {"nt": None, "moc": None}


def _nen_tang():
    """Một phiên đăng nhập cho cả tiến trình MCP; người dùng khai lại kết nối (tệp cấu hình đổi) thì mở phiên mới."""
    try:
        moc = kn.tep_cau_hinh().stat().st_mtime
    except OSError:
        moc = None
    if _phien["nt"] is None or _phien["moc"] != moc:
        _phien["nt"], _phien["moc"] = kn.NenTang.tu_cau_hinh(), moc
    return _phien["nt"]


def _chay(ham, *a, **k) -> str:
    """Gọi phần xử lý với phiên kết nối của máy này; lỗi trả JSON có lý do tiếng Việt thay cho ngoại lệ."""
    try:
        kq = ham(_nen_tang(), *a, **k)
    except (kn.LoiNenTang, OSError, KeyError, ValueError) as e:
        kq = _loi(e)
    return json.dumps(kq, ensure_ascii=False)


def tao_may_chu():
    try:   # mcp 2.x đổi tên FastMCP thành MCPServer (như server/kuro_mcp.py)
        from mcp.server.mcpserver import MCPServer
    except ImportError:
        from mcp.server.fastmcp import FastMCP as MCPServer
    srv = MCPServer("bando", instructions="Nền tảng Bản đồ Cầu Đường (quản lý dự án cầu đường): xem số liệu, ghi sản lượng và vấn đề bằng tài khoản của người dùng. "
                                          "Trả nguyên số nền tảng, không tự tính lại; hỏi lại khi khớp nhiều; mọi lệnh ghi phải đọc lại và chờ người dùng đồng ý.")

    @srv.tool(description="Kiểm tra kết nối với nền tảng Bản đồ Cầu Đường: đã khai chưa, họ tên, phiên bản nền tảng, số dự án được vào; hoặc lý do lỗi.")
    def ket_noi_trang_thai() -> str:
        return json.dumps(trang_thai_ket_noi(kn.NenTang.tu_cau_hinh), ensure_ascii=False)

    @srv.tool(description="Danh sách dự án người dùng được vào trên nền tảng (tên, vai trò, % hoàn thành, đường dẫn).")
    def du_an_danh_sach() -> str:
        return _chay(danh_sach_du_an)

    @srv.tool(description="Tổng quan một dự án đến ngày `den` (YYYY-MM-DD, bỏ trống = hôm nay): % hoàn thành, giá trị hợp đồng, sản lượng lũy kế, "
                          "sản lượng và kế hoạch theo tháng. `du_an`: mã số hoặc tên dự án.")
    def du_an_tong_quan(du_an: str, den: str = "") -> str:
        return _chay(tong_quan_du_an, du_an, den or None)

    @srv.tool(description="Theo từng hạng mục của dự án đến ngày `den`: % hoàn thành, giá trị, thực tế, kế hoạch, chênh lũy kế (đồng); kèm đường dẫn.")
    def hang_muc_gia_tri(du_an: str, den: str = "") -> str:
        return _chay(gia_tri_hang_muc, du_an, den or None)

    @srv.tool(description="Tìm công việc trong dự án theo tên hoặc mã hiệu (bỏ dấu, khớp mọi từ), tuỳ chọn thêm tên hạng mục: khối lượng thiết kế, "
                          "đã làm, %, đơn vị, đường dẫn. Dùng để xác định đúng công việc trước khi trả lời hoặc ghi.")
    def cong_viec_tim(du_an: str, tu_khoa: str, hang_muc: str = "") -> str:
        return _chay(tim_cong_viec, du_an, tu_khoa, hang_muc or None)

    @srv.tool(description="Hồ sơ của dự án người dùng được xem: số hiệu, tên, trạng thái (dang_lam, chia_se, cho_duyet, phat_hanh, luu_tru), đường dẫn.")
    def ho_so_danh_sach(du_an: str, tu_khoa: str = "", trang_thai: str = "") -> str:
        return _chay(danh_sach_ho_so, du_an, tu_khoa or None, trang_thai or None)

    @srv.tool(description="Vấn đề, RFI của dự án; lọc trạng thái (mo, dang_xu_ly, cho_dong, da_dong), quá hạn, giao cho tôi.")
    def van_de_danh_sach(du_an: str, trang_thai: str = "", qua_han: bool = False, giao_cho_toi: bool = False) -> str:
        return _chay(danh_sach_van_de, du_an, trang_thai or None, qua_han, giao_cho_toi)

    @srv.tool(description="Chi tiết một vấn đề theo số (vd VD-012): nội dung, người tạo, người xử lý, hạn, các lần trả lời.")
    def van_de_chi_tiet(du_an: str, so: str) -> str:
        return _chay(chi_tiet_van_de, du_an, so)

    hai_buoc = (" HAI BƯỚC: lần 1 không có ma_xac_nhan chỉ kiểm và trả câu doc_lai (chưa ghi gì); đọc nguyên câu đó cho người dùng. "
                "Chỉ khi người dùng nói đồng ý trong lượt này mới gọi lần 2 với ĐÚNG tham số cũ kèm ma_xac_nhan.")

    @srv.tool(name="ghi_san_luong", description="Ghi khối lượng đã làm cho một công việc (lấy cong_viec_id bằng cong_viec_tim). `ngay` YYYY-MM-DD, `don_vi` đúng đơn vị "
                          "của công việc (không quy đổi), số âm là điều chỉnh giảm và phải có ghi_chu." + hai_buoc)
    def ghi_san_luong_cong_viec(du_an: str, cong_viec_id: int, ngay: str, khoi_luong: float, don_vi: str,
                                ghi_chu: str = "", ma_xac_nhan: str = "") -> str:
        return _chay(ghi_san_luong, du_an, cong_viec_id, ngay, khoi_luong, don_vi, ghi_chu or None, ma_xac_nhan or None)

    @srv.tool(name="tao_van_de", description="Tạo vấn đề hiện trường (loai: Yêu cầu làm rõ (RFI), Sai sót, An toàn, Chất lượng) gắn với một hạng mục (mã hoặc tên); "
                          "tuỳ chọn giao cho thành viên dự án, hạn trả lời YYYY-MM-DD." + hai_buoc)
    def van_de_tao(du_an: str, loai: str, tieu_de: str, hang_muc: str, noi_dung: str = "", giao_cho: str = "", han: str = "",
                   ma_xac_nhan: str = "") -> str:
        return _chay(tao_van_de, du_an, loai, tieu_de, hang_muc, noi_dung or None, giao_cho or None, han or None, ma_xac_nhan or None)

    @srv.tool(name="tra_loi_van_de", description="Trả lời một vấn đề theo số (vd VD-012), tuỳ chọn đổi trạng thái (Mở, Đang xử lý, Chờ đóng, Đã đóng; chỉ người tạo "
                          "đóng hoặc mở lại được)." + hai_buoc)
    def van_de_tra_loi(du_an: str, so: str, noi_dung: str = "", trang_thai_moi: str = "", ma_xac_nhan: str = "") -> str:
        return _chay(tra_loi_van_de, du_an, so, noi_dung or None, trang_thai_moi or None, ma_xac_nhan or None)

    @srv.tool(name="cho_toi_xu_ly", description="Việc đang chờ người dùng xử lý trên mọi dự án (hồ sơ, nghiệm thu, phát sinh chờ duyệt; vấn đề được giao; kiểm tra "
                          "vận hành đến hạn), nhóm theo loại, kèm đường dẫn.")
    def cho_toi_xu_ly_viec() -> str:
        return _chay(cho_toi_xu_ly)

    return srv


if __name__ == "__main__":
    import logging
    logging.getLogger("httpx").setLevel(logging.WARNING)   # không ghi từng yêu cầu HTTP vào nhật ký của Kuro
    tao_may_chu().run("stdio")
