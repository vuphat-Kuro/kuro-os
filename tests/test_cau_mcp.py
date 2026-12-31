"""Cầu nối MCP bằng Rust cho Codex/Antigravity (specs/017, giai đoạn B): trả lời như bản Python, Kuro tắt thì vẫn chạy."""
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

GOC = Path(__file__).resolve().parent.parent
# Đặt TRƯỚC khi nạp mã Kuro: chạy chung bộ test, tệp nào nạp config trước thì mọi test sau dùng state và não của tệp đó
for _k in ("KURO_STATE_DIR", "KURO_BRAINS_DIR"):
    os.environ[_k] = tempfile.mkdtemp()
sys.path.insert(0, str(GOC / "server"))
import chon_vo  # noqa: E402
import kuro_mcp  # noqa: E402

CHAO = [{"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}},
        {"method": "notifications/initialized"}]
LIET_KE = {"id": 2, "method": "tools/list"}


def goi(so, cong_cu, /, **doi_so):
    return {"id": so, "method": "tools/call", "params": {"name": cong_cu, "arguments": doi_so}}


class May:
    """Máy chủ Kuro thật trên một cổng trống, không bật vòng nền."""
    def __init__(self, app):
        import uvicorn
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        self.cong = s.getsockname()[1]
        self.uv = uvicorn.Server(uvicorn.Config(app, lifespan="off", log_level="critical"))
        self.luong = threading.Thread(target=self.uv.run, kwargs={"sockets": [s]}, daemon=True)
        self.luong.start()
        while not self.uv.started:
            time.sleep(0.02)

    def tat(self):
        self.uv.should_exit = True
        self.luong.join(10)


class AI:
    """Đóng vai Codex: bật lệnh MCP trong thư mục dự án, hỏi từng câu."""
    def __init__(self, lenh, noi):
        moi_truong = {k: v for k, v in os.environ.items() if k != "KURO_PORT"}
        c = kuro_mcp.config     # cùng state và não với máy chủ trong test
        moi_truong |= {"KURO_STATE_DIR": str(c.STATE), "KURO_BRAINS_DIR": str(c.BRAIN.parent)}
        self.p = subprocess.Popen([str(x) for x in lenh], cwd=noi, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=moi_truong)

    def hoi(self, *tin):
        ra = []
        for t in tin:
            self.p.stdin.write((json.dumps({"jsonrpc": "2.0", **t}) + "\n").encode())
            self.p.stdin.flush()
            if "id" in t:
                ra.append(json.loads(self.p.stdout.readline()))
        return ra

    def dong(self):
        self.p.stdin.close()
        thua = self.p.stdout.read()
        self.p.stdout.close()
        return self.p.wait(30), thua


@unittest.skipUnless(os.name == "nt", "kuro-vo.exe chỉ chạy trên Windows")
class CauMCP(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        tam = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tam.cleanup)
        self.duan = Path(tam.name).resolve() / "Dự án Cầu A"
        self.duan.mkdir()
        self.exe = chon_vo.cau_mcp(GOC)
        self.assertIsNotNone(self.exe)
        self.python = [GOC / ".venv/Scripts/python.exe", GOC / "server/kuro_mcp.py"]

    def ai(self, lenh):
        a = AI(lenh, self.duan)
        self.addCleanup(a.p.kill)
        return a

    def kuro(self, app=None):
        if app is None:
            import main
            app = main.app
        m = May(app)
        self.addCleanup(m.tat)
        return m

    def test_tra_loi_nhu_ban_python(self):
        (self.duan / "a.txt").write_text("x", encoding="utf-8")
        cau = [*CHAO, LIET_KE, {"id": 3, "method": "ping"}, {"id": "bốn", "method": "la/lam"},
               goi(5, "tinh_python", code="import os; print(os.getcwd(), 12*6*94, 'mố')", muc_dich="thử"),
               goi(6, "khong_co"), goi(7, "tinh_python"), goi(8, "doc_skill_nganh", ten="khong-co"), goi(9, "doc_skill", skill="khong-co"),
               goi(10, "tinh_python", code=r"import os; os.remove(r'\\phuongthanhtranconsin.data.com\12.KỸ THUẬT THI CÔNG\a.xlsx')"),
               goi(11, "tien_do", buoc=[{"ten": "Đọc", "trang_thai": "xong"}]), goi(12, "phong_to_pdf", pdf="khong-co.pdf", trang=1, vung="0,0,1,1"),
               goi(13, "chay_ma_kho", skill="khong-co", tep="a.py"), goi(14, "luu_khoi_luong", ten="kl", bang=[], nguon=""),
               goi(15, "tinh_nhanh", bai="q = 12  # kN/m\nM = q*8**2/8")]
        rust, py = self.ai([self.exe, "mcp", self.kuro().cong]), self.ai(self.python)
        a, b = rust.hoi(*cau), py.hoi(*cau)
        for x in (a, b):
            x[0]["result"].pop("capabilities")                     # Rust chỉ khai công cụ; Python khai thêm prompts, resources rỗng
        gon = lambda x: json.loads(re.sub(r"\d{8}-\d{6}-\d{6}", "GIO", json.dumps(x, ensure_ascii=False)))
        for x, y in zip(gon(a), gon(b)):
            self.assertEqual(x, y)
        self.assertEqual(len(a[1]["result"]["tools"]), 13)
        chu = lambda i: a[i]["result"]["content"][0]["text"]
        self.assertIn("6768 mố", chu(4))
        self.assertIn(str(self.duan / "tinh-toan"), chu(4))       # lưu vào dự án của phiên, không phải thư mục Kuro
        self.assertEqual(chu(9), kuro_mcp.config.TU_CHOI_XOA_KHO)
        self.assertEqual(rust.dong(), (0, b""))
        py.dong()

    def test_kuro_tat_hoac_ban_cu_thi_dung_python(self):
        import fastapi
        trong = socket.socket()
        trong.bind(("127.0.0.1", 0))                                # cổng có chủ nhưng không nghe
        self.addCleanup(trong.close)
        ds = [self.ai([self.exe, "mcp", c]) for c in (trong.getsockname()[1], self.kuro(fastapi.FastAPI()).cong)]
        for a in ds:
            chao, lk, tinh = a.hoi(*CHAO, LIET_KE, goi(3, "tinh_python", code="print(2+3)"))
            self.assertEqual((chao["id"], len(lk["result"]["tools"])), (1, 13))
            self.assertIn(str(self.duan / "tinh-toan"), tinh["result"]["content"][0]["text"])
            self.assertEqual(a.dong(), (0, b""))

    def test_kuro_tat_giua_phien(self):
        m = self.kuro()
        a = self.ai([self.exe, "mcp", m.cong])
        a.hoi(*CHAO, LIET_KE)
        m.tat()
        self.assertIn("5", a.hoi(goi(3, "tinh_python", code="print(2+3)"))[0]["result"]["content"][0]["text"])
        self.assertEqual(a.dong(), (0, b""))                        # không lộ câu chào thứ hai

    def test_dut_giua_lenh_thi_bao_loi_khong_goi_lai(self):
        s = socket.create_server(("127.0.0.1", 0))
        self.addCleanup(s.close)
        nhan = []

        def nghe():
            k, _ = s.accept()
            nhan.append(k.recv(65536))
            k.close()
        threading.Thread(target=nghe, daemon=True).start()
        a = self.ai([self.exe, "mcp", s.getsockname()[1]])
        tra = a.hoi(goi(3, "ghi_nho", chu_de="x", noi_dung="y"))[0]
        self.assertEqual((tra["id"], tra["error"]["code"], len(nhan)), (3, -32603, 1))
        self.assertEqual(a.dong(), (0, b""))

    def test_chi_may_nay_va_khong_cho_trang_la(self):
        import main
        from fastapi.testclient import TestClient
        than = {"thu_muc": str(self.duan), "tin": {"jsonrpc": "2.0", **LIET_KE}}
        nay = TestClient(main.app, base_url="http://127.0.0.1", client=("127.0.0.1", 5))
        self.assertEqual(nay.post("/api/mcp", json=than).status_code, 200)
        self.assertEqual(nay.post("/api/mcp", json=than, headers={"Origin": "https://la.com"}).status_code, 403)
        xa = TestClient(main.app, base_url="http://192.168.1.5", client=("192.168.1.9", 5), cookies={"kuro_t": main.config.remote_token()})
        self.assertEqual(xa.post("/api/mcp", json=than).status_code, 403)       # điện thoại đã ghép cũng không

    def test_giao_viec_tep_theo_du_an(self):
        with mock.patch.object(kuro_mcp.giao_viec_mod, "tra_loi", return_value="ok") as g:
            kuro_mcp.tra_loi_rpc(goi(1, "giao_viec", hanh_dong="gui", tep=["ho-so/a.xlsx", r"D:\b.xlsx", " "]), str(self.duan))
        self.assertEqual(g.call_args.kwargs["tep"], [str(self.duan / "ho-so/a.xlsx"), r"D:\b.xlsx"])
        self.assertIsNone(kuro_mcp.THU_MUC.get())

    def test_mcp_ban_1(self):
        from mcp.types import TextContent
        khoi = [TextContent(type="text", text="a")]
        for tra, mong in ((khoi, None), ((khoi, {"result": "a"}), {"result": "a"})):
            with mock.patch.object(kuro_mcp.srv, "call_tool", mock.AsyncMock(return_value=tra)):
                kq = kuro_mcp.tra_loi_rpc(goi(1, "tien_do"), str(self.duan))["result"]
            self.assertEqual((kq["content"], kq["isError"], kq.get("structuredContent")), ([{"type": "text", "text": "a"}], False, mong))

    def test_chon_rust_hay_python(self):
        import cli_engines
        self.assertEqual(cli_engines.lenh_kuro_mcp(7799), [str(self.exe), "mcp", "7799"])
        self.assertIn(f'mcp_servers.kuro.args=["mcp", "{cli_engines.config.PORT}"]', cli_engines.kuro_mcp_args())
        goc = self.duan / "kuro"
        (goc / "vo").mkdir(parents=True)
        self.assertIsNone(chon_vo.cau_mcp(goc))                      # thiếu tệp
        (goc / "vo" / "kuro-vo.exe").write_bytes(b"MZ hong")
        self.assertIsNone(chon_vo.cau_mcp(goc))                      # tệp hỏng hoặc bị chặn
        with mock.patch.object(chon_vo, "cau_mcp", return_value=None):
            self.assertTrue(cli_engines.lenh_kuro_mcp(7799)[1].endswith("kuro_mcp.py"))
            self.assertIn("kuro_mcp.py", " ".join(cli_engines.kuro_mcp_args()))

    def test_thay_ban_moi_khi_ban_cu_dang_chay(self):
        goc = self.duan / "kuro"
        (goc / "vo").mkdir(parents=True)
        (goc / "app_desktop.py").touch()
        tep = goc / "vo" / "kuro-vo.exe"
        tep.write_bytes(self.exe.read_bytes())
        dich = chon_vo.cau_mcp(goc)
        a = self.ai([dich, "mcp", 1])
        tep.write_bytes(self.exe.read_bytes() + b"\0")               # bản mới, vẫn chạy được
        self.assertEqual(chon_vo.cau_mcp(goc), dich)
        self.assertEqual(dich.read_bytes(), tep.read_bytes())
        a.p.stdin.close()
        a.p.stdout.close()
        a.p.wait(10)


if __name__ == "__main__":
    unittest.main()
