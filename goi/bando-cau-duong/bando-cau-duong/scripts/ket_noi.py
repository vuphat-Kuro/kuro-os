# -*- coding: utf-8 -*-
"""Kết nối nền tảng Bản đồ Cầu Đường (đặc tả 006 của nền tảng): cấu hình trên máy, mật khẩu mã hoá DPAPI,
phiên đăng nhập bằng tài khoản riêng của người dùng, gọi API kèm tiêu đề nguồn X-Nguon: kuro-os."""
from __future__ import annotations

import base64
import ctypes
import json
import os
import time
from ctypes import wintypes
from pathlib import Path

import httpx

PHIEN_BAN_TOI_THIEU = (0, 3, 0)
NGUON = "kuro-os"
TEN_TEP = "bando-cau-duong.json"


def thu_muc_state() -> Path:
    """state/ của Kuro: KURO_STATE_DIR, rồi KURO_ROOT/state, rồi tính từ vị trí tệp (goi/<id>/<skill>/scripts)."""
    if os.environ.get("KURO_STATE_DIR"):
        return Path(os.environ["KURO_STATE_DIR"])
    if os.environ.get("KURO_ROOT"):
        return Path(os.environ["KURO_ROOT"]) / "state"
    return Path(__file__).resolve().parents[4] / "state"


def tep_cau_hinh() -> Path:
    return thu_muc_state() / TEN_TEP


# ---- Mã hoá mật khẩu theo tài khoản Windows (DPAPI), không thêm thư viện ----
class _Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi(du_lieu: bytes, ma_hoa: bool) -> bytes:
    buf = ctypes.create_string_buffer(du_lieu, len(du_lieu))
    vao = _Blob(len(du_lieu), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    ra = _Blob()
    crypt = ctypes.windll.crypt32
    ok = (crypt.CryptProtectData(ctypes.byref(vao), "bando-cau-duong", None, None, None, 0x1, ctypes.byref(ra)) if ma_hoa
          else crypt.CryptUnprotectData(ctypes.byref(vao), None, None, None, None, 0x1, ctypes.byref(ra)))
    if not ok:
        raise OSError("Không mã hoá hoặc giải mã được mật khẩu bằng tài khoản Windows này.")
    try:
        return ctypes.string_at(ra.pbData, ra.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(ra.pbData)


def ma_hoa(mat_khau: str) -> str:
    return base64.b64encode(_dpapi(mat_khau.encode("utf-8"), True)).decode("ascii")


def giai_ma(chuoi: str) -> str:
    return _dpapi(base64.b64decode(chuoi), False).decode("utf-8")


# ---- Cấu hình ----
def chuan_dia_chi(dia_chi: str) -> str:
    d = (dia_chi or "").strip().rstrip("/")
    if not (d.startswith("http://") or d.startswith("https://")):
        raise ValueError("Địa chỉ nền tảng phải bắt đầu bằng http:// hoặc https:// (vd http://192.168.1.20:3000).")
    return d


def doc_cau_hinh() -> dict | None:
    try:
        return json.loads(tep_cau_hinh().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def luu_cau_hinh(dia_chi: str, ten_dang_nhap: str, mat_khau: str, ho_ten: str | None = None) -> dict:
    ten = (ten_dang_nhap or "").strip()
    if not ten or not mat_khau:
        raise ValueError("Cần tên đăng nhập và mật khẩu.")
    cfg = {"dia_chi": chuan_dia_chi(dia_chi), "ten_dang_nhap": ten, "mat_khau": ma_hoa(mat_khau),
           "ho_ten": ho_ten, "kiem_tra_luc": time.strftime("%Y-%m-%d %H:%M") if ho_ten else None, "ngat": False}
    tep_cau_hinh().parent.mkdir(parents=True, exist_ok=True)
    tep_cau_hinh().write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return cfg


def ngat_ket_noi() -> None:
    """Ngắt kết nối nhưng giữ thông tin đã khai, để lần khai lại chỉ cần sửa chỗ cần sửa (vd đổi máy chủ)."""
    cfg = doc_cau_hinh()
    if cfg:
        cfg["ngat"] = True
        tep_cau_hinh().write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def xoa_cau_hinh() -> None:
    tep_cau_hinh().unlink(missing_ok=True)


# ---- Gọi nền tảng ----
class LoiNenTang(Exception):
    """ma: chua_khai, sai_mat_khau, bi_khoa, khong_toi_duoc, ban_cu, khong_quyen, khong_thay, xung_dot, loi"""

    def __init__(self, ma: str, thong_bao: str, them: dict | None = None):
        super().__init__(thong_bao)
        self.ma, self.thong_bao, self.them = ma, thong_bao, them or {}


def _phien_ban(s: str) -> tuple:
    try:
        return tuple(int(x) for x in str(s).split(".")[:3])
    except ValueError:
        return (0,)


class NenTang:
    def __init__(self, dia_chi: str, ten_dang_nhap: str, mat_khau: str, transport: httpx.BaseTransport | None = None, timeout: float = 15):
        self.dia_chi = chuan_dia_chi(dia_chi)
        self._ten, self._mk = ten_dang_nhap, mat_khau
        self.c = httpx.Client(base_url=self.dia_chi, headers={"X-Nguon": NGUON}, transport=transport, timeout=timeout)
        self._da_dang_nhap = False
        self.ho_ten = None

    @classmethod
    def tu_cau_hinh(cls, transport: httpx.BaseTransport | None = None) -> "NenTang":
        cfg = doc_cau_hinh()
        if not cfg or cfg.get("ngat"):
            raise LoiNenTang("chua_khai", "Chưa khai kết nối nền tảng Bản đồ Cầu Đường. Vào Cài đặt › Plugins › Bản đồ Cầu Đường › Khai kết nối.")
        return cls(cfg["dia_chi"], cfg["ten_dang_nhap"], giai_ma(cfg["mat_khau"]), transport)

    def duong_dan(self, tuong_doi: str | None) -> str | None:
        return f"{self.dia_chi}{tuong_doi}" if tuong_doi else None

    def _gui(self, phuong_thuc: str, duong: str, **kw) -> httpx.Response:
        try:
            return self.c.request(phuong_thuc, duong, **kw)
        except httpx.TransportError as e:
            raise LoiNenTang("khong_toi_duoc", f"Không tới được nền tảng tại {self.dia_chi} ({type(e).__name__}). Kiểm tra máy chủ đang chạy và địa chỉ đã khai.") from e

    @staticmethod
    def _loi(r: httpx.Response) -> str:
        try:
            return r.json().get("loi") or r.text
        except ValueError:
            return r.text or f"Lỗi {r.status_code}"

    def dang_nhap(self) -> None:
        r = self._gui("POST", "/api/login", json={"username": self._ten, "password": self._mk})
        if r.status_code == 429:
            raise LoiNenTang("bi_khoa", self._loi(r))
        if r.status_code == 401:
            loi = self._loi(r)
            raise LoiNenTang("bi_khoa" if "khoá" in loi or "khóa" in loi else "sai_mat_khau", loi)
        if r.status_code >= 400:
            raise LoiNenTang("loi", self._loi(r))
        self.ho_ten = r.json()["user"]["full_name"]
        self._da_dang_nhap = True

    def goi(self, phuong_thuc: str, duong: str, json: dict | None = None, params: dict | None = None):
        """Gọi API; hết phiên thì đăng nhập lại đúng MỘT lần (nền tảng khoá 15 phút sau 5 lần sai, không thử liên tục)."""
        if not self._da_dang_nhap:
            self.dang_nhap()
        r = self._gui(phuong_thuc, duong, json=json, params=params)
        if r.status_code == 401:
            self.dang_nhap()
            r = self._gui(phuong_thuc, duong, json=json, params=params)
        if r.status_code == 401:
            raise LoiNenTang("sai_mat_khau", self._loi(r))
        if r.status_code == 403:
            raise LoiNenTang("khong_quyen", self._loi(r))
        if r.status_code == 404:
            raise LoiNenTang("khong_thay", self._loi(r))
        if r.status_code == 409:
            try:
                them = r.json()
            except ValueError:
                them = {}
            raise LoiNenTang("xung_dot", self._loi(r), them)
        if r.status_code >= 400:
            raise LoiNenTang("loi", self._loi(r))
        return r.json() if r.content else None

    def kiem_tra(self) -> dict:
        """Phiên bản nền tảng (≥ 0.3.0), đăng nhập, họ tên, số dự án được vào."""
        r = self._gui("GET", "/api/version")
        pb = None
        if r.status_code == 200:
            try:
                pb = r.json().get("phien_ban")
            except ValueError:
                pb = None
        if not pb or _phien_ban(pb) < PHIEN_BAN_TOI_THIEU:
            can = ".".join(map(str, PHIEN_BAN_TOI_THIEU))
            raise LoiNenTang("ban_cu", f"Nền tảng tại {self.dia_chi} là bản {pb or 'cũ'}; cần bản {can} trở lên. Nhờ quản trị cập nhật nền tảng.")
        self.dang_nhap()
        du_an = self.goi("GET", "/api/projects") or []
        return {"ho_ten": self.ho_ten, "phien_ban_nen_tang": pb, "so_du_an": len(du_an), "dia_chi": self.dia_chi}
