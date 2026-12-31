"""Cập nhật khi máy có sửa cục bộ: tệp xung đột lấy bản mới, tệp khác giữ sửa cục bộ (sự cố 1.10.07, 21/12/2026)."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

for _k in ("KURO_STATE_DIR", "KURO_BRAINS_DIR"):   # không đụng dữ liệu thật
    os.environ[_k] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))
import updater  # noqa: E402


def git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, encoding="utf-8", check=True).stdout


class TraStashXungDot(unittest.TestCase):
    def test_chi_tep_xung_dot_lay_ban_moi(self):
        tmp = Path(tempfile.mkdtemp())
        goc, may, nguoi_khac = tmp / "goc.git", tmp / "may", tmp / "khac"
        git(tmp, "init", "-q", "--bare", "-b", "main", str(goc))
        for d in (may, nguoi_khac):
            git(tmp, "clone", "-q", str(goc), str(d))
            git(d, "config", "user.email", "t@t"); git(d, "config", "user.name", "t")
        (nguoi_khac / "VERSION").write_text("1"); (nguoi_khac / "a.py").write_text("x = 1\n")
        git(nguoi_khac, "add", "."); git(nguoi_khac, "commit", "-qm", "1"); git(nguoi_khac, "push", "-q", "origin", "HEAD:main")
        git(may, "pull", "-q", "origin", "main")
        (nguoi_khac / "VERSION").write_text("2")
        git(nguoi_khac, "commit", "-qam", "2"); git(nguoi_khac, "push", "-q", "origin", "HEAD:main")
        (may / "VERSION").write_text("1-cuc-bo"); (may / "a.py").write_text("x = 99\n")   # sửa cục bộ chưa commit

        with mock.patch.multiple(updater, ROOT=may, STATE_DIR=tmp / "state", LOG_FILE=tmp / "state" / "u.log",
                                 STATE_FILE=tmp / "state" / "s.json", VERSION_FILE=may / "VERSION",
                                 start_kuro_server=lambda p: None, free_port=lambda p: None,
                                 is_server_healthy=lambda p: True), \
                mock.patch.object(updater.time, "sleep", lambda s: None), \
                mock.patch.object(sys, "argv", ["updater.py"]):
            updater.main()

        self.assertEqual((may / "VERSION").read_text(), "2")              # tệp xung đột: bản mới
        self.assertEqual((may / "a.py").read_text(), "x = 99\n")         # tệp khác: giữ sửa cục bộ
        self.assertEqual(git(may, "diff", "--name-only", "--diff-filter=U"), "")
        self.assertIn("kuro-auto-update", git(may, "stash", "list"))      # bản đầy đủ còn trong stash
        self.assertIn("a.py", git(may, "status", "--porcelain"))          # chưa staged, vẫn là sửa cục bộ


if __name__ == "__main__":
    unittest.main()
