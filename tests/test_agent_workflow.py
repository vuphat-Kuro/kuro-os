"""Kiểm tra tài liệu quy trình Archify và cơ chế chuẩn Phòng KT-TC cho nhóm Việc thường xuyên PKTTC."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

TMP = tempfile.mkdtemp()
os.environ["KURO_STATE_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
os.environ["KURO_BRAINS_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))

import config  # noqa: E402
import engine  # noqa: E402
import main  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


PKTTC_SLUGS = (
    "ky-su-boc-bang-nguyen-tu",
    "ky-su-ke-hoach",
    "soan-thao-cong-van",
    "xac-nhan-thanh-quyet-toan",
)


class TestAgentWorkflowGuide(unittest.TestCase):
    def test_sync_bundled_copies_workflow_files(self):
        config.ensure_dirs()
        qt_brain = config.BRAIN / "agents" / "quy-trinh"
        self.assertTrue(qt_brain.is_dir())
        for slug in PKTTC_SLUGS:
            self.assertTrue((qt_brain / f"{slug}.html").is_file(), f"Thiếu {slug}.html trong brain")
            self.assertTrue((qt_brain / f"{slug}.archify.md").is_file(), f"Thiếu {slug}.archify.md trong brain")

    def test_find_and_list_agents_workflow_and_chuan_flag(self):
        config.ensure_dirs()
        agents_by_slug = {a["slug"]: a for a in engine.list_agents_info()}
        for slug in PKTTC_SLUGS:
            self.assertIn(slug, agents_by_slug)
            self.assertTrue(agents_by_slug[slug]["has_workflow_guide"], f"{slug} phải có has_workflow_guide=True")
            self.assertTrue(agents_by_slug[slug]["chuan_pkttc"], f"{slug} phải có chuan_pkttc=True")
            self.assertIsNotNone(engine.find_agent_workflow_html(slug))

        self.assertFalse(agents_by_slug["kuro-core"]["chuan_pkttc"])
        self.assertFalse(agents_by_slug["ky-su-qs"]["chuan_pkttc"])
        self.assertIsNone(engine.find_agent_workflow_html("../secret"))
        self.assertIsNone(engine.find_agent_workflow_html("a/b"))
        self.assertIsNone(engine.find_agent_workflow_html("khong-ton-tai"))

    def test_workflow_endpoint_and_detail_chuan_flag(self):
        config.ensure_dirs()
        client = TestClient(main.app, base_url="http://127.0.0.1:7788", client=("127.0.0.1", 50000))
        for slug in PKTTC_SLUGS:
            res = client.get(f"/api/agents/{slug}/workflow")
            self.assertEqual(res.status_code, 200)
            self.assertIn("text/html", res.headers.get("content-type", ""))
            self.assertGreater(len(res.text), 1000)

            detail = client.get(f"/api/agents/{slug}")
            self.assertEqual(detail.status_code, 200)
            self.assertTrue(detail.json().get("has_workflow_guide"))
            self.assertTrue(detail.json().get("chuan_pkttc"))

        res_missing = client.get("/api/agents/khong-ton-tai/workflow")
        self.assertEqual(res_missing.status_code, 404)

    def test_chuan_pkttc_force_sync_with_backup_and_preserves_normal_agent(self):
        config.ensure_dirs()

        # Mô phỏng máy người dùng tự sửa agent chuẩn Phòng KT-TC và trang quy trình của nó
        brain_md = config.BRAIN / "agents" / "ky-su-ke-hoach.md"
        brain_html = config.BRAIN / "agents" / "quy-trinh" / "ky-su-ke-hoach.html"
        local_custom_md = "---\ntype: agent\nname: Custom\nslug: ky-su-ke-hoach\n---\nSua cuc bo"
        brain_md.write_text(local_custom_md, encoding="utf-8")
        brain_html.write_text("<html>old custom</html>", encoding="utf-8")

        # Mô phỏng máy người dùng tự sửa một agent thường (không gắn chuan_pkttc)
        normal_md = config.BRAIN / "agents" / "ky-su-qs.md"
        normal_custom = normal_md.read_text(encoding="utf-8") + "\n# ghi chu rieng cua may nay\n"
        normal_md.write_text(normal_custom, encoding="utf-8")

        # Chạy sync_bundled() như khi người dùng cập nhật Kuro từ GitHub và khởi động lại
        config.sync_bundled()

        # 1. Agent chuẩn Phòng KT-TC + HTML quy trình bị ghi đè đúng theo bản gốc
        root_md = (config.ROOT / "agents" / "ky-su-ke-hoach.md").read_text(encoding="utf-8")
        root_html = (config.ROOT / "agents" / "quy-trinh" / "ky-su-ke-hoach.html").read_text(encoding="utf-8")
        self.assertEqual(brain_md.read_text(encoding="utf-8"), root_md)
        self.assertEqual(brain_html.read_text(encoding="utf-8"), root_html)

        # 2. Bản sửa cục bộ cũ của agent chuẩn được sao lưu an toàn vào _backup_chuan_pkttc/
        bk_dir = config.BRAIN / "agents" / "_backup_chuan_pkttc"
        backups = list(bk_dir.glob("ky-su-ke-hoach_*.md"))
        self.assertGreaterEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding="utf-8"), local_custom_md)

        # 3. Agent thường không gắn chuan_pkttc vẫn giữ nguyên bản sửa cục bộ
        self.assertEqual(normal_md.read_text(encoding="utf-8"), normal_custom)


if __name__ == "__main__":
    unittest.main()
