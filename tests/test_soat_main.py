"""Các lỗi đã soát trong server/main.py (agent, phiên, đính kèm, skill, hạn mức, tự học).
Chạy: .venv\\Scripts\\python -m unittest discover -s tests -p test_soat_main.py"""
import asyncio
import errno
import io
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock

TMP = tempfile.mkdtemp()
os.environ["KURO_STATE_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
os.environ["KURO_BRAINS_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))

from fastapi import HTTPException  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
import config  # noqa: E402
import engine  # noqa: E402
import main as srv_main  # noqa: E402
import store  # noqa: E402


class SoatMainApi(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.keep = (config.ROOT, config.STATE, config.BRAIN, dict(os.environ))
        config.ROOT = self.tmp / "repo"
        config.STATE = self.tmp / "state"
        config.BRAIN = self.tmp / "brain"
        for d in (config.ROOT, config.STATE, config.BRAIN):
            d.mkdir(parents=True, exist_ok=True)
        (config.ROOT / ".env").write_text("", encoding="utf-8")
        for k in [k for k in os.environ if k.startswith("KURO_")]:
            del os.environ[k]
        config.load_runtime()
        store.init()
        # thư mục dự án giả: test không được ghi vào dự án thật của máy
        self.ws = self.tmp / "du-an"
        self.ws.mkdir()
        # hàm thật trả đường dẫn đã resolve(); Temp dạng ngắn 8.3 (KTTCCA~1) mà không resolve thì relative_to lệch
        self.ws = self.ws.resolve()
        p = mock.patch.object(engine, "active_workspace_dir", lambda: self.ws)
        p.start()
        self.addCleanup(p.stop)
        self.client = TestClient(srv_main.app, base_url="http://127.0.0.1:7788", client=("127.0.0.1", 5000))

    def tearDown(self):
        config.ROOT, config.STATE, config.BRAIN = self.keep[0], self.keep[1], self.keep[2]
        os.environ.clear()
        os.environ.update(self.keep[3])
        config.load_runtime()

    # --- agent: slug, frontmatter, trùng mã ---
    def test_vo_rust_tra_trang_giong_python(self):
        """Vỏ Rust tự trả mọi tệp có trong dashboard/ (vo/src/tra_trang.rs), phần còn lại mới tới Python. Hai bên chỉ
        giống nhau khi không đường dẫn nào của máy chủ trùng với một tệp ở đó."""
        trang = Path(srv_main.__file__).resolve().parent.parent / "dashboard"     # config.ROOT đang là thư mục giả
        tep = {"/" + t.relative_to(trang).as_posix() for t in trang.rglob("*") if t.is_file()}
        duong = {r.path for r in srv_main.app.routes if r.name != "ui"}
        self.assertFalse(tep & duong)
        self.assertFalse(sorted(t for t in tep if t.startswith(("/api/", "/ws", "/health", "/__vo/"))))
        # trang phải tự đứng được khi chưa có Internet và chưa có máy chủ: không gọi thư viện, phông chữ từ mạng
        html = (trang / "index.html").read_text(encoding="utf-8")
        self.assertNotRegex(html, r'(?:src|href)="https?://')
        css = (trang / "vendor" / "phong.css").read_text(encoding="utf-8") + (trang / "vendor" / "katex.min.css").read_text(encoding="utf-8")
        self.assertNotIn("http", css.replace("http://www.w3.org", ""))
        for ten in re.findall(r"url\((fonts/[^)]+\.woff2)\)", css):
            self.assertTrue((trang / "vendor" / ten).is_file(), ten)

    def test_may_chu_len_khong_can_thu_vien_claude(self):
        """specs/021: nạp main không được kéo theo engine và thư viện Claude; chúng nạp ở luồng nền sau khi máy chủ lên."""
        ma = ("import sys; sys.path.insert(0, 'server'); import main; "
              "print([m for m in ('engine', 'claude_agent_sdk', 'calc', 'PIL') if m in sys.modules]); print(main.engine.active_workspace_dir.__name__)")
        kq = subprocess.run([sys.executable, "-X", "utf8", "-c", ma], cwd=Path(srv_main.__file__).resolve().parent.parent, capture_output=True,
                            text=True, encoding="utf-8", env={**os.environ, "KURO_STATE_DIR": str(self.tmp / "state-nap")})
        self.assertEqual(kq.stdout.split("\n")[:2], ["[]", "active_workspace_dir"], kq.stderr[-800:])

    def test_slug_khong_thoat_khoi_thu_muc_agents(self):
        for xau in ("", "..", "../claude", "a/b", "..\\x", ".an"):
            if os.name != "nt" and "\\" in xau:
                continue   # dấu \ chỉ là dấu phân cách trên Windows
            with self.assertRaises(HTTPException, msg=xau):
                srv_main._slug_trong_agents(xau)
        self.assertEqual(srv_main._slug_trong_agents("kỹ sư qs"), "kỹ sư qs")   # agent cũ slug có dấu vẫn sửa được

        r = self.client.post("/api/agents", json={"name": "Kẻ lạ", "slug": "../claude", "prompt": "chiếm quyền"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["slug"], "claude")
        self.assertTrue((config.ROOT / "agents" / "claude.md").is_file())
        self.assertFalse((config.ROOT / "claude.md").exists())
        self.assertEqual(self.client.put("/api/agents/.an", json={"name": "x"}).status_code, 400)
        self.assertEqual(self.client.delete("/api/agents/.an").status_code, 400)

    def test_frontmatter_ky_tu_dac_biet_va_trung_slug(self):
        than = {"name": "[BIM] Điều phối", "slug": "bim", "role": "Chuyên trách: QS, QC # ghi chú", "group": "QS",
                "provider": "claude", "model": "sonnet"}
        self.assertEqual(self.client.post("/api/agents", json=than).status_code, 200)
        d = self.client.get("/api/agents/bim").json()
        self.assertEqual((d["name"], d["role"], d["provider"], d["model"]), (than["name"], than["role"], "claude", "sonnet"))
        # tạo trùng mã: 409, không ghi đè
        r = self.client.post("/api/agents", json={"name": "Khác", "slug": "bim"})
        self.assertEqual(r.status_code, 409)
        self.assertEqual(self.client.get("/api/agents/bim").json()["name"], than["name"])

        # sửa: giữ khoá cũ ngoài 9 khoá chuẩn (goi_y), bật/tắt chuan_pkttc
        p = config.BRAIN / "agents" / "bim.md"
        p.write_text(p.read_text(encoding="utf-8").replace("---\n", "---\ngoi_y:\n- Bóc khối lượng\n", 1), encoding="utf-8")
        r = self.client.put("/api/agents/bim", json={"name": "BIM: mới", "role": "a: b", "group": "QS", "chuan_pkttc": True})
        self.assertEqual(r.status_code, 200, r.text)
        meta, _ = engine.agent_persona("bim")
        self.assertEqual((meta["name"], meta["goi_y"], meta["chuan_pkttc"]), ("BIM: mới", ["Bóc khối lượng"], True))
        self.client.put("/api/agents/bim", json={"name": "BIM", "group": "QS", "chuan_pkttc": False})
        self.assertNotIn("chuan_pkttc", engine.agent_persona("bim")[0])

        # đổi tên nhóm sang tên có ':' rồi đổi tiếp (giá trị đã bọc nháy) vẫn đọc được
        self.assertEqual(self.client.post("/api/agent-groups/rename", json={"old_name": "QS", "new_name": "QS: dự toán"}).json()["updated"], 2)
        self.assertEqual(engine.agent_persona("bim")[0]["group"], "QS: dự toán")
        self.client.post("/api/agent-groups/rename", json={"old_name": "QS: dự toán", "new_name": "Khối lượng"})
        self.assertEqual(engine.agent_persona("bim")[0]["group"], "Khối lượng")

    # --- tải gói .skill/.zip ---
    def test_tai_goi_skill_khong_thanh_agent(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("ten-skill/SKILL.md", "---\nname: ten-skill\ndescription: thử\n---\nNội dung")
            z.writestr("ten-skill/README.md", "# tài liệu kèm")
            z.writestr("agents/tro-ly.md", "---\ntype: agent\nname: 'Trợ lý: A'\nslug: 5\nprovider: 7\n---\nXin chào")
        r = self.client.post("/api/agents/upload", files={"file": ("goi.skill", buf.getvalue())})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual([a["slug"] for a in r.json()["agents"]], ["5"])
        self.assertTrue((config.ROOT / "skills" / "ten-skill" / "SKILL.md").is_file())
        self.assertFalse((config.ROOT / "agents" / "skill.md").exists())
        self.assertFalse((config.ROOT / "agents" / "readme.md").exists())
        meta, than = engine.agent_persona("5")
        self.assertEqual((meta["name"], meta["provider"], than), ("Trợ lý: A", "", "Xin chào"))

        # SKILL.md ở gốc zip hoặc '../': không ghi ra ngoài thư mục skills
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("SKILL.md", "goc")
            z.writestr("../SKILL.md", "ngoai")
        self.assertEqual(self.client.post("/api/agents/upload", files={"file": ("bo-cuc.zip", buf.getvalue())}).status_code, 200)
        self.assertTrue((config.ROOT / "skills" / "bo-cuc" / "SKILL.md").is_file())
        self.assertFalse((config.ROOT / "SKILL.md").exists())
        self.assertFalse((config.ROOT / "skills" / "SKILL.md").exists())

        # frontmatter không phải mapping: không 500
        r = self.client.post("/api/agents/upload", files={"file": ("la.md", "---\njust text\n---\nthân".encode("utf-8"))})
        self.assertEqual(r.status_code, 200, r.text)

    # --- phiên, đính kèm, skill ---
    def test_xoa_phien_dung_luot_dang_chay(self):
        async def chay():
            task = asyncio.create_task(asyncio.sleep(60))
            srv_main.session_chat_tasks["phien-x"] = task
            await srv_main.delete_session("phien-x")
            await asyncio.sleep(0)
            return task.cancelled()
        self.assertTrue(asyncio.run(chay()))
        self.assertNotIn("phien-x", srv_main.session_chat_tasks)

    def test_dinh_kem_ten_la_va_khoa_script(self):
        r = self.client.post("/api/upload-file", files={"file": ("a?b*.svg", b"<svg xmlns='http://www.w3.org/2000/svg'><script>1</script></svg>")})
        self.assertEqual(r.status_code, 200, r.text)
        j = r.json()
        self.assertNotRegex(j["filename"], r'[<>:"/\\|?*]')
        self.assertTrue(j["filename"].endswith("_a_b_.svg"))
        self.assertTrue(Path(j["path"]).is_file() and self.ws in Path(j["path"]).parents)
        g = self.client.get(j["url"])
        self.assertEqual(g.status_code, 200)
        self.assertEqual(g.headers.get("content-security-policy"), "sandbox")
        self.assertEqual(g.headers.get("x-content-type-options"), "nosniff")
        (self.ws / ".attachments" / "ban-ve.pdf").write_bytes(b"%PDF-1.4")
        self.assertIsNone(self.client.get("/api/attachments/ban-ve.pdf").headers.get("content-security-policy"))

    def test_skill_hong_khong_lam_sap_danh_sach(self):
        goc = config.BRAIN / ".claude" / "skills"
        for ten, du_lieu in (("utf16", "---\nname: a\n---\n".encode("utf-16")),
                             ("chuoi", b"---\njust text\n---\n"),
                             ("ds", b"---\nname: 5\ndescription: [a, b]\n---\n"),
                             ("tot", "---\nname: Tốt\ndescription: mô tả\n---\n".encode("utf-8"))):
            (goc / ten).mkdir(parents=True)
            (goc / ten / "SKILL.md").write_bytes(du_lieu)
        r = self.client.get("/api/skills")
        self.assertEqual(r.status_code, 200, r.text)
        kq = {s["slug"]: s for s in r.json()}
        self.assertEqual(set(kq), {"utf16", "chuoi", "ds", "tot"})
        self.assertEqual((kq["tot"]["name"], kq["tot"]["desc"], kq["ds"]["name"]), ("Tốt", "mô tả", "5"))

    # --- cây tệp: ranh giới workspace, tệp bí mật, dán, xóa, tìm ---
    def test_thiet_bi_da_ghep_khong_doc_duoc_env(self):
        (config.ROOT / ".env").write_text("# bi-mat", encoding="utf-8")
        xa = TestClient(srv_main.app, base_url="http://192.168.1.5:7788", client=("192.168.1.5", 5000))
        ck = {"cookie": f"kuro_t={config.remote_token()}"}
        self.assertEqual(xa.get("/api/fs/tree", headers=ck).status_code, 200)   # thiết bị đã ghép thật
        self.assertEqual(xa.get("/api/fs/file", params={"path": ".env"}, headers=ck).status_code, 403)
        r = self.client.get("/api/fs/file", params={"path": ".env"})
        self.assertEqual((r.status_code, r.json().get("content")), (200, "# bi-mat"))

    def test_fs_khong_thoat_sang_thu_muc_anh_em(self):
        anh_em = self.tmp / "du-an-2"   # trùng tiền tố tên với workspace "du-an"
        anh_em.mkdir()
        (anh_em / "giu.txt").write_text("x", encoding="utf-8")
        c = self.client
        self.assertEqual(c.post("/api/fs/delete", json={"path": "../du-an-2"}).status_code, 400)
        self.assertEqual(c.post("/api/fs/rename", json={"path": "../du-an-2", "new_name": "mat"}).status_code, 400)
        self.assertEqual(c.post("/api/fs/new-file", json={"parent": "../du-an-2", "name": "la.txt"}).status_code, 400)
        self.assertEqual(c.post("/api/fs/new-folder", json={"parent": "../du-an-2", "name": "la"}).status_code, 400)
        self.assertEqual(c.post("/api/fs/copy", json={"src": "../du-an-2/giu.txt", "dest": ""}).status_code, 400)
        self.assertEqual(c.get("/api/fs/tree", params={"sub": "../du-an-2"}).status_code, 400)
        self.assertEqual(c.get("/api/fs/file", params={"path": str(anh_em / "giu.txt")}).status_code, 404)
        self.assertEqual([p.name for p in anh_em.iterdir()], ["giu.txt"])
        self.assertEqual(list(self.ws.iterdir()), [])

    def test_fs_dan_vao_chinh_no_va_xoa_tep_chi_doc(self):
        (self.ws / "HoSo" / "BanVe").mkdir(parents=True)
        tep = self.ws / "HoSo" / "khoa.txt"
        tep.write_text("x", encoding="utf-8")
        os.chmod(tep, stat.S_IREAD)
        for dich in ("HoSo", "HoSo/BanVe"):
            self.assertEqual(self.client.post("/api/fs/copy", json={"src": "HoSo", "dest": dich}).status_code, 400)
        r = self.client.post("/api/fs/copy", json={"src": "HoSo", "dest": ""})   # dán vào thư mục cha vẫn được
        self.assertEqual((r.status_code, r.json().get("new_name")), (200, "HoSo - Copy"))
        self.assertEqual(self.client.post("/api/fs/delete", json={"path": "HoSo"}).status_code, 200)
        self.assertFalse((self.ws / "HoSo").exists())

    def test_cay_tep_con_hien_khi_mot_muc_stat_loi(self):
        (self.ws / "hong.tmp").write_text("x", encoding="utf-8")
        (self.ws / "tot.txt").write_text("xy", encoding="utf-8")
        that = Path.stat

        def stat_gia(p, **kw):
            if p.name == "hong.tmp":
                raise OSError(errno.ENOENT, "tệp vừa bị xóa")
            return that(p, **kw)

        with mock.patch.object(Path, "stat", stat_gia):
            r = self.client.get("/api/fs/tree")
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual({i["name"]: i["size"] for i in r.json()["items"]}, {"hong.tmp": None, "tot.txt": 2})

    def test_tim_tep_dung_sau_han_gio(self):
        (self.ws / "a").mkdir()
        (self.ws / "a" / "tim-toi.txt").write_text("x", encoding="utf-8")
        kq = srv_main.search_fs("tim-toi")
        self.assertEqual((kq["truncated"], len(kq["items"])), (False, 1))
        dong_ho = iter([0])
        with mock.patch.object(srv_main.time, "monotonic", lambda: next(dong_ho, 100)):
            kq = srv_main.search_fs("tim-toi")
        self.assertEqual((kq["truncated"], kq["items"]), (True, []))

    def test_mo_workspace_khong_tao_thu_muc_tren_kho_mang(self):
        moi = self.tmp / "go-nham"
        with mock.patch.object(config, "la_kho_mang", lambda p: True):
            r = self.client.post("/api/workspaces/open", json={"path": str(moi)})
        self.assertEqual(r.status_code, 404, r.text)
        self.assertFalse(moi.exists())

    # --- lượt chat và nén phiên ---
    def test_luot_cu_khong_go_nham_luot_moi_va_chan_khi_dang_nen(self):
        async def chat_gia(*_a, **_k):
            await asyncio.sleep(60)

        def doi(w, loai):
            while True:
                m = w.receive_json()
                if m.get("type") == loai:
                    return m

        # địa chỉ đầy đủ: websocket_connect("/ws") gửi Host "testserver", bị is_local chặn
        with mock.patch.object(engine, "chat", chat_gia), \
                self.client.websocket_connect("ws://127.0.0.1:7788/ws") as w:
            w.send_json({"text": "câu 1"})
            sid = doi(w, "session")["id"]
            w.send_json({"text": "câu 2", "session": sid})   # hủy lượt 1, đăng ký lượt 2
            doi(w, "turn_stopped")
            w.send_json({"type": "ping"})
            doi(w, "pong")                                   # tới đây finally của lượt 1 đã chạy
            task = srv_main.session_chat_tasks.get(sid)
            self.assertTrue(task is not None and not task.done())   # lượt 2 còn trong sổ: nút Dừng còn tác dụng
            srv_main.dang_nen.add(sid)
            self.addCleanup(srv_main.dang_nen.discard, sid)
            w.send_json({"text": "câu 3", "session": sid})
            self.assertIn("đang nén", doi(w, "turn_error")["error"])
            self.assertIs(srv_main.session_chat_tasks.get(sid), task)   # không mở lượt mới giữa lúc nén
            w.send_json({"type": "stop", "session": sid})
            doi(w, "turn_stopped")

    def test_cau_hoi_dau_kem_parent(self):
        """specs/015: phiên mới gửi kèm mã phiên mẹ thì thành phiên con; phiên đã có thì không đổi mẹ."""
        async def chat_gia(*_a, **_k):
            return "xong"

        def doi(w, loai):
            while True:
                m = w.receive_json()
                if m.get("type") == loai:
                    return m

        me = store.ensure(None, title="mẹ")
        with mock.patch.object(engine, "chat", chat_gia), \
                self.client.websocket_connect("ws://127.0.0.1:7788/ws") as w:
            w.send_json({"text": "việc con", "parent": me})
            con = doi(w, "session")["id"]
            doi(w, "session_saved")
            w.send_json({"text": "câu 2", "session": me, "parent": con})
            doi(w, "session_saved")
        self.assertEqual(store.get(con)["parent"], me)
        self.assertEqual(store.get(me)["parent"], "")

    def test_mo_phien_con_tu_the_goi_y(self):
        """specs/015: nút "Mở phiên": phiên con cùng thư mục, bộ não, model với phiên mẹ, có parent, lượt đầu được chạy;
        không phát user_message (tin đó kéo máy đang xem phiên mẹ sang cộng sự của phiên con)."""
        goi, phat = [], []

        async def chat_gia(sid, text, **k):
            goi.append((sid, text, k.get("provider"), k.get("model"), store.normalize_workspace(k.get("workspace"))))
            return "xong"

        async def phat_gia(tin):
            phat.append(tin)

        me = store.ensure(None, title="mẹ", workspace=TMP, model="gpt-x", provider="chatgpt")

        async def chay():
            con = await srv_main.mo_phien_con(me, "Bóc thép trụ T2", "Theo KC-05, xuất Excel")
            await srv_main.session_chat_tasks[con]
            return con

        with mock.patch.object(engine, "chat", chat_gia), mock.patch.object(srv_main.manager, "broadcast", phat_gia):
            con = asyncio.run(chay())
        sc = store.get(con)
        self.assertEqual((sc["parent"], sc["title"], sc["provider"], sc["model"], sc["workspace"], sc["agent_tay"]),
                         (me, "Bóc thép trụ T2", "chatgpt", "gpt-x", store.normalize_workspace(TMP), 0))
        self.assertEqual(goi, [(con, "Bóc thép trụ T2\n\nTheo KC-05, xuất Excel", "chatgpt", "gpt-x", store.normalize_workspace(TMP))])
        self.assertEqual([t["type"] for t in phat], ["session", "turn_complete", "session_saved", "bao_phien_con"])
        self.assertNotIn(con, srv_main.session_chat_tasks)          # lượt xong thì tự gỡ khỏi bảng đang chạy
        self.assertEqual(self.client.post(f"/api/sessions/{me}/con", json={"tieu_de": " ", "noi_dung": "x"}).status_code, 400)
        self.assertEqual(self.client.post("/api/sessions/khong-co/con", json={"tieu_de": "a", "noi_dung": "x"}).status_code, 404)

    def test_gom_phien_vao_nhom(self):
        """specs/019: gom phiên có sẵn vào nhóm mới, chuyển ra, không thành vòng, không đổi giờ dùng của phiên."""
        def xep(**k):
            return self.client.post("/api/sessions/xep-nhom", json=k)

        self.enterContext(mock.patch.object(config, "ROOT", ROOT))      # cần vo/kuro-vo.exe thật
        a, b, c = [store.ensure(None, title=t, workspace=TMP) for t in "abc"]
        khac = store.ensure(None, title="khác", workspace=os.path.join(TMP, "du-an-khac"))
        gio = store.get(a)["updated"]
        r = xep(phien=[a, b], ten_moi="  Dựng   hệ thống ", workspace=TMP)
        self.assertEqual(r.status_code, 200, r.text)
        nhom = r.json()["vao"]
        self.assertEqual((store.get(nhom)["title"], store.get(a)["parent"], store.get(b)["parent"], store.get(c)["parent"]), ("Dựng hệ thống", nhom, nhom, ""))
        self.assertEqual(store.get(a)["updated"], gio)
        self.assertEqual(xep(phien=[c], vao=a).json()["doi"], [c])
        for sai in ({"phien": [nhom], "vao": c}, {"phien": [a], "vao": a}, {"phien": [khac], "vao": nhom}, {"phien": ["mat"], "vao": nhom}):
            self.assertEqual(xep(**sai).status_code, 409, sai)
        so = len(store.sessions(limit=500))
        self.assertEqual(xep(phien=["mat"], ten_moi="nhóm hỏng", workspace=TMP).status_code, 409)
        self.assertEqual(len(store.sessions(limit=500)), so)           # gom hỏng không để lại nhóm rỗng
        self.assertEqual(xep(phien="a", vao=nhom).status_code, 400)
        self.assertEqual(xep(phien=[a], vao="").status_code, 200)
        self.assertEqual((store.get(a)["parent"], store.get(c)["parent"]), ("", a))   # phiên con đi theo phiên mẹ
        with mock.patch.object(srv_main.phien_con.chon_vo, "ban_sao", side_effect=PermissionError("bị chặn")):
            self.assertEqual(xep(phien=[a], vao=nhom).status_code, 503)
        self.assertEqual(store.get(a)["parent"], "")

    def test_nhom_cu_nam_ngoai_gioi_han_van_du(self):
        """specs/019: phiên tổng lâu không dùng nằm ngoài `limit` vẫn có trong danh sách, kẻo cả nhóm vỡ thành phiên rời."""
        nhom = store.ensure(None, title="nhóm cũ", workspace=TMP)
        con = store.ensure(None, title="con", workspace=TMP)
        store.dat_parent(con, nhom)
        store._q("UPDATE sessions SET updated=1 WHERE id=?", (nhom,))
        store._q("UPDATE sessions SET updated=? WHERE id=?", (time.time() + 9e6, con))
        self.addCleanup(store.delete_session, con)
        self.assertEqual([s["id"] for s in store.sessions(limit=1)], [con, nhom])
        self.assertEqual(len(store.sessions(limit=1, workspace=TMP)), 1)

    def test_tu_mo_phien_con_khi_noi_ro(self):
        """specs/015 giai đoạn 3: câu người dùng nói rõ "tách phiên riêng" thì các gợi ý của lượt đó được mở luôn;
        câu thường, công tắc tắt, hay lượt đầu của chính phiên con (Kuro mở) thì không."""
        ds = [{"tieu_de": "Việc A", "noi_dung": "làm A"}, {"tieu_de": "Việc B", "noi_dung": "làm B"}]
        mo = []

        async def chat_gia(sid, text, emit=None, **_k):
            await emit({"type": "de_xuat_phien", "ds": ds})
            return "xong"

        async def mo_gia(me, tieu_de, noi_dung):
            mo.append((me, tieu_de, noi_dung))
            return "con-gia"

        async def phat_gia(_tin):
            pass

        me = store.ensure(None, title="mẹ tự mở", provider="chatgpt")

        def chay(cau, bat="1", me_cua_luot=""):
            mo.clear()
            with mock.patch.dict(os.environ, {"KURO_PHIEN_CON": bat}):
                asyncio.run(srv_main._chay_luot(me, cau, "kuro-core", TMP, "chatgpt", "", me=me_cua_luot))
            return list(mo)

        with mock.patch.object(engine, "chat", chat_gia), mock.patch.object(srv_main, "mo_phien_con", mo_gia), \
                mock.patch.object(srv_main.manager, "broadcast", phat_gia):
            self.assertEqual(chay("tách hai việc này ra phiên riêng"), [(me, "Việc A", "làm A"), (me, "Việc B", "làm B")])
            self.assertEqual(chay("làm hai việc này giúp anh"), [])
            self.assertEqual(chay("chạy song song nhé", bat="0"), [])
            self.assertEqual(chay("Việc con\n\ncó thể mở phiên con nếu cần", me_cua_luot="phien-ong"), [])

    def test_gioi_han_phien_con_va_dong_bao(self):
        """specs/015 giai đoạn 3: quá 3 phiên con đang chạy thì từ chối kèm lời báo; lượt đầu của phiên con xong thì phiên mẹ
        có đúng một dòng báo (Kuro ghi, không gọi AI), lượt sau của phiên con không báo nữa."""
        phat = []

        async def chat_gia(sid, text, emit=None, **_k):
            if "tách" in text:
                await emit({"type": "de_xuat_phien", "ds": [{"tieu_de": "Việc thừa", "noi_dung": "x"}]})
            if "hỏng" in text:
                await emit({"type": "error", "text": "hết hạn mức"})
            if "sập" in text:
                raise RuntimeError("sập")
            return "xong"

        async def phat_gia(tin):
            phat.append(tin)

        def bao(sid):
            return [m for m in store.messages(sid) if (m.get("meta") or {}).get("bao_con")]

        me = store.ensure(None, title="mẹ báo", provider="chatgpt")

        async def chay():
            con = await srv_main.mo_phien_con(me, "Bóc thép T2", "Theo KC-05")
            await srv_main.session_chat_tasks[con]
            await asyncio.sleep(0)
            mot = len(bao(me))
            await srv_main._chay_luot(con, "câu thứ hai", "kuro-core", TMP, "chatgpt", "")
            for viec in ("Việc hỏng", "Việc sập"):   # phiên con lỗi giữa chừng hoặc sập hẳn: báo là gặp lỗi, không báo "đã xong"
                c = await srv_main.mo_phien_con(me, viec, "x")
                await srv_main.session_chat_tasks[c]
            hai_loi = [m["text"] for m in bao(me)][1:]
            # 3 phiên con đang chạy: nút "Mở phiên" bị từ chối, tự mở thì ghi lời báo vào phiên mẹ
            treo = [asyncio.create_task(asyncio.sleep(60), name="phien-con") for _ in range(3)]
            for i, t in enumerate(treo):
                c = store.ensure(None, title=f"con treo {i}")
                store.dat_parent(c, me)
                srv_main.session_chat_tasks[c] = t
            try:
                with self.assertRaises(HTTPException) as loi:
                    await srv_main.mo_phien_con(me, "Việc thứ tư", "x")
                await srv_main._chay_luot(me, "tách ra phiên riêng", "kuro-core", TMP, "chatgpt", "")
            finally:
                for c, t in list(srv_main.session_chat_tasks.items()):
                    if t in treo:
                        t.cancel()
                        srv_main.session_chat_tasks.pop(c, None)
            return con, mot, loi.exception.status_code, hai_loi

        with mock.patch.object(engine, "chat", chat_gia), mock.patch.object(srv_main.manager, "broadcast", phat_gia):
            con, mot, ma_loi, hai_loi = asyncio.run(chay())
        self.assertEqual(hai_loi, ['Phiên con "Việc hỏng" gặp lỗi, mở ra xem.', 'Phiên con "Việc sập" gặp lỗi, mở ra xem.'])
        ds = [m for m in bao(me) if "gặp lỗi" not in m["text"]]
        self.assertEqual((mot, ma_loi, len(ds)), (1, 409, 2))
        self.assertEqual((ds[0]["role"], ds[0]["meta"]["bao_con"], ds[0]["text"]),
                         ("assistant", {"id": con, "tieu_de": "Bóc thép T2"}, 'Phiên con "Bóc thép T2" đã xong.'))
        self.assertIn("Việc thừa", ds[1]["text"])
        self.assertIn("3 phiên con", ds[1]["text"])
        self.assertEqual(bao(con), [])
        self.assertEqual([t["con"] for t in phat if t["type"] == "bao_phien_con" and "gặp lỗi" not in t["text"]], [con, ""])

    def test_nen_phien_khong_chay_chong(self):
        trong = []

        async def nen_gia(sid):
            trong.append((sid in srv_main.dang_nen, await srv_main.session_compact(sid)))
            return {"ok": False, "error": "giả"}

        with mock.patch.object(engine, "nen_phien", nen_gia):
            self.assertEqual(asyncio.run(srv_main.session_compact("phien-n"))["error"], "giả")
        self.assertTrue(trong[0][0])
        self.assertIn("đang nén", trong[0][1]["error"])   # lần nén thứ hai bị từ chối, không gọi AI lần nữa
        self.assertNotIn("phien-n", srv_main.dang_nen)


class SoatMainNen(unittest.TestCase):
    def test_claude_usage_cache_ket_qua_rong_va_loi(self):
        giu = dict(srv_main._USAGE)
        self.addCleanup(lambda: srv_main._USAGE.update(giu))
        lan = []

        def run_gia(_coro):
            lan.append(1)
            if len(lan) == 2:
                raise RuntimeError("CLI lỗi")
            return "không có hạn mức theo gói"

        # wait_for giả đóng coroutine go() (không bật Claude CLI); print giả vì console test có thể không phải UTF-8
        with mock.patch.object(srv_main.asyncio, "run", run_gia),                 mock.patch.object(srv_main.asyncio, "wait_for", lambda c, _t: c.close()),                 mock.patch("builtins.print"):
            srv_main._USAGE.update(t=0.0, v=None)
            self.assertIsNone(srv_main._claude_usage())
            self.assertIsNone(srv_main._claude_usage())          # kết quả rỗng cũng được cache
            self.assertEqual(len(lan), 1)
            srv_main._USAGE.update(t=0.0, v={"session": (10.0, "")})
            self.assertEqual(srv_main._claude_usage(), {"session": (10.0, "")})   # lỗi: giữ số cũ
            srv_main._claude_usage()                              # trong 60 giây không chạy lại
            self.assertEqual(len(lan), 2)
            self.assertLess(time.time() - srv_main._USAGE["t"], 300)

    def test_do_messages_nho_ca_lan_loi(self):
        giu = dict(srv_main._CTX_MSG)
        self.addCleanup(lambda: (srv_main._CTX_MSG.clear(), srv_main._CTX_MSG.update(giu)))
        lan = []

        def run_gia(_coro):
            lan.append(1)
            raise RuntimeError("mất mạng")

        with mock.patch.object(srv_main.asyncio, "run", run_gia), \
                mock.patch.object(srv_main.asyncio, "wait_for", lambda c, _t: c.close()), \
                mock.patch("builtins.print"):
            for _ in range(2):
                self.assertIsNone(srv_main._real_messages_tokens("claude", "", "kuro-core", TMP, "conv-soat", 3))
        self.assertEqual(len(lan), 1)   # lần lỗi cũng được nhớ: không sinh thêm tiến trình Claude Code

    def test_o_mang_mat_ket_noi_chi_kiem_mot_lan(self):
        srv_main._O_MANG_OK.clear()
        self.addCleanup(srv_main._O_MANG_OK.clear)
        lan = []
        with mock.patch.object(srv_main.giao_viec, "vao_duoc", lambda p, han=3.0: lan.append(p) or False), \
                mock.patch.object(Path, "is_file", return_value=False) as la_tep:
            kq = srv_main._extract_chat_artifacts(
                [], Path(tempfile.mkdtemp()), [r"\\may-gia-kuro\kho\a.xlsx", r"\\may-gia-kuro\kho\b.xlsx"])
        self.assertEqual((kq, len(lan), la_tep.call_count), ([], 1, 0))   # không thử từng đường dẫn UNC

    def test_tu_hoc_loop_toi_da_3_lan_hong_moi_ngay(self):
        class Dung(Exception):
            pass

        goi, dong_ho, vong = [], [time.time()], [0]

        async def tu_hoc_gia():
            goi.append(1)
            return {"loi": "AI không trả JSON"}

        async def ngu_gia(_giay):
            vong[0] += 1
            dong_ho[0] += 1801   # mỗi vòng qua luôn 30 phút chờ sau lỗi
            if vong[0] > 8:
                raise Dung

        with mock.patch.object(srv_main.bo_nao, "tu_hoc", tu_hoc_gia), \
                mock.patch.object(srv_main.bo_nao, "trang_thai_tu_hoc", lambda: {}), \
                mock.patch.object(srv_main.asyncio, "sleep", ngu_gia), \
                mock.patch.object(srv_main.time, "time", lambda: dong_ho[0]), \
                mock.patch.dict(os.environ, {"KURO_TU_HOC": "00:00"}):
            with self.assertRaises(Dung):
                asyncio.run(srv_main.tu_hoc_loop())
        self.assertEqual(len(goi), 3)

    def test_tu_hoc_ngay_bao_409_khi_dang_hoc(self):
        asyncio.run(srv_main._TU_HOC_LOCK.acquire())
        self.addCleanup(srv_main._TU_HOC_LOCK.release)
        client = TestClient(srv_main.app, base_url="http://127.0.0.1:7788", client=("127.0.0.1", 5000))
        with mock.patch.object(srv_main.bo_nao, "tu_hoc", side_effect=AssertionError("không được gọi AI")):
            self.assertEqual(client.post("/api/bo-nao/tu-hoc").status_code, 409)


class CongSuChoLuot(unittest.TestCase):
    """specs/014: hội thoại mới thì tự chọn hoặc theo tên gửi lên, hội thoại cũ luôn giữ cộng sự; đổi qua API."""

    def test_moi_cu_doi(self):
        f = srv_main._cong_su_cho_luot
        self.assertEqual(f("auto", None, "Kiểm tra dự toán hạng mục cống hộp"), "ky-su-qs")
        self.assertEqual(f("", None, "Chào em"), "kuro-core")
        self.assertEqual(f("auto", {"agent": "ky-su-qaqc"}, "Kiểm tra dự toán hạng mục cống hộp"), "ky-su-qaqc")
        self.assertEqual(f("", {"agent": None}, "Kiểm tra dự toán"), "kuro-core")
        self.assertEqual(f("ky-su-trac-dia", {"agent": "ky-su-qaqc"}, "Kiểm tra dự toán"), "ky-su-qaqc")
        self.assertEqual(f("ky-su-trac-dia", None, "Kiểm tra dự toán"), "ky-su-trac-dia")
        # hội thoại Kuro tự chọn (agent_tay = 0): tự đổi khi câu hỏi rõ là việc của cộng sự khác; đã ghim thì giữ
        self.assertEqual(f("auto", {"agent": "kuro-core", "agent_tay": 0}, "Kiểm tra dự toán hạng mục cống hộp"), "ky-su-qs")
        self.assertEqual(f("", {"agent": "ky-su-qs", "agent_tay": 0}, "Thế còn phần móng thì sao?"), "ky-su-qs")
        self.assertEqual(f("", {"agent": "kuro-core", "agent_tay": 1}, "Kiểm tra dự toán hạng mục cống hộp"), "kuro-core")

    def test_api_doi_cong_su(self):
        store.init()
        sid = store.ensure(None, title="thử đổi", agent="ky-su-qs")
        client = TestClient(srv_main.app, base_url="http://127.0.0.1:7788", client=("127.0.0.1", 5000))
        self.assertEqual(client.post(f"/api/sessions/{sid}/agent", json={"agent": "khong-co"}).status_code, 400)
        self.assertEqual(client.post("/api/sessions/khong-co/agent", json={"agent": "ky-su-qaqc"}).status_code, 404)
        self.assertEqual(client.post(f"/api/sessions/{sid}/agent", json={"agent": "ky-su-qaqc"}).status_code, 200)
        self.assertEqual(store.get(sid)["agent"], "ky-su-qaqc")
        self.assertEqual(srv_main._cong_su_cho_luot("auto", store.get(sid), "Kiểm tra dự toán"), "ky-su-qaqc")
        # "auto" = bỏ ghim: giữ cộng sự đang có, lượt sau được tự đổi; chọn tay lại thì ghim lại
        self.assertEqual(client.post(f"/api/sessions/{sid}/agent", json={"agent": "auto"}).json(),
                         {"ok": True, "agent": "ky-su-qaqc", "tay": False})
        self.assertEqual(store.get(sid)["agent_tay"], 0)
        self.assertEqual(srv_main._cong_su_cho_luot("auto", store.get(sid), "Kiểm tra dự toán hạng mục cống hộp"), "ky-su-qs")
        client.post(f"/api/sessions/{sid}/agent", json={"agent": "ky-su-qaqc"})
        self.assertEqual(store.get(sid)["agent_tay"], 1)
        self.assertEqual(store.get(store.ensure(None, title="phiên kiểu cũ"))["agent_tay"], 1)   # Telegram, lịch hẹn: ghim


class PhienCon(unittest.TestCase):
    """specs/015 giai đoạn 1: phiên con ghi mã phiên mẹ; xoá mẹ thì con thành phiên thường."""

    def _ds(self):
        return {s["id"]: s for s in store.sessions(limit=500, agent="all", workspace="all")}

    def test_parent_luu_va_xoa_me(self):
        store.init()
        me, con, chau = (store.ensure(None, title=t) for t in ("mẹ", "con", "cháu"))
        self.assertEqual(self._ds()[con]["parent"], "")     # phiên thường (và phiên cũ trước bản này): rỗng
        store.dat_parent(con, me)
        store.dat_parent(chau, con)
        store.dat_parent(me, "khong-co")                    # mẹ không tồn tại: bỏ qua
        store.dat_parent(me, me)                            # không tự làm mẹ mình
        ds = self._ds()
        self.assertEqual([ds[me]["parent"], ds[con]["parent"], ds[chau]["parent"]], ["", me, con])
        client = TestClient(srv_main.app, base_url="http://127.0.0.1:7788", client=("127.0.0.1", 5000))
        self.assertEqual(client.delete(f"/api/sessions/{me}").status_code, 200)
        ds = self._ds()
        self.assertNotIn(me, ds)
        self.assertEqual([ds[con]["parent"], ds[chau]["parent"]], ["", con])   # con trồi lên, cháu vẫn dưới con


if __name__ == "__main__":
    unittest.main()
