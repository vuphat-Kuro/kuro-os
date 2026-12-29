# -*- coding: utf-8 -*-
"""Kết nối nền tảng Bản đồ Cầu Đường (đặc tả 006 của nền tảng): cấu hình trên máy, mật khẩu mã hoá DPAPI,
phiên đăng nhập bằng tài khoản riêng của người dùng, gọi API kèm tiêu đề nguồn X-Nguon: kuro-os.
Bản đồ nằm sau Cổng làm việc chung (đặc tả 002 của hệ thống quản trị) thì đăng nhập bằng tài khoản Cổng, gọi qua /ban-do."""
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
TIEN_TO_CONG = "/ban-do"   # đường của Bản đồ sau Cổng
DOI_MK = "Đăng nhập Cổng trên trình duyệt để đổi mật khẩu trước."
# Bản đồ sau Cổng từ chối (403): mảnh câu của Bản đồ -> (mã, câu báo). Không khớp mảnh nào thì báo nguyên câu của Bản đồ
TU_CHOI_CONG = (("Cần đổi mật khẩu", "doi_mat_khau", DOI_MK),
                ("chưa được cấp quyền vào Bản đồ", "khong_quyen", "Tài khoản chưa được giao quyền Bản đồ ở Cổng. Liên hệ quản trị Cổng."),
                ("đang chờ quản trị Bản đồ ghép", "cho_ghep", "Tài khoản Bản đồ cũ chưa được ghép, liên hệ quản trị Bản đồ."))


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


def luu_cau_hinh(dia_chi: str, ten_dang_nhap: str, mat_khau: str, ho_ten: str | None = None, kieu: str | None = None) -> dict:
    ten = (ten_dang_nhap or "").strip()
    if not ten or not mat_khau:
        raise ValueError("Cần tên đăng nhập và mật khẩu.")
    cfg = {"dia_chi": chuan_dia_chi(dia_chi), "ten_dang_nhap": ten, "mat_khau": ma_hoa(mat_khau),
           "ho_ten": ho_ten, "kiem_tra_luc": time.strftime("%Y-%m-%d %H:%M") if ho_ten else None, "ngat": False, "kieu": kieu}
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
    """ma: chua_khai, sai_mat_khau, bi_khoa, khong_toi_duoc, ban_cu, khong_quyen, khong_thay, xung_dot, loi;
    qua Cổng thêm: chua_mo, qua_nhieu_lan, doi_mat_khau, cho_ghep, cong_ngung, da_chuyen"""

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
        self.kieu = None   # "cong" (Cổng có Bản đồ) hoặc "rieng"; nhận biết lại ở lần đăng nhập đầu của mỗi phiên

    @classmethod
    def tu_cau_hinh(cls, transport: httpx.BaseTransport | None = None) -> "NenTang":
        cfg = doc_cau_hinh()
        if not cfg or cfg.get("ngat"):
            raise LoiNenTang("chua_khai", "Chưa khai kết nối nền tảng Bản đồ Cầu Đường. Vào Cài đặt › Plugins › Bản đồ Cầu Đường › Khai kết nối.")
        return cls(cfg["dia_chi"], cfg["ten_dang_nhap"], giai_ma(cfg["mat_khau"]), transport)

    def duong_dan(self, tuong_doi: str | None) -> str | None:
        return f"{self.dia_chi}{self._tt}{tuong_doi}" if tuong_doi else None

    @property
    def _tt(self) -> str:
        return TIEN_TO_CONG if self.kieu == "cong" else ""

    def nhan_biet(self) -> str:
        """Địa chỉ đã khai là Cổng có Bản đồ ("cong") hay Bản đồ chạy riêng ("rieng")."""
        r = self._gui("GET", "/api/v1/auth/status")
        try:
            la_cong = r.status_code == 200 and "needsSetup" in r.json()["data"]
        except (ValueError, KeyError, TypeError):
            la_cong = False
        if la_cong and self._gui("GET", TIEN_TO_CONG + "/health").status_code != 200:
            raise LoiNenTang("chua_mo", f"Cổng này chưa mở Bản đồ, hoặc Bản đồ đang ngừng ({self.dia_chi}). Hỏi quản trị Cổng.")
        self.kieu = "cong" if la_cong else "rieng"
        return self.kieu

    def _gui(self, phuong_thuc: str, duong: str, **kw) -> httpx.Response:
        try:
            return self.c.request(phuong_thuc, duong, **kw)
        except httpx.TransportError as e:
            raise LoiNenTang("khong_toi_duoc", f"Không tới được nền tảng tại {self.dia_chi} ({type(e).__name__}). Kiểm tra máy chủ đang chạy và địa chỉ đã khai; máy chủ đã đổi địa chỉ thì hỏi quản trị địa chỉ mới.") from e

    @staticmethod
    def _loi(r: httpx.Response) -> str:
        try:
            d = r.json()
            return d.get("loi") or (d.get("error") or {}).get("message") or r.text   # Bản đồ: loi; Cổng: error.message
        except (ValueError, AttributeError):
            return r.text or f"Lỗi {r.status_code}"

    def _dang_nhap_cong(self) -> None:
        r = self._gui("POST", "/api/v1/auth/login", json={"identifier": self._ten, "password": self._mk})
        loi = {401: ("sai_mat_khau", "Sai mã nhân viên hoặc mật khẩu Cổng. Tài khoản Bản đồ cũ không đăng nhập được ở đây: nhập tài khoản Cổng."),
               423: ("bi_khoa", "Tài khoản đang bị khóa, liên hệ quản trị Cổng."),
               429: ("qua_nhieu_lan", "Gõ sai quá nhiều lần, chờ ít phút rồi thử lại.")}.get(r.status_code)
        if loi:
            raise LoiNenTang(*loi)
        if r.status_code >= 400:
            raise LoiNenTang("loi", self._loi(r))
        nguoi = r.json()["data"]["user"]
        if nguoi.get("mustChangePassword"):
            raise LoiNenTang("doi_mat_khau", DOI_MK)
        self.ho_ten = nguoi.get("displayName")
        self._da_dang_nhap = True   # cookie phiên của Cổng nằm trong self.c, không ghi ra đĩa

    def dang_nhap(self) -> None:
        if not self.kieu:
            self.nhan_biet()
        if self.kieu == "cong":
            return self._dang_nhap_cong()
        r = self._gui("POST", "/api/login", json={"username": self._ten, "password": self._mk})
        if r.status_code == 409:
            try:
                cong = r.json().get("cong")
            except (ValueError, AttributeError):
                cong = None
            if cong:   # kết nối cũ khai bằng tài khoản Bản đồ: không báo sai mật khẩu, không thử lại
                raise LoiNenTang("da_chuyen", f"Bản đồ đã chuyển sang đăng nhập qua Cổng tại {cong}. "
                                              "Bấm Khai kết nối, nhập địa chỉ đó và tài khoản Cổng của bạn.")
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
        r = self._gui(phuong_thuc, self._tt + duong, json=json, params=params)
        if r.status_code == 401:
            self.dang_nhap()
            r = self._gui(phuong_thuc, self._tt + duong, json=json, params=params)
        if r.status_code == 401:
            raise LoiNenTang("sai_mat_khau", self._loi(r))
        if r.status_code == 403:
            loi = self._loi(r)
            for manh, ma, cau in TU_CHOI_CONG if self.kieu == "cong" else ():
                if manh in loi:
                    raise LoiNenTang(ma, cau)
            raise LoiNenTang("khong_quyen", loi)
        if r.status_code == 503 and self.kieu == "cong":
            raise LoiNenTang("cong_ngung", "Cổng đang ngừng, thử lại sau.")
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
        self.nhan_biet()
        r = self._gui("GET", self._tt + "/api/version")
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
