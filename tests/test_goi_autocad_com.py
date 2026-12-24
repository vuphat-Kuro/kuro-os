"""Gói autocad-com: cấu trúc plugin, thư viện acadcom, script kiểm tra COM và tích hợp cài/gỡ với Kuro.
Chạy: .venv\\Scripts\\python.exe -X utf8 -m unittest tests.test_goi_autocad_com -v
"""
import json
import os
import py_compile
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

TMP = tempfile.mkdtemp()
os.environ["KURO_STATE_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
os.environ["KURO_BRAINS_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
ROOT = Path(__file__).resolve().parent.parent
PKG_DIR = ROOT / "goi" / "autocad-com"
SKILL_DIR = PKG_DIR / "autocad-com"

sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(SKILL_DIR))

from fastapi.testclient import TestClient  # noqa: E402
import config  # noqa: E402
import goi  # noqa: E402
import main as srv_main  # noqa: E402
from acadcom import bom, read  # noqa: E402


class GoiAutocadComStructure(unittest.TestCase):
    def test_cau_truc_va_manifest(self):
        manifest_path = PKG_DIR / "goi.json"
        self.assertTrue(manifest_path.is_file())
        m = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(m["skill"], "autocad-com")
        self.assertEqual(m["import"], ["win32com", "openpyxl", "shapely"])
        self.assertTrue(any(p.startswith("pywin32") for p in m["pip"]))
        self.assertTrue(any(p.startswith("openpyxl") for p in m["pip"]))
        self.assertTrue(any(p.startswith("shapely") for p in m["pip"]))
        self.assertTrue(m.get("mac_dinh"))
        self.assertNotIn("khoa_cai", m)
        self.assertNotIn("mcp", m)
        self.assertNotIn("kiem_tra", m)

        expected_files = [
            "SKILL.md",
            "LICENSE",
            "acadcom/__init__.py",
            "acadcom/core.py",
            "acadcom/read.py",
            "acadcom/bom.py",
            "scripts/kiem_tra_com.py",
            "examples/01_thong-ke-ban-ve.py",
            "examples/02_dung-mat-bang-nha.py",
            "examples/03_tao-ban-ve-mau-bang-ke.py",
            "examples/04_boc-khoi-luong-bang-ke.py",
            "benchmark/do-toc-do.py",
            "references/01_so-sanh-com-mcp.md",
            "references/02_cai-dat.md",
            "references/03_ra-lenh-cho-claude.md",
            "references/04_loi-thuong-gap.md",
        ]
        for rel in expected_files:
            self.assertTrue((SKILL_DIR / rel).is_file(), f"Thiếu tệp {rel}")

        raw_skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8").replace("\r\n", "\n")
        self.assertTrue(raw_skill.startswith("---\n"))
        meta = yaml.safe_load(raw_skill.split("---\n", 2)[1])
        self.assertEqual(meta["name"], "autocad-com")
        self.assertTrue(meta["description"])

        for py_file in sorted(PKG_DIR.rglob("*.py")):
            py_compile.compile(str(py_file), doraise=True)


class AcadcomPurePython(unittest.TestCase):
    def test_acadcom_thu_vien_thuan_python(self):
        self.assertEqual(
            read.clean_mtext(r"{\fArial|b0;PL10x200x300\P\H0.8x;SS400}"),
            "PL10x200x300 SS400",
        )

        frames = [{"block": "A3", "bbox": (0.0, 0.0, 420.0, 297.0), "attrs": {"SO_TO": "KC-01"}}]
        self.assertIsNotNone(read.frame_of(100.0, 150.0, frames))
        self.assertIsNone(read.frame_of(500.0, 150.0, frames))

        # Bảng thường không phải bảng kê vật tư
        self.assertEqual(read_non_bom := bom.check_table([["A", "B"], ["1", "2"]]), {"la_bang_ke": False})
        self.assertFalse(read_non_bom["la_bang_ke"])

        # Bảng kê đủ 4 loại lỗi giống ví dụ 03
        rows = [
            ["BẢNG KÊ DẦM CHÍNH MẪU", "", "", "", "", "", "", "", ""],
            ["TT", "Mô tả", "Dày (mm)", "Rộng (mm)", "Dài (mm)", "Số lượng", "KL chi tiết (kg)", "KL tổng (kg)", "Vật liệu"],
            ["1", "PL12x500x12000", "12", "500", "12000", "1", "565.20", "565.20", "SS400"],
            ["2", "PL6x160x880", "6", "160", "880", "24", "7.00", "168.00", "SS400"],      # KL chi tiết lệch (đúng ~6.63)
            ["3", "PL10x200x350", "10", "200", "300", "4", "4.71", "18.84", "SS400"],       # Mô tả khác quy cách
            ["4", "PL16x300x400", "16", "300", "400", "2", "15.07", "40.00", "SS400"],      # KL tổng lệch SL x KL
            ["Tổng khối lượng", "", "", "", "", "", "", "817.04", ""],                        # Tổng ghi lệch cộng dòng (792.04)
        ]
        res = bom.check_table(rows)
        self.assertTrue(res["la_bang_ke"])
        self.assertAlmostEqual(res["tong_ghi"], 817.04, places=2)
        self.assertAlmostEqual(res["tong_cong"], 792.04, places=2)
        joined_notes = "\n".join(nd for _, _, nd in res["nhan_xet"])
        self.assertIn("KL chi tiết ghi 7.00", joined_notes)
        self.assertIn("khác cột quy cách", joined_notes)
        self.assertIn("khác SL x KL chi tiết", joined_notes)
        self.assertIn("Tổng ghi 817.04", joined_notes)


class KiemTraComScript(unittest.TestCase):
    def test_kiem_tra_com_chi_doc(self):
        script = SKILL_DIR / "scripts" / "kiem_tra_com.py"
        r = subprocess.run(
            [sys.executable, "-X", "utf8", str(script)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads((r.stdout or "").strip())
        for key in ("ok", "nen_tang", "thu_vien", "autocad_da_cai", "autocad_dang_chay", "ket_noi_com", "thong_bao"):
            self.assertIn(key, data)
        self.assertIsInstance(data["thu_vien"], dict)
        self.assertIsInstance(data["autocad_da_cai"], list)
        self.assertTrue(data["thong_bao"])


class CaiGoVaApiAutocadCom(unittest.TestCase):
    def setUp(self):
        config.ensure_dirs()
        goi.go("autocad-com")
        self.client = TestClient(srv_main.app, base_url="http://127.0.0.1:7788", client=("127.0.0.1", 50000))

    def tearDown(self):
        goi.go("autocad-com")

    def test_cai_go_va_api_plugins(self):
        ds = goi.danh_sach()
        item = next((p for p in ds["plugins"] if p["id"] == "autocad-com"), None)
        self.assertIsNotNone(item)
        self.assertEqual(item["nguon"], "builtin")
        self.assertFalse(item["co_cai_dat_may"])
        self.assertFalse(item["da_cai"])

        msg = goi.cai("autocad-com")
        self.assertIn("autocad-com", msg)
        dst = config.BRAIN / ".claude" / "skills" / "autocad-com"
        for rel in (
            "SKILL.md",
            "LICENSE",
            "acadcom/core.py",
            "scripts/kiem_tra_com.py",
            "examples/04_boc-khoi-luong-bang-ke.py",
            "references/04_loi-thuong-gap.md",
        ):
            self.assertTrue((dst / rel).is_file(), f"Thiếu {rel} trong brain")

        prompt = goi.cong_cu_mac_dinh_prompt()
        self.assertIn("AutoCAD COM", prompt)
        self.assertIn("`autocad-com`", prompt)

        config.sync_bundled()
        self.assertTrue((dst / "SKILL.md").is_file())

        goi.go("autocad-com")
        self.assertFalse(dst.exists())
        self.assertNotIn("AutoCAD COM", goi.cong_cu_mac_dinh_prompt())

        # Kiểm thử API FastAPI
        r_list = self.client.get("/api/plugins")
        self.assertEqual(r_list.status_code, 200)
        self.assertTrue(any(p["id"] == "autocad-com" and not p["da_cai"] for p in r_list.json()["plugins"]))

        r_inst = self.client.post("/api/plugins/install", json={"id": "autocad-com"})
        self.assertEqual(r_inst.status_code, 200, r_inst.text)
        self.assertTrue(next(p for p in r_inst.json()["plugins"] if p["id"] == "autocad-com")["da_cai"])
        self.assertTrue((dst / "SKILL.md").is_file())

        r_un = self.client.post("/api/plugins/uninstall", json={"id": "autocad-com"})
        self.assertEqual(r_un.status_code, 200, r_un.text)
        self.assertFalse(next(p for p in r_un.json()["plugins"] if p["id"] == "autocad-com")["da_cai"])
        self.assertFalse(dst.exists())


if __name__ == "__main__":
    unittest.main()
