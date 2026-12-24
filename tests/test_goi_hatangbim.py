"""Gói hatangbim: cài từ tệp zip có kiểm SHA-256 (kho riêng tư, không tải mạng), khai báo gói.
Chạy: .venv\\Scripts\\python -X utf8 -m unittest tests.test_goi_hatangbim"""
import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GOI = ROOT / "goi" / "hatangbim"
sys.path.insert(0, str(GOI / "hatangbim-cau-duong" / "scripts"))

import hatangbim_setup as hs  # noqa: E402


def tao_zip(thu_muc, ten_tep):
    zp = Path(thu_muc) / "goi.zip"
    with zipfile.ZipFile(zp, "w") as z:
        for ten, noi_dung in ten_tep.items():
            z.writestr(ten, noi_dung)
    return zp, hashlib.sha256(zp.read_bytes()).hexdigest()


class CaiTuZip(unittest.TestCase):
    def test_zip_dung_ma_bam_thi_cai_va_thay_ban_cu(self):
        with tempfile.TemporaryDirectory() as t:
            zp, sha = tao_zip(t, {"HaTangBIM/hatangbim.exe": "exe", "HaTangBIM/mau/tuyen.xml": "<x/>"})
            dst = Path(t) / "Programs" / "HaTangBIM"
            dst.mkdir(parents=True)
            (dst / "cu.txt").write_text("bản cũ", encoding="utf-8")
            hs.cai_tu_zip(zp, dst, sha.upper(), "hatangbim.exe")
            self.assertTrue((dst / "hatangbim.exe").is_file())
            self.assertTrue((dst / "mau" / "tuyen.xml").is_file())
            self.assertFalse((dst / "cu.txt").exists())

    def test_sai_ma_bam_thi_tu_choi_va_khong_dung_ban_dang_co(self):
        with tempfile.TemporaryDirectory() as t:
            zp, _ = tao_zip(t, {"HaTangBIM/hatangbim.exe": "exe"})
            dst = Path(t) / "HaTangBIM"
            dst.mkdir()
            (dst / "hatangbim.exe").write_text("đang dùng", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "SHA-256"):
                hs.cai_tu_zip(zp, dst, "0" * 64, "hatangbim.exe")
            self.assertEqual((dst / "hatangbim.exe").read_text(encoding="utf-8"), "đang dùng")

    def test_zip_co_duong_dan_thoat_ra_ngoai_thi_tu_choi(self):
        with tempfile.TemporaryDirectory() as t:
            zp, sha = tao_zip(t, {"../ngoai.txt": "x", "HaTangBIM/hatangbim.exe": "exe"})
            with self.assertRaisesRegex(RuntimeError, "độc hại"):
                hs.cai_tu_zip(zp, Path(t) / "HaTangBIM", sha, "hatangbim.exe")
            self.assertFalse((Path(t).parent / "ngoai.txt").exists())

    def test_zip_khong_co_exe_thi_tu_choi(self):
        with tempfile.TemporaryDirectory() as t:
            zp, sha = tao_zip(t, {"HaTangBIM/DOC-TRUOC.txt": "x"})
            with self.assertRaisesRegex(RuntimeError, "Không thấy"):
                hs.cai_tu_zip(zp, Path(t) / "HaTangBIM", sha, "hatangbim.exe")


class KhaiBao(unittest.TestCase):
    def test_goi_json_khop_thu_muc_va_phien_ban_da_ghim(self):
        g = json.loads((GOI / "goi.json").read_text(encoding="utf-8"))
        self.assertTrue((GOI / g["skill"] / "SKILL.md").is_file())
        self.assertTrue((GOI / g["skill"] / g["kiem_tra"].split()[0]).is_file())
        mcp = " ".join(g["mcp"]["hatangbim"]["args"])
        self.assertTrue((ROOT / mcp.split("${KURO_ROOT}/")[1]).is_file())
        self.assertEqual(g["phien_ban"], hs.CFG["tag"].lstrip("v"))
        self.assertIn(g["phien_ban"], hs.ZIP)
        self.assertRegex(hs.SHA256, r"^[0-9a-f]{64}$")


if __name__ == "__main__":
    unittest.main()
