# -*- coding: utf-8 -*-
"""Kiểm thử module server/office_an.py và các script xuất PDF chạy ngầm qua desktop ẩn."""
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _k in ("KURO_STATE_DIR", "KURO_BRAINS_DIR"):   # không đụng dữ liệu thật
    os.environ[_k] = tempfile.mkdtemp()
sys.path.insert(0, str(ROOT / "server"))

import office_an  # noqa: E402


def _pid_con_song(pid: int) -> bool:
    if sys.platform != "win32" or not pid:
        return False
    import win32api
    import win32con
    import win32event

    try:
        h = win32api.OpenProcess(win32con.SYNCHRONIZE, False, pid)
    except Exception:
        return False
    try:
        return win32event.WaitForSingleObject(h, 0) != 0
    finally:
        win32api.CloseHandle(h)


class TestOfficeAnUnit(unittest.TestCase):
    def test_tao_min_xlsx_va_docx(self):
        with tempfile.TemporaryDirectory() as d:
            p_xl = Path(d) / "boot.xlsx"
            p_wd = Path(d) / "boot.docx"
            office_an._tao_min_xlsx(p_xl)
            office_an._tao_min_docx(p_wd)
            self.assertTrue(p_xl.is_file())
            self.assertTrue(p_wd.is_file())
            with zipfile.ZipFile(p_xl) as zx:
                self.assertIn("xl/workbook.xml", zx.namelist())
                self.assertIn("xl/worksheets/sheet1.xml", zx.namelist())
            with zipfile.ZipFile(p_wd) as zw:
                self.assertIn("word/document.xml", zw.namelist())

    def test_tim_soffice(self):
        if sys.platform != "win32":
            self.skipTest("Chỉ kiểm tra đường dẫn Windows")
        lo = office_an.tim_soffice()
        if Path(r"C:\Program Files\LibreOffice\program\soffice.exe").is_file():
            self.assertIsNotNone(lo)
            self.assertTrue(Path(lo).is_file())


@unittest.skipUnless(sys.platform == "win32", "Office COM chỉ chạy trên Windows")
class TestOfficeAnIntegration(unittest.TestCase):
    def test_excel_an_va_thoat_sach(self):
        if not office_an._tim_office_exe("Excel.Application"):
            self.skipTest("Máy chưa cài Microsoft Excel")
        import openpyxl

        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            xlsx = tmp / "sample.xlsx"
            pdf = tmp / "sample.pdf"
            wb0 = openpyxl.Workbook()
            ws0 = wb0.active
            ws0.title = "DNVT-01"
            ws0["A1"] = "Kiem tra Excel an"
            ws0["A2"] = "=6*7"
            wb0.save(xlsx)

            pid_used = 0
            with office_an.excel_an() as xl:
                import win32process

                try:
                    _, pid_used = win32process.GetWindowThreadProcessId(xl.Hwnd)
                except Exception:
                    pid_used = 0
                wb = xl.Workbooks.Open(str(xlsx), UpdateLinks=0, ReadOnly=True)
                try:
                    xl.CalculateFull()
                    self.assertEqual(wb.Worksheets("DNVT-01").Range("A2").Value, 42.0)
                    wb.ExportAsFixedFormat(0, str(pdf), 0, True, False)
                finally:
                    wb.Close(False)

            self.assertTrue(pdf.is_file())
            data = pdf.read_bytes()
            self.assertTrue(data.startswith(b"%PDF-"))
            self.assertGreater(len(data), 1000)
            if pid_used:
                self.assertFalse(_pid_con_song(pid_used), f"EXCEL.EXE pid={pid_used} vẫn chưa thoát")

    def test_word_an_va_thoat_sach(self):
        if not office_an._tim_office_exe("Word.Application"):
            self.skipTest("Máy chưa cài Microsoft Word")
        from docx import Document

        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            docx = tmp / "sample.docx"
            pdf = tmp / "sample.pdf"
            doc0 = Document()
            doc0.add_paragraph("Kiểm tra xuất PDF chạy ngầm tiếng Việt có dấu")
            doc0.save(docx)

            with office_an.word_an() as wd:
                doc = wd.Documents.Open(str(docx), ReadOnly=True)
                try:
                    doc.ExportAsFixedFormat(str(pdf), 17)
                finally:
                    doc.Close(False)

            self.assertTrue(pdf.is_file())
            data = pdf.read_bytes()
            self.assertTrue(data.startswith(b"%PDF-"))
            self.assertGreater(len(data), 1000)

    def test_xuat_pdf_api_va_cli(self):
        if not (office_an._tim_office_exe("Excel.Application") and office_an._tim_office_exe("Word.Application")):
            self.skipTest("Cần đủ MS Excel và MS Word")
        import openpyxl
        from docx import Document

        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            xlsx = tmp / "bao_cao.xlsx"
            wb0 = openpyxl.Workbook()
            wb0.active.title = "Bang1"
            wb0.active["A1"] = "Sheet mot"
            ws2 = wb0.create_sheet("Bang2")
            ws2["A1"] = "Sheet hai"
            wb0.save(xlsx)

            out_xl = tmp / "chi_sheet2.pdf"
            res_xl = office_an.xuat_pdf(xlsx, out=out_xl, sheet="Bang2")
            self.assertEqual(res_xl, [out_xl.resolve()])
            self.assertTrue(out_xl.read_bytes().startswith(b"%PDF-"))

            w1 = tmp / "van_ban_1.docx"
            w2 = tmp / "van_ban_2.docx"
            for idx, p in enumerate((w1, w2), 1):
                doc = Document()
                doc.add_paragraph(f"Văn bản thử số {idx}")
                doc.save(p)

            out_dir = tmp / "pdf_batch"
            res_wd = office_an.xuat_pdf([w1, w2], out=out_dir)
            self.assertEqual(len(res_wd), 2)
            for p in res_wd:
                self.assertTrue(p.is_file())
                self.assertTrue(p.read_bytes().startswith(b"%PDF-"))

            # Kiểm tra CLI
            cli_out = tmp / "cli_vb1.pdf"
            proc = subprocess.run(
                [sys.executable, str(ROOT / "server" / "office_an.py"), str(w1), "--out", str(cli_out)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(cli_out.is_file())
            self.assertTrue(cli_out.read_bytes().startswith(b"%PDF-"))

    def test_scripts_skills_dung_office_an(self):
        if not (office_an._tim_office_exe("Excel.Application") and office_an._tim_office_exe("Word.Application")):
            self.skipTest("Cần đủ MS Excel và MS Word")
        import importlib.util
        import openpyxl
        from docx import Document

        def _load(name, path):
            spec = importlib.util.spec_from_file_location(name, str(path))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod

        vb = _load("van_ban_engine_test", ROOT / "skills" / "soan-thao-cong-van" / "scripts" / "van_ban_engine.py")
        dnvt = _load("xuat_phieu_dnvt_test", ROOT / "skills" / "duyet-vat-tu-thi-cong" / "scripts" / "xuat_phieu_dnvt.py")

        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            docx = tmp / "cong_van.docx"
            pdf_wd = tmp / "cong_van.pdf"
            doc = Document()
            doc.add_paragraph("Công văn thử nghiệm chạy ngầm")
            doc.save(docx)
            out_p = vb.export_pdf(str(docx), str(pdf_wd))
            self.assertEqual(Path(out_p).resolve(), pdf_wd.resolve())
            self.assertTrue(pdf_wd.read_bytes().startswith(b"%PDF-"))

            xlsx = tmp / "phieu_dnvt.xlsx"
            pdf_xl = tmp / "phieu_dnvt.pdf"
            wb0 = openpyxl.Workbook()
            ws0 = wb0.active
            ws0.title = "DNVT-01"
            ws0["B1"] = "PHIEU DUYET VAT TU"
            wb0.save(xlsx)
            dnvt.export_sheet_to_pdf_com(str(xlsx), "DNVT-01", str(pdf_xl))
            self.assertTrue(pdf_xl.read_bytes().startswith(b"%PDF-"))


if __name__ == "__main__":
    unittest.main()
