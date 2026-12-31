"""Bộ tính Rust tinh_nhanh (specs/018): số ra phải khớp Python, hỏng thì chỉ sang tinh_python; MCP plugin chạy thẳng phần mềm."""
import json
import math
import os
import random
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

GOC = Path(__file__).resolve().parent.parent
for _k in ("KURO_STATE_DIR", "KURO_BRAINS_DIR"):      # trước khi nạp mã Kuro, như tests/test_vo.py
    os.environ[_k] = tempfile.mkdtemp()
sys.path.insert(0, str(GOC / "server"))
import calc  # noqa: E402
import goi  # noqa: E402

HAM = {k: getattr(math, k) for k in ("sqrt", "exp", "sin", "cos", "atan", "atan2", "hypot", "radians", "degrees", "floor", "ceil", "log10", "pi")}
HAM |= {"abs": abs, "min": min, "max": max, "round": round}


def bieu_thuc(r: random.Random, sau: int) -> str:
    if sau == 0 or r.random() < 0.15:
        so = r.choice([str(r.randint(0, 50)), f"{r.uniform(0, 100):.3f}", f"{r.uniform(1, 9):.2f}e{r.randint(-3, 6)}", "a", "b", "pi"])
        return f"§{so}§"      # đánh dấu số đầu vào để thử nhích nhẹ
    x, y = bieu_thuc(r, sau - 1), bieu_thuc(r, sau - 1)
    return r.choice([f"{x} {r.choice(['+', '-', '*', '/', '//', '%'])} {y}"] * 6 + [f"({x} {r.choice('+-*/')} {y})"] * 3 + [
        f"-{x}", f"({x})**{r.choice(['2', '3', '-1', '0.5'])}", f"-({x})**2", f"{r.choice(['sqrt', 'abs', 'sin', 'atan', 'floor', 'ceil', 'log10', 'radians'])}({x})",
        f"{r.choice(['min', 'max', 'atan2', 'hypot'])}({x}, {y})", f"round({x}, {r.randint(0, 4)})", f"({x} if {x} < {y} else {y})"])


@unittest.skipUnless(os.name == "nt" and (GOC / "vo" / "kuro-vo.exe").is_file(), "cần vo/kuro-vo.exe")
class TinhNhanh(unittest.TestCase):
    def setUp(self):
        tam = tempfile.TemporaryDirectory()
        self.addCleanup(tam.cleanup)
        self.ws = Path(tam.name)

    def phieu(self, kq: str) -> str:
        return Path(re.search(r"lưu tại (.+)", kq)[1]).read_text(encoding="utf-8")

    def test_khop_python(self):
        """3000 biểu thức ngẫu nhiên, Python tính lại từng cái."""
        r, bien, dong, dung = random.Random(18), {"a": 2.75, "b": -13.0}, ["a = 2.75", "b = -13"], []
        while len(dung) < 3000:
            goc = bieu_thuc(r, 3)
            bt = goc.replace("§", "")
            try:
                v, *gan = [eval(re.sub("§(.+?)§", rf"(\1*{k!r})", goc), {"__builtins__": {}}, HAM | bien) for k in (1, 1 + 1e-13, 1 - 1e-13)]
            except (ArithmeticError, ValueError, TypeError):
                continue
            if any(isinstance(x, complex) or not math.isfinite(x) for x in (v, *gan)):
                continue
            # // % floor ceil round nhảy bậc: ở đúng mép, sai số máy 1e-16 đổi hẳn kết quả (6 // 0.1: Python 59, Rust 60), không so được
            if any(abs(x - v) > 1e-10 * abs(v) for x in gan):
                continue
            dung.append((bt, float(v)))
            dong.append(f"v{len(dung)} = {bt}")
        kq = calc.run_nhanh("\n".join(dong), "", self.ws)
        self.assertTrue(kq.startswith("[OK]"), kq[:300])
        ra = dict(re.findall(r"^(v\d+) = (\S+)$", kq, re.M))
        for i, (bt, v) in enumerate(dung, 1):
            if f"v{i}" in ra:      # dòng chỉ có số liệu không in lại
                self.assertLessEqual(abs(float(ra[f"v{i}"]) - v), 2e-11 * abs(v) + 1e-15, f"{bt}: Rust {ra[f'v{i}']}, Python {v!r}")
        self.assertGreater(len(ra), 2500)

    def test_phieu_tinh_doc_lai_duoc(self):
        kq = calc.run_nhanh("q = 12  # kN/m, bản vẽ KC-05\r\n\r\n# Nội lực\r\nM = q*8**2/8  # kNm\r\nM <= 120", "Mô men dầm", self.ws)
        self.assertEqual(kq.splitlines()[1:], ["M = 96", "M <= 120 = ĐÚNG"])
        self.assertEqual(self.phieu(kq), "# Mô men dầm\nq = 12  # kN/m, bản vẽ KC-05\n\n# Nội lực\nM = q*8**2/8  # kNm    => 96\nM <= 120    => ĐÚNG\n")
        self.assertIn(str(self.ws / "tinh-toan"), kq)

    def test_loi_noi_ro_dong_va_khong_luu(self):
        kq = calc.run_nhanh("loi = 5\nx = loi*2\ny = x/0", "", self.ws)
        self.assertEqual(kq, "[LỖI] dòng 3: chia cho 0\nx = 10")
        self.assertIn("Chưa có phép tính", calc.run_nhanh("# trống", "", self.ws))
        self.assertFalse((self.ws / "tinh-toan").exists())

    def test_may_khong_chay_duoc_thi_chi_sang_python(self):
        with mock.patch.object(calc.chon_vo, "ban_sao", side_effect=PermissionError("bị chặn")):
            self.assertIn("Dùng tinh_python", calc.run_nhanh("1+1", "", self.ws))


class McpChayThang(unittest.TestCase):
    def setUp(self):
        goi._LENH_THAT.clear()
        tam = tempfile.TemporaryDirectory()
        self.addCleanup(tam.cleanup)
        self.d = Path(tam.name)
        self.exe = self.d / "gia-cli.exe"
        self.exe.write_bytes(b"x")

    def khai(self, ma: str) -> dict:
        (self.d / "mcp_chay.py").write_text(ma, encoding="utf-8")
        return {"command": sys.executable, "args": ["-X", "utf8", str(self.d / "mcp_chay.py")], "env": {"A": "1"}}

    def test_bo_lop_python(self):
        chung = str(GOC / "goi" / "_chung")
        c = self.khai(f"import sys; sys.path.insert(0, {chung!r})\nimport cai_phan_mem as cp\ncp.find_file = lambda *a: {str(self.exe)!r}\n"
                      "cp.mcp_chay({'id': 'x', 'ten': 'X'}, 'gia-cli.exe', ['mcp'])")
        self.assertEqual(goi.lenh_mcp_that(c), {"command": str(self.exe), "args": ["mcp"], "env": {"A": "1"}})
        with mock.patch.object(goi.subprocess, "run", side_effect=AssertionError("phải nhớ, không hỏi lại")):
            goi.lenh_mcp_that(c)
        self.exe.unlink()                                   # gỡ phần mềm giữa chừng: quay về script để nó báo cách cài
        self.assertEqual(goi.lenh_mcp_that(c), c)

    def test_giu_nguyen_khi_khong_chac(self):
        for ma in ("print('việc riêng')", "# cp.mcp_chay(\nraise SystemExit(2)", "# cp.mcp_chay(\nprint('không phải JSON')"):
            c = self.khai(ma)
            self.assertEqual(goi.lenh_mcp_that(c), c, ma)
        revit = {"command": "revit-mcp.exe", "args": []}
        self.assertIs(goi.lenh_mcp_that(revit), revit)


if __name__ == "__main__":
    unittest.main()
