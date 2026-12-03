"""Kiểm tra tài liệu quy trình Archify và API phục vụ cho nhóm Việc thường xuyên PKTTC."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

TMP = tempfile.mkdtemp()
os.environ.setdefault("KURO_STATE_DIR", TMP)
os.environ.setdefault("KURO_BRAINS_DIR", TMP)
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

    def test_find_and_list_agents_workflow_flag(self):
        config.ensure_dirs()
        agents_by_slug = {a["slug"]: a for a in engine.list_agents_info()}
        for slug in PKTTC_SLUGS:
            self.assertIn(slug, agents_by_slug)
            self.assertTrue(agents_by_slug[slug]["has_workflow_guide"], f"{slug} phải có has_workflow_guide=True")
            self.assertIsNotNone(engine.find_agent_workflow_html(slug))

        self.assertIsNone(engine.find_agent_workflow_html("../secret"))
        self.assertIsNone(engine.find_agent_workflow_html("a/b"))
        self.assertIsNone(engine.find_agent_workflow_html("khong-ton-tai"))

    def test_workflow_endpoint_returns_html_and_404(self):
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

        res_missing = client.get("/api/agents/khong-ton-tai/workflow")
        self.assertEqual(res_missing.status_code, 404)


if __name__ == "__main__":
    unittest.main()
