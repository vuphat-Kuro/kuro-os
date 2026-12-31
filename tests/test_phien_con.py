"""Phiên con (specs/015): bộ tách khối gợi ý <de_xuat_phien>. Không gọi AI.
Chạy: .venv\\Scripts\\python -m unittest discover -s tests -p test_phien_con.py"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

for _k in ("KURO_STATE_DIR", "KURO_BRAINS_DIR"):   # không đụng dữ liệu thật
    os.environ[_k] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))

import phien_con  # noqa: E402


def khoi(td: str, nd: str) -> str:
    return f'<de_xuat_phien tieu_de="{td}">{nd}</de_xuat_phien>'


class Tach(unittest.TestCase):
    def test_khong_co_khoi(self):
        self.assertEqual(phien_con.tach("Dầm T33 dài 33 m."), ("Dầm T33 dài 33 m.", []))
        self.assertEqual(phien_con.tach(""), ("", []))

    def test_mot_khoi_cuoi_cau(self):
        sach, ds = phien_con.tach("Em bóc xong trụ T1.\n\n" + khoi("Bóc thép trụ T2", "Bóc thép trụ T2 theo bản vẽ KC-05,\nxuất Excel."))
        self.assertEqual(sach, "Em bóc xong trụ T1.")
        self.assertEqual(ds, [{"tieu_de": "Bóc thép trụ T2", "noi_dung": "Bóc thép trụ T2 theo bản vẽ KC-05,\nxuất Excel."}])

    def test_bon_khoi_chi_lay_ba(self):
        sach, ds = phien_con.tach("Xong.\n" + "\n".join(khoi(f"Việc {i}", f"nội dung {i}") for i in range(1, 5)))
        self.assertEqual([x["tieu_de"] for x in ds], ["Việc 1", "Việc 2", "Việc 3"])
        self.assertEqual(sach, "Xong.")          # khối thứ tư cũng không lọt ra câu trả lời

    def test_khoi_hong_giu_nguyen_chu(self):
        for hong in ('Xong. <de_xuat_phien tieu_de="A">chưa đóng',
                     "Xong. <de_xuat_phien>thiếu tên</de_xuat_phien>",
                     "Thẻ <de_xuat_phien> dùng để gợi ý."):
            self.assertEqual(phien_con.tach(hong), (hong, []))

    def test_khoi_giua_cau(self):
        sach, ds = phien_con.tach("Phần đầu.\n\n" + khoi("Lập tiến độ", "Lập tiến độ tháng 1") + "\n\nPhần cuối.")
        self.assertEqual(sach, "Phần đầu.\n\nPhần cuối.")
        self.assertEqual(len(ds), 1)

    def test_tieu_de_co_dau_nhay(self):
        _, ds = phien_con.tach('<de_xuat_phien tieu_de="Bóc "thép" trụ   T1">nd</de_xuat_phien>')
        self.assertEqual(ds[0]["tieu_de"], 'Bóc "thép" trụ T1')
        _, ds = phien_con.tach("<de_xuat_phien tieu_de='Nháy đơn' >nd</de_xuat_phien>")
        self.assertEqual(ds[0]["tieu_de"], "Nháy đơn")

    def test_khoi_rong_bi_bo(self):
        self.assertEqual(phien_con.tach('Xong.<de_xuat_phien tieu_de="A">  </de_xuat_phien>'), ("Xong.", []))

    def test_chi_co_khoi(self):
        self.assertEqual(phien_con.tach(khoi("A", "làm A")), ("", [{"tieu_de": "A", "noi_dung": "làm A"}]))

    def test_cong_tac(self):
        with mock.patch.dict(os.environ, {"KURO_PHIEN_CON": "0"}):
            self.assertEqual(phien_con.loi_dan(), "")
        with mock.patch.dict(os.environ, {"KURO_PHIEN_CON": "1"}):
            self.assertIn("<de_xuat_phien", phien_con.loi_dan())
        self.assertLess(len(phien_con.LOI_DAN), 700)   # lời dặn đi vào MỌI lượt: giữ ngắn


class NoiRo(unittest.TestCase):
    def test_noi_ro_moi_tu_mo(self):
        for cau in ("tách việc này ra phiên riêng", "Tách ra phiên khác làm giúp anh", "hai việc này chạy song song nhé",
                    "mở phiên con làm biện pháp", "TÁCH 2 PHIÊN", "ta\u0301ch ra phie\u0302n rie\u0302ng"):   # câu cuối: dấu tổ hợp
            self.assertTrue(phien_con.noi_ro(cau), cau)
        for cau in ("bóc khối lượng mố M1", "phiên họp sáng nay bàn gì", "tách thép chủ và thép đai", "tách cọc. Còn phiên họp?", ""):
            self.assertFalse(phien_con.noi_ro(cau), cau)


if __name__ == "__main__":
    unittest.main()
