"""Kiểm các bản sửa đợt soát lỗi nhóm tệp WORK (goi, giao_viec, scheduler, so_tay, bo_nao).
Chạy: .venv\\Scripts\\python -m unittest discover -s tests -p test_soat_work.py"""
import asyncio
import contextlib
import io
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

TMP = tempfile.mkdtemp()
os.environ["KURO_STATE_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
os.environ["KURO_BRAINS_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))

import config  # noqa: E402
import bo_nao  # noqa: E402
import giao_viec  # noqa: E402
import goi  # noqa: E402
import scheduler  # noqa: E402
import so_tay  # noqa: E402
import updater  # noqa: E402


class GoGoi(unittest.TestCase):
    def test_ma_goi_la_khong_cham_thu_muc_ngoai_plugin(self):
        d = Path(tempfile.mkdtemp())
        (d / "moi.txt").write_text("x", encoding="utf-8")
        # rmtree bị thay bằng mock: dù bản sửa có bị lùi thì test cũng không xoá gì thật
        with mock.patch.object(goi, "ngoai_dir", lambda: d), mock.patch.object(goi, "da_cai", lambda: {}), \
                mock.patch.object(goi.shutil, "rmtree") as xoa:
            for gid in ("C:", "E:", ".", "..", "a/b", "A"):
                self.assertIn("chưa cài", goi.go(gid, xoa_ngoai=True))
            xoa.assert_not_called()
            for gid in ("C:", "."):
                with self.assertRaises(ValueError):
                    goi._find_plugin(gid)
        self.assertTrue((d / "moi.txt").is_file())


class McpJson(unittest.TestCase):
    def test_bom_doc_duoc_va_tep_hong_co_ban_sao(self):
        f = Path(tempfile.mkdtemp()) / "mcp.json"
        with mock.patch.object(config, "MCP_FILE", f):
            f.write_text(json.dumps({"mcpServers": {"user-keep": {"command": "echo"}}}), encoding="utf-8-sig")
            self.assertIn("user-keep", goi._doc_mcp()["mcpServers"])
            hong = '{"mcpServers": {"user-keep": {"command": "echo"},}}'
            f.write_text(hong, encoding="utf-8")
            self.assertEqual(goi._doc_mcp(), {"mcpServers": {}})
            self.assertEqual(f.with_name("mcp.json.hong").read_text(encoding="utf-8"), hong)


class NhanSu(unittest.TestCase):
    DAU = "ma_nv,thu_muc_kuro,ho_ten,chuc_danh,to_chuyen_mon,trang_thai\n"

    def setUp(self):
        g = Path(tempfile.mkdtemp())
        self.cv = g / "99_TEMP" / "00_CHUYEN_VIEC"
        self.csv = g / "00_QUY_TAC_CHUNG" / "NHAN_SU_PHONG_KTTC" / "NHAN_SU_KTTC.csv"
        self.cv.mkdir(parents=True)
        self.csv.parent.mkdir(parents=True)
        self.tam = g
        for p in (mock.patch.dict(os.environ, {"KURO_GIAO_VIEC_DIR": str(self.cv), "KURO_TEN": ""}),
                  mock.patch.object(giao_viec, "DA_BAO", g / "da-bao.json")):
            p.start()
            self.addCleanup(p.stop)

    def test_csv_excel_ansi_va_cham_phay(self):
        # Excel: bảng mã cp1258 (dấu thanh là ký tự tổ hợp) + dấu phân cách ';'
        dong = "PT1166;Nghia_Kieu;Kiều Linh Nghĩa;PHO_PHONG;LANH_DAO_PHONG;DANG_LAM\r\n"
        raw = (self.DAU.replace(",", ";").replace("\n", "\r\n") + dong).encode("cp1258")
        with self.assertRaises(UnicodeDecodeError):
            raw.decode("utf-8")
        self.csv.write_bytes(raw)
        ax = giao_viec.anh_xa_nhan_su("PT1166")
        self.assertEqual((ax["thu_muc_chuan"], ax["nhan_su"]["ho_ten"]), ("Nghia_Kieu", "Kiều Linh Nghĩa"))
        self.assertEqual(giao_viec.anh_xa_nhan_su("Kiều Linh Nghĩa")["thu_muc_chuan"], "Nghia_Kieu")

    def test_trung_ho_ten_bo_dau_thi_bao_trung(self):
        self.csv.write_text(self.DAU + "PT1,Hung_Nguyen,Nguyễn Văn Hùng,CV,N1,DANG_LAM\n"
                            "PT2,Hung_Nguyen_2,Nguyễn Văn Hưng,CV,N1,DANG_LAM\n", encoding="utf-8-sig")
        ax = giao_viec.anh_xa_nhan_su("Nguyễn Văn Hưng")
        self.assertEqual((ax["trang_thai"], len(ax["ung_vien"]), ax["thu_muc_chuan"]), ("trung", 2, ""))
        self.assertIn("mã nhân viên", ax["thong_bao"])
        self.assertEqual(giao_viec.anh_xa_nhan_su("PT2")["thu_muc_chuan"], "Hung_Nguyen_2")

    def test_nguoi_nhan_khai_ho_ten_van_la_toi(self):
        self.csv.write_text(self.DAU + "PT1166,Nghia_Kieu,Kiều Linh Nghĩa,PHO_PHONG,LANH_DAO_PHONG,DANG_LAM\n",
                            encoding="utf-8-sig")
        tep = self.tam / "bang-tinh.txt"
        tep.write_text("x", encoding="utf-8")
        os.environ["KURO_TEN"] = "Kiều Linh Nghĩa"
        self.assertEqual(giao_viec.dang_ky().name, "Nghia_Kieu")
        os.environ["KURO_TEN"] = "Phát"
        kq = giao_viec.gui("Soát bảng tính", "Nghĩa Kiều", [str(tep)])
        self.assertEqual(kq["nguoi_nhan"], "Nghia_Kieu")
        for ten in ("Kiều Linh Nghĩa", "PT1166"):   # chọn từ dropdown hoặc gõ mã nhân viên
            os.environ["KURO_TEN"] = ten
            self.assertEqual([x["id"] for x in giao_viec.xem()["gui_den_toi"]], [kq["id"]])
        os.environ["KURO_TEN"] = "Kiều Linh Nghĩa"
        self.assertEqual([(x["loai"], x["id"]) for x in giao_viec.quet()], [("moi", kq["id"])])
        self.assertEqual(giao_viec.cap_nhat(kq["id"], "duyet")["trang_thai"], "duyet")
        with self.assertRaises(giao_viec.LoiGiaoViec) as cm:
            giao_viec.gui("Tự gửi", "Nghĩa Kiều", [str(tep)])
        self.assertIn("chính mình", str(cm.exception))
        self.assertEqual(giao_viec.phan_tich_chuyen("Nghĩa Kiều soát giúp")["ly_do"], "tu_gui")


class HenGio(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        for p in (mock.patch.object(config, "REMINDERS_FILE", self.d / "reminders.json"),
                  mock.patch.object(config, "STATE", self.d),
                  mock.patch.object(scheduler, "khi_xong", None),
                  mock.patch.object(scheduler, "_luu_khong_ai", lambda *a: None)):
            p.start()
            self.addCleanup(p.stop)

    def test_muc_hong_khong_chan_viec_dung_sau_va_tep_co_bom(self):
        config.REMINDERS_FILE.write_text(json.dumps([
            {"id": "thieu-cron"}, {"cron": "* * * * *"}, {"id": "cron-sai", "cron": "99 * * * *"},
            {"id": "hop-le", "cron": "* * * * *", "kieu": "nhac"}]), encoding="utf-8-sig")
        chay, ngu_that = [], asyncio.sleep

        class Dung(Exception):
            pass

        async def gia_fire(r, notify):
            chay.append(r["id"])

        async def ngu(_):
            await ngu_that(0)   # nhường cho các task _fire chạy
            raise Dung

        with mock.patch.object(scheduler, "_fire", gia_fire), mock.patch.object(scheduler.asyncio, "sleep", ngu), \
                mock.patch.object(scheduler.dien_hoa, "tat_neu_ranh", lambda: False):
            # nuốt dòng print tiếng Việt: console test có thể là cp1252 (Kuro thật chạy với PYTHONUTF8=1)
            with self.assertRaises(Dung), contextlib.redirect_stdout(io.StringIO()):
                asyncio.run(scheduler.loop())
        self.assertIn("hop-le", chay)
        self.assertNotIn("cron-sai", chay)

    def test_soat_ho_so_ai_loi_giu_moc_va_mo_phien_moi(self):
        goc = Path(tempfile.mkdtemp())
        (goc / "moi.docx").write_text("x", encoding="utf-8")
        moc = self.d / "soat-ho-so.json"
        cu = json.dumps({"lan_truoc": time.time() - 3600})
        moc.write_text(cu, encoding="utf-8")
        viec = next(v for v in scheduler.MAC_DINH if v["id"] == "soat-ho-so")
        tra = ["Đang soát\n\n[Lỗi] hết hạn mức"]

        async def gia_chat(sid, text):
            return tra[0]

        with mock.patch.object(scheduler.engine, "chat", gia_chat), mock.patch.object(scheduler, "_phien_moi") as moi, \
                mock.patch.object(scheduler.engine, "active_workspace_dir", lambda: goc):
            asyncio.run(scheduler.run_job(viec))
            self.assertEqual(moc.read_text(encoding="utf-8"), cu)   # AI lỗi: mốc không nhảy
            moi.assert_called_once_with("nhac-soat-ho-so", viec["ten"])
            tra[0] = "Đã soát 1 tệp."
            asyncio.run(scheduler.run_job(viec))
            self.assertGreater(json.loads(moc.read_text(encoding="utf-8"))["lan_truoc"], time.time() - 60)
            moc.write_text(cu, encoding="utf-8")
            with mock.patch.object(config, "la_kho_mang", lambda p: True), \
                    mock.patch.object(scheduler, "tep_moi", side_effect=AssertionError("không được quét kho mạng")):
                self.assertIn("Bỏ qua", asyncio.run(scheduler.run_job(viec)))
            self.assertEqual(moc.read_text(encoding="utf-8"), cu)


class SoTay(unittest.TestCase):
    def test_ky_tu_loi_khong_lam_trang_ghi_chu_cu(self):
        g = Path(tempfile.mkdtemp()).resolve()
        with mock.patch.object(so_tay, "goc", lambda kho: g):
            kq = so_tay.ghi("nao", "a.md", "nội dung cũ\r\ndòng 2")
            with self.assertRaises(UnicodeEncodeError):
                so_tay.ghi("nao", "a.md", "mới \ud83d", kq["mtime"])
        self.assertEqual((g / "a.md").read_bytes(), "nội dung cũ\r\ndòng 2".encode("utf-8"))


class BiMat(unittest.TestCase):
    def test_ten_ho_so_dai_khong_bi_coi_la_bi_mat(self):
        for s in ("2026-12-10-nghiem-thu-coc-khoan-nhoi-tru-t12-goi-xl05",
                  "BIEN_BAN_NGHIEM_THU_COC_KHOAN_NHOI_TRU_T12_GOI_XL05",
                  "Bien_ban_nghiem_thu_coc_khoan_nhoi_tru_T12_goi_XL05"):
            self.assertIsNone(bo_nao.BI_MAT.search(f"nhớ là {s} đã ký"), s)
        for s in ("da39a3ee5e6b4b0d3255bfef95601890afd80709", "a" * 64,
                  "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEYab", "sk-" + "a1B2" * 5):
            self.assertIsNotNone(bo_nao.BI_MAT.search(f"khoá: {s}"), s)


class KyUc(unittest.TestCase):
    def test_doan_da_gui_khong_gui_lai_trong_cung_hoi_thoai(self):
        kq = [{"path": "memory/a.md", "ten": "A", "doan": "cọc ván Larssen IV", "lien_quan": []},
              {"path": "memory/b.md", "ten": "B", "doan": "trụ T3 sâu 12 m", "lien_quan": ["A"]}]
        song = []
        with mock.patch.object(bo_nao, "tra", lambda *a, **k: list(kq)),                 mock.patch.object(bo_nao, "ghi_song", lambda loai, paths, **k: song.append(paths)):
            da_gui = set()
            self.assertIn("Larssen IV", bo_nao.khoi_ky_uc("cọc ván", da_gui))
            self.assertEqual(bo_nao.khoi_ky_uc("cọc ván", da_gui), "")   # cùng hội thoại: không gửi lại
            kq.append({"path": "memory/c.md", "ten": "C", "doan": "đoạn mới ghi", "lien_quan": []})
            lan3 = bo_nao.khoi_ky_uc("cọc ván", da_gui)
            self.assertIn("đoạn mới ghi", lan3)
            self.assertNotIn("Larssen", lan3)
            self.assertIn("Larssen IV", bo_nao.khoi_ky_uc("cọc ván"))   # không truyền tập: gửi đủ như cũ
        # sóng não chỉ ghi đoạn thật sự gửi
        self.assertEqual(song, [["memory/a.md", "memory/b.md"], ["memory/c.md"], ["memory/a.md", "memory/b.md", "memory/c.md"]])


class TuHoc(unittest.TestCase):
    def test_goi_ai_mot_lan_khong_chay_luot_agent_du(self):
        goi, tra = [], [('{"ky_uc": []}', "")]

        async def gia(prompt, timeout=120, provider=None, model=None):
            goi.append((timeout, provider, model))
            return tra[0]

        with mock.patch.object(scheduler.engine, "mot_lan", gia),                 mock.patch.object(scheduler.engine, "_engine_turn", side_effect=AssertionError("không chạy lượt agent đủ")):
            with mock.patch.object(config, "PROVIDER", "claude"):
                self.assertEqual(asyncio.run(bo_nao._goi_ai_mac_dinh("p")), '{"ky_uc": []}')
            with mock.patch.object(config, "PROVIDER", "chatgpt"):
                tra[0] = ("dở dang", "Quá 300 giây không thấy trả lời.")
                self.assertEqual(asyncio.run(bo_nao._goi_ai_mac_dinh("p")), "")   # lỗi: rỗng để tu_hoc thử lại sau
        self.assertEqual(goi, [(300, "claude", "haiku"), (300, "chatgpt", None)])


class CapNhat(unittest.TestCase):
    """updater.main với git/pip giả: không chạm git thật, không tắt bật Kuro thật."""

    def _chay(self, ma_thoat):
        lenh, viec, tt = [], [], {}

        def gia_run(cmd):
            lenh.append(cmd)
            return mock.Mock(returncode=ma_thoat(cmd, lenh), stdout="")

        with mock.patch.object(updater, "run_cmd", gia_run), mock.patch.object(updater, "is_git_dirty", lambda: True),                 mock.patch.object(updater, "write_state", tt.update), mock.patch.object(updater, "log", lambda m: None),                 mock.patch.object(updater, "kill_process", lambda pid: viec.append("tat")),                 mock.patch.object(updater, "free_port", lambda p: viec.append("cong")),                 mock.patch.object(updater, "start_kuro_server", lambda p: viec.append("bat")),                 mock.patch.object(updater, "is_server_healthy", lambda p: True),                 mock.patch.object(updater.time, "sleep", lambda s: None),                 mock.patch.object(sys, "argv", ["updater.py", "--server-pid", "4242"]):
            updater.main()
        return lenh, viec, tt

    def test_pull_loi_huy_merge_roi_tra_lai_stash(self):
        lenh, viec, tt = self._chay(lambda cmd, lenh: 1 if cmd[:2] == ["git", "pull"] else 0)
        self.assertEqual(tt["result"], "error")
        self.assertLess(lenh.index(["git", "merge", "--abort"]), lenh.index(["git", "stash", "pop"]))   # hủy merge trước, pop sau
        self.assertIn(["git", "rebase", "--abort"], lenh)
        self.assertNotIn(["git", "reset", "--hard", "HEAD"], lenh)   # pop được thì không đụng cây làm việc
        self.assertEqual(viec, [])   # chưa tới bước tắt máy chủ: Kuro cũ vẫn chạy

    @staticmethod
    def _pip_loi(so_lan):
        def ma(cmd, lenh):
            la_pip = cmd[-1].endswith("requirements.txt")
            return 1 if la_pip and sum(c[-1].endswith("requirements.txt") for c in lenh) <= so_lan else 0
        return ma

    def test_pip_loi_tat_may_chu_thu_lai_mot_lan(self):
        lenh, viec, tt = self._chay(self._pip_loi(1))
        self.assertEqual(tt["result"], "success")
        self.assertEqual(viec, ["tat", "cong", "bat"])   # tắt đúng một lần, bật đúng một lần
        self.assertEqual(sum(c[-1].endswith("requirements.txt") for c in lenh), 2)

    def test_pip_loi_hai_lan_thi_bat_lai_may_chu(self):
        lenh, viec, tt = self._chay(self._pip_loi(2))
        self.assertEqual(tt["result"], "error")
        self.assertEqual(viec, ["tat", "cong", "bat"])   # không bỏ người dùng với Kuro đã tắt
        self.assertEqual(sum(c[-1].endswith("requirements.txt") for c in lenh), 2)   # chỉ thử lại MỘT lần


if __name__ == "__main__":
    unittest.main()
