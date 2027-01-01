"""Vỏ Rust tự cập nhật và sửa Kuro khi máy chủ Python không lên (vo/src/sua.rs, specs/021 giai đoạn 3).
Thử trên kho Git giả: `kuro-vo.exe sua <thư mục>` phải kéo được bản mới và không làm mất tệp người dùng đã sửa.
Chạy: .venv\\Scripts\\python -m unittest discover -s tests -p test_vo_sua.py"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VO = ROOT / "vo" / "kuro-vo.exe"


@unittest.skipUnless(VO.is_file() and shutil.which("git"), "chưa có vo/kuro-vo.exe hoặc git")
class VoSua(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.nguon, self.may = self.tmp / "nguon", self.tmp / "may"      # nguon: "GitHub"; may: Kuro trên máy người dùng
        self.nguon.mkdir()
        self.git(self.nguon, "init", "-q", "-b", "main")
        self.ghi(self.nguon, "VERSION", "1.0.0")
        self.ghi(self.nguon, "a.py", "dòng 1\ndòng 2\ndòng 3\n")
        self.ghi(self.nguon, "b.py", "b\n")
        self.ghi(self.nguon, ".gitignore", "state/\n")
        self.nop(self.nguon, "bản 1.0.0")
        self.git(self.tmp, "clone", "-q", str(self.nguon), str(self.may))
        self.git(self.may, "config", "core.autocrlf", "false")      # máy bật autocrlf thì tệp kéo về đổi xuống dòng, so chữ sẽ lệch
        self.ghi(self.nguon, "VERSION", "1.0.1")
        self.ghi(self.nguon, "a.py", "dòng 1 MỚI\ndòng 2\ndòng 3\n")
        self.nop(self.nguon, "bản 1.0.1")

    def git(self, o, *ts):
        r = subprocess.run(["git", "-c", "user.name=thu", "-c", "user.email=thu@example.invalid", "-c", "core.autocrlf=false", *ts],
                           cwd=o, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def ghi(self, o, ten, chu):
        (o / ten).write_text(chu, encoding="utf-8", newline="\n")

    def nop(self, o, loi):
        self.git(o, "add", "-A")
        self.git(o, "commit", "-q", "-m", loi)

    def doc(self, ten):
        return (self.may / ten).read_text(encoding="utf-8")

    def sua(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("KURO_")}
        r = subprocess.run([str(VO), "sua", str(self.may)], capture_output=True, env=env, timeout=120)
        return r.returncode, r.stdout.decode("utf-8", "replace")

    def test_keo_ban_moi(self):
        ma, ra = self.sua()
        self.assertEqual(ma, 0, ra)
        self.assertEqual(self.doc("VERSION"), "1.0.1")
        self.assertIn("Đã kéo bản mới", ra)
        nk = self.doc("state/update.log")
        self.assertIn("$ git pull --ff-only origin main", nk)
        self.assertEqual(self.git(self.may, "status", "--porcelain"), "")       # state/ nằm trong .gitignore, cây sạch

    def test_giu_tep_nguoi_dung_da_sua(self):
        self.ghi(self.may, "b.py", "b của tôi\n")                               # không đụng bản mới
        self.ghi(self.may, "ghi-chu.txt", "tệp chưa theo dõi")
        ma, ra = self.sua()
        self.assertEqual(ma, 0, ra)
        self.assertEqual(self.doc("VERSION"), "1.0.1")
        self.assertEqual(self.doc("b.py"), "b của tôi\n")
        self.assertEqual(self.doc("ghi-chu.txt"), "tệp chưa theo dõi")
        self.assertEqual(self.git(self.may, "stash", "list"), "")               # đã trả lại hết

    def test_xung_dot_thi_dung_ban_moi_va_con_ban_sao_luu(self):
        self.ghi(self.may, "a.py", "dòng 1 CỦA TÔI\ndòng 2\ndòng 3\n")           # cùng dòng với bản mới
        self.ghi(self.may, "b.py", "b của tôi\n")
        ma, ra = self.sua()
        self.assertEqual(ma, 0, ra)
        self.assertEqual(self.doc("a.py"), "dòng 1 MỚI\ndòng 2\ndòng 3\n")       # không còn dấu <<<<<<< làm Kuro không lên
        self.assertEqual(self.doc("b.py"), "b của tôi\n")                       # tệp không xung đột vẫn giữ
        self.assertIn("kuro-auto-update", self.git(self.may, "stash", "list"))  # bản của người dùng còn đó
        self.assertIn("CỦA TÔI", self.git(self.may, "stash", "show", "-p"))

    def test_mat_mang_thi_khong_hong_gi(self):
        self.ghi(self.may, "b.py", "b của tôi\n")
        self.git(self.may, "remote", "set-url", "origin", str(self.tmp / "khong-co"))
        ma, ra = self.sua()
        self.assertEqual(ma, 0, ra)                                             # vẫn cho bật lại Kuro
        self.assertIn("Chưa kéo được bản mới", ra)
        self.assertEqual(self.doc("VERSION"), "1.0.0")
        self.assertEqual(self.doc("b.py"), "b của tôi\n")
        self.assertEqual(self.git(self.may, "stash", "list"), "")

    def test_thieu_moi_truong_python_va_dang_tu_cap_nhat(self):
        self.ghi(self.nguon, "requirements.txt", "fastapi\n")
        self.nop(self.nguon, "thêm thư viện")
        ma, ra = self.sua()
        self.assertEqual(ma, 1, ra)
        self.assertIn("setup.bat", ra)
        self.assertTrue((self.may / "requirements.txt").is_file())             # mã mới vẫn đã về
        # bộ tự cập nhật của Kuro đang làm dở: không chen vào
        self.ghi(self.may / "state", "update_state.json", '{"phase": "pulling"}')
        truoc = self.git(self.may, "rev-parse", "HEAD")
        self.ghi(self.nguon, "VERSION", "1.0.2")
        self.nop(self.nguon, "bản 1.0.2")
        ma, ra = self.sua()
        self.assertEqual(ma, 1, ra)
        self.assertIn("đang tự cập nhật", ra)
        self.assertEqual(self.git(self.may, "rev-parse", "HEAD"), truoc)


if __name__ == "__main__":
    unittest.main()
