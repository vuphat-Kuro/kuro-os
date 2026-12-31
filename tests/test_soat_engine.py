"""Soát lỗi nhóm ENGINE (engine, cli_engines, calc, token_stats, dinh_tuyen, tiet_kiem). Không gọi AI, không đụng kho mạng.
Chạy: .venv\\Scripts\\python -m unittest discover -s tests -p test_soat_engine.py"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

TMP = tempfile.mkdtemp()
os.environ["KURO_STATE_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
os.environ["KURO_BRAINS_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))

import config  # noqa: E402
import calc  # noqa: E402
import cli_engines  # noqa: E402
import dinh_tuyen  # noqa: E402
import engine  # noqa: E402
import store  # noqa: E402
import tiet_kiem  # noqa: E402
import token_stats  # noqa: E402

MAY = "phuongthanhtranconsin.data.com"   # chỉ dùng làm CHỮ để thử hàng rào, không truy cập


def _con(ma: str) -> list[str]:
    return [sys.executable, "-c", ma]


async def _chay_cli(ma: str, stdin: bytes | None = None, kind: str = "codex") -> list[dict]:
    with mock.patch.object(cli_engines, "find", return_value="gia"), \
         mock.patch.object(cli_engines, "_cmd", return_value=(_con(ma), stdin)):
        return [ev async for ev in cli_engines.run(kind, "hỏi", None, cwd=TMP)]


class CliEngines(unittest.TestCase):
    def test_stderr_day_va_dong_json_la_khong_treo(self):
        """#8: stderr vượt bộ đệm ống mà không ai đọc thì CLI treo. #6: dòng JSON không phải object không làm vỡ parser."""
        ma = ("import sys\n"
              "sys.stderr.write('x' * 300000); sys.stderr.flush()\n"
              "print('123'); print('\"chuoi\"'); print('[1]')\n"
              "print('{\"type\":\"thread.started\",\"thread_id\":\"t1\"}')\n"
              "print('{\"type\":\"item.completed\",\"item\":{\"type\":\"agent_message\",\"text\":\"xin chao\"}}')\n")
        evs = asyncio.run(asyncio.wait_for(_chay_cli(ma), 60))
        self.assertEqual([e["text"] for e in evs if e["type"] == "text"], ["xin chao"])
        self.assertEqual((evs[-1]["type"], evs[-1]["claude_id"]), ("final", "t1"))
        self.assertFalse([e for e in evs if e["type"] == "error"])

    def test_cli_chet_truoc_khi_doc_prompt(self):
        """#6: CLI thoát ngay, Kuro đang ghi prompt dài vào stdin: phải ra sự kiện lỗi, không ném ngoại lệ."""
        ma = "import sys\nsys.stderr.write('chet som'); sys.exit(3)\n"
        evs = asyncio.run(asyncio.wait_for(_chay_cli(ma, stdin=b"x" * (8 * 1024 * 1024)), 60))
        self.assertEqual([e["type"] for e in evs], ["error", "final"])
        self.assertIn("chet som", evs[0]["text"])

    def test_im_lang_qua_han_thi_dung(self):
        """#8: CLI không in gì quá KURO_CLI_IM_LANG_S thì báo lỗi và dừng, không kẹt lượt mãi."""
        with mock.patch.dict(os.environ, {"KURO_CLI_IM_LANG_S": "1"}):
            t0 = time.monotonic()
            evs = asyncio.run(asyncio.wait_for(_chay_cli("import time\ntime.sleep(60)\n"), 30))
        self.assertLess(time.monotonic() - t0, 20)
        self.assertEqual([e["type"] for e in evs], ["error", "final"])
        self.assertIn("im lặng", evs[0]["text"])

    def test_han_im_lang(self):
        for gia_tri, mong in (("0", None), ("-5", None), ("abc", 1800.0), ("", 1800.0), ("90", 90.0)):
            with mock.patch.dict(os.environ, {"KURO_CLI_IM_LANG_S": gia_tri}):
                self.assertEqual(cli_engines._han_im_lang(), mong, gia_tri)

    @unittest.skipUnless(os.name == "nt", "cây tiến trình kiểu shim npm chỉ có trên Windows")
    def test_dung_luot_diet_ca_tien_trinh_chau(self):
        """#0: bấm Dừng (đóng generator) phải diệt cả tiến trình con của CLI, không chỉ lớp vỏ."""
        ma = ("import subprocess, sys, time, json\n"
              "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
              "print(json.dumps({'type': 'item.completed', 'item': {'type': 'agent_message', 'text': str(p.pid)}}), flush=True)\n"
              "time.sleep(60)\n")

        async def chay() -> int:
            with mock.patch.object(cli_engines, "find", return_value="gia"), \
                 mock.patch.object(cli_engines, "_cmd", return_value=(_con(ma), None)):
                g = cli_engines.run("codex", "hỏi", None, cwd=TMP)
                ev = await asyncio.wait_for(g.__anext__(), 30)
                await g.aclose()
                return int(ev["text"])

        pid = asyncio.run(chay())

        def con_song() -> bool:
            r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return str(pid) in r.stdout

        het = time.monotonic() + 10
        while con_song() and time.monotonic() < het:
            time.sleep(0.3)
        self.assertFalse(con_song(), f"tiến trình cháu {pid} vẫn chạy sau khi dừng lượt")

    def test_agy_model_hong_chay_lai_khong_kem_model(self):
        """#5: model agy bị Google bỏ: lần chạy lại phải truyền model="" (không --model), None sẽ lấy lại đúng model hỏng."""
        with mock.patch.object(cli_engines, "find", return_value="agy"):
            cmd, _ = cli_engines._cmd("agy", "x", None, shell=False, model="", write=False)
        self.assertNotIn("--model", cmd)
        da_goi = []

        def cmd_gia(kind, prompt, resume, **kw):
            da_goi.append(kw.get("model"))
            if kw.get("model") == "cu":
                return _con("import sys\nsys.stderr.write('Error: invalid model: cu'); sys.exit(1)\n"), None
            return _con("print('xong')\n"), None

        async def chay():
            with mock.patch.object(cli_engines, "find", return_value="gia"), \
                 mock.patch.object(cli_engines, "_cmd", side_effect=cmd_gia), \
                 mock.patch.object(cli_engines, "go_hook_agy"), mock.patch.object(cli_engines, "dam_bao_mcp_agy"):
                return [ev async for ev in cli_engines.run("agy", "hỏi", None, cwd=TMP, model="cu")]

        evs = asyncio.run(asyncio.wait_for(chay(), 60))
        self.assertEqual(da_goi, ["cu", ""])
        self.assertEqual(evs[-1]["type"], "final")


class ChanXoaTinhPython(unittest.TestCase):
    def test_tinh_python_khong_xoa_duoc_kho_mang(self):
        """#2: Codex/agy gọi tinh_python qua MCP (không có hook của Claude): mã xóa trên kho mạng bị từ chối ngay trong calc."""
        ws = Path(tempfile.mkdtemp())
        kho = rf"\\{MAY}\12.KỸ THUẬT THI CÔNG\Cau A"
        nghia = rf"\\{MAY}\Public\KY THUAT THI CONG\NGHIA"
        chay = mock.Mock(return_value=(0, "ok", ""))
        with mock.patch.object(config, "_o_mang_da_map", return_value={}), \
             mock.patch.object(config, "KHO_MANG_DUOC_PHEP", [nghia]), \
             mock.patch.object(engine, "active_workspace_dir", return_value=ws), \
             mock.patch.object(calc.kho, "chay_co_han", chay):
            kq = calc.run_python(f"import shutil; shutil.rmtree(r'{kho}')")
            self.assertEqual(kq, config.TU_CHOI_XOA_KHO)
            self.assertFalse((ws / "tinh-toan").exists())          # không tạo script, không chạy gì
            self.assertEqual(chay.call_count, 0)
            calc.run_python(f"import shutil; shutil.rmtree(r'{nghia}\\tam')")   # vùng ngoại lệ: vẫn cho chạy
            self.assertEqual(chay.call_count, 1)

    def test_cong_cu_lam_trong_thu_muc_cua_phien(self):
        """Công cụ của Kuro làm việc trong thư mục dự án của PHIÊN đang chạy lượt, không phải dự án đang mở trên giao diện:
        chạy 2 phiên ở 2 dự án, hoặc đổi dự án khi lượt còn chạy, thì script tính và sổ khối lượng không rơi nhầm dự án."""
        mo, phien = Path(tempfile.mkdtemp()).resolve(), Path(tempfile.mkdtemp()).resolve()
        chay = mock.Mock(return_value=(0, "ok", ""))
        with mock.patch.object(engine, "active_workspace_dir", return_value=mo), mock.patch.object(calc.kho, "chay_co_han", chay):
            self.assertIn(str(mo / "tinh-toan"), calc.run_python("print(1)"))        # ngoài lượt chat: dự án đang mở
            tok = calc.WS_LUOT.set(str(phien))
            try:
                self.assertEqual(calc._ws(), phien)
                self.assertIn(str(phien / "tinh-toan"), calc.run_python("print(1)"))
            finally:
                calc.WS_LUOT.reset(tok)
            self.assertEqual(calc._ws(), mo)
            # Codex/agy: kuro_mcp chạy trong thư mục làm việc của AI (= dự án của phiên) và truyền thẳng thư mục đó
            import kuro_mcp
            with mock.patch.object(kuro_mcp.Path, "cwd", return_value=phien):
                self.assertIn(str(phien / "tinh-toan"), kuro_mcp.tinh_python("print(2)"))


class TokenStats(unittest.TestCase):
    def test_bo_qua_ban_ghi_synthetic(self):
        """#3: bản ghi lỗi API "<synthetic>" (usage 0) không được ghi đè ngữ cảnh cuối và tên model thật."""
        def dong(ma, model, doc):
            return json.dumps({"type": "assistant", "timestamp": f"2026-12-01T10:0{ma}:00Z", "message": {
                "id": f"m{ma}", "model": model,
                "usage": {"input_tokens": 100 if doc else 0, "cache_creation_input_tokens": 0,
                          "cache_read_input_tokens": doc, "output_tokens": 10 if doc else 0}}})
        f = Path(tempfile.mkdtemp()) / "phien.jsonl"
        f.write_text(dong(1, "claude-sonnet-4", 50000) + "\n" + dong(2, "<synthetic>", 0) + "\n", encoding="utf-8")
        r = token_stats._doc_claude(str(f))
        self.assertEqual((r["ctx_cuoi"], r["model"]), (50100, "claude-sonnet-4"))

    def test_ghi_dem_1_gio_gia_gap_doi(self):
        """Ghi bộ nhớ đệm loại 1 giờ tính 2, loại 5 phút tính 1.25; phiên trong thư mục tạm là thử nghiệm."""
        f = Path(tempfile.mkdtemp()) / "phien.jsonl"
        f.write_text(json.dumps({"type": "assistant", "timestamp": "2026-12-01T10:00:00Z", "cwd": str(f.parent), "message": {
            "id": "m1", "model": "claude-sonnet-4", "usage": {
                "input_tokens": 0, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 0, "output_tokens": 0,
                "cache_creation": {"ephemeral_1h_input_tokens": 600, "ephemeral_5m_input_tokens": 400}}}}) + "\n",
            encoding="utf-8")
        r = token_stats._doc_claude(str(f))
        v = next(iter(r["theo_ngay"].values()))
        self.assertEqual(token_stats.quy_doi(*v[:4], v[5]), 600 * 2 + 400 * 1.25)
        self.assertEqual(token_stats.tiet_kiem(v[1], v[2], v[5]), -(600 * 1 + 400 * 0.25))
        self.assertTrue(token_stats._thu_nghiem(r["cwd"]))
        self.assertFalse(token_stats._thu_nghiem(r"D:\DuAn\CauA"))

    def test_het_dem(self):
        """Nghỉ quá 60 phút + ngữ cảnh trên ngưỡng mới mở hội thoại mới; 0 = tắt; thiếu giờ lần gọi cuối thì không."""
        from datetime import datetime, timezone
        luc = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
        cu, moi = "2026-12-01T10:30:00.000Z", "2026-12-01T11:30:00.000Z"
        with mock.patch.dict(os.environ, {"KURO_NGHI_LAM_MOI_TOKEN": "40000"}):
            self.assertTrue(engine.het_dem({"ctx_cuoi": 50000, "cuoi": cu}, luc))
            self.assertFalse(engine.het_dem({"ctx_cuoi": 50000, "cuoi": moi}, luc))
            self.assertFalse(engine.het_dem({"ctx_cuoi": 30000, "cuoi": cu}, luc))
            self.assertFalse(engine.het_dem({"ctx_cuoi": 50000, "vuot": False}, luc))
            self.assertFalse(engine.het_dem(None, luc))
        with mock.patch.dict(os.environ, {"KURO_NGHI_LAM_MOI_TOKEN": "0"}):
            self.assertFalse(engine.het_dem({"ctx_cuoi": 50000, "cuoi": cu}, luc))


class DinhTuyen(unittest.TestCase):
    def test_nhieu_phien_ghi_cung_luc_khong_mat_nhom(self):
        """#11: nhiều phiên chốt nhóm cùng lúc: tệp vẫn là JSON hợp lệ và đủ mọi phiên."""
        tep = Path(tempfile.mkdtemp()) / "dinh-tuyen-phien.json"
        with mock.patch.object(dinh_tuyen, "PHIEN", tep), mock.patch.dict(os.environ, {"KURO_DINH_TUYEN": "1"}):
            ds = [threading.Thread(target=dinh_tuyen.nhom_phien, args=(f"p{i}", "xuất file excel")) for i in range(24)]
            for t in ds:
                t.start()
            for t in ds:
                t.join()
            self.assertEqual(dinh_tuyen.nhom_phien("p0", ""), ["ghi_tep"])   # câu rỗng không thêm nhóm
        luu = json.loads(tep.read_text(encoding="utf-8"))
        self.assertEqual(sorted(luu), sorted(f"p{i}" for i in range(24)))
        self.assertFalse(tep.with_suffix(".tmp").exists())


class Headroom(unittest.TestCase):
    def test_khong_xoa_dia_chi_trong_luc_kiem(self):
        """#12: trong lúc chờ /readyz, phiên khác vẫn phải thấy địa chỉ proxy cũ (không bị đi thẳng, trượt cache)."""
        thay = []

        class Khach:
            def __init__(self, ma):
                self.ma = ma

            async def __aenter__(self):
                return self

            async def __aexit__(self, *_):
                return False

            async def get(self, url):
                thay.append(tiet_kiem._headroom["url"])
                return mock.Mock(status_code=self.ma)

        cu = tiet_kiem._headroom["url"]
        try:
            with mock.patch.object(tiet_kiem, "headroom_bat", return_value=True), \
                 mock.patch.object(tiet_kiem, "headroom_mo") as mo:
                tiet_kiem._headroom["url"] = "http://cu"
                with mock.patch.object(tiet_kiem.httpx, "AsyncClient", lambda **_: Khach(200)):
                    url = asyncio.run(tiet_kiem.headroom_kiem())
                self.assertEqual(thay, ["http://cu"])
                self.assertEqual((url, mo.call_count), (tiet_kiem._headroom["url"], 0))
                self.assertTrue(url.startswith("http://127.0.0.1:"))
                with mock.patch.object(tiet_kiem.httpx, "AsyncClient", lambda **_: Khach(503)):
                    self.assertIsNone(asyncio.run(tiet_kiem.headroom_kiem()))
                self.assertEqual((tiet_kiem._headroom["url"], mo.call_count), (None, 1))   # proxy chết: xóa và mở lại
        finally:
            tiet_kiem._headroom["url"] = cu


class KhoMangNhoTam(unittest.TestCase):
    def test_do_o_mang_mot_lan_cho_nhieu_lan_goi(self):
        """#9: dò ổ mạng chậm khi rời mạng công ty: trong 60 s chỉ dò một lần cho cả add_dirs lẫn khối quy tắc."""
        goc = Path(tempfile.mkdtemp())
        (goc / "NGHIA").mkdir()
        do = mock.Mock(return_value={f"{goc}\\": r"\\may-gia\chia"})   # UNC giả đổi về thư mục tạm trên máy
        with mock.patch.object(config, "_o_mang_da_map", do), \
             mock.patch.object(config, "DATA_PUBLIC_KTTC", r"\\may-gia\chia"), \
             mock.patch.object(config, "KHO_MANG_DUOC_PHEP", [r"\\may-gia\chia\NGHIA"]), \
             mock.patch.dict(os.environ, {"KURO_ADD_DIRS": ""}):
            a = engine._add_dirs_kho_mang()
            b = engine._add_dirs_kho_mang()
            quy_tac = engine._kho_mang_cam_xoa_prompt()
            self.assertEqual(do.call_count, 1)
            self.assertEqual((len(a), a), (2, b))
            self.assertIn(str(goc / "NGHIA"), quy_tac)
            engine._KHO_MANG_TAM["han"] = 0.0                      # hết hạn thì dò lại
            engine._add_dirs_kho_mang()
            self.assertEqual(do.call_count, 2)

    def test_do_o_mang_treo_khong_giu_luot_chat(self):
        """Rời mạng công ty isdir treo tới 60 s: lượt chat chỉ chờ 2 s, và trong 60 s sau không chờ lại."""
        engine._KHO_MANG_TAM.update(khoa=None, luong=None)
        with mock.patch.object(engine, "_do_kho_mang", lambda *a: time.sleep(4)):
            t = time.monotonic(); engine._add_dirs_kho_mang(); lan1 = time.monotonic() - t
            t = time.monotonic(); engine._add_dirs_kho_mang(); lan2 = time.monotonic() - t
        self.assertLess(lan1, 3)
        self.assertLess(lan2, 0.5)
        engine._KHO_MANG_TAM.update(khoa=None, luong=None, treo=False)   # luồng giả còn ngủ: test sau phải dò bằng luồng mới

    def test_dang_treo_thi_lan_sau_cho_ngan_va_nhan_lai_kho(self):
        """Đang rời mạng: hết 60 s chỉ chờ thêm 0,3 s. Nối lại mạng thì ngay câu hỏi đó có kho, các lần sau chờ đủ 2 s như cũ."""
        kho = tempfile.mkdtemp()
        engine._KHO_MANG_TAM.update(khoa=None, luong=None, treo=False)
        with mock.patch.object(config, "DATA_PUBLIC_KTTC", kho), mock.patch.object(config, "KHO_MANG_DUOC_PHEP", []), \
             mock.patch.object(config, "_o_mang_da_map", lambda: {}), mock.patch.dict(os.environ, {"KURO_ADD_DIRS": ""}):
            with mock.patch.object(engine, "_do_kho_mang", lambda *a: time.sleep(4)):
                self.assertEqual(engine._add_dirs_kho_mang(), [])
                engine._KHO_MANG_TAM["han"] = 0.0
                t = time.monotonic(); engine._add_dirs_kho_mang(); cho = time.monotonic() - t
            self.assertLess(cho, 1)
            engine._KHO_MANG_TAM.update(han=0.0, luong=None)
            self.assertEqual(engine._add_dirs_kho_mang(), [kho])
            self.assertFalse(engine._KHO_MANG_TAM["treo"])
        engine._KHO_MANG_TAM.update(khoa=None, luong=None, treo=False)


class LuotChat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        store.init()

    def _phien(self, sid: str, prov: str, conv: str):
        store.ensure(sid, title="t", provider=prov)
        store.add(sid, "user", "câu cũ", provider=prov)
        store.set_conv_id(sid, prov, conv)
        self.addCleanup(store.delete_session, sid)
        self.addCleanup((engine.TOM_TAT_DIR / f"{sid}.md").unlink, True)

    def _gia(self, ham):
        p = mock.patch.object(engine, "_engine_turn", ham)
        p.start()
        self.addCleanup(p.stop)

    def test_tu_nen_giu_cache_va_khong_tom_tat_lai(self):
        """#1: lượt tóm tắt dùng nhóm công cụ đã chốt + mức suy nghĩ của lượt. #4: lượt mới lỗi thì bản tóm tắt còn đó."""
        sid, goi, hong = "soat-tu-nen", [], [True]
        self._phien(sid, "claude", "c-cu")

        async def gia(prompt, resume, cur, **kw):
            goi.append({"prompt": prompt, "resume": resume, "nhom": dinh_tuyen.NHOM_LUOT.get(), "thinking": kw.get("thinking"),
                        "ws": calc._ws()})
            if prompt == engine.TOM_TAT:
                yield {"type": "text", "text": "TÓM TẮT: dầm T33 = 12,5 m3"}
                yield {"type": "final", "text": "", "claude_id": "c-cu"}
            elif hong[0]:
                yield {"type": "error", "text": "mất mạng"}
            else:
                yield {"type": "text", "text": "ok"}
                yield {"type": "final", "text": "", "claude_id": "c-moi"}

        self._gia(gia)
        tep = engine.TOM_TAT_DIR / f"{sid}.md"
        with mock.patch.dict(os.environ, {"KURO_DINH_TUYEN": "1"}), \
             mock.patch.object(token_stats, "mot_phien", return_value={"vuot": True, "ctx_cuoi": 900000}):
            da_chot = dinh_tuyen.nhom_phien(sid, "xuất file excel")
            mong = sorted(set(da_chot) | ({"kho_skill"} if engine.agent_dung_kho("kuro-core") else set()))
            asyncio.run(engine.chat(sid, "tra web giúp mình", provider="claude", workspace=TMP, thinking="high"))
            self.assertEqual(len(goi), 2)
            self.assertEqual((goi[0]["resume"], goi[0]["nhom"], goi[0]["thinking"]), ("c-cu", mong, "high"))
            self.assertNotIn("web", goi[0]["nhom"])                    # nhóm của câu mới chưa được lọt vào lượt tóm tắt
            self.assertIn("web", goi[1]["nhom"])
            self.assertIsNone(goi[1]["resume"])
            self.assertTrue(tep.is_file())                             # lượt mới lỗi: bản tóm tắt còn
            self.assertEqual({g["ws"] for g in goi}, {Path(TMP).resolve()})   # trong lượt: công cụ thấy thư mục của phiên
            self.assertEqual(calc.WS_LUOT.get(), "")                   # hết lượt thì trả lại
            self.assertNotIn("claude", store.get_conv_ids(sid))        # hội thoại cũ đã bỏ
            hong[0] = False
            asyncio.run(engine.chat(sid, "làm tiếp", provider="claude", workspace=TMP))
            self.assertEqual(len(goi), 3)                              # không tóm tắt lại
            self.assertIn("12,5 m3", goi[2]["prompt"])
            self.assertFalse(tep.is_file())
            self.assertEqual(store.get_conv_ids(sid).get("claude"), "c-moi")
        self.assertIsNone(dinh_tuyen.NHOM_LUOT.get())

    def test_dung_giua_chung_giu_phan_da_tra_loi(self):
        """#7: bấm Dừng khi AI đang trả lời: phần đã hiện được lưu vào phiên kèm "[Đã dừng]"."""
        sid = "soat-dung"
        self._phien(sid, "claude", "c1")

        async def gia(prompt, resume, cur, **_):
            yield {"type": "text", "text": "nửa câu trả lời"}
            await asyncio.Event().wait()

        self._gia(gia)

        async def chay():
            da_co = asyncio.Event()

            async def emit(ev):
                if ev["type"] == "text":
                    da_co.set()

            viec = asyncio.create_task(engine.chat(sid, "hỏi", provider="claude", workspace=TMP, emit=emit))
            await asyncio.wait_for(da_co.wait(), 30)
            viec.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await viec

        with mock.patch.object(token_stats, "mot_phien", return_value=None):
            asyncio.run(chay())
        cuoi = store.messages(sid)[-1]
        self.assertEqual((cuoi["role"], cuoi["meta"].get("dung")), ("assistant", True))
        self.assertIn("nửa câu trả lời", cuoi["text"])
        self.assertIn("[Đã dừng]", cuoi["text"])

    def test_agy_tu_nen_theo_token_da_luu(self):
        """#10: agy không ghi token ra tệp: dùng số lượt trước đã lưu trong store để biết lúc phải nén."""
        goi = []

        async def gia(prompt, resume, cur, **_):
            goi.append((prompt == engine.TOM_TAT, resume))
            yield {"type": "text", "text": "TÓM TẮT" if prompt == engine.TOM_TAT else "ok"}
            yield {"type": "final", "text": "", "claude_id": "a-moi"}

        self._gia(gia)
        with mock.patch.object(token_stats, "mot_phien", return_value=None):
            self._phien("soat-agy-nhe", "antigravity", "a-cu")
            store.set_usage("soat-agy-nhe", "antigravity", {"total_tokens": 5})
            asyncio.run(engine.chat("soat-agy-nhe", "hỏi", provider="antigravity", workspace=TMP))
            self.assertEqual(goi, [(False, "a-cu")])                    # còn nhẹ: nối tiếp như cũ
            goi.clear()
            self._phien("soat-agy-nang", "antigravity", "a-cu")
            store.set_usage("soat-agy-nang", "antigravity", {"total_tokens": 10 ** 9})
            asyncio.run(engine.chat("soat-agy-nang", "hỏi", provider="antigravity", workspace=TMP))
            self.assertEqual(goi, [(True, "a-cu"), (False, None)])      # tóm tắt trong hội thoại cũ rồi mở mới
            self.assertEqual(store.get_usage("soat-agy-nang", "antigravity")["total_tokens"], 0)

    def test_khoi_goi_y_phien_con_thanh_the(self):
        """specs/015: khối <de_xuat_phien> bị bỏ khỏi câu trả lời đã lưu, gợi ý vào meta và phát cho giao diện;
        KURO_PHIEN_CON=0 thì vẫn bỏ khối nhưng không có thẻ, và lời dặn không vào prompt."""
        khoi = '<de_xuat_phien tieu_de="Bóc thép trụ T2">Bóc thép trụ T2 theo KC-05</de_xuat_phien>'

        async def gia(prompt, resume, cur, **_):
            yield {"type": "text", "text": "Xong trụ T1.\n\n"}
            yield {"type": "text", "text": khoi}
            yield {"type": "final", "text": "", "claude_id": "c2"}

        self._gia(gia)
        mong = [{"tieu_de": "Bóc thép trụ T2", "noi_dung": "Bóc thép trụ T2 theo KC-05"}]
        for bat, sid in (("1", "soat-pc-bat"), ("0", "soat-pc-tat")):
            self._phien(sid, "claude", "c1")
            phat = []

            async def emit(ev):
                phat.append(ev)

            with mock.patch.dict(os.environ, {"KURO_PHIEN_CON": bat}), \
                 mock.patch.object(token_stats, "mot_phien", return_value=None):
                tra = asyncio.run(engine.chat(sid, "bóc thép", provider="claude", workspace=TMP, emit=emit))
                co_dan = "<de_xuat_phien" in engine.cli_prompt("hỏi", True, ws_dir=TMP)
            cuoi = store.messages(sid)[-1]
            self.assertEqual((tra, cuoi["text"]), ("Xong trụ T1.", "Xong trụ T1."))
            the = [e["ds"] for e in phat if e["type"] == "de_xuat_phien"]
            self.assertEqual((the, (cuoi["meta"] or {}).get("de_xuat"), co_dan),
                             (([mong], mong, True) if bat == "1" else ([], None, False)))
        self.assertNotIn("<de_xuat_phien", engine.cli_prompt("câu 2", False, ws_dir=TMP))   # lượt sau không gửi lại lời dặn

    def test_dong_bao_phien_con_khong_vao_ngu_canh(self):
        """specs/015 TC4: dòng báo "phiên con đã xong" nằm trong phiên mẹ nhưng không được gửi cho AI ở lượt sau."""
        sid = "soat-pc-bao"
        self._phien(sid, "claude", "c1")
        store.add(sid, "assistant", 'Phiên con "X" đã xong.', meta={"bao_con": {"id": "c", "tieu_de": "X"}})
        nhan = []

        cau = []

        async def gia(prompt, resume, **kw):
            nhan.append(kw.get("handoff_messages"))
            cau.append(prompt)
            yield {"type": "text", "text": "ok"}

        with mock.patch.object(engine, "run_turn", gia), mock.patch.object(token_stats, "mot_phien", return_value=None):
            asyncio.run(engine.chat(sid, "làm tiếp", provider="claude", workspace=TMP))
            self.assertEqual([m["text"] for m in nhan[0]], ["câu cũ"])
            self.assertEqual(len(store.messages(sid)), 4)   # câu cũ, dòng báo, câu hỏi mới, câu trả lời: dòng báo vẫn còn để hiển thị
            # nói rõ "tách phiên riêng": Kuro nhắc AI viết khối gợi ý ngay trong câu hỏi; câu thường và công tắc tắt thì không
            asyncio.run(engine.chat(sid, "tách hai việc này ra phiên riêng", provider="claude", workspace=TMP))
            with mock.patch.dict(os.environ, {"KURO_PHIEN_CON": "0"}):
                asyncio.run(engine.chat(sid, "chạy song song nhé", provider="claude", workspace=TMP))
        self.assertEqual(["<de_xuat_phien" in c for c in cau], [False, True, False])


class DoiVaiGiuaHoiThoai(unittest.TestCase):
    """specs/014: đổi cộng sự giữa hội thoại thì vai mới đi kèm câu hỏi, hướng dẫn đầu hội thoại giữ nguyên."""

    def test_vai_luot(self):
        with mock.patch.dict(engine._VAI_DA_GUI, {}, clear=True), \
                mock.patch.object(engine, "agent_persona", lambda a: ({"name": f"Tên {a}"}, "")), \
                mock.patch.object(engine, "agent_prompt_block", lambda a: "" if a == "kuro-core" else f"\n\nVAI {a}"):
            self.assertEqual(engine._vai_luot(None, "ky-su-qs")[:2], ("ky-su-qs", ""))           # lượt đầu
            self.assertEqual(engine._vai_luot("claude:x", "ky-su-qs")[:2], ("ky-su-qs", ""))     # Kuro vừa khởi động lại
            engine._VAI_DA_GUI["claude:x"] = ("kuro-core", "kuro-core", frozenset({"kuro-core"}))
            self.assertEqual(engine._vai_luot("claude:x", "kuro-core")[:2], ("kuro-core", ""))   # vai không đổi: không gửi gì
            goc, khoi, co = engine._vai_luot("claude:x", "ky-su-qs")
            self.assertEqual(goc, "kuro-core")                                               # hướng dẫn đầu giữ nguyên (còn cache)
            self.assertIn("VAI ky-su-qs", khoi)
            self.assertTrue(khoi.startswith("<doi_cong_su>"))
            self.assertEqual(co, {"kuro-core", "ky-su-qs"})
            engine._VAI_DA_GUI["claude:x"] = ("kuro-core", "ky-su-qs", co)                   # lượt đổi đã xong
            self.assertEqual(engine._vai_luot("claude:x", "ky-su-qs")[1], "")                # lượt sau không gửi lại
            self.assertIn("Kuro chung", engine._vai_luot("claude:x", "kuro-core")[1])        # đổi về Kuro chung
            engine._VAI_DA_GUI["claude:x"] = ("kuro-core", "ky-su-ke-hoach", co | {"ky-su-ke-hoach"})
            khoi = engine._vai_luot("claude:x", "ky-su-qs")[1]                               # quay lại vai đã có hồ sơ: chỉ nhắc tên
            self.assertIn("Tên ky-su-qs", khoi)
            self.assertNotIn("VAI ky-su-qs", khoi)


if __name__ == "__main__":
    unittest.main()
