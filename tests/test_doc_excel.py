"""Đọc Excel bằng Rust (specs/017, giai đoạn C): từng ô giống openpyxl, đúng số dòng và chữ cột, Rust hỏng thì vẫn đọc được."""
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

GOC = Path(__file__).resolve().parent.parent
# Đặt TRƯỚC khi nạp mã Kuro: chạy chung bộ test, tệp nào nạp config trước thì mọi test sau dùng state và não của tệp đó
for _k in ("KURO_STATE_DIR", "KURO_BRAINS_DIR"):
    os.environ[_k] = tempfile.mkdtemp()
sys.path.insert(0, str(GOC / "server"))
import doc_excel as D  # noqa: E402


@unittest.skipUnless(os.name == "nt", "kuro-vo.exe chỉ chạy trên Windows")
class DocExcel(unittest.TestCase):
    def setUp(self):
        tam = tempfile.TemporaryDirectory()
        self.addCleanup(tam.cleanup)
        self.tep = Path(tam.name) / "Khối lượng mố.xlsx"

    def ghi(self, he_1904=False):
        import openpyxl
        from openpyxl.utils.datetime import MAC_EPOCH
        wb = openpyxl.Workbook()
        if he_1904:
            wb.epoch = MAC_EPOCH
        a = wb.active
        a.title = "KL mố & trụ"
        a["C4"], a["D4"], a["E4"] = "Bê tông\nC30 <&>", 12.5, 7
        a["C6"], a["D6"], a["E6"], a["F6"] = dt.datetime(2026, 12, 31, 14, 30), dt.date(2026, 1, 2), dt.time(7, 45), dt.timedelta(hours=30)
        a["C7"], a["D7"], a["E7"], a["F7"] = True, "#N/A", 0, 1e18
        a["C8"], a["D8"] = dt.datetime(2026, 12, 2), 46358
        a["C8"].number_format = '"Hà Nội, ngày" dd "tháng" mm "năm" yyyy'     # calamine 0.30 trả ra số
        a["D8"].number_format = '#,##0 "md";[Red]-#,##0'                      # số thường có chữ m, d trong ngoặc
        a["AB9"] = " giữ khoảng trắng "
        a.merge_cells("C10:D11")
        a["C10"] = "gộp"
        a["A5000"].font = openpyxl.styles.Font(bold=True)       # ô chỉ có định dạng, không có dữ liệu
        wb.create_sheet("Trống")
        wb.save(self.tep)

    def test_tung_o_nhu_openpyxl(self):
        import openpyxl
        for he in (False, True):
            self.ghi(he)
            with mock.patch.object(D, "_python", side_effect=AssertionError("Rust phải đọc được")):
                ds, bang = D.ds_sheet(self.tep), D.doc(self.tep, "KL mố & trụ")
                self.assertEqual(D.doc(self.tep, "Trống"), [])
            self.assertEqual(ds, [{"ten": "KL mố & trụ", "vung": "C4:AB10", "so_o": 15}, {"ten": "Trống", "vung": "", "so_o": 0}])
            ws = openpyxl.load_workbook(self.tep, data_only=True)["KL mố & trụ"]
            self.assertEqual({f"{c}{i}": v for i, o in bang for c, v in o.items()},
                             {c.coordinate: c.value for d in ws.iter_rows() for c in d if c.value is not None})
            self.assertIs(type(dict(bang)[4]["E"]), int)
            with mock.patch.object(D, "_rust", return_value=None):
                self.assertEqual((D.ds_sheet(self.tep), D.doc(self.tep, "KL mố & trụ")), (ds, bang))

    def test_xuong_dong_va_sai_duoi_tep(self):
        """Hai ca gặp trong hồ sơ thật: ô xuống dòng kiểu Windows; tệp xlsx mang đuôi .xls."""
        import zipfile
        self.ghi()
        xls = self.tep.with_suffix(".xls")
        with zipfile.ZipFile(self.tep) as a, zipfile.ZipFile(xls, "w") as b:
            for n in a.namelist():
                b.writestr(n, a.read(n).replace("Bê tông\n".encode(), "Bê tông&#13;\n".encode()))
        self.assertEqual(D.doc(xls, "KL mố & trụ", "C4:C4"), [(4, {"C": "Bê tông\nC30 <&>"})])

    def test_vung(self):
        self.ghi()
        for r in (D._rust, lambda *a: None):
            with mock.patch.object(D, "_rust", r):
                self.assertEqual(D.doc(self.tep, "KL mố & trụ", "D4:E5"), [(4, {"D": 12.5, "E": 7})])
                self.assertEqual([i for i, _ in D.doc(self.tep, "KL mố & trụ", "C:C")], [4, 6, 7, 8, 10])

    def test_loi_van_ro_rang(self):
        self.ghi()
        with self.assertRaises(KeyError):
            D.doc(self.tep, "khong co")
        with self.assertRaises(FileNotFoundError):
            D.ds_sheet(self.tep.with_name("mat.xlsx"))

    def test_goi_trong_script_va_go_lenh(self):
        self.ghi()
        import calc
        ra = calc.run_python("import os, sys\nsys.path.insert(0, os.environ['KURO_ROOT'] + '/server')\nfrom doc_excel import doc\n"
                             f"print(doc(r'{self.tep}', 'KL mố & trụ', 'D4:D4'))", ws=self.tep.parent)
        self.assertIn("[(4, {'D': 12.5})]", ra)
        r = subprocess.run([sys.executable, str(GOC / "server/doc_excel.py"), str(self.tep), "KL mố & trụ", "C6:C6"], capture_output=True)
        self.assertEqual(json.loads(r.stdout), [6, {"C": "2026-12-31 14:30:00"}])


if __name__ == "__main__":
    unittest.main()
