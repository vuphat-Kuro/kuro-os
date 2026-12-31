"""Chọn vỏ cửa sổ (specs/016-vo-rust): vỏ Rust hỏng kiểu gì thì Kuro vẫn mở được bằng vỏ Python."""
import importlib.util
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

GOC = Path(__file__).resolve().parent.parent
# Đặt TRƯỚC khi nạp mã Kuro: chạy chung bộ test, tệp nào nạp config trước thì mọi test sau dùng state và não của tệp đó
for _k in ("KURO_STATE_DIR", "KURO_BRAINS_DIR"):
    os.environ[_k] = tempfile.mkdtemp()
sys.path.insert(0, str(GOC / "server"))
import chon_vo  # noqa: E402


class ChonVo(unittest.TestCase):
    def setUp(self):
        tam = tempfile.TemporaryDirectory()
        self.addCleanup(tam.cleanup)
        self.goc = Path(tam.name)
        (self.goc / "vo").mkdir()
        self.tep = self.goc / "vo" / "kuro-vo.exe"
        self.tep.write_bytes(b"ban 1")
        self.chay = mock.patch.object(chon_vo, "_chay", return_value="").start()
        mock.patch.object(chon_vo, "_nha_cong").start()
        mock.patch.dict(os.environ, {"KURO_VO": "rust"}).start()
        self.addCleanup(mock.patch.stopall)

    def ban_sao(self):
        return sorted(p.read_bytes() for p in (self.goc / "state" / "vo").glob("*.exe"))

    def test_mac_dinh_la_rust_dat_python_thi_theo(self):
        for gia_tri in ("python", "khac"):
            with mock.patch.dict(os.environ, {"KURO_VO": gia_tri}):
                self.assertFalse(chon_vo.mo_rust(self.goc), gia_tri)
        self.chay.assert_not_called()
        with mock.patch.dict(os.environ, {"KURO_VO": ""}):
            self.assertTrue(chon_vo.mo_rust(self.goc))

    def test_doc_tu_tep_env(self):
        (self.goc / ".env").write_text('# KURO_VO=rust\nKURO_VO = "Python"\n', encoding="utf-8")
        with mock.patch.dict(os.environ, {"KURO_VO": ""}):
            self.assertFalse(chon_vo.mo_rust(self.goc))

    def test_thieu_tep_rust(self):
        self.tep.unlink()
        self.assertFalse(chon_vo.mo_rust(self.goc))
        self.chay.assert_not_called()

    def test_chay_ban_sao_va_don_ban_cu(self):
        self.assertTrue(chon_vo.mo_rust(self.goc))
        self.assertNotEqual(self.chay.call_args[0][0], self.tep)
        self.tep.write_bytes(b"ban 2")
        self.assertTrue(chon_vo.mo_rust(self.goc))
        self.assertEqual(self.ban_sao(), [b"ban 2"])

    def test_hong_mot_lan_thi_thoi_toi_khi_co_ban_moi(self):
        self.chay.return_value = "vỏ chết sớm"
        self.assertFalse(chon_vo.mo_rust(self.goc))
        self.assertIn("vỏ chết sớm", (self.goc / "state" / "vo-rust.log").read_text(encoding="utf-8"))
        self.assertFalse(chon_vo.mo_rust(self.goc))
        self.assertEqual(self.chay.call_count, 1)
        self.chay.return_value = ""
        self.tep.write_bytes(b"ban 2")
        self.assertTrue(chon_vo.mo_rust(self.goc))

    def test_loi_la_van_ve_python(self):
        self.chay.side_effect = PermissionError("diệt virus chặn")
        self.assertFalse(chon_vo.mo_rust(self.goc))
        self.chay.side_effect = None      # bị chặn tức thì thì không mất 8 giây chờ, nên lần sau vẫn thử lại
        self.assertTrue(chon_vo.mo_rust(self.goc))


class ChoVoBao(unittest.TestCase):
    """_chay với tiến trình thật: thay vỏ Rust bằng một đoạn Python."""

    def chay(self, ma: str, han: float = 8.0) -> str:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:   # vỏ còn đang thoát thì vẫn giữ tệp nhật ký
            nhat_ky = Path(tam) / "vo.log"
            kq = chon_vo._chay([sys.executable, "-c", ma], GOC, nhat_ky, han)
            self.nhat_ky = nhat_ky.read_text(encoding="utf-8", errors="replace")
        return kq

    def test_bao_da_hien(self):
        self.assertEqual(self.chay("print('HIEN', flush=True)"), "")

    def test_kuro_dang_mo_san_thi_thoat_0(self):
        self.assertEqual(self.chay("pass"), "")

    def test_chet_som(self):
        self.assertIn("3", self.chay("import sys; print('ly do', file=sys.stderr); sys.exit(3)"))
        self.assertIn("ly do", self.nhat_ky)

    def test_treo_thi_bi_tat(self):
        dau = time.time()
        self.assertTrue(self.chay("import time; time.sleep(60)", han=1.0))
        self.assertLess(time.time() - dau, 6)


class TepChay(unittest.TestCase):
    def test_ma_nguon_khop_tep_chay(self):
        spec = importlib.util.spec_from_file_location("dung_vo", GOC / "vo" / "dung.py")
        dung = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(dung)
        self.assertIn(dung.ma_nguon().encode(), (GOC / "vo" / "kuro-vo.exe").read_bytes(),
                      "Mã trong vo/ đã đổi mà chưa dựng lại: chạy python vo/dung.py")


if __name__ == "__main__":
    unittest.main()
