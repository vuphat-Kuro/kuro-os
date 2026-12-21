"""Hệ thống Plugins (gói tích hợp sẵn + gói bên ngoài) và gói AutoCAD PKTTC (tích hợp sẵn + gói bên ngoài). Chạy: .venv\\Scripts\\python -m unittest discover -s tests"""
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock
import zipfile
from pathlib import Path

TMP = tempfile.mkdtemp()
os.environ["KURO_STATE_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
os.environ["KURO_BRAINS_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "goi" / "pkttc-cad" / "pkttc-cad" / "scripts"))

from fastapi.testclient import TestClient  # noqa: E402
import config  # noqa: E402
import goi  # noqa: E402
import main as srv_main  # noqa: E402
import pkttc_setup  # noqa: E402


def _make_zip(files: dict[str, str | bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, content in files.items():
            zf.writestr(name, content)
    return buf.getvalue()


class GoiPkttcCad(unittest.TestCase):
    def test_goi_nguyen_ven_va_dung_chung_kho_font(self):
        # MANIFEST khớp SHA-256 từng tệp: bắt lỗi git đổi xuống dòng (.gitattributes) hoặc thiếu tệp
        self.assertEqual(pkttc_setup.verify_manifest(pkttc_setup.PAYLOAD / pkttc_setup.BUNDLE), [])
        # Kho font không nằm trong gói này mà dùng chung với texthub
        self.assertFalse((pkttc_setup.PAYLOAD / "KhoFont").exists())
        th = pkttc_setup._texthub()
        self.assertIsNotNone(th)
        self.assertTrue(th.KHO_SRC.is_dir())
        self.assertEqual(th.KHO_SRC.parents[2].name, "pkttc-cad")   # TextHub + kho font nam trong cung goi

    def test_khong_ha_cap_ban_dang_cai_moi_hon(self):
        # Máy đang có bản mới hơn gói (từng xảy ra: 1.0.8 trên máy, gói 1.0.7): install và --hot-shared phải từ chối, giữ nguyên bản đang cài
        with tempfile.TemporaryDirectory() as tgt:
            b = Path(tgt) / pkttc_setup.BUNDLE
            b.mkdir()
            x = '<ApplicationPackage AppVersion="99.0.0"/>'
            (b / "PackageContents.xml").write_text(x, encoding="utf-8")
            for r in (pkttc_setup.install(tgt, with_fonts=False), pkttc_setup.install(tgt, hot_shared=True)):
                self.assertFalse(r["ok"])
                self.assertTrue(r["ha_cap"])
            self.assertEqual((b / "PackageContents.xml").read_text(encoding="utf-8"), x)

    def test_goi_json_khai_du_skill_va_thay_the(self):
        m = json.loads((ROOT / "goi" / "pkttc-cad" / "goi.json").read_text(encoding="utf-8"))
        self.assertEqual(set(m["skills"]), {"pkttc-cad", "texthub-cad"})
        self.assertTrue(set(m["thay_the"]) >= {"autocad", "texthub"})
        for s in m["skills"]:
            self.assertTrue((ROOT / "goi" / "pkttc-cad" / s / "SKILL.md").is_file())


class CaiGoi(unittest.TestCase):
    def setUp(self):
        config.ensure_dirs()   # brain tạm cần đủ thư mục như lúc Kuro khởi động
        patcher = mock.patch.dict(os.environ, {"KURO_MO_KHOA_CAI": "1"})   # pkttc-cad đang khóa cài (goi.json khoa_cai): mở khóa cho các test cài/gỡ
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_khoa_cai_chan_cai_tu_kuro(self):
        with mock.patch.dict(os.environ, {"KURO_MO_KHOA_CAI": ""}):
            m = json.loads((ROOT / "goi" / "pkttc-cad" / "goi.json").read_text(encoding="utf-8"))
            if not m.get("khoa_cai"):
                self.skipTest("pkttc-cad đã mở khóa")
            goi.go("pkttc-cad")
            with self.assertRaises(ValueError):
                goi.cai("pkttc-cad")
            with self.assertRaises(ValueError):
                goi.cai_dat_may("pkttc-cad", "install")

    def test_cai_roi_go(self):
        skill = config.BRAIN / ".claude" / "skills" / "pkttc-cad"
        goi.go("pkttc-cad")
        self.assertFalse(skill.exists())
        self.assertIn("chưa cài", goi.liet_ke())
        goi.cai("pkttc-cad")
        self.assertTrue((skill / "SKILL.md").is_file())
        self.assertTrue((skill / "scripts" / "pkttc_setup.py").is_file())
        self.assertIn("ĐÃ CÀI", goi.liet_ke())
        goi.go("pkttc-cad")
        self.assertFalse(skill.exists())
        with self.assertRaises(ValueError):
            goi.cai("khong-co")

    def test_don_goi_tich_hop_da_bi_go_khoi_ma_nguon(self):
        # Máy đã cài gói 'autocad' cũ (nay thay bằng 'pkttc-cad'): lần khởi động sau dọn skill mồ côi và bỏ khỏi danh sách
        old = config.BRAIN / ".claude" / "skills" / "autocad-pkttc"
        old.mkdir(parents=True, exist_ok=True)
        (old / "SKILL.md").write_text("# cu", encoding="utf-8")
        st = goi.da_cai()
        st["autocad"] = {"skill": "autocad-pkttc", "skills": ["autocad-pkttc"], "nguon": "builtin"}
        goi._luu(st)
        config.sync_bundled()
        self.assertFalse(old.exists())
        self.assertNotIn("autocad", goi.da_cai())
        # 'autocad' có gói thay thế (pkttc-cad, goi.json "thay_the"): gói đó được bật cùng đủ 2 skill
        self.assertIn("pkttc-cad", goi.da_cai())
        self.assertTrue((config.BRAIN / ".claude" / "skills" / "texthub-cad" / "SKILL.md").is_file())
        goi.go("pkttc-cad")

    def test_cai_goi_ngoai_tu_zip_day_du_va_go(self):
        # Giữ sẵn 1 MCP server của người dùng để kiểm tra không bị ghi đè/xóa nhầm
        config.MCP_FILE.write_text(json.dumps({"mcpServers": {"user-keep": {"command": "echo"}}}), encoding="utf-8")
        data = _make_zip({
            "my-bridge-main/goi.json": json.dumps({
                "id": "cau-thu-nghiem",
                "ten": "Kiểm toán dầm cầu thử nghiệm",
                "mo_ta": "Plugin ngoài mẫu cho kỹ sư cầu",
                "phien_ban": "1.2.0",
                "skill": "dam-cau-mau",
                "agents": ["ky-su-dam-mau.md"],
                "mcp": {"bridge-mcp": {"command": "python", "args": ["-V"]}},
            }, ensure_ascii=False),
            "my-bridge-main/dam-cau-mau/SKILL.md": "---\nname: dam-cau-mau\ndescription: Skill mẫu\n---\n# Hướng dẫn",
            "my-bridge-main/agents/ky-su-dam-mau.md": "---\nname: ky-su-dam-mau\ndescription: Cộng sự mẫu\n---\nNội dung",
        })
        res = goi.cai_tu_zip(data, "cau-thu-nghiem.zip")
        self.assertTrue(res["ok"])
        self.assertEqual(res["id"], "cau-thu-nghiem")
        self.assertTrue((config.BRAIN / ".claude" / "skills" / "dam-cau-mau" / "SKILL.md").is_file())
        self.assertTrue((config.BRAIN / "agents" / "ky-su-dam-mau.md").is_file())
        mcp_now = json.loads(config.MCP_FILE.read_text(encoding="utf-8"))["mcpServers"]
        self.assertIn("user-keep", mcp_now)
        self.assertIn("bridge-mcp", mcp_now)

        ds = goi.danh_sach()
        ext = next(p for p in ds["plugins"] if p["id"] == "cau-thu-nghiem")
        self.assertEqual(ext["nguon"], "external")
        self.assertTrue(ext["da_cai"])
        self.assertEqual(ext["skills"], ["dam-cau-mau"])
        self.assertEqual(ext["agents"], ["ky-su-dam-mau.md"])
        self.assertEqual(ext["mcp"], ["bridge-mcp"])

        # Đồng bộ lại vẫn giữ nguyên plugin ngoài
        config.sync_bundled()
        self.assertTrue((config.BRAIN / ".claude" / "skills" / "dam-cau-mau" / "SKILL.md").is_file())

        # Gỡ plugin ngoài -> xóa skill, agent, đúng MCP của nó và giữ nguyên MCP của người dùng
        goi.go("cau-thu-nghiem")
        self.assertFalse((config.BRAIN / ".claude" / "skills" / "dam-cau-mau").exists())
        self.assertFalse((config.BRAIN / "agents" / "ky-su-dam-mau.md").exists())
        self.assertFalse((goi.ngoai_dir() / "cau-thu-nghiem").exists())
        mcp_after = json.loads(config.MCP_FILE.read_text(encoding="utf-8"))["mcpServers"]
        self.assertIn("user-keep", mcp_after)
        self.assertNotIn("bridge-mcp", mcp_after)

    def test_cai_goi_ngoai_chi_co_skill_md_va_tu_thu_muc(self):
        # 1) Zip chỉ có SKILL.md (không có goi.json)
        data = _make_zip({
            "SKILL.md": "---\nname: kiem-tra-thep-ngoai\ndescription: Kiểm tra bố trí cốt thép\n---\n# Quy trình"
        })
        res = goi.cai_tu_zip(data, "kiem-tra-thep-ngoai.kuro-plugin")
        self.assertEqual(res["id"], "kiem-tra-thep-ngoai")
        self.assertTrue((config.BRAIN / ".claude" / "skills" / "kiem-tra-thep-ngoai" / "SKILL.md").is_file())
        goi.go("kiem-tra-thep-ngoai")

        # 2) Thư mục cục bộ (không sửa nguồn)
        src = Path(tempfile.mkdtemp()) / "goi-thu-muc"
        (src / "skill-thu-muc").mkdir(parents=True)
        (src / "goi.json").write_text(json.dumps({
            "id": "goi-thu-muc",
            "ten": "Gói từ thư mục",
            "mo_ta": "Cài từ ổ đĩa cục bộ",
            "skill": "skill-thu-muc",
        }, ensure_ascii=False), encoding="utf-8")
        (src / "skill-thu-muc" / "SKILL.md").write_text("# Skill từ thư mục", encoding="utf-8")

        res2 = goi.cai_tu_duong_dan(str(src))
        self.assertEqual(res2["id"], "goi-thu-muc")
        self.assertTrue((config.BRAIN / ".claude" / "skills" / "skill-thu-muc" / "SKILL.md").is_file())
        goi.go("goi-thu-muc")
        # Thư mục nguồn vẫn còn nguyên vẹn
        self.assertTrue((src / "goi.json").is_file())

    def test_bao_mat_goi_ngoai(self):
        # Chặn Zip Slip
        bad_zip = _make_zip({"../thoat.txt": "hack"})
        with self.assertRaises(ValueError):
            goi.cai_tu_zip(bad_zip, "bad.zip")

        # Chặn cờ pip độc hại
        bad_pip = _make_zip({
            "goi.json": json.dumps({"id": "pip-xau", "skill": "s1", "pip": ["--index-url=http://evil"]}),
            "s1/SKILL.md": "# x",
        })
        with self.assertRaises(ValueError):
            goi.cai_tu_zip(bad_pip, "pip.zip")

        # Chặn trùng mã plugin tích hợp sẵn
        dup_builtin = _make_zip({
            "goi.json": json.dumps({"id": "pkttc-cad", "skill": "khac"}),
            "khac/SKILL.md": "# x",
        })
        with self.assertRaises(ValueError):
            goi.cai_tu_zip(dup_builtin, "dup.zip")

        # Chặn ghi đè skill lõi của Kuro
        dup_core = _make_zip({
            "goi.json": json.dumps({"id": "ngoai-trung-loi", "skill": "tinh-toan-ky-thuat"}),
            "tinh-toan-ky-thuat/SKILL.md": "# x",
        })
        with self.assertRaises(ValueError):
            goi.cai_tu_zip(dup_core, "dup-core.zip")

    def test_solidcraft_bat_duoc_khi_mcp_cu_da_ton_tai(self):
        """Lỗi thực tế: state/mcp.json đã có mục solidcraft bản cũ (solidcraft-cli.exe) -> bật SolidCraft vẫn phải thành công."""
        goi.go("solidcraft")
        config.MCP_FILE.write_text(json.dumps({
            "mcpServers": {
                "solidcraft": {
                    "command": r"C:\Program Files\SolidCraft\solidcraft-cli.exe",
                    "args": ["mcp"],
                    "_kuro": {"khi_can": True, "tu_khoa": ["solidcraft"]},
                }
            }
        }, ensure_ascii=False), encoding="utf-8")
        msg = goi.cai("solidcraft")
        self.assertIn("solidcraft", msg)
        self.assertTrue(goi.da_bat("solidcraft"))
        self.assertTrue((config.BRAIN / ".claude" / "skills" / "solidcraft-3d" / "SKILL.md").is_file())
        mcp_now = json.loads(config.MCP_FILE.read_text(encoding="utf-8"))["mcpServers"]["solidcraft"]
        self.assertIn("mcp_chay.py", " ".join(mcp_now["args"]))
        self.assertIn(".step", mcp_now["_kuro"]["tu_khoa"])
        # Không lặp từ khóa trùng nhau
        self.assertEqual(len(mcp_now["_kuro"]["tu_khoa"]), len(set(mcp_now["_kuro"]["tu_khoa"])))
        goi.go("solidcraft")

    def test_bimcraft_bat_va_tu_nap_mcp_theo_ifc(self):
        """Bật BIMCraft: chép skill, ghi MCP; câu hỏi nhắc tệp .ifc thì tự nạp MCP bimcraft, câu khác thì không."""
        import engine
        goi.go("bimcraft")
        goi.cai("bimcraft")
        try:
            self.assertTrue((config.BRAIN / ".claude" / "skills" / "bimcraft-ifc" / "SKILL.md").is_file())
            mcp_now = json.loads(config.MCP_FILE.read_text(encoding="utf-8"))["mcpServers"]["bimcraft"]
            self.assertIn("mcp_chay.py", " ".join(mcp_now["args"]))
            with tempfile.TemporaryDirectory() as ws:
                nap, _, _ = engine.mcp_cho_luot("Đổi file nha-dieu-hanh.ifc sang mặt bằng PNG", None, ws_path=ws)
                self.assertIn("bimcraft", nap)
                nap2, _, _ = engine.mcp_cho_luot("Tính diện tích hình chữ nhật 3x4", None, ws_path=ws)
                self.assertNotIn("bimcraft", nap2)
        finally:
            goi.go("bimcraft")

    def test_phan_mem_mac_dinh_va_mcp_tu_nap(self):
        """Phần mềm đã bật trong Kuro được đưa vào prompt công cụ mặc định, tự nạp MCP và tự cấp quyền tool."""
        import cli_engines
        import engine
        goi.go("pdfcraft")
        self.assertNotIn("PdfCraft", goi.cong_cu_mac_dinh_prompt())
        goi.cai("pdfcraft")
        try:
            prompt_pm = goi.cong_cu_mac_dinh_prompt()
            self.assertIn("PdfCraft", prompt_pm)
            self.assertIn("MCP `pdfcraft`", prompt_pm)
            with tempfile.TemporaryDirectory() as ws:
                # Câu hỏi chỉ nhắc tệp .pdf (không nhắc chữ "pdfcraft") -> vẫn tự nạp MCP pdfcraft + trỏ PDFCRAFT_ROOT
                nap, cho, dung = engine.mcp_cho_luot("Tách trang 1-3 file bao-cao.pdf giúp mình", None, ws_path=ws)
                self.assertIn("pdfcraft", nap)
                self.assertEqual(nap["pdfcraft"]["env"]["PDFCRAFT_ROOT"], ws)
                self.assertIn("pdfcraft", dung)
                self.assertFalse(any(t == "pdfcraft" for t, _ in cho))
                # Câu hỏi không liên quan PDF -> chưa nạp MCP pdfcraft (tiết kiệm token)
                nap2, cho2, _ = engine.mcp_cho_luot("Tính diện tích hình chữ nhật 3x4", None, ws_path=ws)
                self.assertNotIn("pdfcraft", nap2)
                self.assertTrue(any(t == "pdfcraft" for t, _ in cho2))
                # Claude options tự cho phép mcp__pdfcraft và mang khối phần mềm mặc định
                opts = engine.options(None, cwd=ws, provider="claude", prompt="Đọc file ho-so.pdf")
                self.assertIn("mcp__pdfcraft", opts.allowed_tools)
                self.assertIn("Phần mềm mặc định đã bật trong Kuro", opts.system_prompt["append"])
                # CLI prompt (Codex / Agy) cũng nhận khối phần mềm mặc định + Codex nhận cờ MCP pdfcraft
                cp = engine.cli_prompt("Đọc file ho-so.pdf", True, ws_dir=ws, kuro_mcp=True)
                self.assertIn("PdfCraft", cp)
                cargs = " ".join(cli_engines._codex_mcp_args(nap))
                self.assertIn("mcp_servers.pdfcraft.command=", cargs)
                self.assertIn("mcp_servers.pdfcraft.env.PDFCRAFT_ROOT=", cargs)
        finally:
            goi.go("pdfcraft")


class PluginsApi(unittest.TestCase):
    def setUp(self):
        config.ensure_dirs()
        patcher = mock.patch.dict(os.environ, {"KURO_MO_KHOA_CAI": "1"})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = TestClient(srv_main.app, base_url="http://127.0.0.1:7788", client=("127.0.0.1", 50000))

    def test_api_plugins_end_to_end(self):
        r = self.client.get("/api/plugins")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertTrue(any(p["id"] == "pkttc-cad" and p["nguon"] == "builtin" for p in body["plugins"]))

        # Cài & gỡ gói tích hợp sẵn qua API
        r_inst = self.client.post("/api/plugins/install", json={"id": "pkttc-cad"})
        self.assertEqual(r_inst.status_code, 200)
        self.assertTrue(r_inst.json()["ok"])
        self.assertTrue(next(p for p in r_inst.json()["plugins"] if p["id"] == "pkttc-cad")["da_cai"])

        r_un = self.client.post("/api/plugins/uninstall", json={"id": "pkttc-cad"})
        self.assertEqual(r_un.status_code, 200)
        self.assertFalse(next(p for p in r_un.json()["plugins"] if p["id"] == "pkttc-cad")["da_cai"])

        # Tải lên file .zip gói plugin bên ngoài qua API
        zip_bytes = _make_zip({
            "goi.json": json.dumps({
                "id": "api-ext-demo",
                "ten": "Plugin API mẫu",
                "mo_ta": "Thử nghiệm tải lên zip",
                "skill": "api-ext-skill",
            }, ensure_ascii=False),
            "api-ext-skill/SKILL.md": "# API Ext Skill",
        })
        r_up = self.client.post(
            "/api/plugins/install-external-upload",
            files={"file": ("api-ext-demo.zip", zip_bytes, "application/zip")},
        )
        self.assertEqual(r_up.status_code, 200, r_up.text)
        self.assertEqual(r_up.json()["id"], "api-ext-demo")
        self.assertTrue(any(p["id"] == "api-ext-demo" and p["nguon"] == "external" for p in r_up.json()["plugins"]))

        # Gỡ gói ngoài qua API
        r_del = self.client.post("/api/plugins/uninstall", json={"id": "api-ext-demo"})
        self.assertEqual(r_del.status_code, 200)
        self.assertFalse(any(p["id"] == "api-ext-demo" for p in r_del.json()["plugins"]))

        # Cài từ thư mục cục bộ qua API
        src = Path(tempfile.mkdtemp()) / "api-dir-demo"
        (src / "api-dir-skill").mkdir(parents=True)
        (src / "api-dir-skill" / "SKILL.md").write_text("---\nname: api-dir-skill\ndescription: Skill từ thư mục API\n---\n# Hi", encoding="utf-8")
        r_path = self.client.post("/api/plugins/install-external-path", json={"path": str(src)})
        self.assertEqual(r_path.status_code, 200, r_path.text)
        self.assertEqual(r_path.json()["id"], "api-dir-skill")
        self.assertEqual(self.client.post("/api/plugins/uninstall", json={"id": "api-dir-skill"}).status_code, 200)

        # Thiết bị từ xa (đã ghép hoặc chưa ghép) bị chặn
        remote = TestClient(srv_main.app, base_url="http://192.168.1.5:7788", client=("192.168.1.50", 50000))
        remote.cookies.set("kuro_t", config.remote_token())
        self.assertEqual(remote.get("/api/plugins").status_code, 403)

    def test_pkttc_cad_gom_texthub_va_kiem_tra_may(self):
        r = self.client.get("/api/plugins")
        self.assertEqual(r.status_code, 200)
        th = next((p for p in r.json()["plugins"] if p["id"] == "pkttc-cad"), None)
        self.assertIsNotNone(th)
        self.assertEqual(th["nguon"], "builtin")
        self.assertEqual(th["phien_ban"], "1.0.10")
        self.assertEqual(set(th["skills"]), {"pkttc-cad", "texthub-cad"})
        self.assertNotIn("texthub", [p["id"] for p in r.json()["plugins"]])   # đã gộp, không còn plugin riêng
        self.assertTrue(th["co_cai_dat_may"])
        self.assertIsInstance(th["trang_thai_may"], dict)
        self.assertEqual(th["trang_thai_may"].get("id"), "pkttc-cad")
        self.assertIn("texthub", th["trang_thai_may"])
        self.assertNotEqual(th["trang_thai_may"].get("trang_thai"), "loi")

        # Cài & gỡ skill texthub trong Brain (không đụng AutoCAD)
        r_inst = self.client.post("/api/plugins/install", json={"id": "pkttc-cad"})
        self.assertEqual(r_inst.status_code, 200)
        self.assertTrue((config.BRAIN / ".claude" / "skills" / "texthub-cad" / "SKILL.md").is_file())

        # API setup chỉ đọc (status) hoạt động, hành động lạ bị chặn 400
        r_st = self.client.post("/api/plugins/setup", json={"id": "pkttc-cad", "action": "status"})
        self.assertEqual(r_st.status_code, 200)
        self.assertEqual(r_st.json()["ket_qua"]["id"], "pkttc-cad")
        self.assertEqual(self.client.post("/api/plugins/setup", json={"id": "pkttc-cad", "action": "hack"}).status_code, 400)
        self.assertEqual(self.client.post("/api/plugins/setup", json={"id": "khong-co-goi", "action": "status"}).status_code, 400)

        r_un = self.client.post("/api/plugins/uninstall", json={"id": "pkttc-cad"})
        self.assertEqual(r_un.status_code, 200)
        self.assertFalse((config.BRAIN / ".claude" / "skills" / "texthub-cad").exists())
        self.assertFalse((config.BRAIN / ".claude" / "skills" / "pkttc-cad").exists())


if __name__ == "__main__":
    unittest.main()
