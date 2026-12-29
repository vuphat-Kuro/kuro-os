"""Gói bando-cau-duong: kết nối nền tảng Bản đồ Cầu Đường (cấu hình, DPAPI, phiên đăng nhập), công cụ MCP.
Chạy: .venv\\Scripts\\python -m unittest tests.test_goi_bando"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import httpx

TMP = tempfile.mkdtemp()
os.environ["KURO_STATE_DIR"] = TMP
os.environ["KURO_BRAINS_DIR"] = TMP
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "goi" / "bando-cau-duong" / "bando-cau-duong" / "scripts"))

import ket_noi as kn  # noqa: E402

_ENV_CU = {}


def setUpModule():
    # ket_noi đọc KURO_STATE_DIR lúc chạy; chạy cả bộ thì tệp test import sau đã ghi đè biến này lúc import
    for k in ("KURO_STATE_DIR", "KURO_BRAINS_DIR"):
        _ENV_CU[k] = os.environ.get(k)
        os.environ[k] = TMP


def tearDownModule():
    for k, v in _ENV_CU.items():
        os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


class NenTangGia:
    """Máy chủ nền tảng giả: đếm lần gọi, ghi tiêu đề, cho phép giả hết phiên, sai mật khẩu, khoá, bản cũ."""

    def __init__(self, phien_ban="0.3.0", mat_khau="dung", khoa=False):
        self.phien_ban, self.mat_khau, self.khoa = phien_ban, mat_khau, khoa
        self.dang_nhap = 0
        self.tieu_de = []
        self.het_phien_mot_lan = False
        self.du_lieu = {}   # duong -> json tra ve (GET)
        self.ghi = []       # (duong, body) cua cac lenh POST khac login
        self.tra_ghi = {}   # duong -> json tra ve (POST)

    def __call__(self, req: httpx.Request) -> httpx.Response:
        self.tieu_de.append(req.headers.get("x-nguon"))
        p = req.url.path
        if p == "/api/version":
            return httpx.Response(200, json={"phien_ban": self.phien_ban}) if self.phien_ban else httpx.Response(404, json={"loi": "Không có đường dẫn này"})
        if p == "/api/login":
            self.dang_nhap += 1
            body = json.loads(req.content)
            if self.khoa:
                return httpx.Response(401, json={"loi": "Tài khoản đã bị khoá. Liên hệ quản trị."})
            if body["password"] != self.mat_khau:
                return httpx.Response(401, json={"loi": "Sai tên đăng nhập hoặc mật khẩu"})
            return httpx.Response(200, json={"user": {"full_name": "Nguyễn Văn Thử"}}, headers={"set-cookie": "sid=abc; Path=/"})
        if self.het_phien_mot_lan:
            self.het_phien_mot_lan = False
            return httpx.Response(401, json={"loi": "Chưa đăng nhập"})
        if req.method == "POST":
            self.ghi.append((p, json.loads(req.content or b"{}")))
            return httpx.Response(201, json=self.tra_ghi.get(p, {"ok": True}))
        if p in self.du_lieu:
            return httpx.Response(200, json=self.du_lieu[p])
        if p == "/api/projects":
            return httpx.Response(200, json=[{"id": 4, "name": "Phương Thành", "role": "ky_thuat"}])
        return httpx.Response(404, json={"loi": "Không tìm thấy"})


def nen_tang(gia, mat_khau="dung"):
    return kn.NenTang("http://nas:3000/", "thu", mat_khau, transport=httpx.MockTransport(gia))


class KetNoi(unittest.TestCase):
    def tearDown(self):
        kn.xoa_cau_hinh()

    def test_cau_hinh_ma_hoa_mat_khau_va_chuan_dia_chi(self):
        kn.luu_cau_hinh("  http://192.168.1.20:3000/ ", "thu", "mat-khau-bi-mat", "Nguyễn Văn Thử")
        tho = kn.tep_cau_hinh().read_text(encoding="utf-8")
        self.assertNotIn("mat-khau-bi-mat", tho)
        cfg = kn.doc_cau_hinh()
        self.assertEqual(cfg["dia_chi"], "http://192.168.1.20:3000")
        self.assertEqual(kn.giai_ma(cfg["mat_khau"]), "mat-khau-bi-mat")
        with self.assertRaises(ValueError):
            kn.chuan_dia_chi("192.168.1.20:3000")

    def test_ngat_ket_noi_giu_thong_tin_nhung_bao_chua_khai(self):
        kn.luu_cau_hinh("http://nas:3000", "thu", "x")
        kn.ngat_ket_noi()
        self.assertEqual(kn.doc_cau_hinh()["dia_chi"], "http://nas:3000")
        with self.assertRaises(kn.LoiNenTang) as e:
            kn.NenTang.tu_cau_hinh()
        self.assertEqual(e.exception.ma, "chua_khai")

    def test_kiem_tra_va_tieu_de_nguon(self):
        gia = NenTangGia()
        kq = nen_tang(gia).kiem_tra()
        self.assertEqual(kq, {"ho_ten": "Nguyễn Văn Thử", "phien_ban_nen_tang": "0.3.0", "so_du_an": 1, "dia_chi": "http://nas:3000"})
        self.assertTrue(all(t == "kuro-os" for t in gia.tieu_de))

    def test_het_phien_dang_nhap_lai_dung_mot_lan(self):
        gia = NenTangGia()
        nt = nen_tang(gia)
        nt.goi("GET", "/api/projects")
        gia.het_phien_mot_lan = True
        self.assertEqual(nt.goi("GET", "/api/projects")[0]["id"], 4)
        self.assertEqual(gia.dang_nhap, 2)

    def test_loi_ro_rang(self):
        for gia, mk, ma in [(NenTangGia(), "sai", "sai_mat_khau"), (NenTangGia(khoa=True), "dung", "bi_khoa"),
                            (NenTangGia(phien_ban="0.2.4"), "dung", "ban_cu"), (NenTangGia(phien_ban=None), "dung", "ban_cu")]:
            with self.assertRaises(kn.LoiNenTang) as e:
                nen_tang(gia, mk).kiem_tra()
            self.assertEqual(e.exception.ma, ma, e.exception.thong_bao)

        def mat_mang(_req):
            raise httpx.ConnectError("refused")
        with self.assertRaises(kn.LoiNenTang) as e:
            kn.NenTang("http://nas:3000", "thu", "dung", transport=httpx.MockTransport(mat_mang)).kiem_tra()
        self.assertEqual(e.exception.ma, "khong_toi_duoc")
        self.assertIn("http://nas:3000", e.exception.thong_bao)


class CongGia:
    """Cổng làm việc chung giả, có Bản đồ ở /ban-do: đếm lần đăng nhập, ghi cookie và tiêu đề từng lời gọi tới Bản đồ."""

    def __init__(self, mo_ban_do=True, dang_nhap_tra=None, doi_mk=False, ban_do_tra=None):
        self.mo_ban_do, self.dang_nhap_tra, self.doi_mk, self.ban_do_tra = mo_ban_do, dang_nhap_tra, doi_mk, ban_do_tra
        self.dang_nhap = 0
        self.goi = []   # (đường, cookie, x-nguon)
        self.het_phien_mot_lan = False

    def __call__(self, req: httpx.Request) -> httpx.Response:
        p = req.url.path
        if p == "/api/v1/auth/status":
            return httpx.Response(200, json={"data": {"needsSetup": False}})
        if p == "/ban-do/health":
            return httpx.Response(200, json={"status": "ok"}) if self.mo_ban_do else httpx.Response(502, text="Ban do chua chay")
        if p == "/api/v1/auth/login":
            self.dang_nhap += 1
            body = json.loads(req.content)
            if self.dang_nhap_tra:
                return httpx.Response(self.dang_nhap_tra, json={"error": {"code": "X", "message": "câu của Cổng"}})
            if body != {"identifier": "mau.gdbdh", "password": "dung"}:
                return httpx.Response(401, json={"error": {"code": "INVALID_CREDENTIALS", "message": "câu của Cổng"}})
            return httpx.Response(200, json={"data": {"user": {"displayName": "Trần Thị Cổng", "mustChangePassword": self.doi_mk}}},
                                  headers={"set-cookie": "pt_session=bi-mat-phien; Path=/; HttpOnly"})
        if p == "/ban-do/api/version":
            return httpx.Response(200, json={"phien_ban": "0.5.0"})
        if p.startswith("/ban-do/api/"):
            self.goi.append((p, req.headers.get("cookie"), req.headers.get("x-nguon")))
            if self.ban_do_tra:
                return httpx.Response(self.ban_do_tra[0], json={"loi": self.ban_do_tra[1]})
            if self.het_phien_mot_lan:
                self.het_phien_mot_lan = False
                return httpx.Response(401, json={"loi": "Chưa đăng nhập", "cong": "http://cong:3020"})
            if p == "/ban-do/api/projects":
                return httpx.Response(200, json=[{"id": 4, "name": "Phương Thành", "role": "ky_thuat"}])
        return httpx.Response(404, json={"loi": "Không có đường dẫn này"})


def qua_cong(gia, mat_khau="dung"):
    return kn.NenTang("http://cong:3020", "mau.gdbdh", mat_khau, transport=httpx.MockTransport(gia))


class QuaCong(unittest.TestCase):
    """Đặc tả 002 của hệ thống quản trị (contracts/kuro-dang-nhap.md): Bản đồ nằm sau Cổng, đăng nhập bằng tài khoản Cổng."""

    def tearDown(self):
        kn.xoa_cau_hinh()

    def test_nhan_biet_ba_kieu_may_chu(self):
        nt = qua_cong(CongGia())
        kq = nt.kiem_tra()
        self.assertEqual(nt.kieu, "cong")
        self.assertEqual(kq, {"ho_ten": "Trần Thị Cổng", "phien_ban_nen_tang": "0.5.0", "so_du_an": 1, "dia_chi": "http://cong:3020"})

        gia = CongGia(mo_ban_do=False)
        with self.assertRaises(kn.LoiNenTang) as e:
            qua_cong(gia).kiem_tra()
        self.assertEqual(e.exception.ma, "chua_mo")
        self.assertIn("Cổng này chưa mở Bản đồ", e.exception.thong_bao)
        self.assertEqual(gia.dang_nhap, 0)

        nt = nen_tang(NenTangGia())
        nt.kiem_tra()
        self.assertEqual(nt.kieu, "rieng")
        self.assertEqual(nt.duong_dan("/du-an/4"), "http://nas:3000/du-an/4")

    def test_goi_ban_do_qua_cong_kem_cookie_va_nguon(self):
        gia = CongGia()
        nt = qua_cong(gia)
        self.assertEqual(nt.goi("GET", "/api/projects")[0]["id"], 4)
        self.assertEqual(gia.goi, [("/ban-do/api/projects", "pt_session=bi-mat-phien", "kuro-os")])
        self.assertEqual(nt.duong_dan("/du-an/4"), "http://cong:3020/ban-do/du-an/4")

    def test_het_phien_dang_nhap_lai_dung_mot_lan(self):
        gia = CongGia()
        nt = qua_cong(gia)
        nt.goi("GET", "/api/projects")
        gia.het_phien_mot_lan = True
        self.assertEqual(nt.goi("GET", "/api/projects")[0]["id"], 4)
        self.assertEqual(gia.dang_nhap, 2)

    def test_doi_loi_sang_cau_bao(self):
        for gia, mk, ma, cau in [
            (CongGia(), "sai", "sai_mat_khau", "Sai mã nhân viên hoặc mật khẩu Cổng"),
            (CongGia(dang_nhap_tra=423), "dung", "bi_khoa", "Tài khoản đang bị khóa, liên hệ quản trị Cổng"),
            (CongGia(dang_nhap_tra=429), "dung", "qua_nhieu_lan", "Gõ sai quá nhiều lần, chờ ít phút rồi thử lại"),
            (CongGia(doi_mk=True), "dung", "doi_mat_khau", "Đăng nhập Cổng trên trình duyệt để đổi mật khẩu trước"),
            (CongGia(ban_do_tra=(403, "Cần đổi mật khẩu ở Cổng làm việc chung trước khi vào Bản đồ.")), "dung", "doi_mat_khau",
             "Đăng nhập Cổng trên trình duyệt để đổi mật khẩu trước"),
            (CongGia(ban_do_tra=(403, "Tài khoản chưa được cấp quyền vào Bản đồ. Liên hệ quản trị Cổng.")), "dung", "khong_quyen",
             "Tài khoản chưa được giao quyền Bản đồ ở Cổng"),
            (CongGia(ban_do_tra=(403, "Tài khoản Bản đồ cũ của anh/chị đang chờ quản trị Bản đồ ghép.")), "dung", "cho_ghep",
             "Tài khoản Bản đồ cũ chưa được ghép, liên hệ quản trị Bản đồ"),
            (CongGia(ban_do_tra=(403, "Chỉ trưởng nhóm mới sửa được.")), "dung", "khong_quyen", "Chỉ trưởng nhóm mới sửa được."),
            (CongGia(ban_do_tra=(503, "Cổng làm việc chung đang ngừng. Thử lại sau ít phút.")), "dung", "cong_ngung", "Cổng đang ngừng, thử lại sau"),
        ]:
            with self.assertRaises(kn.LoiNenTang) as e:
                qua_cong(gia, mk).goi("GET", "/api/projects")
            self.assertEqual(e.exception.ma, ma, e.exception.thong_bao)
            self.assertIn(cau, e.exception.thong_bao)
            self.assertNotIn("câu của Cổng", e.exception.thong_bao)
            self.assertLessEqual(gia.dang_nhap, 1, ma)   # không lỗi nào làm gói tự đăng nhập lại

    def test_dia_chi_cu_da_chuyen_sang_cong(self):
        dem = {"dang_nhap": 0}

        def ban_do_sau_cong(req):
            if req.url.path == "/api/version":
                return httpx.Response(200, json={"phien_ban": "0.5.0"})
            if req.url.path == "/api/login":
                dem["dang_nhap"] += 1
                return httpx.Response(409, json={"loi": "Bản đồ đang đăng nhập qua Cổng làm việc chung.", "cong": "http://cong:3020"})
            return httpx.Response(404, json={"loi": "Không có đường dẫn này"})
        with self.assertRaises(kn.LoiNenTang) as e:
            kn.NenTang("http://nas:3000", "chihuy", "cu", transport=httpx.MockTransport(ban_do_sau_cong)).kiem_tra()
        self.assertEqual(e.exception.ma, "da_chuyen")
        self.assertIn("http://cong:3020", e.exception.thong_bao)
        self.assertIn("Khai kết nối", e.exception.thong_bao)
        self.assertNotIn("Sai", e.exception.thong_bao)
        self.assertEqual(dem["dang_nhap"], 1)

    def test_luu_kieu_va_cookie_khong_ghi_ra_dia(self):
        kn.luu_cau_hinh("http://cong:3020", "mau.gdbdh", "dung", "Trần Thị Cổng", "cong")
        self.assertEqual(kn.doc_cau_hinh()["kieu"], "cong")
        gia = CongGia()
        kn.NenTang.tu_cau_hinh(httpx.MockTransport(gia)).goi("GET", "/api/projects")
        self.assertEqual(len(gia.goi), 1)
        for tep in Path(TMP).rglob("*"):
            if tep.is_file():
                self.assertNotIn(b"bi-mat-phien", tep.read_bytes(), tep.name)

    def test_khong_toi_duoc_goi_y_hoi_dia_chi_moi(self):
        def mat_mang(_req):
            raise httpx.ConnectError("refused")
        with self.assertRaises(kn.LoiNenTang) as e:
            kn.NenTang("http://nas:3000", "thu", "dung", transport=httpx.MockTransport(mat_mang)).goi("GET", "/api/projects")
        self.assertEqual(e.exception.ma, "khong_toi_duoc")
        self.assertIn("địa chỉ mới", e.exception.thong_bao)


if __name__ == "__main__":
    unittest.main()


import subprocess  # noqa: E402
import mcp_chay as mc  # noqa: E402

SETUP = ROOT / "goi" / "bando-cau-duong" / "bando-cau-duong" / "scripts" / "bando_setup.py"


def chay_setup(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", str(SETUP), *args], capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "KURO_STATE_DIR": TMP})
    return json.loads(r.stdout.strip().splitlines()[-1])


class KhaiKetNoi(unittest.TestCase):
    def tearDown(self):
        kn.xoa_cau_hinh()

    def test_status_chua_khai_va_ngat(self):
        d = chay_setup("status")
        self.assertEqual((d["trang_thai"], d["goi_y"], d["nhan_cai"], d["nhan_go"]), ("chua_cai", ["install"], "Khai kết nối", "Ngắt kết nối"))
        kn.luu_cau_hinh("http://127.0.0.1:9", "thu", "x", "Thử")
        d = chay_setup("status")   # máy chủ không có: lỗi, gợi ý khai lại
        self.assertEqual((d["trang_thai"], d["goi_y"]), ("loi", ["install"]))
        self.assertIn("Không tới được", d["thong_bao"])
        d = chay_setup("uninstall")
        self.assertEqual(d["trang_thai"], "chua_cai")
        self.assertIn("Đã ngắt kết nối với http://127.0.0.1:9", d["thong_bao"])
        self.assertEqual(kn.doc_cau_hinh()["ten_dang_nhap"], "thu", "ngắt vẫn giữ thông tin để khai lại nhanh")

    def test_trang_thai_ket_noi_bao_ly_do(self):
        self.assertEqual(mc.trang_thai_ket_noi(kn.NenTang.tu_cau_hinh)["ma"], "chua_khai")
        for gia, mk, ma in [(NenTangGia(), "sai", "sai_mat_khau"), (NenTangGia(khoa=True), "dung", "bi_khoa"), (NenTangGia(phien_ban="0.2.4"), "dung", "ban_cu")]:
            kq = mc.trang_thai_ket_noi(lambda g=gia, m=mk: nen_tang(g, m))
            self.assertEqual((kq["da_ket_noi"], kq["ma"]), (False, ma))
        kq = mc.trang_thai_ket_noi(lambda: nen_tang(NenTangGia()))
        self.assertEqual((kq["da_ket_noi"], kq["ho_ten"], kq["so_du_an"]), (True, "Nguyễn Văn Thử", 1))


class CongCuXem(unittest.TestCase):
    def setUp(self):
        self.gia = NenTangGia()
        self.gia.du_lieu["/api/projects"] = [{"id": 4, "name": "Mở rộng cao tốc – Phương Thành", "role": "ky_thuat", "percent": 85.2},
                                             {"id": 1, "name": "Đường trục phía Tây", "role": "xem", "percent": 31},
                                             {"id": 7, "name": "Cầu Phương Thành 2", "role": "xem", "percent": 0}]
        self.gia.du_lieu["/api/projects/4/tong-quan"] = {
            "du_an": {"id": 4, "ten": "Phương Thành", "den": "2026-11-30", "phan_tram": 84.82, "luy_ke": 486148886804, "duong_dan": "/du-an/4"},
            "hang_muc": [{"id": 14, "ten": "Cầu cạn", "phan_tram": 91.06, "thuc_te": 477e9, "lay_theo": [17, 18], "duong_dan": "/du-an/4#hang-muc-14"}],
            "doan": [], "theo_thang": [{"thang": "2026-11", "thuc_hien": 31263114361, "ke_hoach": None}], "ke_hoach_da_ghep": False}
        self.gia.du_lieu["/api/projects/4/cong-viec"] = {"tong_so": 1, "cong_viec": [
            {"id": 286, "ten": "Bê tông bệ trụ T15P", "don_vi": "m3", "khoi_luong_thiet_ke": 64.33, "da_lam": 64.33, "duong_dan": "/du-an/4#cong-viec-286"}]}
        self.gia.du_lieu["/api/projects/4/issues"] = [{"id": 9, "so": "VD-012", "kind": "chat_luong", "title": "Nứt lan can", "status": "mo",
                                                        "due_date": "2026-12-18", "qua_han": False, "so_tra_loi": 0}]
        self.gia.du_lieu["/api/projects/4/issues/9"] = {**self.gia.du_lieu["/api/projects/4/issues"][0], "body": "Nứt chân lan can T14P", "replies": []}
        self.nt = nen_tang(self.gia)

    def test_tim_du_an_theo_ma_ten_va_khop_nhieu(self):
        self.assertEqual(mc.tim_du_an(self.nt, "4")[0]["id"], 4)
        self.assertEqual(mc.tim_du_an(self.nt, "duong truc")[0]["id"], 1)
        p, tra = mc.tim_du_an(self.nt, "Phương Thành")
        self.assertIsNone(p)
        self.assertEqual([x["id"] for x in tra["can_chon"]], [4, 7])
        self.assertIn("loi", mc.tim_du_an(self.nt, "không có")[1])

    def test_tong_quan_tra_nguyen_so_kem_duong_dan_day_du(self):
        kq = mc.tong_quan_du_an(self.nt, "4", "2026-11-30")
        self.assertEqual(kq["du_an"]["luy_ke"], 486148886804)
        self.assertEqual(kq["du_an"]["phan_tram"], 84.82)
        self.assertEqual(kq["du_an"]["duong_dan"], "http://nas:3000/du-an/4")
        hm = mc.gia_tri_hang_muc(self.nt, "4")["hang_muc"][0]
        self.assertEqual((hm["phan_tram"], hm["duong_dan"]), (91.06, "http://nas:3000/du-an/4#hang-muc-14"))

    def test_cong_viec_van_de(self):
        cv = mc.tim_cong_viec(self.nt, "4", "bê tông bệ", "T15P")["cong_viec"][0]
        self.assertEqual(cv["duong_dan"], "http://nas:3000/du-an/4#cong-viec-286")
        vd = mc.danh_sach_van_de(self.nt, "4")["van_de"][0]
        self.assertEqual((vd["so"], vd["loai"], vd["trang_thai"], vd["duong_dan"]), ("VD-012", "Chất lượng", "Mở", "http://nas:3000/du-an/4#van-de-9"))
        for so in ["VD-012", "12", "vd12"]:
            self.assertEqual(mc.chi_tiet_van_de(self.nt, "4", so)["noi_dung"], "Nứt chân lan can T14P", so)

    def test_du_cong_cu_khong_co_xoa(self):
        import asyncio
        ten = {t.name for t in asyncio.run(mc.tao_may_chu().list_tools())}
        self.assertEqual(ten, {"ket_noi_trang_thai", "du_an_danh_sach", "du_an_tong_quan", "hang_muc_gia_tri", "cong_viec_tim", "ho_so_danh_sach",
                               "van_de_danh_sach", "van_de_chi_tiet", "ghi_san_luong", "tao_van_de", "tra_loi_van_de", "cho_toi_xu_ly"})


import re  # noqa: E402


class CongCuGhi(unittest.TestCase):
    """Ghi hai bước (đặc tả 006 câu chuyện 3, 4, 5): lần 1 không ghi, lần 2 cùng tham số + mã mới ghi, mã làm client_id."""

    def setUp(self):
        mc.BAN_CHO.clear()
        g = self.gia = NenTangGia()
        g.du_lieu["/api/projects"] = [{"id": 4, "name": "Phương Thành", "role": "ky_thuat"}, {"id": 1, "name": "Đường trục", "role": "xem"}]
        g.du_lieu["/api/projects/4"] = {
            "items": [{"id": 14, "name": "Trụ T15P"}, {"id": 15, "name": "Trụ T16P"}],
            "work_items": [{"id": 286, "item_id": 14, "name": "Bê tông bệ", "unit": "m³", "design_qty": 64.33}],
            "progress": [{"work_item_id": 286, "done": 60}]}
        g.du_lieu["/api/projects/4/members"] = [{"user_id": 5, "username": "phat", "full_name": "Vũ Phát"},
                                                {"user_id": 6, "username": "nghia", "full_name": "Nguyễn Nghĩa"}]
        g.du_lieu["/api/me"] = {"user": {"id": 5}}
        g.du_lieu["/api/projects/4/issues"] = [{"id": 9, "so": "VD-012", "title": "Nứt lan can", "status": "mo", "created_by": 3, "nguoi_tao": "Trần An"}]
        g.tra_ghi["/api/projects/4/progress"] = {"id": 77, "luy_ke": 63}
        g.tra_ghi["/api/projects/4/issues"] = {"id": 10, "so": "VD-013", "title": "Cao độ bệ"}
        self.nt = nen_tang(g)

    def sl(self, **k):
        return mc.ghi_san_luong(self.nt, **{"du_an": "4", "cong_viec_id": 286, "ngay": "2026-12-01", "khoi_luong": 3, "don_vi": "m3", **k})

    def test_lan_1_doc_lai_khong_ghi_lan_2_ghi_dung_client_id(self):
        kq = self.sl()
        self.assertTrue(kq["can_xac_nhan"])
        self.assertIn("Ghi 3 m³ cho «Trụ T15P › Bê tông bệ», ngày 01/12/2026", kq["doc_lai"])
        self.assertIn("Lũy kế sau khi ghi 63/64,33 m³.", kq["doc_lai"])
        self.assertEqual(self.gia.ghi, [], "lần 1 không gọi lệnh ghi")
        ma = kq["ma_xac_nhan"]
        kq2 = self.sl(ma_xac_nhan=ma)
        self.assertEqual((kq2["da_ghi"], kq2["luy_ke"], kq2["duong_dan"]), (True, 63, "http://nas:3000/du-an/4#cong-viec-286"))
        duong, than = self.gia.ghi[0]
        self.assertEqual(duong, "/api/projects/4/progress")
        self.assertEqual((than["work_item_id"], than["qty"], than["date"], than["client_id"], than["confirm_over"]), (286, 3.0, "2026-12-01", ma, False))
        self.sl(ma_xac_nhan=ma)   # gửi lại (mất mạng): cùng client_id, nền tảng chống trùng
        self.assertEqual(self.gia.ghi[1][1]["client_id"], ma)

    def test_vuot_thiet_ke_canh_bao_va_gui_confirm_over(self):
        kq = self.sl(khoi_luong=10)
        self.assertEqual(kq["canh_bao"], ["vuot_thiet_ke"])
        self.assertIn("70/64,33 m³ (VƯỢT thiết kế)", kq["doc_lai"])
        self.sl(khoi_luong=10, ma_xac_nhan=kq["ma_xac_nhan"])
        self.assertTrue(self.gia.ghi[0][1]["confirm_over"])

    def test_lan_2_tu_choi_thieu_ma_qua_han_khac_tham_so(self):
        ma = self.sl()["ma_xac_nhan"]
        self.assertIn("loi", self.sl(ma_xac_nhan="k-bia"))
        self.assertIn("Tham số khác", self.sl(khoi_luong=4, ma_xac_nhan=ma)["loi"])
        goc = mc._gio
        try:
            mc._gio = lambda: goc() + 601
            self.assertIn("quá 10 phút", self.sl(ma_xac_nhan=ma)["loi"])
        finally:
            mc._gio = goc
        self.assertEqual(self.gia.ghi, [])

    def test_lan_1_tu_choi_khong_tao_ban_cho(self):
        self.assertIn("Không quy đổi", self.sl(don_vi="tấn")["loi"])
        for sai in [{"khoi_luong": "abc"}, {"khoi_luong": 0}, {"ngay": "01/12"}, {"ngay": "2999-01-01"}, {"khoi_luong": -2},
                    {"cong_viec_id": 999}]:
            self.assertIn("loi", self.sl(**sai), sai)
        self.assertEqual(self.sl(du_an="1")["ma"], "khong_quyen", "tài khoản xem bị từ chối ngay lần 1")
        self.assertEqual(mc.BAN_CHO, {})
        self.assertEqual(self.gia.ghi, [])

    def test_tao_van_de_hai_buoc(self):
        k = {"du_an": "4", "loai": "RFI", "tieu_de": "Cao độ bệ", "hang_muc": "T15P", "giao_cho": "nghia", "han": "2026-12-20"}
        kq = mc.tao_van_de(self.nt, **k)
        self.assertIn("«Yêu cầu làm rõ (RFI)» «Cao độ bệ» tại hạng mục «Trụ T15P»", kq["doc_lai"])
        self.assertIn("giao cho Nguyễn Nghĩa; hạn trả lời 20/12/2026", kq["doc_lai"])
        self.assertEqual(self.gia.ghi, [])
        kq2 = mc.tao_van_de(self.nt, **k, ma_xac_nhan=kq["ma_xac_nhan"])
        self.assertEqual((kq2["so"], kq2["duong_dan"]), ("VD-013", "http://nas:3000/du-an/4#van-de-10"))
        than = self.gia.ghi[0][1]
        self.assertEqual((than["kind"], than["item_id"], than["assignee_id"], than["due_date"], than["client_id"]),
                         ("lam_ro", 14, 6, "2026-12-20", kq["ma_xac_nhan"]))
        self.assertIn("can_chon", mc.tao_van_de(self.nt, **{**k, "hang_muc": "Trụ"}))
        self.assertIn("loi", mc.tao_van_de(self.nt, **{**k, "giao_cho": "người lạ"}))
        self.assertIn("loi", mc.tao_van_de(self.nt, **{**k, "loai": "linh tinh"}))
        self.assertIn("hạng mục", mc.tao_van_de(self.nt, **{**k, "hang_muc": ""})["loi"])

    def test_tra_loi_van_de_hai_buoc_va_quyen_dong(self):
        self.assertEqual(mc.tra_loi_van_de(self.nt, "4", "12", "Xong", "Đã đóng")["ma"], "khong_quyen", "không phải người tạo")
        kq = mc.tra_loi_van_de(self.nt, "4", "VD-012", "Đã trám vữa", "Chờ đóng")
        self.assertIn("VD-012 «Nứt lan can»", kq["doc_lai"])
        self.assertIn("«Mở» → «Chờ đóng»", kq["doc_lai"])
        mc.tra_loi_van_de(self.nt, "4", "VD-012", "Đã trám vữa", "Chờ đóng", ma_xac_nhan=kq["ma_xac_nhan"])
        duong, than = self.gia.ghi[0]
        self.assertEqual((duong, than["status_to"], than["body"], than["client_id"]),
                         ("/api/projects/4/issues/9/replies", "cho_dong", "Đã trám vữa", kq["ma_xac_nhan"]))

    def test_cho_toi_xu_ly(self):
        self.gia.du_lieu["/api/me/todo"] = {"ho_so": [{"id": 31, "ten": "Bản vẽ trụ", "project_id": 4, "project_name": "Phương Thành"}],
                                            "nghiem_thu": [], "phat_sinh": [], "kiem_tra": [],
                                            "van_de": [{"id": 9, "so": "VD-012", "project_id": 4, "project_name": "Phương Thành"},
                                                       {"id": 2, "so": "VD-002", "project_id": 1, "project_name": "Đường trục"}]}
        kq = mc.cho_toi_xu_ly(self.nt)
        self.assertEqual(kq["tong_so"], 3)
        self.assertEqual([(n["loai"], n["so_luong"]) for n in kq["nhom"]], [("Hồ sơ chờ bạn duyệt", 1), ("Vấn đề chờ bạn xử lý", 2)])
        self.assertEqual(kq["nhom"][0]["viec"][0]["duong_dan"], "http://nas:3000/du-an/4#ho-so-31")
        self.assertEqual(kq["nhom"][1]["viec"][1]["duong_dan"], "http://nas:3000/du-an/1#van-de-2")
        self.gia.du_lieu["/api/me/todo"] = {"ho_so": [], "nghiem_thu": [], "phat_sinh": [], "van_de": [], "kiem_tra": []}
        kq = mc.cho_toi_xu_ly(self.nt)
        self.assertEqual((kq["tong_so"], kq["nhom"]), (0, []))
