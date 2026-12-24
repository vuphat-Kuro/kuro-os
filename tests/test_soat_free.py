"""Kiểm thử các bản sửa sau đợt soát mã nhóm Model Free + config. Chạy: .venv\\Scripts\\python -m unittest discover -s tests -p test_soat_free.py"""
import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TMP = tempfile.mkdtemp()
os.environ["KURO_STATE_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
os.environ["KURO_BRAINS_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))

import config  # noqa: E402
import model_free  # noqa: E402

KILO = {"mode": "kilo", "base": model_free.KILO_BASE, "key": ""}


def _chay_luong(chunks, **kw):
    """Đưa các chunk OpenAI qua bộ chuyển đổi, trả danh sách (event, data) Anthropic."""
    async def gen():
        for c in chunks:
            yield "data: " + json.dumps(c)
        yield "data: [DONE]"

    async def chay():
        return [x async for x in model_free.stream_openai_to_anthropic(gen(), "m", **kw)]

    ra = []
    for khoi in asyncio.run(chay()):
        ev, data = khoi.strip().split("\n", 1)
        ra.append((ev.split(": ", 1)[1], json.loads(data.split(": ", 1)[1])))
    return ra


def _tc(**kw):
    return {"choices": [{"delta": {"tool_calls": [kw]}}]}


class LuongStream(unittest.TestCase):
    def test_bi_cat_giua_lenh_goi_cong_cu(self):
        self.assertEqual(model_free.map_stop_reason("length", True), "max_tokens")
        self.assertEqual(model_free.map_stop_reason("tool_calls", True), "tool_use")
        self.assertEqual(model_free.map_stop_reason("stop", True), "tool_use")
        self.assertEqual(model_free.map_stop_reason("stop"), "end_turn")

    def test_tool_calls_thieu_index(self):
        ra = _chay_luong([
            _tc(id="c1", function={"name": "Read", "arguments": '{"a":'}),
            _tc(function={"arguments": "1}"}),                                   # không id: nối vào lệnh gần nhất
            _tc(id="c2", index=None, function={"name": "Grep", "arguments": '{"b":2}'}),   # index null: không được làm đứt luồng
        ])
        mo = [d["content_block"] for e, d in ra if e == "content_block_start"]
        self.assertEqual([(b["id"], b["name"]) for b in mo], [("c1", "Read"), ("c2", "Grep")])
        json_theo_khoi = {}
        for e, d in ra:
            if e == "content_block_delta":
                json_theo_khoi[d["index"]] = json_theo_khoi.get(d["index"], "") + d["delta"]["partial_json"]
        self.assertEqual([json.loads(v) for _, v in sorted(json_theo_khoi.items())], [{"a": 1}, {"b": 2}])

    def test_tool_calls_co_index_van_nhu_cu(self):
        ra = _chay_luong([
            _tc(index=0, id="c1", function={"name": "Read", "arguments": ""}),
            _tc(index=1, id="c2", function={"name": "Grep", "arguments": ""}),
            _tc(index=0, function={"arguments": "{}"}),
        ])
        self.assertEqual(sum(1 for e, _ in ra if e == "content_block_start"), 2)
        self.assertEqual([d["index"] for e, d in ra if e == "content_block_delta"], [0])

    def test_cong_khong_tra_usage_thi_dung_uoc_luong(self):
        chu = {"choices": [{"delta": {"content": "xin chào"}}]}
        usage = lambda ra: next(d["usage"] for e, d in ra if e == "message_delta")
        self.assertEqual(usage(_chay_luong([chu], input_uoc=123))["input_tokens"], 123)
        self.assertNotIn("input_tokens", usage(_chay_luong([chu])))   # mặc định 0: như cũ
        co = _chay_luong([chu, {"choices": [], "usage": {"prompt_tokens": 7, "completion_tokens": 2}}], input_uoc=123)
        self.assertEqual(usage(co), {"output_tokens": 2, "input_tokens": 7})   # cổng có trả usage thì tin cổng

    def test_uoc_luong_bo_anh_base64(self):
        anh = {"type": "image_url", "image_url": {"url": "data:image/png;base64," + "A" * 40000}}
        body = {"messages": [{"role": "user", "content": [{"type": "text", "text": "x" * 400}, anh]}]}
        self.assertTrue(100 <= model_free._uoc_token_vao(body) < 200)


class DanhSachModelLoi(unittest.TestCase):
    def setUp(self):
        model_free.clear_cache()
        self.addCleanup(model_free.clear_cache)

    def test_loi_tai_models_duoc_nho_va_giu_ten_free(self):
        goi = []

        class _ClientHong:
            def __init__(self, **kw):
                goi.append(1)

            async def __aenter__(self):
                raise OSError("mạng bị chặn")

            async def __aexit__(self, *a):
                return False

        with mock.patch.object(model_free, "upstream_info", return_value=KILO), \
                mock.patch.object(model_free.httpx, "AsyncClient", _ClientHong):
            ds = asyncio.run(model_free.list_models())
            self.assertEqual([x["id"] for x in ds], [model_free.DEFAULT_MODEL])
            asyncio.run(model_free.list_models())
            self.assertEqual(len(goi), 1)                         # lần hai dùng kết quả đã nhớ, không chờ timeout lại
            self.assertTrue(model_free._CACHE["error"])
            ten = "google/gemma-4-31b-it:free"
            self.assertEqual(asyncio.run(model_free.model_mien_phi(ten)), ten)   # không đổi ngầm model :free đã chọn
            self.assertEqual(asyncio.run(model_free.model_mien_phi("claude-sonnet-4-5")), model_free.DEFAULT_MODEL)
            asyncio.run(model_free.list_models(force=True))       # bấm làm mới vẫn gọi lại cổng
            self.assertEqual(len(goi), 2)
            with mock.patch.object(model_free.time, "monotonic", return_value=model_free.time.monotonic() + 61):
                asyncio.run(model_free.list_models())             # hết 60 giây thì thử lại
            self.assertEqual(len(goi), 3)

    def test_tai_duoc_danh_sach_thi_ten_la_van_bi_doi(self):
        with mock.patch.object(model_free, "list_models", mock.AsyncMock(return_value=[{"id": "kilo-auto/free"}])):
            self.assertEqual(asyncio.run(model_free.model_mien_phi("x/khong-co:free")), "kilo-auto/free")


class LuongTuChuyen(unittest.TestCase):
    def test_chan_do_dai_va_khong_dung_lai_body(self):
        thay = {}
        oai_body = {"model": "m0", "stream": True, "messages": [], "dau": "da-dung-san"}

        async def dua_gia(client, endpoint, headers, oai, ds, hedge, hedge_dau=None, tao_body=None):
            thay["ds"], thay["body"] = list(ds), tao_body("m0")
            raise model_free._LoiCong(400, '{"error": {"message": "context length exceeded"}}')

        ds = [{"id": f"m{i}"} for i in range(26)]
        with mock.patch.object(model_free, "che_do_tu_chuyen", return_value="doi"), \
                mock.patch.object(model_free, "list_models", mock.AsyncMock(return_value=ds)), \
                mock.patch.object(model_free, "TOC_DO_FILE", Path(tempfile.mkdtemp()) / "t.json"), \
                mock.patch.dict(model_free._TD, {}, clear=True), \
                mock.patch.object(model_free, "_dua", dua_gia), \
                mock.patch.object(model_free, "anthropic_to_openai_request") as dung_lai:
            res = asyncio.run(model_free._luong_tu_chuyen(mock.AsyncMock(), "http://x", {}, oai_body, "m0", {"messages": []}))
        self.assertEqual(res.status_code, 400)
        self.assertEqual(len(thay["ds"]), model_free.SONG_SONG_TOI_DA + 2)
        self.assertEqual(thay["ds"][0], "m0")
        self.assertEqual(thay["body"], oai_body)   # dùng lại body đã dựng cho model đã chọn
        dung_lai.assert_not_called()


class KhongStream(unittest.TestCase):
    def _goi(self, json_data):
        base = "http://127.0.0.1:18900"

        class _Resp:
            status_code = 200
            text = json.dumps(json_data)

            def json(self):
                return json_data

        class _Client:
            def __init__(self, **kw):
                pass

            async def post(self, *a, **kw):
                return _Resp()

            async def aclose(self):
                pass

        with mock.patch.object(model_free, "upstream_info", return_value={"mode": "custom", "base": base, "key": ""}), \
                mock.patch.dict(model_free._PROTO_CACHE, {base: "openai"}), \
                mock.patch.object(model_free.httpx, "AsyncClient", _Client):
            res = asyncio.run(model_free.handle_messages({"model": "m", "messages": [{"role": "user", "content": "hi"}]}))
        return res.status_code, json.loads(res.body)

    def test_http_200_kem_than_loi(self):
        ma, than = self._goi({"error": {"message": "Rate limit exceeded", "code": 429}})
        self.assertEqual(ma, 502)
        self.assertEqual(than["type"], "error")
        self.assertIn("Rate limit exceeded", than["error"]["message"])
        self.assertEqual(self._goi(["khong", "phai", "dict"])[0], 502)

    def test_tra_loi_binh_thuong(self):
        ma, than = self._goi({"choices": [{"message": {"role": "assistant", "content": "chào"}, "finish_reason": "stop"}]})
        self.assertEqual(ma, 200)
        self.assertEqual(than["content"][0]["text"], "chào")


class CauHinh(unittest.TestCase):
    def test_doc_json_tep_trang_thai_hong(self):
        d = Path(tempfile.mkdtemp())
        self.assertEqual(config._doc_json(d / "khong-co.json"), {})
        for ten, nd in (("cut.json", '{"a": "1'), ("rong.json", ""), ("list.json", "[1, 2]")):
            (d / ten).write_text(nd, encoding="utf-8")
            self.assertEqual(config._doc_json(d / ten), {})
        (d / "tot.json").write_text('{"a": "1"}', encoding="utf-8")
        self.assertEqual(config._doc_json(d / "tot.json"), {"a": "1"})

    def test_telegram_owner_ids_co_ky_tu_la(self):
        self.addCleanup(config.load_runtime)
        with mock.patch.dict(os.environ, {"TELEGRAM_OWNER_IDS": "@vuphat, 12, 34;56, '78', --9, -5, ²"}):
            config.load_runtime()
            self.assertEqual(config.TG_OWNERS, {12, -5})


class ChanXoaKhoMang(unittest.TestCase):
    """Hàng rào chặn xóa/di chuyển trên kho mạng (config.xoa_tren_kho_mang). Kho giả, không đụng mạng."""
    MAY = "phuongthanhtranconsin.data.com"
    NGHIA = rf"\\{MAY}\Public\KY THUAT THI CONG\NGHIA"
    KHO = rf"\\{MAY}\12.KỸ THUẬT THI CÔNG\Cau A"
    X = r"X:\KY THUAT THI CONG"

    def setUp(self):
        bmap = {"X:\\": rf"\\{self.MAY}\Public"}

        def la_kho_gia(p):
            s = str(p).strip()
            return s.upper().startswith("X:") and not config.duoc_phep_tren_kho_mang(s, bmap)

        for ten, gia in (("KHO_MANG_DUOC_PHEP", [self.NGHIA]), ("goc_kho_mang", lambda: {self.MAY}),
                         ("_o_mang_da_map", lambda: bmap), ("la_kho_mang", la_kho_gia)):
            p = mock.patch.object(config, ten, gia)
            p.start()
            self.addCleanup(p.stop)

    def test_thu_muc_anh_em_ten_bat_dau_bang_nghia_van_bi_chan(self):
        for lenh in (rf'rm -rf "{self.X}\NGHIA 2025"', rf'Remove-Item -Recurse "{self.NGHIA} BACKUP\a"',
                     rf'del "{self.X}\NGHIA, HUNG\a.xlsx"', rf'Remove-Item "{self.X}\NGHIA - Copy"',
                     rf'rd /s /q "{self.X}\NGHIA;old"', rf'rd /s /q "{self.X}\NGHIA&CO"',
                     'rm -rf "/x/KY THUAT THI CONG/NGHIA 2025/a"'):
            self.assertTrue(config.xoa_tren_kho_mang(lenh), lenh)
        for lenh in (rf'Remove-Item -Recurse "{self.NGHIA}\tam"', rf'Remove-Item "{self.X}\NGHIA"',
                     'rm -rf "/x/KY THUAT THI CONG/NGHIA/sub/a.txt"', rf'os.remove(r"{self.X}\NGHIA\a.txt")',
                     rf"rmdir '{self.X}\NGHIA'" + "\n", rf'Remove-Item "{self.NGHIA}"|Out-Null'):
            self.assertFalse(config.xoa_tren_kho_mang(lenh), lenh)

    def test_di_nguoc_len_thu_muc_cha_cua_vung_ngoai_le(self):
        for lenh in (rf'cd "{self.X}\NGHIA"; cd ..; rm -rf BCSL', rf'(cd "{self.X}\NGHIA" && cd ..&& rm -rf BCSL)',
                     rf'pushd "{self.X}\NGHIA" & cd ..& rd /s /q BCSL',
                     rf'shutil.rmtree(pathlib.Path(r"{self.X}\NGHIA").parent / "BCSL HANG THANG")',
                     rf'shutil.rmtree(Path(r"{self.X}\NGHIA\a").parents[1] / "BCSL")'):
            self.assertTrue(config.xoa_tren_kho_mang(lenh), lenh)
        # tạo thư mục cha của tệp đích trong NGHIA rồi chuyển tệp vào: việc hằng ngày, không được chặn oan
        self.assertFalse(config.xoa_tren_kho_mang(
            rf'd = Path(r"{self.X}\NGHIA\01\a.pdf"); d.parent.mkdir(parents=True, exist_ok=True); shutil.move(r"D:\1\a.pdf", d)'))

    def test_doi_ten_ghi_de_tren_kho_bi_chan(self):
        for lenh in (rf'os.replace(r"{self.KHO}\a.xlsx", r"D:\1\a.xlsx")', rf'os.rename(r"{self.KHO}\a", r"{self.KHO}\b")',
                     rf'os.renames(r"{self.KHO}\a", "b")', rf'Path(r"{self.KHO}\a.pdf").rename(dich)',
                     rf'Rename-Item "{self.KHO}\a.pdf" b.pdf', rf'ren "{self.KHO}\a.pdf" b.pdf',
                     rf'fs.rmSync("{self.KHO}/a")', rf'fs.unlinkSync("{self.KHO}/a")', rf'fso.MoveFile "{self.KHO}\a", "D:\1\a"'):
            self.assertTrue(config.xoa_tren_kho_mang(lenh), lenh)
        # đọc BCSL rồi đổi tên cột bằng pandas: không phải đổi tên tệp
        for lenh in (rf'pd.read_excel(r"{self.KHO}\a.xlsx").rename(columns={{"A": "b"}})',
                     rf'pd.read_excel(r"{self.KHO}\a.xlsx").rename({{"A": "b"}}, axis=1).rename(index=str)',
                     rf'ten = open(r"{self.KHO}\a.txt").read().replace("a", "b")'):
            self.assertFalse(config.xoa_tren_kho_mang(lenh), lenh)
        self.assertFalse(config.xoa_tren_kho_mang(rf'os.rename(r"{self.NGHIA}\a.txt", r"{self.NGHIA}\b.txt")'))


if __name__ == "__main__":
    unittest.main()
