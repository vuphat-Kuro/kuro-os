# -*- coding: utf-8 -*-
"""Bộ não định tuyến (specs/011): trước khi gửi AI, Kuro phân loại câu hỏi bằng từ khoá (không gọi AI, không tốn token)
rồi chỉ gửi nhóm công cụ câu đó cần. Bộ công cụ chốt theo PHIÊN và chỉ THÊM (không bớt): đổi bộ công cụ làm vỡ prompt
cache, bớt qua bớt lại còn tốn hơn. Không chắc thì gửi đủ như cũ.

engine.chat đặt NHOM_LUOT (contextvar) cho lượt; engine.options / cli_engines đọc nó. Lượt tóm tắt của phiên
(engine.tom_tat có sid) dùng lại nhóm đã chốt để giữ cache; lời gọi khác (tự học...) không đặt -> None -> đủ công cụ.
"""
import contextvars
import json
import os
import re
import threading
import time
import unicodedata

import config

# Nhóm -> công cụ built-in của Claude Code, công cụ MCP kuro, có cần context-mode
NHOM = {
    "ghi_tep": {"tich": ("Write", "Edit"), "kuro": ("phong_to_pdf", "luu_khoi_luong"), "ctx": True},
    "web": {"tich": ("WebSearch", "WebFetch"), "kuro": (), "ctx": False},
    "lich": {"tich": (), "kuro": ("hen_nhac",), "ctx": False},
    "kho_skill": {"tich": (), "kuro": ("tim_skill", "doc_skill", "chay_ma_kho", "dien_hoa", "goi_tien_ich"), "ctx": False},
    "giao_viec": {"tich": (), "kuro": ("giao_viec",), "ctx": False},
}
NEN_TICH = ("Read", "Glob", "Grep", "Bash", "Skill", "Agent")              # Bash vẫn theo KURO_ALLOWED_TOOLS
NEN_KURO = ("doc_skill_nganh", "tinh_nhanh", "tinh_python", "tien_do", "tra_nao", "ghi_nho")
TU_KHOA = {   # so trên chữ đã bỏ dấu, chữ thường
    "ghi_tep": r"\b(tep|file|xuat|luu|excel|xlsx?|word|docx?|pdf|bang tinh|boc|khoi luong|ban ve|dwg|dxf|thu muc|"
               r"duong dan|bao cao|bieu mau|mau |viet vao|sua tep|csv|json|hinh anh|anh chup|chup|dinh kem|tai lieu|"
               r"ho so)\b"   # không dùng "anh" trơn: bỏ dấu thì "ảnh" trùng "anh Nghĩa"
               r"|(?<![a-z])[a-z]:[\\/]|\\\\",   # ổ đĩa C:\ (không nhầm "https://")
    "web": r"\b(tra mang|web|internet|google|link|https?|tin tuc|gia thi truong|tim tren mang|online|website|trang mang)\b",
    "lich": r"\b(nhac|hen gio|dat lich|lich|hang ngay|hang tuan|moi thang|moi tuan)\b",
    "kho_skill": r"\b(skill|repo|kho skill|dien hoa|minh hoa|so do|phoi canh|render|tien ich|plugin)\b",
    "giao_viec": r"\b(giao[_ ]?viec|chuyen viec|gui viec|hop[_ ]?viec|phieu)\b|/chuyen\b|chuyen\b.*\b(kiem|cho)|gui\b.*\bkiem",
}
KHO_DAU = re.compile(r"\b(kiem toan|tinh|bien phap|thiet ke|kiem tra|so sanh|lap|phan tich|du toan|tien do)\b")
DAU_HIEU_TEP = ("[Tệp đính kèm", "[Hình ảnh đính kèm", "/api/attachments/")
NHOM_LUOT: contextvars.ContextVar = contextvars.ContextVar("nhom_luot", default=None)
PHIEN = config.STATE / "dinh-tuyen-phien.json"
_KHOA_PHIEN = threading.Lock()   # nhom_phien chạy trong luồng phụ: hai phiên cùng lúc không được ghi đè tệp của nhau
NHAT_KY = config.STATE / "dinh-tuyen.jsonl"


def bat() -> bool:
    return os.getenv("KURO_DINH_TUYEN", "1").strip() != "0"


def _bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def phan_loai(text: str) -> set[str] | None:
    """Nhóm công cụ câu hỏi cần; None = không chắc -> gửi đủ."""
    if len(text or "") > 600:
        return None
    p = _bo_dau(text)
    nhom = {k for k, r in TU_KHOA.items() if re.search(r, p)}
    if any(d in (text or "") for d in DAU_HIEU_TEP):
        nhom.add("ghi_tep")
    return nhom


def nhom_phien(sid: str, text: str) -> list[str] | None:
    """Hợp nhóm của phiên với nhóm câu này (chỉ thêm). Trả None khi tắt định tuyến hoặc phiên đã/đang 'đủ'."""
    if not bat():
        return None
    moi = phan_loai(text)
    with _KHOA_PHIEN:
        try:
            ds = json.loads(PHIEN.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            ds = {}
        cu = ds.get(sid)
        if cu == "du" or moi is None:
            hop = "du"
        else:
            hop = sorted(set(cu or []) | moi)
        if hop != cu:
            ds[sid] = hop
            tam = PHIEN.with_suffix(".tmp")   # ghi tệp tạm rồi đổi tên: đứt giữa chừng không làm hỏng tệp của mọi phiên
            try:
                tam.write_text(json.dumps(ds, ensure_ascii=False), encoding="utf-8")
                os.replace(tam, PHIEN)
            except OSError:   # tệp đang bị giữ (diệt virus...): bỏ lần ghi này, lượt sau ghi lại
                pass
    return None if hop == "du" else hop


def cong_cu(nhom: list[str] | None) -> tuple[set[str] | None, set[str] | None, bool]:
    """(built-in được giữ, tên công cụ kuro được giữ, có context-mode). None = không lọc."""
    if nhom is None:
        return None, None, True
    tich, kuro, ctx = set(NEN_TICH), set(NEN_KURO), False
    for n in nhom:
        tich |= set(NHOM[n]["tich"])
        kuro |= set(NHOM[n]["kuro"])
        ctx = ctx or NHOM[n]["ctx"]
    return tich, kuro, ctx


def cau_de(text: str, nhom: list[str] | None) -> bool:
    """Câu hỏi đáp ngắn, không cần tệp/web/công cụ nặng, không phải việc tính/kiểm/lập: model rẻ trả lời đủ."""
    return nhom == [] and len(text or "") < 160 and not KHO_DAU.search(_bo_dau(text))


def ghi_nhat_ky(sid: str, nhom, so_cong_cu: int, token: int) -> None:
    try:
        with open(NHAT_KY, "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.time(), "sid": sid, "nhom": nhom, "cong_cu": so_cong_cu, "token": token},
                               ensure_ascii=False) + "\n")
    except OSError:
        pass
