"""Chạy: .venv\\Scripts\\python -m unittest discover -s tests"""
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock
from datetime import datetime
from pathlib import Path

TMP = tempfile.mkdtemp()
os.environ["KURO_STATE_DIR"] = TMP
os.environ["KURO_BRAINS_DIR"] = TMP
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))

import config  # noqa: E402
import scheduler  # noqa: E402
import store  # noqa: E402


class TachDuLieuThat(unittest.TestCase):
    def test_moi_tep_test_dat_thu_muc_tam_truoc_khi_nap_kuro(self):
        """31/12/2026: một tệp test quên bước này, chạy chung nhóm làm test_goi ghi đè state/mcp.json thật."""
        for f in sorted(Path(__file__).parent.glob("test_*.py")):
            ma = f.read_text(encoding="utf-8")
            nap = re.search(r'^sys\.path\.insert\(0, .*"server"', ma, re.M)
            if nap:
                self.assertIn("KURO_STATE_DIR", ma[:nap.start()], f.name)
                self.assertIn("KURO_BRAINS_DIR", ma[:nap.start()], f.name)


class McpNgoai(unittest.TestCase):
    def test_revit_cho_codex_va_claude(self):
        """MCP ngoài (gói revit) nạp khi câu hỏi nhắc Revit; Codex nhận cờ -c, tool được duyệt sẵn."""
        import cli_engines
        import engine
        with tempfile.TemporaryDirectory() as d:
            cu = config.MCP_FILE
            config.MCP_FILE = Path(d) / "mcp.json"
            config.MCP_FILE.write_text(json.dumps({"mcpServers": {"revit-mcp": {
                "command": "node", "args": ["C:/x/index.js"], "_kuro": {"khi_can": True, "tu_khoa": ["revit"]}}}}),
                encoding="utf-8")
            try:
                self.assertEqual(cli_engines.mcp_ngoai_args("tính dầm", None), [])            # không nhắc: không nạp
                a = cli_engines.mcp_ngoai_args("vẽ vào Revit đang mở", None)
                self.assertIn('mcp_servers.revit-mcp.command="node"', a)
                self.assertIn('mcp_servers.revit-mcp.args=["C:/x/index.js"]', a)
                self.assertIn('mcp_servers.revit-mcp.default_tools_approval_mode="approve"', a)
                nap = engine.mcp_cho_luot("vẽ vào Revit", None)[0]
                self.assertNotIn("_kuro", nap["revit-mcp"])                                    # khoá riêng Kuro bỏ trước khi đưa AI
                # Revit đang mở: câu không nhắc Revit vẫn nạp (lỗi 30/11: Codex "vẽ biện pháp theo bản này" không có Revit)
                d = json.loads(config.MCP_FILE.read_text(encoding="utf-8"))
                d["mcpServers"]["revit-mcp"]["_kuro"]["khi_mo"] = ["revit.exe"]
                config.MCP_FILE.write_text(json.dumps(d), encoding="utf-8")
                app = engine._app_dang_chay
                engine._app_dang_chay = lambda: {"revit.exe", "explorer.exe"}
                try:
                    self.assertIn("revit-mcp", engine.mcp_cho_luot("vẽ biện pháp thi công theo bản này", None)[0])
                    engine._app_dang_chay = lambda: {"explorer.exe"}
                    self.assertNotIn("revit-mcp", engine.mcp_cho_luot("vẽ biện pháp thi công theo bản này", None)[0])
                finally:
                    engine._app_dang_chay = app
            finally:
                config.MCP_FILE = cu


class Cron(unittest.TestCase):
    def test_nhac_viec(self):
        """specs/006: đặt nhắc (cron sai bị từ chối), nhắc một lần tự tắt sau khi báo, báo pet qua khi_xong."""
        import asyncio
        with tempfile.TemporaryDirectory() as d:
            cu = (config.REMINDERS_FILE, config.STATE, scheduler._luu_khong_ai, scheduler.khi_xong)
            config.REMINDERS_FILE, config.STATE = Path(d) / "nhac.json", Path(d)
            scheduler._luu_khong_ai = lambda *a: None   # không ghi vào kho phiên thật
            bao = []

            async def _bao(*a):
                bao.append(a)
            scheduler.khi_xong = _bao
            try:
                self.assertIn("[LỖI]", scheduler.lenh_nhac("them", "BCSL", "0 8 25 *"))          # thiếu 1 trường
                self.assertIn("Đã đặt", scheduler.lenh_nhac("them", "Nộp BCSL", "0 8 25 * *", "gửi phòng KT", True))
                v = next(v for v in scheduler.load() if v.get("kieu") == "nhac")
                self.assertEqual(asyncio.run(scheduler.run_job(v)), "gửi phòng KT")
                self.assertFalse(next(x for x in scheduler.load() if x["id"] == v["id"])["enabled"])   # một lần: tự tắt
                self.assertEqual(bao[0][1:], ("Nộp BCSL", "gửi phòng KT"))
                self.assertIn("Đã xoá", scheduler.lenh_nhac("xoa", id=v["id"]))
                self.assertIn("Không có", scheduler.lenh_nhac("xoa", id="bao-cao-tuan"))           # việc cài sẵn: không xoá
            finally:
                config.REMINDERS_FILE, config.STATE, scheduler._luu_khong_ai, scheduler.khi_xong = cu

    def test_monday_7am(self):
        self.assertTrue(scheduler.cron_match("0 7 * * 1", datetime(2026, 11, 2, 7, 0)))   # thứ Hai
        self.assertFalse(scheduler.cron_match("0 7 * * 1", datetime(2026, 11, 3, 7, 0)))  # thứ Ba
        self.assertFalse(scheduler.cron_match("0 7 * * 1", datetime(2026, 11, 2, 7, 1)))

    def test_sunday_0_and_7(self):
        sun = datetime(2026, 11, 1, 9, 0)
        self.assertTrue(scheduler.cron_match("0 9 * * 0", sun))
        self.assertTrue(scheduler.cron_match("0 9 * * 7", sun))

    def test_step_range_list(self):
        self.assertTrue(scheduler.cron_match("*/15 8-17 * * 1-5", datetime(2026, 11, 2, 16, 45)))
        self.assertFalse(scheduler.cron_match("*/15 8-17 * * 1-5", datetime(2026, 11, 2, 18, 0)))
        self.assertTrue(scheduler.cron_match("0 12 1,15 * *", datetime(2026, 11, 15, 12, 0)))

    def test_dom_or_dow(self):
        # cron chuẩn: ngày 1 HOẶC thứ Hai
        self.assertTrue(scheduler.cron_match("0 8 1 * 1", datetime(2026, 11, 2, 8, 0)))
        self.assertTrue(scheduler.cron_match("0 8 1 * 1", datetime(2026, 11, 1, 8, 0)))

    def test_bad(self):
        for bad in ("0 7 * *", "61 * * * *", "0 25 * * *"):
            with self.assertRaises(ValueError):
                scheduler.cron_match(bad, datetime(2026, 11, 2))


class Store(unittest.TestCase):
    def test_roundtrip(self):
        config.ensure_dirs()
        store.init()
        sid = store.ensure(None, "thử")
        store.add(sid, "user", "chào")
        store.set_claude_id(sid, "abc")
        self.assertEqual(store.get(sid)["claude_id"], "abc")
        self.assertEqual([m["text"] for m in store.messages(sid)], ["chào"])
        self.assertEqual(store.ensure(sid, "khác"), sid)          # không tạo trùng
        self.assertTrue(any(s["id"] == sid for s in store.sessions()))
        before_upd = store.get(sid)["updated"]
        saved_title = store.set_title(sid, "  Kiểm toán   dầm\ncầu  ")
        self.assertEqual(saved_title, "Kiểm toán dầm cầu")
        after = store.get(sid)
        self.assertEqual(after["title"], "Kiểm toán dầm cầu")
        self.assertEqual(after["updated"], before_upd)             # đổi tên không đảo thứ tự updated


class FreeLLMAPI(unittest.TestCase):
    def test_chay_qua_claude_code(self):
        """FreeLLMAPI đi qua Claude Code (cổng Anthropic): base URL máy, model mặc định auto, key người dùng dán."""
        cu = {k: os.environ.get(k) for k in ("KURO_AI_KEY_FREELLMAPI", "KURO_MODEL_FREELLMAPI", "KURO_BASE_URL_FREELLMAPI")}
        os.environ["KURO_AI_KEY_FREELLMAPI"] = "freellmapi-thu"
        os.environ.pop("KURO_MODEL_FREELLMAPI", None)
        os.environ.pop("KURO_BASE_URL_FREELLMAPI", None)
        try:
            env = config.provider_env(provider="freellmapi")
            self.assertEqual(env["ANTHROPIC_BASE_URL"], "http://127.0.0.1:31415")
            self.assertEqual(env["ANTHROPIC_AUTH_TOKEN"], "freellmapi-thu")
            self.assertEqual(env["ANTHROPIC_MODEL"], "auto")
            self.assertEqual(config.provider_env("auto:smart", provider="freellmapi")["ANTHROPIC_MODEL"], "auto:smart")
            self.assertIsNone(config.PROVIDERS["freellmapi"].get("cli"))   # không phải CLI riêng: đủ tool/MCP như Claude
        finally:
            for k, v in cu.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


class DinhTuyen(unittest.TestCase):
    """specs/011: phân loại câu hỏi -> nhóm công cụ; phiên chỉ thêm; không chắc thì đủ."""

    MAU = {
        "Lớp bảo vệ cốt thép dầm cầu là bao nhiêu?": set(),
        "Xin chào Kuro": set(),
        "Giải thích hệ số vượt tải cho mình": set(),
        "Bóc khối lượng bê tông từ bản vẽ PDF này": {"ghi_tep"},
        "Xuất bảng XNKL ra Excel giúp mình": {"ghi_tep"},
        r"Đọc tệp D:\1\hop dong.docx": {"ghi_tep"},
        "Lưu báo cáo tuần vào thư mục dự án": {"ghi_tep"},
        "Tra mạng giá thép tuần này": {"web"},
        "Mở link https://tcvn.gov.vn xem giúp": {"web"},
        "Nhắc mình 8h sáng mai nộp BCSL": {"lich"},
        "Đặt lịch hằng tuần thứ Sáu soát hồ sơ": {"lich", "ghi_tep"},   # "hồ sơ" thường cần mở/ghi tệp: thừa còn hơn thiếu
        "Tìm skill vẽ sơ đồ tổ chức công trường": {"kho_skill"},
        "Diễn hoạ phối cảnh trụ cầu": {"kho_skill"},
        "Chuyển XNKL G4.8 cho anh Nghĩa kiểm": {"giao_viec"},
        "Hộp việc của tôi có gì": {"giao_viec"},
        "Kiểm phiếu giao việc ab12cd": {"giao_viec"},
        "Tính mô men dầm nhịp 6 m tải 20 kN/m": set(),
        "Lập biện pháp thi công cọc khoan nhồi": set(),
        "[Tệp đính kèm: C:\\a\\b.pdf] tóm tắt giúp": {"ghi_tep"},
        "Vẽ tấm ván khuôn 2000x4000 vào Revit": set(),   # Revit đi qua MCP nạp-khi-cần sẵn có, không qua nhóm
    }

    def test_phan_loai_20_cau(self):
        import dinh_tuyen
        for cau, mong in self.MAU.items():
            self.assertEqual(dinh_tuyen.phan_loai(cau), mong, cau)
        self.assertIsNone(dinh_tuyen.phan_loai("x" * 700))                          # dài -> đủ
        self.assertTrue(dinh_tuyen.cau_de("Lớp bảo vệ cốt thép dầm là bao nhiêu?", []))
        self.assertFalse(dinh_tuyen.cau_de("Tính mô men dầm 6 m", []))
        self.assertFalse(dinh_tuyen.cau_de("Xin chào", ["web"]))

    def test_phien_chi_them_va_tat(self):
        import dinh_tuyen
        cu_phien, cu_env = dinh_tuyen.PHIEN, os.environ.get("KURO_DINH_TUYEN")
        with tempfile.TemporaryDirectory() as d:
            dinh_tuyen.PHIEN = Path(d) / "p.json"
            try:
                self.assertEqual(dinh_tuyen.nhom_phien("s1", "Xin chào"), [])
                self.assertEqual(dinh_tuyen.nhom_phien("s1", "Tra mạng giá thép"), ["web"])
                self.assertEqual(dinh_tuyen.nhom_phien("s1", "cảm ơn"), ["web"])                 # không bớt
                self.assertIsNone(dinh_tuyen.nhom_phien("s1", "y" * 700))                         # không chắc -> đủ
                self.assertIsNone(dinh_tuyen.nhom_phien("s1", "Xin chào"))                        # đã đủ thì giữ đủ
                os.environ["KURO_DINH_TUYEN"] = "0"
                self.assertIsNone(dinh_tuyen.nhom_phien("s2", "Xin chào"))
            finally:
                dinh_tuyen.PHIEN = cu_phien
                os.environ.pop("KURO_DINH_TUYEN", None) if cu_env is None else os.environ.__setitem__("KURO_DINH_TUYEN", cu_env)

    def test_cong_cu_theo_nhom_claude_codex(self):
        import calc
        import cli_engines
        import dinh_tuyen
        tich, kuro, ctx = dinh_tuyen.cong_cu([])
        self.assertNotIn("Write", tich)
        self.assertNotIn("WebSearch", tich)
        self.assertFalse(ctx)
        self.assertEqual(kuro, set(dinh_tuyen.NEN_KURO))
        self.assertEqual(dinh_tuyen.cong_cu(None), (None, None, True))
        self.assertIn("Write", dinh_tuyen.cong_cu(["ghi_tep"])[0])
        self.assertEqual({t.name for t in calc.TAT_CA}, {t[11:] for t in calc.KHO_TOOLS} | {"tinh_python"})
        tok = dinh_tuyen.NHOM_LUOT.set([])
        try:
            a = " ".join(cli_engines.kuro_mcp_args())
            self.assertIn('"tra_nao"', a)
            self.assertNotIn('"giao_viec"', a)
            self.assertNotIn('"hen_nhac"', a)
        finally:
            dinh_tuyen.NHOM_LUOT.reset(tok)
        self.assertIn('"giao_viec"', " ".join(cli_engines.kuro_mcp_args()))                 # ngoài lượt chat: đủ

    def test_phan_loai_chuyen_viec_tu_nhien(self):
        import dinh_tuyen
        for cau in (
            "Chuyển việc này cho anh Hoàng Quốc Việt",
            "Gửi việc cho anh Nghĩa",
            "/chuyen Hoàng Quốc Việt soát giúp",
            "Gọi công cụ giao_viec",
        ):
            self.assertEqual(dinh_tuyen.phan_loai(cau), {"giao_viec"}, cau)


class GiaoViec(unittest.TestCase):
    """specs/010: chuyển việc qua thư mục chung (thư mục tạm thay ổ X)."""

    def setUp(self):
        import giao_viec
        self.gv = giao_viec
        self.tmp = tempfile.TemporaryDirectory()
        g = Path(self.tmp.name)
        (g / "x").mkdir()
        self.cu = ({k: os.environ.get(k) for k in ("KURO_TEN", "KURO_GIAO_VIEC_DIR")}, giao_viec.DA_BAO)
        os.environ["KURO_GIAO_VIEC_DIR"] = str(g / "x" / "GIAO_VIEC")
        giao_viec.DA_BAO = g / "da-bao.json"
        self.tep = g / "XNKL G4.8.xlsx"
        self.tep.write_bytes(b"du lieu")

    def tearDown(self):
        for k, v in self.cu[0].items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        self.gv.DA_BAO = self.cu[1]
        self.tmp.cleanup()

    def la(self, ten):
        os.environ["KURO_TEN"] = ten

    def test_quy_trinh_gui_kiem_tra_lai_gui_lai_duyet(self):
        gv = self.gv
        self.assertEqual(gv.chuan_ten("anh Nghĩa"), gv.chuan_ten("NGHIA"))
        os.environ.pop("KURO_TEN", None)
        self.assertIn("Chưa khai tên", gv.tra_loi("gui", tieu_de="x", nguoi_nhan="Nghĩa", tep=[str(self.tep)]))
        self.la("Phát")
        self.assertIn("Không thấy tệp", gv.tra_loi("gui", tieu_de="x", nguoi_nhan="Nghĩa", tep=["C:/khong/co.xlsx"]))
        self.assertIn("Chưa có người nhận", gv.tra_loi("gui", tieu_de="x", nguoi_nhan="Nghĩa", tep=[str(self.tep)]))
        self.assertTrue((gv.thu_muc() / "Phat").is_dir())                  # người gửi tự có thư mục tên không dấu
        self.la("Nghĩa Kiều")
        self.assertEqual(gv.dang_ky(), gv.thu_muc() / "Nghia_Kieu")        # khai tên -> thư mục chuẩn dùng '_'
        self.assertTrue((gv.thu_muc().parent / "Nghia_Kieu").is_dir())     # đồng nhất thư mục làm việc cùng cấp 99_TEMP
        self.assertTrue((gv.thu_muc() / gv.DANH_BA_FILE).is_file())        # tự lập danh bạ DANH_BA.md
        self.assertTrue(gv.kiem_tra()["ok"])                                # nút Kiểm tra kết nối
        self.la("Phát")
        kq = gv.gui("XNKL gói G4.8 T11", "anh Nghĩa", [str(self.tep)], "Đã bóc 12 hạng mục", "Đơn giá mục 5")
        self.assertEqual(Path(kq["path"]).parent.name, "Nghia_Kieu")      # "anh Nghĩa" khớp thư mục "Nghia_Kieu"
        self.assertEqual(len(kq["da_chep"]), 1)                           # tệp trên máy -> chép lên thư mục chung
        self.assertTrue(Path(kq["tep"][0]).is_file())
        self.assertEqual(Path(kq["tep"][0]).parent, Path(kq["path"]).parent / kq["id"])
        (gv.thu_muc() / "Nghia_Tran").mkdir()
        self.assertIn("khớp nhiều người", gv.tra_loi("gui", tieu_de="x", nguoi_nhan="Nghĩa", tep=[str(self.tep)]))
        (gv.thu_muc() / "Nghia_Tran").rmdir()
        self.la("Nghĩa Kiều")
        su = gv.quet()
        self.assertEqual([(x["loai"], x["ai"]) for x in su], [("moi", "Phát")])
        self.assertEqual(gv.quet(), [])                                    # báo 1 lần
        self.la("Phát")
        self.assertRaises(gv.LoiGiaoViec, gv.cap_nhat, kq["id"], "duyet")  # người gửi không tự duyệt
        gv.quet()                                                          # lần đầu máy Phát: ghi nhận, không báo cũ
        self.la("Nghĩa Kiều")
        self.assertRaises(gv.LoiGiaoViec, gv.cap_nhat, kq["id"], "tra_lai", "")   # trả lại phải có ghi chú
        gv.cap_nhat(kq["id"], "tra_lai", "Mục 5 sai đơn giá")
        self.la("Phát")
        self.assertEqual([x["loai"] for x in gv.quet()], ["tra_lai"])
        self.assertRaises(gv.LoiGiaoViec, gv.gui_lai, "zzzzzz")
        gv.gui_lai(kq["id"], "đã sửa mục 5")
        self.la("Nghĩa Kiều")
        self.assertEqual([x["loai"] for x in gv.quet()], ["moi"])           # gửi lại -> báo lại người nhận
        gv.cap_nhat(kq["id"], "duyet", "OK")
        fm, than = gv.doc_phieu(Path(kq["path"]))
        self.assertEqual(fm["trang_thai"], "duyet")
        self.assertIn("Mục 5 sai đơn giá", than)
        self.assertEqual(than.count("\n- "), 1 + 2 + 4)                    # 1 tệp, 2 ghi chú kiểm, 4 dòng lịch sử
        self.la("Phát")
        self.assertEqual(gv.xem()["toi_da_gui"][0]["trang_thai"], "Duyệt")

    def test_khong_vao_duoc_o_mang(self):
        os.environ["KURO_GIAO_VIEC_DIR"] = str(Path(self.tmp.name) / "khong" / "co" / "GIAO_VIEC")
        self.la("Phát")
        self.assertFalse(self.gv.kiem_tra()["ok"])                         # đi công tác: chưa nối, vòng nền không quét
        self.assertEqual(self.gv.quet(), [])
        self.assertIn("Không vào được", self.gv.tra_loi("gui", tieu_de="x", nguoi_nhan="Nghĩa", tep=[str(self.tep)]))

    def test_phan_tich_va_chan_chuyen_nham(self):
        gv = self.gv
        ds = ["Hoang_Quoc_Viet", "Nghia_Kieu", "Nguyen_Van_A", "Nguyen_Van_B"]
        self.la("Nghĩa Kiều")

        # Tách đúng tên 3 chữ và giữ trọn nội dung chuyển
        kq = gv.phan_tich_chuyen("Hoàng Quốc Việt thực hiện hồ sơ quyết toán Habico gói MRLT", ds=ds)
        self.assertTrue(kq["ok"])
        self.assertEqual(kq["nguoi_nhan"], "Hoang_Quoc_Viet")
        self.assertEqual(kq["noi_dung"], "thực hiện hồ sơ quyết toán Habico gói MRLT")

        # Tách đúng khi có danh xưng và dấu hai chấm
        kq2 = gv.phan_tich_chuyen("anh Hoàng Quốc Việt: soát đơn giá mục 5", ds=ds)
        self.assertTrue(kq2["ok"])
        self.assertEqual(kq2["nguoi_nhan"], "Hoang_Quoc_Viet")
        self.assertEqual(kq2["noi_dung"], "soát đơn giá mục 5")

        # Phân biệt người cùng họ khi gõ đủ họ tên vs gõ thiếu gây trùng
        kq3 = gv.phan_tich_chuyen("Nguyen Van A soát giúp", ds=ds)
        self.assertTrue(kq3["ok"])
        self.assertEqual(kq3["nguoi_nhan"], "Nguyen_Van_A")
        self.assertEqual(kq3["noi_dung"], "soát giúp")

        db_trung = {
            "Nguyen_Van_A": {"thu_muc": "Nguyen_Van_A", "ten_kuro": "Nguyen Van A", "biet_danh": [], "ma_may": "", "ghi_chu": "Cầu"},
            "Nguyen_Van_B": {"thu_muc": "Nguyen_Van_B", "ten_kuro": "Nguyen Van B", "biet_danh": [], "ma_may": "", "ghi_chu": "Đường"},
        }
        kq4 = gv.phan_tich_chuyen("Nguyen soát giúp", ds=ds, danh_ba=db_trung)
        self.assertFalse(kq4["ok"])
        self.assertEqual(kq4["ly_do"], "nhieu")
        self.assertIn("Cầu", kq4["loi"])
        self.assertIn("Đường", kq4["loi"])

        # Chặn tự gửi cho chính mình (kể cả khi gõ tên ngược/đầy đủ)
        kq5 = gv.phan_tich_chuyen("anh Kiều Linh Nghĩa soát mục 5", ds=ds)
        self.assertFalse(kq5["ok"])
        self.assertEqual(kq5["ly_do"], "tu_gui")

        # Kiểm tra danh bạ DANH_BA.md: giữ ghi chú/biệt danh khi đăng ký lại, khớp theo biệt danh/mã máy, không lẫn vào phiếu
        gv.dang_ky()
        (gv.thu_muc() / "Hoang_Quoc_Viet").mkdir(exist_ok=True)
        gv.cap_nhat_danh_ba(
            gv.thu_muc(),
            ten_chuan="Hoang_Quoc_Viet",
            ten_kuro="Hoang Quoc Viet",
            ma_may="PC-VIET",
            biet_danh=["Hoàng Quốc Việt", "Việt"],
            ghi_chu="Phòng KT-TC",
        )
        gv.cap_nhat_danh_ba(
            gv.thu_muc(),
            ten_chuan="Nghia_Kieu",
            ten_kuro="Nghia Kieu",
            ma_may="NGHIAKIEU",
            biet_danh=["Kiều Linh Nghĩa", "Phó phòng"],
            ghi_chu="Phó phòng KT-TC",
        )
        with mock.patch.dict(os.environ, {"COMPUTERNAME": "NGHIAKIEU"}):   # dang_ky ghi mã máy đang chạy test
            gv.dang_ky()   # chạy lại không làm mất biệt danh & ghi chú đã lưu
        db_doc = gv.doc_danh_ba(gv.thu_muc())
        self.assertEqual(db_doc["Hoang_Quoc_Viet"]["ghi_chu"], "Phòng KT-TC")
        self.assertIn("Phó phòng", db_doc["Nghia_Kieu"]["biet_danh"])

        # Khớp theo biệt danh và mã máy khi ở góc nhìn người gửi khác
        self.la("Phát")
        self.assertEqual(gv.phan_tich_chuyen("Phó phòng xem giúp")["nguoi_nhan"], "Nghia_Kieu")
        self.assertEqual(gv.phan_tich_chuyen("NGHIAKIEU xem lại")["nguoi_nhan"], "Nghia_Kieu")
        self.assertEqual(gv.phan_tich_chuyen("PC-VIET: soát mục 5")["nguoi_nhan"], "Hoang_Quoc_Viet")

        # DANH_BA.md không bị xem()/quet() đọc thành phiếu
        self.assertEqual(gv.xem()["gui_den_toi"], [])
        self.assertEqual(gv.quet(), [])

        self.la("Nghĩa Kiều")
        ds_json = json.loads(gv.tra_loi("danh_sach"))
        self.assertEqual(ds_json["nguoi_nhan"], ["Hoang_Quoc_Viet"])
        self.assertEqual(Path(ds_json["thu_muc_lam_viec"]).name, "Nghia_Kieu")
        self.assertIn("Không thể tự chuyển việc cho chính mình", gv.tra_loi(
            "gui", tieu_de="x", nguoi_nhan="Kiều Linh Nghĩa", tep=str(self.tep)))
        gui_ok = gv.tra_loi("gui", tieu_de="KT Habico", nguoi_nhan="Hoang_Quoc_Viet", tep=str(self.tep))
        self.assertIn("cho Hoang_Quoc_Viet", gui_ok)


class BoNao(unittest.TestCase):
    """specs/009: phân tích, tra cứu, ghi nhớ, tự học - trên não tạm."""

    def setUp(self):
        import bo_nao
        import so_tay
        self.tmp = tempfile.TemporaryDirectory()
        g = Path(self.tmp.name)
        self.cu = (config.BRAIN, so_tay.kho_ds, bo_nao.NHAT_KY, bo_nao.TU_HOC_TT, bo_nao.gom_chat)
        config.BRAIN = g
        so_tay.kho_ds = lambda: [{"id": "nao", "ten": "thử", "goc": str(g)}]
        bo_nao.NHAT_KY, bo_nao.TU_HOC_TT = g / "nk.jsonl", g / "tt.json"
        (g / "memory" / "facts").mkdir(parents=True)
        (g / "wiki").mkdir()
        (g / "memory" / "MEMORY.md").write_text("# Mục lục\n- [Cọc ván](facts/coc-van.md)\n", encoding="utf-8")
        (g / "memory" / "facts" / "coc-van.md").write_text(
            "Dự án Cầu Rồng dùng cọc ván thép Larssen IV dài 12 m cho vòng vây trụ T3.", encoding="utf-8")
        (g / "wiki" / "vong-vay.md").write_text(
            "# Vòng vây\nVòng vây cọc ván thép Larssen chắn nước khi đào hố móng trụ cầu.\nXem [[coc-van]].", encoding="utf-8")
        (g / "wiki" / "ho-mong.md").write_text(
            "# Hố móng\nĐào hố móng trụ cầu trong vòng vây cọc ván thép Larssen, bơm nước hố móng.", encoding="utf-8")
        (g / "wiki" / "bcsl.md").write_text("# BCSL\nBáo cáo sản lượng tháng gửi ngày 25.", encoding="utf-8")
        self.bo_nao = bo_nao

    def tearDown(self):
        import so_tay
        config.BRAIN, so_tay.kho_ds, self.bo_nao.NHAT_KY, self.bo_nao.TU_HOC_TT, self.bo_nao.gom_chat = self.cu
        self.tmp.cleanup()

    def test_phan_tich(self):
        a = self.bo_nao.phan_tich("nao")
        cap = {(x["tu"], x["den"]) for x in a["ngam"]}
        self.assertIn(("wiki/ho-mong.md", "wiki/vong-vay.md"), cap)     # giống nội dung mà chưa nối
        self.assertNotIn(("memory/facts/coc-van.md", "wiki/vong-vay.md"), cap)   # đã nối thật thì không gợi ý
        self.assertIn("wiki/bcsl.md", a["mo_coi"])
        cum = {g["path"]: g["cum"] for g in a["ghi_chu"]}
        self.assertEqual(cum["wiki/vong-vay.md"], cum["memory/facts/coc-van.md"])
        self.assertEqual(cum["wiki/bcsl.md"], -1)

    def test_gop_nhieu_kho(self):
        """Tích nhiều kho -> một mạng: id '<kho>:<path>', liên kết ngầm chéo kho, kho hỏng thì bỏ qua."""
        import so_tay
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "bptc.md").write_text(
                "# BPTC\nVòng vây cọc ván thép Larssen cho hố móng trụ cầu, bơm nước hố móng.", encoding="utf-8")
            so_tay.kho_ds = lambda: [{"id": "nao", "ten": "não", "goc": self.tmp.name}, {"id": "ws-1", "ten": "dự án", "goc": d}]
            a = self.bo_nao.phan_tich("nao,ws-1,khong-co")
            ids = {g["path"] for g in a["ghi_chu"]}
            self.assertIn("ws-1:bptc.md", ids)
            self.assertIn("nao:wiki/ho-mong.md", ids)
            self.assertTrue(any(x["cheo"] and "ws-1:bptc.md" in (x["tu"], x["den"]) for x in a["ngam"]))
            self.assertEqual([x["kho"] for x in a["bo_qua"]], ["khong-co"])
            self.assertEqual(self.bo_nao.phan_tich("nao")["ghi_chu"][0]["path"].count(":"), 0)   # một kho: id giữ nguyên

    def test_kho_ds_thu_muc_gan_day(self):
        import engine
        import so_tay
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as dang_mo:
            cu = engine.get_workspaces_config()
            # active phải là thư mục có thật: active hỏng thì engine dựng lại cấu hình, xoá danh sách gần đây
            engine.save_workspaces_config({"active": dang_mo, "recent": [{"name": "dang-mo", "path": dang_mo},
                {"name": "DA1", "path": d}, {"name": "trung", "path": d + "\\"},
                {"name": "mang", "path": r"\\may-chu\chia-se\du-an"}, {"name": "mat", "path": d + "-khong-co"}]})
            try:
                ds = self.cu[1]()   # kho_ds thật (setUp đã thay bằng bản giả)
                ws = [k for k in ds if k["id"].startswith("ws-")]
                self.assertEqual([k["ten"] for k in ws], ["DA1"])   # bỏ trùng, kho mạng, thư mục không còn
                self.assertTrue(ds[0]["ten"].startswith("Não hiện hành"))
                so_tay.kho_ds = self.cu[1]
                self.assertEqual(so_tay.goc(ws[0]["id"]), Path(d).resolve())
            finally:
                engine.save_workspaces_config(cu)

    def test_y_ghi_nho(self):
        """Câu có ý ghi nhớ -> engine nhắc gọi ghi_nho (Codex hay chỉ 'nói là đã nhớ')."""
        for s in ("Nhớ giúp mình: từ nay báo cáo gửi thứ Sáu", "lần sau xuất PDF", "Hãy nhớ rằng tôi xưng tôi"):
            self.assertTrue(self.bo_nao.Y_GHI_NHO.search(s), s)
        for s in ("tính dầm 6 m", "không nhớ nữa", "nhớt bôi trơn"):
            self.assertFalse(self.bo_nao.Y_GHI_NHO.search(s), s)

    def test_tra_va_khoi_ky_uc(self):
        kq = self.bo_nao.tra("cọc ván Larssen cầu Rồng", 2)
        self.assertEqual(kq[0]["path"], "memory/facts/coc-van.md")
        self.assertNotIn("memory/MEMORY.md", [x["path"] for x in self.bo_nao.tra("cọc ván", 9)])   # mục lục không tính
        self.assertIn("Larssen IV", self.bo_nao.khoi_ky_uc("trụ T3 dùng cọc ván gì"))
        self.assertEqual(self.bo_nao.khoi_ky_uc("xyzabc"), "")

    def test_ghi_nho_bo_va_bi_mat(self):
        bn = self.bo_nao
        a = bn.ghi_nho("Báo cáo tuần", "Gửi thứ Sáu.", "preference")
        b = bn.ghi_nho("Báo cáo tuần", "Gửi thứ Năm.", "preference")
        self.assertEqual((a["moi"], b["moi"], a["path"]), (True, False, "memory/facts/bao-cao-tuan.md"))
        idx = (config.BRAIN / "memory" / "MEMORY.md").read_text(encoding="utf-8")
        self.assertEqual(idx.count("facts/bao-cao-tuan.md"), 1)
        self.assertIn("Gửi thứ Năm", idx)
        self.assertRaises(ValueError, bn.ghi_nho, "Key", "sk-ant-api03-abcdefghijklmnopqrstu")
        bn.bo_ky_uc(a["path"])
        self.assertFalse((config.BRAIN / a["path"]).exists())
        self.assertEqual(len(list((config.BRAIN / "memory" / ".bo").glob("bao-cao-tuan-*.md"))), 1)
        self.assertNotIn("bao-cao-tuan", (config.BRAIN / "memory" / "MEMORY.md").read_text(encoding="utf-8"))
        self.assertRaises(ValueError, bn.bo_ky_uc, "../../.env")
        self.assertEqual([x["loai"] for x in bn.nhat_ky()], ["ghi_nho", "ghi_nho", "bo"])

    def test_tu_hoc(self):
        import asyncio
        from datetime import datetime
        bn = self.bo_nao
        bn.gom_chat = lambda ts: "--- Phiên ab ---\nNgười dùng: từ nay báo cáo tuần gửi thứ Sáu"

        async def ai(prompt):
            self.assertIn("báo cáo tuần", prompt)
            return 'Đây: {"ky_uc": [{"chu_de": "Báo cáo tuần", "noi_dung": "Gửi thứ Sáu", "loai": "preference"}],' \
                   ' "bai_hoc": [{"tieu_de": "Hỏi lại hạn", "noi_dung": "Hỏi hạn nộp trước khi lập"}]}'
        ngay = datetime(2026, 12, 2, 17, 5)
        kq = asyncio.run(bn.tu_hoc(ai, ngay))
        self.assertEqual((kq["ky_uc"], kq["bai_hoc"]), (1, 1))
        self.assertTrue((config.BRAIN / "memory" / "facts" / "bao-cao-tuan.md").is_file())
        hoc = (config.BRAIN / "wiki" / "hoc" / "2026-12-02.md").read_text(encoding="utf-8")
        self.assertIn("[[bao-cao-tuan]]", hoc)
        self.assertIsNone(asyncio.run(bn.tu_hoc(ai, ngay)))   # một lần mỗi ngày

        async def hong(prompt):
            return "hết hạn mức"
        bn.TU_HOC_TT.unlink()
        self.assertIn("loi", asyncio.run(bn.tu_hoc(hong, ngay)))
        self.assertFalse(bn.TU_HOC_TT.exists())               # lỗi: không khoá ngày, lần sau thử lại


class KhoMangNgoaiMang(unittest.TestCase):
    def test_unc_khong_treo_va_ngoai_le_nghia(self):
        """Máy ngoài mạng công ty: la_kho_mang trên UNC phải trả ngay (trước đây resolve() UNC treo >25 s mỗi lần)."""
        import time
        s = "\\\\phuongthanhtranconsin.data.com"
        bat_dau = time.monotonic()
        self.assertFalse(config.la_kho_mang(s + "\\Public\\KY THUAT THI CONG\\NGHIA\\a.md"))
        self.assertTrue(config.la_kho_mang(s + "\\Public\\KY THUAT THI CONG\\NGHIA2\\x"))
        self.assertTrue(config.la_kho_mang(s.upper() + "\\public\\ky thuat thi cong\\nghia\\..\\khac"))
        self.assertTrue(config.la_kho_mang(s + "\\12.KỸ THUẬT THI CÔNG\\x"))
        self.assertLess(time.monotonic() - bat_dau, 2)


class SoTay(unittest.TestCase):
    """specs/008: sổ tay kiểu Obsidian."""

    def _kho(self, d):
        import so_tay
        g = Path(d)
        (g / "wiki").mkdir()
        (g / "thep").mkdir()
        (g / ".obsidian").mkdir()
        (g / "wiki" / "Thép CB400.md").write_text("# Thép CB400\nGiới hạn chảy 400 MPa #vat-lieu\n", encoding="utf-8")
        (g / "thep" / "Thép CB400.md").write_text("bản trùng tên trong thư mục khác", encoding="utf-8")
        (g / "wiki" / "Dầm.md").write_text("---\ntags: [ket-cau, dam]\n---\nDùng [[thép cb400|thép]] và [[Bê tông]].\n"
                                           "```\n[[Trong khối mã]]\n```\nXem [ghi chú](../thep/Thép CB400.md)", encoding="utf-8")
        (g / ".obsidian" / "an.md").write_text("[[Dầm]]", encoding="utf-8")
        so_tay.kho_ds = lambda: [{"id": "t", "ten": "thử", "goc": str(g)}]
        return so_tay

    def test_lien_ket_va_the(self):
        import so_tay
        cu = so_tay.kho_ds
        with tempfile.TemporaryDirectory() as d:
            try:
                st = self._kho(d)
                c = st.chi_muc("t")
                self.assertEqual(sorted(x["path"] for x in c["ghi_chu"]),
                                 ["thep/Thép CB400.md", "wiki/Dầm.md", "wiki/Thép CB400.md"])   # bỏ .obsidian
                den = sorted(x["den"] for x in c["canh"] if x["tu"] == "wiki/Dầm.md")
                # [[thép cb400]] trùng tên: ưu tiên cùng thư mục wiki/; [x](../thep/...) đi đúng đường dẫn
                self.assertEqual(den, ["thep/Thép CB400.md", "wiki/Thép CB400.md"])
                self.assertEqual(c["mo"], [{"tu": "wiki/Dầm.md", "dich": "Bê tông"}])   # khối mã không tính
                ghi = {x["path"]: x for x in c["ghi_chu"]}
                self.assertEqual(ghi["wiki/Dầm.md"]["the"], ["dam", "ket-cau"])
                self.assertEqual(ghi["wiki/Thép CB400.md"]["the"], ["vat-lieu"])
                self.assertEqual(ghi["wiki/Thép CB400.md"]["ten"], "Thép CB400")
                self.assertEqual(st.doc("t", "wiki/Dầm.md")["lien_ket"]["Bê tông"], None)
                self.assertEqual(st.tim("t", "400 mpa")[0]["path"], "wiki/Thép CB400.md")
            finally:
                so_tay.kho_ds = cu

    def test_ghi_an_toan(self):
        import so_tay
        cu = so_tay.kho_ds
        with tempfile.TemporaryDirectory() as d:
            try:
                st = self._kho(d)
                for xau in ("../ngoai.md", "wiki/x.txt", "/../../ngoai.md"):
                    self.assertRaises(ValueError, st.ghi, "t", xau, "x")
                m = st.doc("t", "wiki/Dầm.md")["mtime"]
                st.ghi("t", "wiki/Dầm.md", "mới", m)
                self.assertRaises(st.XungDot, st.ghi, "t", "wiki/Dầm.md", "cũ", m)        # tệp đã đổi từ lúc mở
                self.assertRaises(st.XungDot, st.ghi, "t", "wiki/Dầm.md", "đè", None)     # tạo mới trùng tệp có sẵn
                st.ghi("t", "wiki/Bê tông.md", "# Bê tông", None)
                self.assertEqual((Path(d) / "wiki" / "Bê tông.md").read_text(encoding="utf-8"), "# Bê tông")
                kho_mang = config.la_kho_mang
                config.la_kho_mang = lambda p: True
                try:
                    self.assertRaises(PermissionError, st.ghi, "t", "wiki/khac.md", "x", None)
                    self.assertRaises(PermissionError, st.chi_muc, "t")   # không quét đệ quy kho mạng
                finally:
                    config.la_kho_mang = kho_mang
            finally:
                so_tay.kho_ds = cu


class Headroom(unittest.TestCase):
    def test_moi_bo_nao_qua_proxy(self):
        """Proxy sẵn sàng: Claude/Anthropic đổi base URL; hãng khác thêm header x-headroom-base-url = địa chỉ hãng;
        Codex thêm -c openai_base_url; agy không. Đích ngoài danh sách cho phép hoặc proxy chết: đi thẳng.
        Beacon ẩn danh của Headroom luôn tắt."""
        import tiet_kiem
        cu = dict(tiet_kiem._headroom)
        P = "http://127.0.0.1:8787"
        try:
            from types import SimpleNamespace
            song = SimpleNamespace(poll=lambda: None)   # proxy do Kuro mở, đang chạy
            tiet_kiem._headroom.update(url=P, proc=song, cho_phep={"https://openrouter.ai", "http://127.0.0.1:31415"})
            self.assertEqual(tiet_kiem.headroom_env("claude"), {"ANTHROPIC_BASE_URL": P})
            self.assertEqual(tiet_kiem.headroom_env("anthropic"), {"ANTHROPIC_BASE_URL": P})
            self.assertEqual(tiet_kiem.headroom_env("openrouter"),
                             {"ANTHROPIC_BASE_URL": P, "ANTHROPIC_CUSTOM_HEADERS": "x-headroom-base-url: https://openrouter.ai/api"})
            self.assertIn("127.0.0.1:31415", tiet_kiem.headroom_env("freellmapi")["ANTHROPIC_CUSTOM_HEADERS"])
            self.assertEqual(tiet_kiem.headroom_env("deepseek"), {})        # không có trong danh sách cho phép
            self.assertEqual(tiet_kiem.headroom_env("chatgpt"), {})         # Codex đi bằng cờ riêng
            self.assertEqual(tiet_kiem.headroom_env("antigravity"), {})
            self.assertEqual(tiet_kiem.headroom_codex_args(), ["-c", f'openai_base_url="{P}/v1"'])
            # Kuro mở proxy nhưng cổng đã có proxy lạ (headroom agent của Claude Code): proxy Kuro thoát, danh sách vô hiệu
            tiet_kiem._headroom["proc"] = SimpleNamespace(poll=lambda: 1)
            self.assertEqual(tiet_kiem.headroom_env("freellmapi"), {})       # cầu 127.0.0.1 đi thẳng, không bị từ chối
            tiet_kiem._headroom["cho_phep"] = None                          # proxy mở sẵn từ trước: chỉ https công khai
            self.assertIn("ANTHROPIC_CUSTOM_HEADERS", tiet_kiem.headroom_env("deepseek"))
            self.assertEqual(tiet_kiem.headroom_env("ollama"), {})
            tiet_kiem._headroom["url"] = None
            self.assertEqual(tiet_kiem.headroom_env("claude"), {})
            self.assertEqual(tiet_kiem.headroom_codex_args(), [])
            self.assertEqual(tiet_kiem.HEADROOM_ENV["HEADROOM_BEACON"], "off")
        finally:
            tiet_kiem._headroom.clear()
            tiet_kiem._headroom.update(cu)

    def test_headroom_khong_mo_trung_va_tat_sach(self):
        """Cổng 8787 đã có proxy khác thì không spawn trùng/không ghi đè allowlist; thoát server tắt sạch proxy do Kuro mở."""
        import tiet_kiem
        from unittest import mock

        cu = dict(tiet_kiem._headroom)
        try:
            tiet_kiem._headroom.update(proc=None, url=None, cho_phep=None)
            with mock.patch.object(tiet_kiem, "headroom_bat", return_value=True), \
                 mock.patch.object(tiet_kiem, "_cong_dang_mo", return_value=True), \
                 mock.patch.object(tiet_kiem.subprocess, "Popen") as popen_mock:
                tiet_kiem.headroom_mo()
                popen_mock.assert_not_called()
                self.assertIsNone(tiet_kiem._headroom["cho_phep"])

            live_proc = mock.Mock()
            live_proc.poll.return_value = None
            tiet_kiem._headroom.update(proc=live_proc, url="http://127.0.0.1:8787", cho_phep={"https://openrouter.ai"})
            tiet_kiem.headroom_tat()
            live_proc.terminate.assert_called_once()
            live_proc.wait.assert_called_once_with(timeout=3)
            self.assertIsNone(tiet_kiem._headroom["proc"])
            self.assertIsNone(tiet_kiem._headroom["url"])
            self.assertIsNone(tiet_kiem._headroom["cho_phep"])
        finally:
            tiet_kiem._headroom.clear()
            tiet_kiem._headroom.update(cu)


class Ponytail(unittest.TestCase):
    def test_muc_va_tat(self):
        """Luật Ponytail vào khối hướng dẫn của mọi AI; chỉ dòng bảng của mức đang chọn; off/mức lạ thì tắt."""
        import tiet_kiem
        full = tiet_kiem.ponytail("full")
        self.assertIn("lazy senior developer", full)
        self.assertIn("**full**", full)
        self.assertNotIn("**ultra**", full)
        self.assertNotIn("/ponytail", full)          # Kuro không có lệnh /ponytail
        self.assertIn("**ultra**", tiet_kiem.ponytail("ultra"))
        self.assertEqual(tiet_kiem.ponytail("off"), "")
        self.assertEqual(tiet_kiem.ponytail("abc"), "")
        cu = os.environ.get("KURO_PONYTAIL")
        try:
            os.environ["KURO_PONYTAIL"] = "off"
            self.assertNotIn("lazy senior", tiet_kiem.huong_dan(False))
            os.environ.pop("KURO_PONYTAIL")
            self.assertIn("lazy senior", tiet_kiem.huong_dan(False))   # mặc định full
        finally:
            if cu is not None:
                os.environ["KURO_PONYTAIL"] = cu


class TienDo(unittest.TestCase):
    """specs/007: khung tiến trình giai đoạn."""

    def test_chuan_hoa(self):
        import tien_do
        ds = tien_do.chuan_hoa([{"ten": " Bóc  thép ", "trang_thai": "xong"}, {"ten": "Soát", "trang_thai": "in_progress"},
                                {"ten": "Xuất", "trang_thai": "la"}, {"ten": ""}, 5, "Báo cáo"])
        self.assertEqual(ds, [{"ten": "Bóc thép", "trang_thai": "xong"}, {"ten": "Soát", "trang_thai": "dang_lam"},
                              {"ten": "Xuất", "trang_thai": "chua"}, {"ten": "Báo cáo", "trang_thai": "chua"}])
        self.assertIsNone(tien_do.chuan_hoa("hỏng"))
        self.assertIsNone(tien_do.chuan_hoa([]))
        self.assertEqual(len(tien_do.chuan_hoa([{"ten": f"b{i}"} for i in range(30)])), tien_do.TOI_DA)
        self.assertEqual(len(tien_do.chuan_hoa([{"ten": "x" * 500}])[0]["ten"]), 120)
        self.assertIn("1/2", tien_do.tra_loi({"buoc": [{"ten": "a", "trang_thai": "xong"}, {"ten": "b"}]}))
        self.assertTrue(tien_do.tra_loi(None).startswith("[LỖI]"))

    def test_chat_luu_so_lieu_luot(self):
        """Bảng phiên: mỗi câu trả lời lưu giây, chi phí, token của lượt (Claude báo ở final, Codex ở usage)."""
        import asyncio
        import engine
        config.ensure_dirs()
        store.init()

        async def gia(*a, **k):
            yield {"type": "text", "text": "xong"}
            yield {"type": "usage", "usage": {"total_tokens": 500}}
            yield {"type": "final", "text": "", "cost": 0.01234, "token": 1200}

        cu = engine.run_turn
        engine.run_turn = gia
        try:
            sid = store.ensure(None, "thử bảng phiên")
            asyncio.run(engine.chat(sid, "chào", workspace=tempfile.gettempdir()))
            meta = store.messages(sid)[-1]["meta"]
            self.assertEqual((meta["cost"], meta["token"]), (0.0123, 1200))   # final của Claude thắng usage
        finally:
            engine.run_turn = cu

    def test_luu_meta(self):
        config.ensure_dirs()
        store.init()
        sid = store.ensure(None, "thử tiến độ")
        store.add(sid, "assistant", "xong", meta={"tien_do": [{"ten": "Bóc", "trang_thai": "xong"}], "giay": 240})
        store.add(sid, "assistant", "ngắn")
        m = store.messages(sid)
        self.assertEqual(m[0]["meta"]["giay"], 240)
        self.assertEqual(m[1]["meta"], {})

    def test_codex_va_danh_sach_cong_cu(self):
        import cli_engines
        import kuro_mcp
        self.assertEqual(cli_engines.KURO_MCP_TOOLS, kuro_mcp.TOOLS)
        e = {"type": "item.started", "item": {"type": "mcp_tool_call", "server": "kuro", "tool": "tien_do",
                                              "arguments": {"buoc": [{"ten": "Bóc", "trang_thai": "dang_lam"}]}}}
        self.assertEqual(list(cli_engines._codex_event(e, {})),
                         [{"type": "tien_do", "buoc": [{"ten": "Bóc", "trang_thai": "dang_lam"}]}])
        e["item"]["tool"] = "tinh_python"   # công cụ khác vẫn là chip công cụ
        self.assertEqual(list(cli_engines._codex_event(e, {}))[0]["type"], "tool")


class Agents(unittest.TestCase):
    def test_load(self):
        import engine
        d = config.BRAIN / "agents"
        d.mkdir(parents=True, exist_ok=True)
        (d / "ky-su-qs.md").write_text(
            "---\r\ntype: agent\r\nname: Kỹ sư QS\r\nslug: ky-su-qs\r\nrole: Bóc khối lượng\r\n"
            "skills: [qs-khoi-luong-du-toan]\r\nmodel: \"\"\r\n---\r\nBạn là kỹ sư QS.\r\n---\r\nđoạn sau\r\n",
            encoding="utf-8")
        (d / "hong.md").write_text("---\nname: [chưa đóng\n---\nx", encoding="utf-8")   # YAML hỏng: bỏ qua
        (d / "ghi-chu.md").write_text("không có frontmatter", encoding="utf-8")
        a = engine.load_agents()
        # test khác (mở app) có thể đã chép agent có sẵn vào BRAIN: chỉ kiểm tệp của test này
        self.assertIn("ky-su-qs", a)
        self.assertFalse({"hong", "ghi-chu"} & set(a))
        qs = a["ky-su-qs"]
        self.assertEqual((qs.description, qs.skills, qs.model), ("Bóc khối lượng", ["qs-khoi-luong-du-toan"], None))
        self.assertIn("đoạn sau", qs.prompt)        # dấu --- trong thân bài không cắt mất nội dung


class Calc(unittest.TestCase):
    def setUp(self):
        import calc
        self.calc = calc

    def test_ok_error_timeout(self):
        out = self.calc.run_python("print(2 * 21, 'tiếng Việt')", "thử")
        self.assertTrue(out.startswith("[OK]"))
        self.assertIn("42 tiếng Việt", out)
        import engine
        self.assertTrue(any((engine.active_workspace_dir() / "tinh-toan").glob("*.py")))   # script lưu trong dự án đang mở
        self.assertFalse((config.BRAIN / "tinh-toan").exists())   # không rải vào não
        self.assertIn("LỖI", self.calc.run_python("raise SystemExit(3)"))
        old, self.calc.TIMEOUT_S = self.calc.TIMEOUT_S, 2
        try:
            self.assertIn("QUÁ 2 GIÂY", self.calc.run_python("import time; time.sleep(10)"))
        finally:
            self.calc.TIMEOUT_S = old

    def test_skill_examples_match_hand_calcs(self):
        """Code mẫu trong skill phải chạy và khớp đáp số tính tay; lệch là skill dạy sai."""
        import re
        md = (config.ROOT / "skills" / "tinh-toan-ky-thuat" / "SKILL.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```python\n(.*?)```", md, re.S)
        self.assertEqual(len(blocks), 4)
        expect = ["20.25 kilonewton * meter", "5400000000", "M_tay=168.9 kNm, M_lib=168.9 kNm", "45.0"]
        for code, want in zip(blocks, expect):
            out = self.calc.run_python(code)
            self.assertTrue(out.startswith("[OK]"), out)
            self.assertIn(want, out)
        self.assertRegex(out, r"1\.04\d")   # độ võng 5qL^4/384EI = 1.042 mm

    def test_default_skill_installed(self):
        config.ensure_dirs()
        self.assertTrue((config.BRAIN / ".claude" / "skills" / "tinh-toan-ky-thuat" / "SKILL.md").is_file())


class Settings(unittest.TestCase):
    def test_save_env_keeps_comments(self):
        root, keep = Path(tempfile.mkdtemp()), (config.ROOT, dict(os.environ))
        (root / ".env").write_text("# ghi chú\nKURO_MODEL_CLAUDE=\nKURO_PORT=7788\n", encoding="utf-8")
        config.ROOT = root
        try:
            config.save_env({"KURO_PROVIDER": "claude", "KURO_MODEL_CLAUDE": "opus", "TELEGRAM_OWNER_IDS": "12,34"})
            self.assertEqual((root / ".env").read_text(encoding="utf-8"),
                             "# ghi chú\nKURO_MODEL_CLAUDE=opus\nKURO_PORT=7788\nKURO_PROVIDER=claude\n"
                             "TELEGRAM_OWNER_IDS=12,34\n")
            self.assertEqual((config.MODEL, config.TG_OWNERS), ("opus", {12, 34}))
        finally:
            config.ROOT = keep[0]
            os.environ.clear()
            os.environ.update(keep[1])
            config.load_runtime()


class ModelPerAI(unittest.TestCase):
    """specs/001: mỗi AI nhớ model riêng, chặn tên sai, chuyển đổi bản cũ, báo khi đổi AI giữa phiên."""

    def setUp(self):
        self.root, self.keep = Path(tempfile.mkdtemp()), (config.ROOT, dict(os.environ))
        (self.root / ".env").write_text("", encoding="utf-8")
        config.ROOT = self.root
        for k in [k for k in os.environ if k.startswith("KURO_MODEL") or k == "KURO_PROVIDER"]:
            del os.environ[k]   # không để .env thật của máy chạy test lọt vào
        config.load_runtime()

    def tearDown(self):
        config.ROOT = self.keep[0]
        os.environ.clear()
        os.environ.update(self.keep[1])
        config.load_runtime()

    def test_switch_keeps_each_model(self):
        config.save_env({"KURO_PROVIDER": "antigravity", "KURO_MODEL_ANTIGRAVITY": "gemini-3.8-flash-medium"})
        self.assertEqual(config.MODEL, "gemini-3.8-flash-medium")
        config.save_env({"KURO_PROVIDER": "claude"})
        self.assertEqual(config.MODEL, "")                                   # lỗi gốc: không mang model Gemini sang
        config.save_env({"KURO_MODEL_CLAUDE": "sonnet", "KURO_PROVIDER": "antigravity"})
        self.assertEqual(config.MODEL, "gemini-3.8-flash-medium")            # quay lại vẫn còn

    def test_model_error(self):
        agy = [{"id": "gemini-3.8-flash-medium", "ten": "x"}, {"id": "claude-sonnet-5-5-low", "ten": "y"}]
        self.assertEqual(config.model_error("claude", "sonnet", []), "")
        self.assertEqual(config.model_error("", "claude-opus-5-5", []), "")
        self.assertIn("sonnet", config.model_error("claude", "gemini-3.8-flash-medium", []))
        self.assertEqual(config.model_error("antigravity", "gemini-3.8-flash-medium", agy), "")
        self.assertIn("gemini-3.8-flash-medium", config.model_error("antigravity", "gemini-3.8-flash-hi", agy))
        self.assertEqual(config.model_error("antigravity", "gemini-3.8-Flash-medium", agy), "")   # agy không phân biệt hoa
        self.assertEqual(config.model_error("antigravity", "bat-ky", []), "")    # chưa lấy được danh sách: không chặn
        self.assertEqual(config.model_error("deepseek", "bat-ky", agy), "")      # AI không có danh sách: không chặn

    def test_migrate_old_model(self):
        config.save_env({"KURO_PROVIDER": "claude", "KURO_MODEL": "gemini-3.8-flash-medium"})
        config.migrate_model()
        self.assertEqual((os.getenv("KURO_MODEL"), config.MODEL), ("", ""))  # không hợp lệ với Claude: bỏ
        config.save_env({"KURO_MODEL": "opus"})
        config.migrate_model()
        self.assertEqual((os.getenv("KURO_MODEL"), config.MODEL), ("", "opus"))

    def test_conversation_prefix_and_notice(self):
        import asyncio
        import engine
        seen = []

        async def fake(prompt, resume, cur, **_):   # bản 1.5.x thêm agent/cwd/model
            seen.append(resume)
            yield {"type": "final", "text": "", "claude_id": "moi"}

        async def collect(stored):
            return [e async for e in engine.run_turn("hỏi", stored)]

        keep_turn, engine._engine_turn = engine._engine_turn, fake
        try:
            config.save_env({"KURO_PROVIDER": "claude"})
            out = asyncio.run(collect("antigravity:cu"))
            self.assertIn("AI mới chưa biết", out[0]["text"])                # khác AI: báo một dòng
            self.assertEqual((seen[-1], out[-1]["claude_id"]), (None, "claude:moi"))
            out = asyncio.run(collect("abc"))                                 # mã trần bản cũ = claude: nối tiếp
            self.assertEqual((len(out), seen[-1]), (1, "abc"))
            self.assertEqual(engine.split_conv("agy:x"), ("antigravity", "x"))
        finally:
            engine._engine_turn = keep_turn


class TietKiem(unittest.TestCase):
    def test_system_prompt_khong_co_gio(self):
        """Giờ đổi mỗi phút mà nằm trong system prompt thì prompt cache hỏng mỗi lượt."""
        import engine
        with tempfile.TemporaryDirectory() as d:
            o = engine.options(None, cwd=d, provider="claude")
        self.assertNotIn("Bây giờ là", o.system_prompt["append"])
        self.assertEqual((o.skills, "Skill" in o.tools), ([], False))           # dự án không có .claude/skills
        self.assertIn("strict-mcp-config", o.extra_args)                       # không kéo kết nối claude.ai (~72k token)

    def test_hoi_thoai_qua_nang_thi_mo_moi(self):
        """Lần gọi trước quá ngưỡng: không resume hội thoại cũ, bàn giao tin gần nhất, báo cho người dùng."""
        import asyncio
        import engine
        seen = {}

        async def fake(prompt, resume, cur, **_):
            seen.update(prompt=prompt, resume=resume)
            yield {"type": "final", "text": "ok"}

        keep = engine._engine_turn
        engine._engine_turn = fake
        try:
            async def chay():
                return [ev async for ev in engine.run_turn(
                    "câu mới", "claude:cu", provider="claude", conv_ids={"claude": "cu"},
                    handoff_messages=[{"role": "user", "text": "câu cũ"}], lam_moi=150000)]
            evs = asyncio.run(chay())
        finally:
            engine._engine_turn = keep
        self.assertIsNone(seen["resume"])
        self.assertTrue(seen["prompt"].endswith("câu mới"))
        self.assertIn("150,000", evs[0]["text"])

    def test_nen_ngu_canh(self):
        """Nút Nén ngữ cảnh: AI tóm tắt, bỏ hội thoại cũ của AI đang dùng, lượt sau mở mới với bản tóm tắt."""
        import asyncio
        import engine
        import store
        sid = "test-nen-ngu-canh"
        store.init()
        store.ensure(sid, title="t", provider="chatgpt")
        store.set_conv_id(sid, "claude", "c-cu")
        store.set_conv_id(sid, "chatgpt", "g-cu")
        goi = []

        async def fake(prompt, resume, cur, **_):
            goi.append((prompt, resume, cur))
            yield {"type": "text", "text": "TÓM TẮT: cột H300 12 thanh = 7,14 t"}
            yield {"type": "final", "text": "", "claude_id": "g-moi"}

        keep = engine._engine_turn
        engine._engine_turn = fake
        try:
            kq = asyncio.run(engine.nen_phien(sid))
            self.assertTrue(kq["ok"])
            self.assertEqual(goi[0][1:], ("g-cu", "chatgpt"))                      # tóm tắt trong hội thoại cũ
            self.assertEqual(store.get_conv_ids(sid), {"claude": "c-cu"})          # bỏ hội thoại Codex, giữ Claude
            self.assertTrue((engine.TOM_TAT_DIR / f"{sid}.md").is_file())
            asyncio.run(engine.chat(sid, "làm tiếp", provider="chatgpt"))
            self.assertIsNone(goi[1][1])                                           # hội thoại mới
            self.assertIn("7,14 t", goi[1][0])                                     # mang bản tóm tắt
            self.assertFalse((engine.TOM_TAT_DIR / f"{sid}.md").is_file())         # dùng xong thì xoá
        finally:
            engine._engine_turn = keep
            store.delete_session(sid)
            (engine.TOM_TAT_DIR / f"{sid}.md").unlink(missing_ok=True)

    def test_skill_va_cong_cu_cho_moi_ai(self):
        """Codex dùng được skill ngành và tinh_python qua kuro_mcp.py như Claude."""
        import cli_engines
        import engine
        import kuro_mcp
        sk = Path(config.BRAIN) / ".claude" / "skills" / "tinh-thu"
        sk.mkdir(parents=True, exist_ok=True)
        (sk / "SKILL.md").write_text("---\nname: tinh-thu\n---\nDùng tinh_python.", encoding="utf-8")
        self.assertIn("Dùng tinh_python", kuro_mcp.doc_skill_nganh_text("tinh-thu"))
        lt = Path(config.BRAIN) / ".claude" / "skills" / "plugin-structure"            # skill lập trình: ẩn ở mọi máy
        lt.mkdir(parents=True, exist_ok=True)
        (lt / "SKILL.md").write_text("---\nname: plugin-structure\n---\n", encoding="utf-8")
        self.assertIn("tinh-thu", engine.skill_index())
        self.assertNotIn("plugin-structure", engine.skill_index())
        self.assertIn("[LỖI]", kuro_mcp.doc_skill_nganh_text("tinh-thu", "../../../.env"))   # không đi ra ngoài skill
        self.assertIn("[LỖI]", kuro_mcp.doc_skill_nganh_text("../config"))
        self.assertEqual(cli_engines.KURO_MCP_TOOLS, kuro_mcp.TOOLS)
        args = " ".join(cli_engines.kuro_mcp_args())
        self.assertIn('default_tools_approval_mode="approve"', args)              # không bị approval_policy=never chặn
        with tempfile.TemporaryDirectory() as d:
            p = engine.cli_prompt("12 x 6 x 94 bằng bao nhiêu", True, ws_dir=d, kuro_mcp=True)
        self.assertIn("mcp__kuro__tinh_python", p.split("Câu hỏi của người dùng:")[0][-400:])   # nhắc sát câu hỏi

    def test_nguong_theo_cua_so_model(self):
        """Ngưỡng theo % cửa sổ của model (cố định 100k làm model 1M nhảy hội thoại sau 1-2 câu)."""
        from unittest import mock
        with mock.patch.dict(os.environ, {"KURO_NGUONG_NGU_CANH": "80"}):
            self.assertEqual(config.nguong_ngu_canh("claude", "sonnet"), 800_000)
            self.assertEqual(config.nguong_ngu_canh("claude", "claude-sonnet-4-5"), 160_000)
            self.assertEqual(config.nguong_ngu_canh("chatgpt", "gpt-5"), 217_600)
        with mock.patch.dict(os.environ, {"KURO_NGUONG_NGU_CANH": "200"}):
            self.assertEqual(config.nguong_ngu_canh("claude", "sonnet"), 950_000)        # trần 95%: không bao giờ chạm 100%

    def test_cli_quy_tac_chi_gui_khi_doi(self):
        import engine
        with tempfile.TemporaryDirectory() as d:
            self.assertIn("<huong_dan_kuro>", engine.cli_prompt("câu 2", False, ws_dir=d, key="hoi-thoai-x"))
            lan_sau = engine.cli_prompt("câu 3", False, ws_dir=d, key="hoi-thoai-x")
        self.assertNotIn("<huong_dan_kuro>", lan_sau)
        self.assertIn("câu 3", lan_sau)

    def test_context_mode_chi_mo_chay_ma_khi_bat_bash(self):
        from unittest import mock
        import tiet_kiem
        with tempfile.TemporaryDirectory() as d:
            srv = Path(d) / "server.mjs"
            srv.write_text("", encoding="utf-8")
            try:
                with mock.patch.dict(os.environ, {"KURO_CONTEXT_MODE": str(srv)}), \
                        mock.patch.object(tiet_kiem, "_node_du_moi", lambda: True):
                    tiet_kiem.context_mode.cache_clear()
                    doc = " ".join(tiet_kiem.codex_args(shell=False))
                    self.assertIn("ctx_search", doc)
                    self.assertNotIn("ctx_execute", doc)
                    self.assertIn("ctx_execute", " ".join(tiet_kiem.codex_args(shell=True)))
                    self.assertEqual(tiet_kiem.mcp_claude(False)[1][0], "mcp__context-mode__ctx_index")
                with mock.patch.dict(os.environ, {"KURO_CONTEXT_MODE": "0"}):
                    tiet_kiem.context_mode.cache_clear()
                    self.assertEqual(tiet_kiem.codex_args(shell=True), [])
            finally:
                tiet_kiem.context_mode.cache_clear()


class TokenStats(unittest.TestCase):
    def test_tach_nguon_va_khong_dem_trung(self):
        import datetime as dt
        import token_stats
        now = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
        u = {"input_tokens": 10, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 50000, "output_tokens": 200}
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            for ep, ten in (("sdk-py", "kuro"), ("claude-desktop", "desk")):
                p = home / ".claude" / "projects" / ten
                p.mkdir(parents=True)
                dong = json.dumps({"type": "assistant", "entrypoint": ep, "timestamp": now,
                                   "message": {"id": "m1", "usage": u, "content": []}})
                (p / "s.jsonl").write_text(dong + "\n" + dong + "\n", encoding="utf-8")   # một lần gọi, hai dòng
            c = home / ".codex" / "sessions" / "2026"
            c.mkdir(parents=True)
            (c / "r.jsonl").write_text(
                json.dumps({"payload": {"originator": "codex_exec", "cwd": "E:/du-an"}}) + "\n"
                + json.dumps({"timestamp": now, "type": "event_msg", "payload": {"type": "token_count", "info": {
                    "last_token_usage": {"input_tokens": 3000, "cached_input_tokens": 2000, "output_tokens": 10}}}}) + "\n",
                encoding="utf-8")
            r = token_stats.thong_ke(1, home=home)
        mot_lan = token_stats.quy_doi(10, 1000, 50000, 200)
        self.assertEqual(r["nguon"]["Kuro (Claude)"]["goi"], 1)
        self.assertEqual(r["nguon"]["Kuro (Claude)"]["quy_doi"], round(mot_lan))
        self.assertIn("Claude Desktop", r["nguon"])
        self.assertEqual(r["nguon"]["Kuro (Codex)"]["moi"], 1000)                 # input 3000 gồm 2000 đọc lại
        self.assertEqual(r["phien"][0]["max_ctx"], 51010)
        self.assertEqual(r["nguon"]["Kuro (Claude)"]["tiet_kiem"], round(0.9 * 50000 - 0.25 * 1000))


class DocPdf(unittest.TestCase):
    def test_mo_san_pdf(self):
        """PDF thả vào chat hoặc dán đường dẫn có dấu cách: Kuro xuất ảnh từng trang và chữ cho AI."""
        import pypdfium2 as pdfium
        import doc_pdf
        doi = lambda s, f: "".join(doc_pdf.doi_ky_tu(c, f) for c in s)
        self.assertEqual(doi("mÆt c¾t chi tiÕt ®Þnh h×nh", ".VnTime"), "mặt cắt chi tiết định hình")
        self.assertEqual(doi("cét H300, l=12m", "VnAvantH"), "CỘT H300, L=12M")          # font đuôi H = chữ hoa
        self.assertEqual(doi("CÔNG TRÌNH QUẢN LÝ Ø16", "Arial-BoldMT"), "CÔNG TRÌNH QUẢN LÝ Ø16")   # font Unicode giữ nguyên
        gop = doc_pdf.gop_trang([["BAN QLDA", "MẶT CẮT A-A"], ["BAN QLDA", "CHI TIẾT A1"], ["BAN QLDA", "BẢNG KL"]])
        self.assertEqual(gop.count("BAN QLDA"), 1)                                         # khung tên lặp: ghi một lần
        self.assertIn("--- Trang 2 ---\nCHI TIẾT A1", gop)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "II. BAN VE TRU P31.pdf"
            pdf = pdfium.PdfDocument.new()
            pdf.new_page(842, 595)
            pdf.new_page(842, 595)
            pdf.save(str(p))
            pdf.close()
            self.assertEqual(doc_pdf.tim_pdf(f'"{p}" đọc bản vẽ'), [p])
            self.assertEqual(doc_pdf.tim_pdf(f"xem C:\\khong-co và\n[Tệp đính kèm: {p}]"), [p])
            self.assertEqual(doc_pdf.tim_pdf("không có tệp nào"), [])
            ws = Path(d) / "du-an"
            ws.mkdir()
            out = doc_pdf.khoi(f"bóc khối lượng {p}", ws)
            self.assertIn("2 trang", out)
            anh = list(ws.rglob("trang_*.png"))
            self.assertEqual(len(anh), 2)
            self.assertEqual(doc_pdf.khoi(str(p), ws), out)                       # lần 2 dùng lại ảnh đã xuất
            self.assertIn("phong_to_pdf", out)
            kq = doc_pdf.phong_to(str(p), 2, "60,60,100,100", 300, ws)           # % cũng nhận
            from PIL import Image
            with Image.open(re.search(r": (\S+\.png)", kq).group(1)) as anh:
                co = anh.size
            for thuc, mong in zip(co, (842 * 0.4 * 300 / 72, 595 * 0.4 * 300 / 72)):  # đúng vùng 40% x 40%, 300 dpi
                self.assertAlmostEqual(thuc, mong, delta=1.5)
            with self.assertRaises(ValueError):
                doc_pdf.phong_to(str(p), 3, "0,0,1,1", 300, ws)                  # sai trang
            with self.assertRaises(ValueError):
                doc_pdf.phong_to(str(p), 1, "0,0,1", 300, ws)                    # thiếu số

    def test_xuat_anh_bang_rust(self):
        """Rust vẽ đủ trang, giống hệt Python, kể cả đường dẫn quá 260 ký tự; không chạy được Rust thì Python vẽ (specs/020)."""
        import chon_vo
        import doc_pdf
        import pypdfium2 as pdfium
        from PIL import Image, ImageChops
        with tempfile.TemporaryDirectory() as d:
            sau = Path(d, *["hồ sơ bản vẽ thi công " + "x" * 60] * 4)
            sau.mkdir(parents=True)
            p = sau / "bản vẽ.pdf"
            self.assertGreater(len(str(p)), 260)
            anh = Image.new("RGB", (300, 200), "white")
            anh.paste((200, 30, 10), (20, 20, 90, 150))
            anh.save(p, "PDF", save_all=True, append_images=[anh.rotate(90, expand=True), anh.rotate(180)])
            a, b = Path(d) / "a", Path(d) / "b"
            a.mkdir()
            b.mkdir()
            self.assertEqual(doc_pdf._ve_trang_rust(p, a, 3).wait(), 0)
            self.assertEqual(sorted(x.name for x in a.glob("*.png")), ["trang_001.png", "trang_002.png", "trang_003.png"])
            with mock.patch.object(chon_vo, "ban_sao", side_effect=OSError("bị chặn")):
                self.assertEqual(doc_pdf._doc_bang_pdfium(p, b)[:2], (3, 3))
            for x in a.glob("*.png"):
                with Image.open(x) as i, Image.open(b / x.name) as j:
                    self.assertEqual(i.size, j.size)
                    self.assertIsNone(ImageChops.difference(i, j).getbbox())

    def test_trich_chu_bang_rust(self):
        """Rust trích chữ từng trang giống hệt Python và lần sau dùng lại; Rust bị chặn hay tệp chữ hỏng thì Python trích (specs/022)."""
        import ctypes
        import chon_vo
        import doc_pdf
        import pypdfium2 as pdfium
        import pypdfium2.raw as raw
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "chữ.pdf"
            pdf = pdfium.PdfDocument.new()
            font = raw.FPDFText_LoadStandardFont(pdf.raw, b"Helvetica")
            for dong in ("KHOI LUONG 1250.75 m3", 'Thep "D16" \\ 800'):
                trang = pdf.new_page(842, 595)
                chu = raw.FPDFPageObj_CreateTextObj(pdf.raw, font, 14)
                ma = (dong + "\0").encode("utf-16-le")
                raw.FPDFText_SetText(chu, ctypes.cast(ma, ctypes.POINTER(ctypes.c_ushort)))
                raw.FPDFPageObj_Transform(chu, 1, 0, 0, 1, 60, 400)
                raw.FPDFPage_InsertObject(trang.raw, chu)
                raw.FPDFPage_GenerateContent(trang.raw)
            pdf.new_page(842, 595)   # trang trắng
            pdf.save(str(p))
            pdf.close()
            a, b = Path(d) / "a", Path(d) / "b"
            a.mkdir()
            b.mkdir()
            with mock.patch.object(chon_vo, "ban_sao", side_effect=OSError("bị chặn")):
                python = doc_pdf._doc_bang_pdfium(p, b)[2]
            self.assertEqual(python, [["KHOI LUONG 1250.75 m3"], ['Thep "D16" \\ 800'], []])
            self.assertEqual(list(b.glob("*.chu")), [])
            with mock.patch.object(doc_pdf, "_chu_trang", side_effect=AssertionError("Rust phải trích đủ")):
                self.assertEqual(doc_pdf._doc_bang_pdfium(p, a)[2], python)
                self.assertEqual(len(list(a.glob("*.chu"))), 3)
                # mở lại cùng tệp: dùng chữ đã trích, không bật Rust
                with mock.patch.object(doc_pdf, "_ve_trang_rust", side_effect=AssertionError("không được trích lại")):
                    self.assertEqual(doc_pdf._doc_bang_pdfium(p, a)[2], python)
            (a / "trang_002.chu").write_text("hỏng", encoding="utf-8")
            self.assertEqual(doc_pdf._doc_bang_pdfium(p, a)[2], python)
        # đổi font TCVN3 theo cả đoạn phải giống đổi từng ký tự (bản Python cũ)
        doan = "abc \ufffe ¸µ¶·¹¨»¾¼½Æ ®Êt ®¾p\n123"
        for f in (".VnTime", "ABCDEF+.VnArialH", "VnAvantH-Bold", "Arial", ""):
            self.assertEqual(doc_pdf.doi_ky_tu(doan, f), "".join(doc_pdf.doi_ky_tu(c, f) for c in doan), f)
        self.assertNotEqual(doc_pdf.doi_ky_tu(doan, ".VnTime"), doan)
        # ký tự ngoài bảng mã cơ bản pdfium trả thành hai nửa: ghép lại, không thì ghi chu.txt lỗi và cả PDF không mở được
        self.assertEqual(doc_pdf._dong("\ud83d\udc49 xem\n\ud83d"), ["\U0001f449 xem", "\ufffd"])

    def test_ocr_ghep_hai_luot(self):
        """OCR đọc hai lượt (ảnh gốc, ảnh xoay 90 độ): chữ ghi dọc lấy theo lượt xoay; chữ dọc lượt xoay không xác nhận thì đánh dấu ?."""
        import doc_pdf
        from types import SimpleNamespace as NS
        from PIL import Image
        hop = lambda x0, y0, x1, y1: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
        goi = []

        def may(a):
            goi.append(a.shape[:2])
            if len(goi) == 1:   # ảnh gốc rộng 400, cao 200: "800" ghi dọc bị đọc thành "80", "19" là nét vẽ nhận nhầm
                return NS(boxes=[hop(100, 20, 180, 40), hop(30, 80, 50, 140), hop(310, 80, 330, 140)],
                          txts=["1000", "80", "19"], scores=[0.99, 0.67, 0.9])
            # ảnh xoay: "800" nằm ngang quanh (xr=90, yr=40), tức (40, 110) trên ảnh gốc; "1000" giờ thành dọc nên bỏ
            return NS(boxes=[hop(60, 30, 120, 50), hop(150, 100, 170, 180)], txts=["800", "1000"], scores=[0.98, 0.9])

        kq = doc_pdf._doc_ocr(Image.new("RGB", (400, 200), "white"), may)
        self.assertEqual(goi, [(200, 400), (400, 200)])
        chu = {c[3]: c for c in kq}
        self.assertEqual(set(chu), {"1000", "800", "19"})
        self.assertEqual((chu["800"][4], chu["800"][5]), (True, False))
        self.assertEqual((chu["19"][4], chu["19"][5]), (True, True))
        self.assertEqual((chu["1000"][4], chu["1000"][5]), (False, False))
        self.assertEqual(doc_pdf._xep_dong(kq, 0, 0, 1, 1), "0.15: 0.35 1000\n0.55: 0.10 800↕ | 0.80 19↕?")
        # vị trí đổi về tỉ lệ trên TRANG: vùng là góc dưới-phải
        self.assertEqual(doc_pdf._xep_dong([(0.2, 0.4, 0.1, "A", False, False)], 0.5, 0.5, 1.0, 1.0), "0.70: 0.60 A")
        self.assertEqual(doc_pdf._xep_dong([], 0, 0, 1, 1), "")
        self.assertEqual(doc_pdf._doc_ocr(Image.new("RGB", (40, 20)), lambda a: NS(boxes=None, txts=None, scores=None)), [])

    def test_ocr_that_va_phong_to(self):
        """Máy có cài rapidocr: đọc đúng số ngang và số ghi dọc trên ảnh; máy chưa cài thì phong_to vẫn trả ảnh như cũ."""
        import doc_pdf
        import pypdfium2 as pdfium
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "trang-trang.pdf"
            pdf = pdfium.PdfDocument.new()
            pdf.new_page(842, 595)
            pdf.save(str(p))
            pdf.close()
            with mock.patch.object(doc_pdf, "_may_ocr", lambda: None):
                kq = doc_pdf.phong_to(str(p), 1, "0,0,0.5,0.5", 300, Path(d))
            self.assertIn("Mở ảnh này bằng công cụ xem ảnh", kq)
            self.assertNotIn("OCR", kq)
            self.assertEqual(list(Path(d).rglob("*.ocr.txt")), [])
        if not doc_pdf.co_ocr():
            self.skipTest("máy chưa cài rapidocr (requirements-ky-thuat.txt)")
        from PIL import Image, ImageDraw, ImageFont
        font = ImageFont.load_default(size=44)
        anh = Image.new("RGB", (900, 500), "white")
        ImageDraw.Draw(anh).text((320, 380), "1250", fill="black", font=font)
        doc = Image.new("RGB", (160, 70), "white")
        ImageDraw.Draw(doc).text((10, 8), "800", fill="black", font=font)
        anh.paste(doc.rotate(90, expand=True), (60, 150))   # số kích thước ghi dọc, đọc từ dưới lên như bản vẽ CAD
        chu = {c[3]: c for c in doc_pdf._doc_ocr(anh, doc_pdf._may_ocr())}
        self.assertIn("1250", chu)
        self.assertIn("800", chu)
        self.assertTrue(chu["800"][4])
        self.assertFalse(chu["1250"][4])
        # cắt sẵn vùng quanh ô chữ rồi mới nắn: ra đúng ảnh như nắn từ cả trang, kể cả ô nghiêng và ô sát mép
        import numpy as np
        import rapidocr.main as rm
        from rapidocr.utils.process_img import get_rotate_crop_image as goc
        self.assertTrue(rm.get_rotate_crop_image.kuro)
        a = np.array(anh)
        for o in ([[300, 370], [450, 380], [448, 440], [298, 430]], [[0, 0], [120, 0], [120, 40], [0, 40]], [[780, 450], [900, 450], [900, 500], [780, 500]]):
            o = np.array(o, dtype=np.float32)
            self.assertLessEqual(np.abs(rm.get_rotate_crop_image(a, o).astype(int) - goc(a, o)).max(), 1)

    def test_so_boc_khoi_luong(self):
        """Bảng khối lượng ghi ra Excel + .md trong dự án; lưu lại cùng tên thì thay; '12,5' không bị đọc thành 125."""
        import openpyxl
        import khoi_luong
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "03_KET_QUA").mkdir()
            bang = [["Cấu kiện", "ĐV", "KL"], ["Cọc", "m3", "12.5"], ["Bệ", "m3", "12,5"]]
            khoi_luong.luu("Trụ P1", bang, "bv.pdf tr3", d)
            kq = khoi_luong.luu("Trụ P1", bang[:2], "bv.pdf tr3", d)
            f = Path(d) / "03_KET_QUA" / "BOC_KHOI_LUONG.xlsx"
            self.assertIn(str(f), kq)
            ws = openpyxl.load_workbook(f)["Trụ P1"]
            self.assertEqual((ws["C2"].value, ws["A3"].value), (12.5, None))
            khoi_luong.luu("Bệ", bang, "bv.pdf tr4", d)
            self.assertEqual(openpyxl.load_workbook(f).sheetnames, ["Trụ P1", "Bệ"])
            self.assertEqual(openpyxl.load_workbook(f)["Bệ"]["C3"].value, "12,5")
            self.assertIn("## Bệ", f.with_suffix(".md").read_text(encoding="utf-8"))
            with self.assertRaises(ValueError):
                khoi_luong.luu("X", bang, "", d)                                  # bắt buộc ghi nguồn

    def test_uu_tien_pdfcraft_khi_bat(self):
        """Khi plugin pdfcraft đang bật và máy có pdfcraft-cli, doc_pdf dùng PdfCraft làm công cụ chính."""
        from unittest import mock
        import pypdfium2 as pdfium
        import doc_pdf
        import goi
        config.ensure_dirs()
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "mau.pdf"
            pdf = pdfium.PdfDocument.new()
            pdf.new_page(595, 842)
            pdf.save(str(p))
            pdf.close()
            ws = Path(d) / "ws"
            ws.mkdir()
            goi.cai("pdfcraft")
            try:
                fake_cli = Path(d) / "pdfcraft-cli.exe"
                fake_cli.write_text("", encoding="utf-8")
                goi_lenh = []

                def fake_chay(cli, args, timeout=60):
                    goi_lenh.append(args[0])
                    if args[0] == "info":
                        return json.dumps({"pages": 1})
                    if args[0] == "render":
                        Path(args[args.index("--out") + 1]).write_bytes(b"\x89PNG\r\n\x1a\n")
                        return ""
                    if args[0] == "text":
                        return "Hợp đồng thi công cầu"
                    return ""

                with mock.patch.object(doc_pdf, "pdfcraft_cli", lambda: fake_cli), \
                        mock.patch.object(doc_pdf, "_chay_pdfcraft", side_effect=fake_chay):
                    out = doc_pdf.doc(p, ws)
                self.assertIn("bằng PdfCraft", out)
                self.assertIn("Hợp đồng thi công cầu", out)
                self.assertEqual(goi_lenh, ["info", "render", "text"])
            finally:
                goi.go("pdfcraft")


class Origin(unittest.TestCase):
    def test_validation_and_origin(self):
        import re
        import main
        rx = dict((k, v[1]) for k, v in config.SETTINGS.items())
        self.assertFalse(re.fullmatch(rx["KURO_MODEL"], "opus\nKURO_HOST=0.0.0.0"))   # không chèn được khóa lạ
        self.assertTrue(re.fullmatch(rx["TELEGRAM_BOT_TOKEN"], "123456:AAH-x_y"))
        self.assertTrue(main.is_local({"host": "127.0.0.1:7788", "origin": "http://127.0.0.1:7788"}))
        self.assertFalse(main.is_local({"host": "127.0.0.1:7788", "origin": "https://evil.example"}))
        self.assertFalse(main.is_local({"host": "evil.example:7788"}))                 # DNS rebinding

    def test_ghep_dien_thoai(self):
        """Máy khác trong mạng bị chặn; quét QR (mã ghép) thì vào được; điện thoại đã ghép vẫn không mở được cài đặt."""
        from starlette.testclient import TestClient
        import main
        url = "http://192.168.1.5:7788"
        la = TestClient(main.app, base_url=url, client=("192.168.1.20", 5000), follow_redirects=False)
        self.assertEqual(la.get("/").status_code, 401)
        self.assertEqual(la.get("/api/sessions").status_code, 401)
        self.assertEqual(la.get("/?t=doan-bua").status_code, 401)
        r = la.get(f"/?t={config.remote_token()}")
        self.assertEqual((r.status_code, r.headers["location"]), (303, url + "/"))      # mã không nằm lại trên địa chỉ
        self.assertNotEqual(la.get("/").status_code, 401)                               # cookie từ QR
        self.assertEqual(la.get("/api/settings").status_code, 403)
        nha = TestClient(main.app, base_url="http://127.0.0.1:7788", client=("127.0.0.1", 5000))
        self.assertEqual(nha.get("/api/settings").status_code, 200)

    def test_chan_trang_la(self):
        """Trang lạ mở trong trình duyệt của chính máy này không gửi lệnh được vào Kuro (CSRF, DNS rebinding)."""
        from starlette.testclient import TestClient
        import main
        # Origin trong mạng riêng nhưng khác gốc: trước đây lọt qua is_local
        for o in ("http://evil.ts.net", "http://192.168.1.9:7788", "http://127.0.0.1:8080", "null"):
            self.assertFalse(main.is_local({"host": "127.0.0.1:7788", "origin": o}), o)
        self.assertTrue(main.is_local({"host": "100.101.1.2:7788", "origin": "http://100.101.1.2:7788"}))
        nha = TestClient(main.app, base_url="http://127.0.0.1:7788", client=("127.0.0.1", 5000))
        r = nha.post("/api/agents/upload", headers={"origin": "https://evil.example"}, files={"file": ("a.md", b"x")})
        self.assertEqual(r.status_code, 403)                                            # tải tệp chéo trang
        self.assertEqual(nha.post("/api/khong-co", headers={"origin": "http://evil.ts.net"}).status_code, 403)
        self.assertNotEqual(nha.post("/api/khong-co", headers={"origin": "http://127.0.0.1:7788"}).status_code, 403)
        self.assertEqual(nha.get("/api/sessions", headers={"host": "evil.example:7788"}).status_code, 421)


class Providers(unittest.TestCase):
    def setUp(self):
        self.keep = (config.PROVIDER, config.AI_KEY, config.BASE_URL, config.MODEL)
        # Máy thật có thể đã lưu khóa/URL/model riêng từng hãng (KURO_AI_KEY_ANTHROPIC...): bỏ khỏi môi trường test.
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        for k in [k for k in os.environ if k.startswith(("KURO_AI_KEY_", "KURO_BASE_URL_", "KURO_MODEL_"))]:
            del os.environ[k]

    def tearDown(self):
        config.PROVIDER, config.AI_KEY, config.BASE_URL, config.MODEL = self.keep

    def test_env_per_provider(self):
        config.PROVIDER, config.AI_KEY, config.BASE_URL, config.MODEL = "claude", "", "", ""
        self.assertEqual(config.provider_env(), {})                                     # dùng đăng nhập Claude
        config.PROVIDER, config.AI_KEY = "anthropic", "sk-ant-x"
        self.assertEqual(config.provider_env(), {"ANTHROPIC_API_KEY": "sk-ant-x"})
        config.PROVIDER, config.AI_KEY, config.MODEL = "deepseek", "k1", "m1"
        env = config.provider_env()
        self.assertEqual((env["ANTHROPIC_BASE_URL"], env["ANTHROPIC_AUTH_TOKEN"], env["ANTHROPIC_API_KEY"]),
                         ("https://api.deepseek.com/anthropic", "k1", ""))
        self.assertEqual(env["CLAUDE_CODE_SUBAGENT_MODEL"], "m1")                      # agent con cũng dùng model hãng đó
        config.PROVIDER, config.AI_KEY, config.BASE_URL = "ollama", "", "http://192.168.1.5:11434"
        self.assertEqual(config.provider_env()["ANTHROPIC_BASE_URL"], "http://192.168.1.5:11434")
        self.assertTrue(all(re.fullmatch(config.SETTINGS["KURO_PROVIDER"][1], p) for p in config.PROVIDERS))


class CliEngines(unittest.TestCase):
    """Sự kiện mẫu chép từ đầu ra thật của codex-cli 0.156.1 và agy 1.3.3 (31/10/2026)."""

    def run_parse(self, parse, events):
        import cli_engines  # noqa: F401
        st = {"id": None, "text": False, "error": "", "tools": set(), "notes": [], "usage": None, "init_tools": []}
        out = [o for e in events for o in parse(e, st)]
        return st, out

    def test_codex(self):
        import cli_engines
        st, out = self.run_parse(cli_engines._codex_event, [
            {"type": "thread.started", "thread_id": "t1"},
            {"type": "item.started", "item": {"type": "command_execution"}},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "OK"}}])
        self.assertEqual((st["id"], [o["type"] for o in out], out[-1]["text"]), ("t1", ["tool", "text"], "OK"))

    def test_agy_denied_is_not_silent(self):
        import cli_engines
        st, out = self.run_parse(cli_engines._agy_event, [
            {"event": "init", "conversation_id": "c1"},
            {"event": "step_update", "step_update": {"step_index": 2, "state": "ACTIVE", "step_type": "tool",
                                                     "tool_name": "write_file"}},
            {"event": "result", "result": {"status": "SUCCESS", "response": "",
                                           "denied_actions": [{"action": "write_file", "display_name": "WriteFile"}]}}])
        self.assertEqual(st["id"], "c1")
        self.assertIn("WriteFile", st["error"])        # agy dừng vì bị chặn: phải báo, không trả bong bóng rỗng

    def test_agy_text(self):
        import cli_engines
        st, out = self.run_parse(cli_engines._agy_event, [
            {"event": "step_update", "step_update": {"step_type": "agent_response", "text_delta": "OK"}},
            {"event": "result", "result": {"status": "SUCCESS", "response": "OK\n"}}])
        self.assertEqual(([o["text"] for o in out], st["error"]), (["OK"], ""))   # không lặp lại response

    def test_agy_default_model_and_cleanup(self):
        import asyncio
        import cli_engines
        root = Path(tempfile.mkdtemp())
        (root / ".env").write_text("", encoding="utf-8")
        keep_cfg = (config.ROOT, dict(os.environ))
        keep_cli = (cli_engines.models, cli_engines.find, dict(cli_engines._models))
        try:
            config.ROOT = root
            for k in [k for k in os.environ if k.startswith("KURO_MODEL") or k == "KURO_PROVIDER"]:
                del os.environ[k]
            config.save_env({"KURO_PROVIDER": "antigravity", "KURO_MODEL_ANTIGRAVITY": "gemini-3.8-flash-medium"})
            cli_engines.find = lambda b: "agy.exe"

            cmd_empty, _ = cli_engines._cmd("agy", "hi", None, False, model="")
            self.assertNotIn("--model", cmd_empty)

            config.save_env({"KURO_MODEL_ANTIGRAVITY": ""})
            cmd_none, _ = cli_engines._cmd("agy", "hi", None, False, model=None)
            self.assertNotIn("--model", cmd_none)

            config.save_env({"KURO_MODEL_ANTIGRAVITY": "gemini-3.8-flash-medium"})
            async def fake_models(kind):
                return [
                    {"id": "gemini-4-neon-high", "ten": "Gemini 4 Neon (High)"},
                    {"id": "gemini-4-neon-medium", "ten": "Gemini 4 Neon (Medium)"},
                ]
            cli_engines.models = fake_models
            resolved_stale = asyncio.run(cli_engines.resolve_agy_model("gemini-3.8-flash-medium"))
            self.assertEqual(resolved_stale, "")
            self.assertEqual(config.get_provider_model("antigravity"), "")
            self.assertEqual(os.getenv("KURO_MODEL_ANTIGRAVITY"), "")

            resolved_think = asyncio.run(cli_engines.resolve_agy_model("gemini-4-neon-high", thinking="medium"))
            self.assertEqual(resolved_think, "gemini-4-neon-medium")

            config.save_env({"KURO_MODEL_ANTIGRAVITY": "gemini-3.8-flash-medium"})
            async def fake_empty(kind):
                return []
            cli_engines.models = fake_empty
            resolved_unavail = asyncio.run(cli_engines.resolve_agy_model("gemini-3.8-flash-medium"))
            self.assertEqual(resolved_unavail, "gemini-3.8-flash-medium")
            self.assertEqual(config.get_provider_model("antigravity"), "gemini-3.8-flash-medium")
        finally:
            cli_engines.models, cli_engines.find = keep_cli[0], keep_cli[1]
            cli_engines._models.clear()
            cli_engines._models.update(keep_cli[2])
            config.ROOT = keep_cfg[0]
            os.environ.clear()
            os.environ.update(keep_cfg[1])
            config.load_runtime()

    def test_agy_prompt_qua_stdin_khong_vuot_gioi_han_windows(self):
        import json
        import cli_engines
        keep_find = cli_engines.find
        try:
            cli_engines.find = lambda b: "agy.exe"
            long_prompt = "A" * 50000
            cmd, stdin_bytes = cli_engines._cmd("agy", long_prompt, None, True, model="gemini-4-neon-medium")
            self.assertIn("--input-format", cmd)
            self.assertIn("stream-json", cmd)
            self.assertLess(sum(len(x) + 3 for x in cmd), 1000)
            self.assertIsNotNone(stdin_bytes)
            payload = json.loads(stdin_bytes.decode("utf-8"))
            self.assertEqual(payload, {"event": "user", "message": {"role": "user", "content": long_prompt}})
        finally:
            cli_engines.find = keep_find

    def test_dam_bao_mcp_agy(self):
        import json
        import cli_engines
        from unittest.mock import patch

        keep = (cli_engines.MCP_AGY, cli_engines._AGY_MCP_OK, cli_engines.find)
        with tempfile.TemporaryDirectory() as d:
            cfg_path = Path(d) / "mcp_config.json"
            cli_engines.MCP_AGY = cfg_path
            cli_engines._AGY_MCP_OK = False
            cli_engines.find = lambda b: "agy.exe"
            calls = []

            def fake_run(cmd, **kw):
                calls.append(cmd)
                if cmd[1:3] == ["mcp", "add"]:
                    cfg_path.write_text(json.dumps({
                        "mcpServers": {
                            "kuro": {
                                "command": cmd[6],
                                "args": cmd[7:],
                                "env": {"KURO_MCP_RELOAD_ENV": "1"},
                            }
                        }
                    }), encoding="utf-8")
                return type("R", (), {"returncode": 0, "stdout": "", "stderr": ""})()

            try:
                with patch("cli_engines.subprocess.run", side_effect=fake_run), \
                        patch("cli_engines.lenh_kuro_mcp", return_value=["D:/kuro/kuro-mcp.exe", "mcp"]):
                    self.assertTrue(cli_engines.dam_bao_mcp_agy())
                    self.assertEqual([c[1:3] for c in calls], [["mcp", "add"], ["mcp", "enable"]])
                    self.assertIn("KURO_MCP_RELOAD_ENV=1", calls[0])
                    calls.clear()
                    # Đọc từ file đã khớp sẵn -> không gọi lại agy mcp add
                    cli_engines._AGY_MCP_OK = False
                    self.assertTrue(cli_engines.dam_bao_mcp_agy())
                    self.assertEqual(calls, [])
            finally:
                cli_engines.MCP_AGY, cli_engines._AGY_MCP_OK, cli_engines.find = keep

    def test_claude_system_prompt_dai_ghi_ra_tep(self):
        import engine
        slug = "_test-long-agent-206"
        ag_file = config.BRAIN / "agents" / f"{slug}.md"
        ag_file.parent.mkdir(parents=True, exist_ok=True)
        long_body = "B" * 25000
        ag_file.write_text(
            f"---\nname: Test Long Agent\nslug: {slug}\nrole: Test\ngroup: Chuyên môn\n---\n{long_body}\n",
            encoding="utf-8",
        )
        try:
            opts = engine.options(None, agent=slug, cwd=TMP, provider="claude")
            if os.name == "nt":
                sp_file = opts.extra_args.get("append-system-prompt-file")
                self.assertTrue(sp_file and Path(sp_file).is_file())
                self.assertIn(long_body, Path(sp_file).read_text(encoding="utf-8"))
                self.assertNotIn("append", opts.system_prompt)
            else:
                self.assertIn(long_body, opts.system_prompt.get("append", ""))
        finally:
            ag_file.unlink(missing_ok=True)


class KuroPet(unittest.TestCase):
    """specs/004: cài đặt pet đọc từ state, kéo vào màn hình, cắt cửa sổ theo dáng đo trên canvas."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import app_desktop
        cls.ad = app_desktop

    def test_cai_dat(self):
        cd = self.ad._cai_dat_pet
        self.assertEqual(cd(None), {"x": None, "y": None, "co": 3, "hien": True})
        self.assertEqual(cd({"x": 10, "y": -5, "co": 5, "hien": False}), {"x": 10, "y": -5, "co": 5, "hien": False})
        lech = cd({"x": "10", "y": True, "co": 9, "hien": "co"})          # tệp state hỏng: về mặc định
        self.assertEqual(lech, {"x": None, "y": None, "co": 3, "hien": True})

    def test_trang_nho_cai_dat(self):
        """specs/016 Y5: tắt Kuro không xoá cài đặt của trang; không tạo được thư mục thì vẫn mở được như cũ."""
        d = Path(tempfile.mkdtemp())
        with mock.patch.dict(os.environ, {"KURO_STATE_DIR": str(d)}):
            self.assertEqual(self.ad._luu_trang(), {"private_mode": False, "storage_path": str(d / "webview-py")})
            self.assertTrue((d / "webview-py").is_dir())
        (d / "tep").write_text("x")
        with mock.patch.dict(os.environ, {"KURO_STATE_DIR": str(d / "tep")}):
            self.assertEqual(self.ad._luu_trang(), {})

    def test_kep_vao_man_hinh(self):
        kep = self.ad._kep_vao_man_hinh
        self.assertEqual(kep(5000, 3000, 180, 210, 0, 0, 2560, 1600), (2380, 1390))      # rút màn hình phụ
        self.assertEqual(kep(-3000, 100, 180, 210, -1920, 0, 4480, 1600), (-1920, 100))  # màn hình bên trái
        self.assertEqual(kep(100, 100, 180, 210, 0, 0, 2560, 1600), (100, 100))

    def test_quet_tep_moi(self):
        """specs/006: lần quét đầu chỉ ghi nhận; tệp mới báo khi đã đứng yên 2 lần quét; chỉ quét 01_TAI_LIEU."""
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))
        import pet_theo_doi
        with tempfile.TemporaryDirectory() as d:
            goc = Path(d)
            (goc / "01_TAI_LIEU").mkdir()
            (goc / "02_KURO_XU_LY").mkdir()
            (goc / "01_TAI_LIEU" / "cu.pdf").write_bytes(b"x")
            td = pet_theo_doi.TheoDoi()
            self.assertEqual(td.quet(goc), [])                                   # lần đầu: chỉ ghi nhận
            moi = goc / "01_TAI_LIEU" / "Tru P5.pdf"
            moi.write_bytes(b"pdf")
            (goc / "02_KURO_XU_LY" / "ket_qua.xlsx").write_bytes(b"k")         # tệp Kuro tạo: không báo
            (goc / "01_TAI_LIEU" / "ghi.txt").write_bytes(b"t")                # không phải tệp hồ sơ
            self.assertEqual(td.quet(goc), [])                                   # còn đang chép?
            self.assertEqual(td.quet(goc), [str(moi)])
            self.assertEqual(td.quet(goc), [])                                   # không báo lại

    def test_lenh_nhanh(self):
        """specs/006: tệp lệnh nhanh tạo từ mẫu khi chưa có; điền {thang} {nam} {copy}."""
        from datetime import datetime as _dt
        with tempfile.TemporaryDirectory() as d:
            tep = Path(d) / "pet-lenh-nhanh.txt"
            ds = self.ad._doc_lenh_nhanh(tep)
            self.assertTrue(tep.is_file())
            self.assertEqual(ds[0][0], "Bóc khối lượng bản vẽ PDF")
            tep.write_text("# ghi chú\nA | hỏi {thang}/{nam}: {copy}\nhỏng không có gạch\n", encoding="utf-8")
            self.assertEqual(self.ad._doc_lenh_nhanh(tep), [("A", "hỏi {thang}/{nam}: {copy}")])
        self.assertEqual(self.ad._dien_mau("hỏi {thang}/{nam}: {copy}", "x", _dt(2026, 3, 9)), "hỏi 03/2026: x")

    def test_bieu_cam_uu_tien(self):
        """specs/005: bị kéo > động tác một lần > chờ chụp màn hình > ngủ khi rảnh lâu > trạng thái Kuro báo."""
        import time as _t
        f = type("F", (), {"pet": self.ad._cai_dat_pet(None)})()
        p = self.ad.PetController(f)
        p.khung = {"ranh": [1], "ngu": [1]}
        self.assertEqual(p._dang_hien(), "ranh")
        p._ranh_tu = _t.time() - 400
        self.assertEqual(p._dang_hien(), "ngu")
        p.trang_thai = "lam"
        self.assertEqual(p._dang_hien(), "lam")                     # đang làm thì không ngủ
        p._cho_chup = True
        self.assertEqual(p._dang_hien(), "nghe")
        p._phu = "an"
        self.assertEqual(p._dang_hien(), "an")
        p._keo = True
        self.assertEqual(p._dang_hien(), "keo")

    def test_diem_trong_menu(self):
        class _Bounds:
            def __init__(self, x1, y1, x2, y2):
                self.r = (x1, y1, x2, y2)

            def Contains(self, pt):
                return self.r[0] <= pt[0] < self.r[2] and self.r[1] <= pt[1] < self.r[3]

        class _Item:
            def __init__(self, dd=None):
                self.HasDropDownItems = dd is not None
                self.DropDown = dd

        class _Menu:
            def __init__(self, bounds, items=(), visible=True, disposed=False):
                self.Bounds = bounds
                self.Items = items
                self.Visible = visible
                self.IsDisposed = disposed

        sub_open = _Menu(_Bounds(200, 50, 350, 180), visible=True)
        sub_closed = _Menu(_Bounds(200, 200, 350, 300), visible=False)
        sub_disposed = _Menu(_Bounds(200, 310, 350, 400), visible=True, disposed=True)
        main = _Menu(_Bounds(50, 50, 200, 260), items=[_Item(), _Item(sub_open), _Item(sub_closed), _Item(sub_disposed)])

        self.assertTrue(self.ad._diem_trong_menu(main, (100, 100)))
        self.assertTrue(self.ad._diem_trong_menu(main, (250, 100)))
        self.assertFalse(self.ad._diem_trong_menu(main, (250, 250)))
        self.assertFalse(self.ad._diem_trong_menu(main, (250, 350)))
        self.assertFalse(self.ad._diem_trong_menu(main, (10, 10)))
        self.assertFalse(self.ad._diem_trong_menu(None, (100, 100)))

    def test_menu_toggle_va_dong(self):
        import time as _t

        class _StubMenu:
            def __init__(self):
                self.IsDisposed = False
                self.Visible = True
                self.closed = 0

            def Close(self):
                self.closed += 1
                self.Visible = False

        class _StubFloating:
            def __init__(self, pet):
                self.pet = pet

            def _invoke_ui(self, fn, wait=False):
                fn()

        p = self.ad.PetController(_StubFloating(self.ad._cai_dat_pet(None)))
        self.assertFalse(p._menu_dang_hoac_vua_dong())
        m = _StubMenu()
        p._menu = m
        p._menu_mo = True
        self.assertTrue(p._menu_dang_hoac_vua_dong())

        p._dong_menu()
        self.assertEqual(m.closed, 1)
        self.assertFalse(p._menu_mo)
        self.assertTrue(p._menu_dang_hoac_vua_dong(nguong_s=0.15))

        p._menu_dong_luc = _t.monotonic() - 1.0
        self.assertFalse(p._menu_dang_hoac_vua_dong(nguong_s=0.15))


class Bundled(unittest.TestCase):
    def test_update_but_keep_user_edits(self):
        keep = (config.ROOT, config.BRAIN, config.STATE)
        tmp = Path(tempfile.mkdtemp())
        config.ROOT, config.BRAIN, config.STATE = tmp / "repo", tmp / "brain", tmp / "state"
        src, dst = config.ROOT / "skills" / "a" / "SKILL.md", config.BRAIN / ".claude" / "skills" / "a" / "SKILL.md"
        try:
            src.parent.mkdir(parents=True)
            config.STATE.mkdir()
            src.write_text("v1", encoding="utf-8")
            config.sync_bundled()
            self.assertEqual(dst.read_text(encoding="utf-8"), "v1")                  # cài mới
            src.write_text("v2", encoding="utf-8")
            config.sync_bundled()
            self.assertEqual(dst.read_text(encoding="utf-8"), "v2")                  # chưa sửa: nhận bản mới
            dst.write_text("của tôi", encoding="utf-8")
            src.write_text("v3", encoding="utf-8")
            config.sync_bundled()
            self.assertEqual(dst.read_text(encoding="utf-8"), "của tôi")             # đã sửa: giữ nguyên
        finally:
            config.ROOT, config.BRAIN, config.STATE = keep


class Update(unittest.TestCase):
    def test_detects_new_version(self):
        import subprocess
        import update
        tmp = Path(tempfile.mkdtemp())

        def git(cwd, *a):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True,
                           capture_output=True)
        git(tmp, "init", "--bare", "-b", "main", "origin.git")
        git(tmp, "clone", "origin.git", "tac-gia")
        (tmp / "tac-gia" / "VERSION").write_text("1.0.0\n")
        git(tmp / "tac-gia", "add", ".")
        git(tmp / "tac-gia", "commit", "-m", "Bản đầu")
        git(tmp / "tac-gia", "push", "-u", "origin", "main")
        git(tmp, "clone", "origin.git", "nguoi-dung")
        (tmp / "tac-gia" / "VERSION").write_text("1.1.0\n")
        git(tmp / "tac-gia", "commit", "-am", "Thêm skill an toàn")
        git(tmp / "tac-gia", "push")
        keep = config.ROOT
        config.ROOT = tmp / "nguoi-dung"
        try:
            update.check()
            self.assertEqual((update.STATUS["behind"], update.STATUS["latest"], update.STATUS["notes"]),
                             (1, "1.1.0", ["Thêm skill an toàn"]))
        finally:
            config.ROOT = keep


class Kho(unittest.TestCase):
    """specs/002: tìm, đọc, chỉ chạy mã đã duyệt, đồng bộ giữ mã đã duyệt."""

    def test_tim_doc_that(self):
        import kho
        kq = kho.tim("ifc quantity takeoff")
        self.assertTrue(kq and kq[0]["repo"] == "ddc")                        # kho thật trong repo
        self.assertIn("[Kuro] Skill", kho.doc(kq[0]["id"]))
        with self.assertRaises(ValueError):
            kho.doc(kq[0]["id"], "../../../.env")                           # không thoát ra ngoài skill

    def test_chi_chay_ma_da_duyet(self):
        import kho
        tmp = Path(tempfile.mkdtemp())
        keep = (config.ROOT, config.STATE, kho.MUC_LUC, kho.SO_GOC)
        d = tmp / "kho" / "t" / "s"
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text("---\nname: s\n---\n", encoding="utf-8")
        (d / "run.py").write_text("print('xin chao')", encoding="utf-8")
        (tmp / "state").mkdir()
        ml = tmp / "kho" / "muc-luc.json"
        ml.write_text(json.dumps({"nguon": [], "skill": [{"id": "t/s", "ten": "s", "mo_ta": "", "repo": "t",
                                                          "duong_dan": "kho/t/s", "co_ma": True}]}), encoding="utf-8")
        config.ROOT, config.STATE, kho.MUC_LUC, kho.SO_GOC = tmp, tmp / "state", ml, tmp / "kho" / "da-duyet.json"
        try:
            self.assertIn("[CHẶN]", kho.chay("t/s", "run.py", [], tmp))     # chưa duyệt
            kho.duyet("t/s")
            self.assertIn("xin chao", kho.chay("t/s", "run.py", [], tmp))   # đã duyệt
            (d / "run.py").write_text("print('da sua')", encoding="utf-8")
            self.assertIn("[CHẶN]", kho.chay("t/s", "run.py", [], tmp))     # sửa sau khi duyệt: chặn lại
            self.assertIn("[CHẶN]", kho.chay("t/s", "../../../x.py", [], tmp))
        finally:
            config.ROOT, config.STATE, kho.MUC_LUC, kho.SO_GOC = keep

    def test_dong_bo_giu_ma_da_duyet(self):
        import kho
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
        import dong_bo_kho
        tmp = Path(tempfile.mkdtemp())
        keep = kho.KHO
        kho.KHO = tmp / "kho"
        try:
            cu, moi = tmp / "cu" / "a", tmp / "moi" / "a"
            for root, code, doc in ((cu, "print(1)", "cu"), (moi, "print(2)", "moi")):
                root.mkdir(parents=True)
                (root / "SKILL.md").write_text(doc, encoding="utf-8")
                (root / "x.py").write_text(code, encoding="utf-8")
            so = {"r/a": {"van_tay": kho.van_tay_goi(cu)}}
            giu = dong_bo_kho.giu_ma_da_duyet("r", tmp / "moi", tmp / "cu", so)
            self.assertEqual(giu, ["r/a"])
            self.assertEqual((moi / "x.py").read_text(), "print(1)")           # mã cũ đã duyệt vẫn chạy
            self.assertEqual((moi / "SKILL.md").read_text(), "moi")             # chữ dùng bản mới
            self.assertEqual((kho.KHO / "_cho-duyet" / "r" / "a" / "x.py").read_text(), "print(2)")
        finally:
            kho.KHO = keep


class Lich(unittest.TestCase):
    def setUp(self):
        import scheduler
        self.keep = config.REMINDERS_FILE
        config.REMINDERS_FILE = Path(tempfile.mkdtemp()) / "reminders.json"
        self.s = scheduler

    def tearDown(self):
        config.REMINDERS_FILE = self.keep

    def test_mac_dinh_khong_ghi_de(self):
        self.s.save([{"id": "bao-cao-tuan", "cron": "0 8 * * 1", "prompt": "của tôi", "enabled": False}])
        viec = {v["id"]: v for v in self.s.ensure_defaults()}
        self.assertEqual(set(viec), {"bao-cao-tuan", "soat-ho-so", "kiem-tra-kho"})
        self.assertEqual((viec["bao-cao-tuan"]["enabled"], viec["bao-cao-tuan"]["prompt"]), (False, "của tôi"))

    def test_soat_khong_co_tep_moi_thi_khong_goi_ai(self):
        import asyncio
        import time
        import engine
        goc = Path(tempfile.mkdtemp())
        (goc / "cu.docx").write_text("x")
        (config.STATE / "soat-ho-so.json").write_text(json.dumps({"lan_truoc": time.time() + 60}))

        async def khong_duoc_goi(*a, **k):
            raise AssertionError("không được gọi AI khi không có tệp mới")
        keep = (engine.chat, engine.active_workspace_dir)
        engine.chat, engine.active_workspace_dir = khong_duoc_goi, lambda: goc
        try:
            config.ensure_dirs()
            store.init()
            self.assertIn("Không có gì mới", asyncio.run(self.s.run_job(next(
                v for v in self.s.MAC_DINH if v["id"] == "soat-ho-so"))))
            self.assertEqual(self.s.tep_moi(goc, time.time() - 3600), ["cu.docx"])
        finally:
            engine.chat, engine.active_workspace_dir = keep


class DienHoa(unittest.TestCase):
    """specs/003: nhận yêu cầu diễn hoạ, kích thước SDXL, quy trình ComfyUI nối đúng nút."""

    def test_yeu_cau(self):
        import dien_hoa
        j = dien_hoa.yeu_cau("Diễn hoạ thành nhà phố 3 tầng [Tệp đính kèm: E:/da/mat-dung.png]")
        self.assertEqual((j["che_do"], j["anh"].name, j["mo_ta"]), ("net", "mat-dung.png", "Diễn hoạ thành nhà phố 3 tầng"))
        self.assertEqual(dien_hoa.yeu_cau("diễn họa ảnh hiện trạng [Tệp đính kèm: a.jpg]")["che_do"], "anh")
        with mock.patch.object(dien_hoa, "thieu", return_value=""):   # chữ "render" chỉ được nhận khi máy có ComfyUI
            self.assertEqual(dien_hoa.yeu_cau("render mô hình Revit [Hình ảnh đính kèm: a.png]")["che_do"], "3d")
        with mock.patch.object(dien_hoa, "thieu", return_value="chưa cài ComfyUI"):
            self.assertIsNone(dien_hoa.yeu_cau("render mô hình Revit [Hình ảnh đính kèm: a.png]"))
        self.assertIsNone(dien_hoa.yeu_cau("diễn hoạ giúp mình"))                           # không có ảnh
        self.assertIsNone(dien_hoa.yeu_cau("xem file [Tệp đính kèm: a.png]"))               # không nhờ diễn hoạ
        self.assertIsNone(dien_hoa.yeu_cau("diễn hoạ [Tệp đính kèm: bang-tinh.xlsx]"))      # không phải ảnh

    def test_kich_thuoc(self):
        import dien_hoa
        for w, h in ((1920, 1080), (800, 2000), (1024, 1024), (300, 300)):
            W, H = dien_hoa.kich_thuoc(w, h)
            self.assertTrue(W % 64 == 0 and H % 64 == 0 and 512 <= W <= 1536 and 512 <= H <= 1536)
            self.assertAlmostEqual(W / H, w / h, delta=0.25 if w != 800 else 0.6)  # giữ gần tỉ lệ gốc

    def test_workflow_noi_dung_nut(self):
        import dien_hoa
        for che_do in dien_hoa.CHE_DO:
            wf = dien_hoa.workflow("a.png", "house", che_do, 1024, 1024, 2, 1)
            for nut in wf.values():
                for v in nut["inputs"].values():
                    if isinstance(v, list):
                        self.assertIn(v[0], wf)                                               # không trỏ tới nút lạ
            self.assertEqual(wf["9"]["inputs"]["batch_size"], 2)

    def test_workflow_khop_comfyui_that(self):
        """Tên nút, tên tham số và giá trị chọn khớp /object_info đo trên bản cài thật (tests/comfyui_object_info.json)."""
        import dien_hoa
        oi = json.loads((Path(__file__).parent / "comfyui_object_info.json").read_text(encoding="utf-8"))
        for che_do in dien_hoa.CHE_DO:
            for id_, nut in dien_hoa.workflow("a.png", "house", che_do, 1024, 1024, 2, 1).items():
                self.assertIn(nut["class_type"], oi, id_)
                cho = oi[nut["class_type"]]
                for ten, v in nut["inputs"].items():
                    self.assertIn(ten, cho, f"{nut['class_type']}.{ten}")
                    if cho[ten] is not None and not isinstance(v, list):
                        self.assertIn(v, cho[ten], f"{nut['class_type']}.{ten}")


class TestCodexFileLinks(unittest.TestCase):
    def test_decode_file_uri_str_codex_variants(self):
        import main
        self.assertEqual(
            main._decode_file_uri_str("/D:/Phuong%20an/NHAP_BM03A.docx"),
            r"D:\Phuong an\NHAP_BM03A.docx",
        )
        self.assertEqual(
            main._decode_file_uri_str("/D:/a/b.py:12:5"),
            r"D:\a\b.py",
        )
        self.assertEqual(
            main._decode_file_uri_str("//phuongthanhtranconsin.data.com/Public/a.docx"),
            r"\\phuongthanhtranconsin.data.com\Public\a.docx",
        )
        self.assertEqual(
            main._decode_file_uri_str("file:///D:/a%20b/c.docx#L10-L20"),
            r"D:\a b\c.docx",
        )

    def test_resolve_open_target_and_extract_artifacts_codex(self):
        import main
        with tempfile.TemporaryDirectory() as d:
            ws = Path(d)
            doc = ws / "NHAP test.docx"
            doc.write_bytes(b"dummy")
            codex_href = "/" + doc.as_posix().replace(" ", "%20")

            resolved1 = main.resolve_open_target(codex_href)
            resolved2 = main.resolve_open_target(codex_href + ":15")
            self.assertEqual(resolved1.resolve(), doc.resolve())
            self.assertEqual(resolved2.resolve(), doc.resolve())

            msgs = [{"text": f"File: [NHAP.docx]({codex_href})"}]
            artifacts = main._extract_chat_artifacts(msgs, ws)
            self.assertTrue(any(Path(a["full_path"]).resolve() == doc.resolve() and a["from_chat"] for a in artifacts))


class BoNaoSong(unittest.TestCase):
    """Bộ não sinh động: sóng não khi tra (mọi bộ não), ngày sinh ghi chú cho thanh thời gian."""

    def test_song_khi_tra_va_ngay_sinh(self):
        import bo_nao
        import so_tay
        cu = bo_nao.SONG
        with tempfile.TemporaryDirectory() as d:
            bo_nao.SONG = Path(d) / "song.jsonl"
            try:
                bo_nao.ghi_song("tra", ["a.md", "a.md", "b.md"], cau="x" * 500, nguon="tra_nao")
                s = bo_nao.song(0)
                self.assertEqual((s[0]["paths"], len(s[0]["cau"])), (["a.md", "b.md"], 120))
                self.assertEqual(bo_nao.song(s[0]["t"]), [])   # chỉ trả cái mới hơn mốc
                p = Path(d) / "n.md"
                p.write_text("---\ncreated: 2020-01-02\n---\n# N\n", encoding="utf-8")
                self.assertEqual(datetime.fromtimestamp(so_tay._phan_tich(p)["tao"]).date().isoformat(), "2020-01-02")
                q = Path(d) / "sai.md"
                q.write_text("---\ncreated: 2026-13-45\n---\n# S\n", encoding="utf-8")
                self.assertGreater(so_tay._phan_tich(q)["tao"], 0)   # ngày sai không làm hỏng chỉ mục
            finally:
                bo_nao.SONG = cu


class AgentConstruction(unittest.TestCase):
    """specs/013: skill Construction trong kho, chọn agent là skill đã nạp sẵn (mọi bộ não)."""

    def test_kho_tim_va_chay_script_da_duyet(self):
        import kho
        self.assertEqual(kho.tim("rfi drafting")[0]["id"], "construction/skills/rfi-drafting")
        with tempfile.TemporaryDirectory() as d:
            csv = Path(d) / "dt.csv"
            src = config.ROOT / "kho/construction/skills/unit-rate-sanity-check/templates/estimate.csv"
            csv.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
            out = kho.chay("unit-rate-sanity-check", "scripts/check_rates.py", [str(csv)], Path(d))
            self.assertTrue(out.startswith("[OK]"), out[:200])
            self.assertIn("finding", out)

    def test_agent_nap_san_skill(self):
        import engine
        b = engine.agent_prompt_block("cq-chi-huy-truong-hien-truong")
        self.assertIn("SKILL ĐÃ NẠP SẴN", b)
        self.assertIn("# RFI drafting", b)
        self.assertTrue(engine.agent_dung_kho("cq-chi-huy-truong-hien-truong"))
        # trùng tên với DDC: id đầy đủ lấy đúng bản Construction
        self.assertIn("construction", engine._skill_md("construction/skills/subcontractor-prequalification").as_posix())
        # agent không khai skill, Kuro Core, đường dẫn lạ: như cũ
        self.assertNotIn("SKILL ĐÃ NẠP SẴN", engine.agent_prompt_block("ky-su-trac-dia"))
        self.assertEqual(engine.agent_prompt_block("kuro-core"), "")
        self.assertIsNone(engine._skill_md("../server"))
        self.assertFalse(engine.agent_dung_kho("ky-su-qs"))
        a = next(x for x in engine.list_agents_info() if x["slug"] == "cq-hse-an-toan")
        self.assertEqual((a["group"], len(a["goi_y"])), ("Construction quốc tế", 3))

    def test_van_tay_crlf_lf_va_3_skill_construction(self):
        import kho
        with tempfile.TemporaryDirectory() as d:
            d1, d2 = Path(d) / "lf", Path(d) / "crlf"
            d1.mkdir()
            d2.mkdir()
            (d1 / "a.py").write_bytes(b"print(1)\nprint(2)\n")
            (d2 / "a.py").write_bytes(b"print(1)\r\nprint(2)\r\n")
            self.assertEqual(kho.van_tay_goi(d1), kho.van_tay_goi(d2))
        for sid in ("construction/skills/bid-go-no-go", "construction/skills/pay-application-check", "construction/skills/unit-rate-sanity-check"):
            self.assertTrue(kho.da_duyet(kho._skill(sid)), sid)


if __name__ == "__main__":
    unittest.main()
