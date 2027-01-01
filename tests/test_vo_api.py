"""Vỏ Rust tự trả vài câu hỏi chỉ-đọc lúc mở, khi máy chủ Python chưa lên (vo/src/api.rs, specs/021 giai đoạn 2).
Luật: trả ĐÚNG như Python, hoặc không trả (mã thoát 3) để Python trả. Ở đây so từng câu với máy chủ Python trên cùng
một bộ dữ liệu giả.
Chạy: .venv\\Scripts\\python -m unittest discover -s tests -p test_vo_api.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import quote

TMP = tempfile.mkdtemp()
os.environ["KURO_STATE_DIR"] = TMP
os.environ["KURO_BRAINS_DIR"] = TMP
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))

from fastapi.testclient import TestClient  # noqa: E402
import config  # noqa: E402
import engine  # noqa: E402
import main as srv_main  # noqa: E402
import store  # noqa: E402
import update  # noqa: E402

VO = ROOT / "vo" / "kuro-vo.exe"

HO_SO = {
    "qs.md": '---\nname: Kỹ sư QS\nrole: "Bóc khối lượng: thép, bê tông"\ngroup: Chuyên môn\nskills: [boc-khoi-luong, du-toan]\n'
             'goi_y:\n  - "Bóc thép dầm"\n  - Lập bảng khối lượng\n  - c3\n  - c4\n  - c5\nupdated: 2026-12-08\n'
             "provider: ' codex '\nmodel: gpt-5\nchuan_pkttc: yes\n---\nNội dung\n",
    "doi-cau.md": "---\nname: Đội cầu\nrole: Điều phối\nmembers:\n  - qs\n  - khong-co\nso: 12\nrong:\n---\n",
    "Tran.MD": "Không có phần đầu\n",
    "so.md": "---\nname: 123\nrole: ~\ngroup: ''\nmodel: 'x'\n---\n",
    "ghi-chu.txt": "không phải cộng sự",
}


@unittest.skipUnless(VO.is_file(), "chưa có vo/kuro-vo.exe")
class VoApi(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.keep = (config.ROOT, config.STATE, config.BRAIN, dict(os.environ))
        config.ROOT, config.STATE, config.BRAIN = self.tmp / "repo", self.tmp / "state", self.tmp / "brains" / "Nao Thu"
        for d in (config.ROOT, config.STATE, config.BRAIN / "agents" / "quy-trinh", config.BRAIN / "DuAn_KhoiTao"):
            d.mkdir(parents=True, exist_ok=True)
        (config.ROOT / ".env").write_text("", encoding="utf-8")
        for k in [k for k in os.environ if k.startswith("KURO_")]:
            del os.environ[k]
        config.load_runtime()
        store.init()
        so = update.STATUS["current"]
        (config.ROOT / "VERSION").write_text(so + "\n", encoding="utf-8")
        for p in (mock.patch.object(engine, "GROUPS_FILE", config.STATE / "groups.json"),
                  mock.patch.object(engine, "WORKSPACES_FILE", config.STATE / "workspaces.json"),
                  mock.patch.dict(update.STATUS, {"latest": so, "behind": 0, "update_available": False, "notes": [],
                                                  "last_checked": None, "error": None})):
            p.start()
            self.addCleanup(p.stop)
        self.ws = self.tmp / "Dự án cầu"
        (self.ws / "thư mục con").mkdir(parents=True)
        for ten in ("a.txt", "B.PDF", ".an", "~$tam.docx", "khong_duoi", "x.tar.gz", "Bản vẽ.dwg"):
            (self.ws / ten).write_text("x", encoding="utf-8")
        for ten, chu in HO_SO.items():
            (config.BRAIN / "agents" / ten).write_text(chu, encoding="utf-8")
        (config.BRAIN / "agents" / "quy-trinh" / "qs.html").write_text("<p>", encoding="utf-8")
        self.ghi_du_an({"active": str(self.ws), "recent": [{"path": str(self.ws), "name": "Dự án cầu"}, {"path": str(self.tmp / "da-xoa")}]})
        self.client = TestClient(srv_main.app, base_url="http://127.0.0.1:7788", client=("127.0.0.1", 5000))

    def tearDown(self):
        config.ROOT, config.STATE, config.BRAIN = self.keep[0], self.keep[1], self.keep[2]
        os.environ.clear()
        os.environ.update(self.keep[3])
        config.load_runtime()

    def ghi_du_an(self, cau_hinh):
        (config.STATE / "workspaces.json").write_text(json.dumps(cau_hinh, ensure_ascii=False), encoding="utf-8")

    def vo(self, duong):
        """Câu trả lời của vỏ Rust cho `duong`, hoặc None nếu nó để Python trả."""
        env = {**os.environ, "KURO_STATE_DIR": str(config.STATE), "KURO_BRAINS_DIR": str(config.BRAIN.parent), "KURO_BRAIN": config.BRAIN.name}
        r = subprocess.run([str(VO), "api", str(config.ROOT), duong], capture_output=True, env=env, timeout=30)
        if r.returncode == 3:
            return None
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
        return json.loads(r.stdout.decode("utf-8"))

    def giong(self, duong):
        """Vỏ PHẢI trả, và trả đúng như Python (cả thứ tự khoá, để khỏi lệch thứ tự hiển thị)."""
        py = self.client.get(duong)
        self.assertEqual(py.status_code, 200, duong)
        rust = self.vo(duong)
        self.assertIsNotNone(rust, f"vỏ không trả {duong}")
        self.assertEqual(json.dumps(rust, ensure_ascii=False), json.dumps(py.json(), ensure_ascii=False), duong)
        return rust

    def phien(self):
        ws = str(self.ws)
        store.ensure("me-cu", "Nhóm cũ", workspace=ws)
        store.ensure("con-1", "Con 1", agent="qs", workspace=ws, model="gpt-5", provider="codex")
        store.ensure("con-2", "Con 2 \"nháy\" \\ gạch", workspace=ws)
        store.ensure("khac", "Dự án khác", workspace=str(self.tmp / "khac"))
        store.ensure("trong", "Không dự án")
        store.dat_parent("con-1", "me-cu")
        store.dat_parent("con-2", "me-cu")
        store.set_agent_tay("con-2", True)
        store.set_conv_id("con-1", "codex", "abc-123")
        store.set_usage("con-1", "codex", {"input_tokens": 12, "cost": 0.5})
        store.add("con-1", "user", "Xin chào\nhai dòng", provider="codex")
        store.add("con-1", "assistant", "Trả lời", provider="codex", meta={"tools": [{"name": "Read"}], "ms": 1234.5, "ok": True, "x": None})
        store.add("con-1", "user", "")
        # phiên mẹ cũ nhất, nằm ngoài giới hạn 2: vẫn phải có mặt để nhóm không vỡ
        for i, ma in enumerate(("me-cu", "khac", "trong", "con-1", "con-2")):
            store._q("UPDATE sessions SET updated=?, created=? WHERE id=?", (1700000000.25 + i * 10, 1690000000 + i, ma))

    def test_tra_giong_python(self):
        self.phien()
        (config.STATE / "groups.json").write_text(json.dumps({"groups": [{"id": "g1", "name": "Nhóm ă"}], "n": 1.5}, ensure_ascii=False), encoding="utf-8")
        for duong in ("/api/groups", "/api/version", "/api/version?check=0", "/api/workspaces", "/api/agents",
                      "/api/fs/tree", "/api/fs/tree?sub=&show_hidden=true", "/api/fs/tree?show_hidden=false",
                      "/api/sessions", "/api/sessions?workspace=all", "/api/sessions?workspace=all&limit=2",
                      "/api/sessions?workspace=all&agent=qs", "/api/sessions?agent=all&limit=300", "/api/sessions?workspace=&limit=9999",
                      "/api/sessions/con-1", "/api/sessions/con-2", "/api/sessions/khong-co",
                      "/api/sessions/con-1/info", "/api/sessions/me-cu/info", "/api/sessions/" + quote("con-1") + "/info"):
            with self.subTest(duong):
                self.giong(duong)
        # có dữ liệu thật trong câu trả lời, không phải hai bên cùng rỗng
        self.assertEqual([p["id"] for p in self.giong("/api/sessions?workspace=all&limit=2")], ["con-2", "con-1", "me-cu"])
        self.assertEqual(len(self.giong("/api/sessions/con-1")), 3)
        self.assertEqual([a["slug"] for a in self.giong("/api/agents")], ["kuro-core", "doi-cau", "qs", "so", "Tran"])
        self.assertIn("Bản vẽ.dwg", [m["name"] for m in self.giong("/api/fs/tree")["items"]])

    def test_chua_co_nhom_va_phien(self):
        for duong in ("/api/groups", "/api/sessions", "/api/sessions?workspace=all", "/api/sessions/x"):
            with self.subTest(duong):
                self.giong(duong)

    def test_python_phai_ghi_thi_vo_khong_tra(self):
        """Chỗ Python sẽ ghi tệp, hỏi mạng, báo lỗi hoặc vỏ không chắc: vỏ im, không đoán."""
        self.phien()
        for duong in ("/api/version?check=1", "/api/version?check=true", "/api/fs/tree?sub=" + quote("thư mục con"),
                      "/api/fs/tree?show_hidden=1", "/api/sessions?workspace=" + quote(str(self.ws)), "/api/sessions?limit=abc",
                      "/api/sessions/khong-co/info", "/api/sessions/con-1/context", "/api/sessions/con-1/token",
                      "/api/settings", "/api/skills", "/api/thong-bao", "/api/fs/file?path=a.txt", "/health", "/api/sessions?agent=a&agent=b"):
            with self.subTest(duong):
                self.assertIsNone(self.vo(duong))
        # dự án đang mở chưa có trong danh sách gần đây: Python thêm vào rồi ghi workspaces.json
        self.ghi_du_an({"active": str(self.ws), "recent": []})
        self.assertIsNone(self.vo("/api/workspaces"))
        self.giong("/api/fs/tree")                       # cây tệp thì không ghi gì: vẫn trả
        # thư mục dự án đã mất, hoặc chưa có cấu hình: Python quay về dự án mặc định và ghi lại
        self.ghi_du_an({"active": str(self.tmp / "da-xoa"), "recent": []})
        for duong in ("/api/workspaces", "/api/fs/tree", "/api/sessions"):
            self.assertIsNone(self.vo(duong), duong)
        self.giong("/api/sessions?workspace=all")        # không cần biết dự án đang mở
        (config.STATE / "workspaces.json").unlink()
        self.assertIsNone(self.vo("/api/workspaces"))
        # tệp quy tắc kiểu cũ: Python đổi tên sang tệp mới
        self.ghi_du_an({"active": str(self.ws), "recent": [{"path": str(self.ws)}]})
        self.giong("/api/workspaces")
        (self.ws / "QUY_TAC_RIENG.md").write_text("cũ", encoding="utf-8")
        self.assertIsNone(self.vo("/api/workspaces"))

    def test_ho_so_cong_su_la(self):
        """Phần đầu hồ sơ mà vỏ không chắc PyYAML hiểu ra sao: trường không dùng thì kệ, trường có dùng thì để Python."""
        tep = config.BRAIN / "agents" / "la.md"
        for dau, vo_tra in (("name: A\nngay: 2026-12-08\nso_thuc: 1.5e3\n", True), ("name: 2026-12-08\n", False),
                            ("name: &a X\nrole: *a\n", False), ("name: !!str 5\n", False), ("name: [a, b\n", False),
                            ("name: A\nname: B\n", True), ("goi_y: [1, 2]\n", False), ("skills: {a: 1}\n", True),
                            ("name: 0x1F\n", False), ("name: 1_000\n", False), ("name: 012\n", False), ("name: Yes\nrole: off\n", True),
                            ("name: 1:30\n", False), ("name: .5\n", False), ("name: |\n  hai\n  dòng\n", True)):
            with self.subTest(dau):
                tep.write_text(f"---\n{dau}---\nthân\n", encoding="utf-8")
                if vo_tra:
                    self.giong("/api/agents")
                else:
                    self.assertIsNone(self.vo("/api/agents"))
                    self.assertEqual(self.client.get("/api/agents").status_code, 200)


if __name__ == "__main__":
    unittest.main()
