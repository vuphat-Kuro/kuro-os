"""Kiểm thử plugin Model Free: vòng đời cài/gỡ, danh sách model Kilo/custom, cầu Anthropic <-> OpenAI."""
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

from fastapi.testclient import TestClient  # noqa: E402
import config  # noqa: E402
import goi  # noqa: E402
import main as srv_main  # noqa: E402
import model_free  # noqa: E402
import store  # noqa: E402


class _FakeAsyncResponse:
    def __init__(self, status_code=200, json_data=None, text="", lines=None, headers=None):
        self.status_code = status_code
        self._json = json_data
        self._text = text if text else (json.dumps(json_data, ensure_ascii=False) if json_data is not None else "")
        self._lines = list(lines or [])
        self.headers = headers or {"content-type": "application/json"}

    @property
    def text(self):
        return self._text

    def json(self):
        if self._json is not None:
            return self._json
        return json.loads(self._text)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    async def aread(self):
        return self._text.encode("utf-8")

    async def aiter_lines(self):
        for line in self._lines:
            yield line

    async def aiter_bytes(self):
        for line in self._lines:
            yield (line + "\n").encode("utf-8")

    async def aclose(self):
        pass


def _make_fake_async_client(handler):
    class _FakeClient:
        def __init__(self, *_, **__):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def aclose(self):
            pass

        def build_request(self, method, url, **kwargs):
            return (method, url, kwargs)

        async def send(self, request, stream=False):
            method, url, kwargs = request
            return await handler(method, url, kwargs)

        async def get(self, url, **kwargs):
            return await handler("GET", url, kwargs)

        async def post(self, url, **kwargs):
            return await handler("POST", url, kwargs)

    return _FakeClient


class ModelFreeLifecycleAndBridge(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.keep = (
            config.ROOT,
            config.STATE,
            config.BRAIN,
            goi.GOI,
            dict(os.environ),
            dict(config._MODEL_FREE_CONTEXTS),
        )
        config.ROOT = self.tmp / "repo"
        config.STATE = self.tmp / "state"
        config.BRAIN = self.tmp / "brain"
        config.ROOT.mkdir(parents=True, exist_ok=True)
        config.STATE.mkdir(parents=True, exist_ok=True)
        config.BRAIN.mkdir(parents=True, exist_ok=True)
        (config.ROOT / ".env").write_text("", encoding="utf-8")
        (config.ROOT / "goi" / "model-free").mkdir(parents=True, exist_ok=True)
        (config.ROOT / "goi" / "model-free" / "goi.json").write_text(
            (ROOT / "goi" / "model-free" / "goi.json").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        goi.GOI = config.ROOT / "goi"
        for k in [k for k in os.environ if k.startswith("KURO_")]:
            del os.environ[k]
        config.MCP_FILE = config.STATE / "mcp.json"
        config.REMINDERS_FILE = config.STATE / "reminders.json"
        config._MODEL_FREE_CONTEXTS.clear()
        model_free.clear_cache()
        config.ensure_dirs()
        config.load_runtime()
        store.init()
        self.client = TestClient(srv_main.app, base_url="http://127.0.0.1:7788", client=("127.0.0.1", 5000))

    def tearDown(self):
        config.ROOT, config.STATE, config.BRAIN, goi.GOI = self.keep[0], self.keep[1], self.keep[2], self.keep[3]
        os.environ.clear()
        os.environ.update(self.keep[4])
        config._MODEL_FREE_CONTEXTS.clear()
        config._MODEL_FREE_CONTEXTS.update(self.keep[5])
        model_free.clear_cache()
        config.MCP_FILE = config.STATE / "mcp.json"
        config.REMINDERS_FILE = config.STATE / "reminders.json"
        config.load_runtime()

    def test_lifecycle_install_and_uninstall_visibility_and_order(self):
        # Trước khi cài: model_free không nằm trong enabled_providers, /api/models không hiện và cầu nối từ chối 403
        self.assertNotIn("model_free", config.enabled_providers())
        r_before = self.client.get("/api/models?scope=enabled").json()
        self.assertNotIn("model_free", [g["provider"] for g in r_before["groups"]])

        r_bridge = self.client.post(
            "/api/model-free/v1/messages",
            headers={"x-api-key": config.model_free_bridge_token()},
            json={"model": "kilo-auto/free", "messages": [{"role": "user", "content": "hi"}]},
        )
        self.assertEqual(r_bridge.status_code, 403)

        # Kiểm tra thứ tự khi KURO_ENABLED_PROVIDERS có sẵn antigravity,claude,chatgpt
        config.save_env({"KURO_ENABLED_PROVIDERS": "antigravity,claude,chatgpt,deepseek"})

        fake_models_payload = {
            "data": [
                {"id": "paid/model", "name": "Paid Model", "isFree": False, "context_length": 128000},
                {"id": "google/gemma-4-31b-it:free", "name": "Google: Gemma 4 31B (free)", "isFree": True, "context_length": 262144},
                {"id": "kilo-auto/free", "name": "Auto Free", "isFree": True, "context_length": 256000},
                {"id": "openrouter/free", "name": "OpenRouter Free", "isFree": True, "context_length": 200000},
            ]
        }

        async def fake_handler(method, url, kwargs):
            self.assertEqual(method, "GET")
            self.assertEqual(url, f"{model_free.KILO_BASE}/models")
            return _FakeAsyncResponse(200, json_data=fake_models_payload)

        with mock.patch.object(model_free.httpx, "AsyncClient", _make_fake_async_client(fake_handler)):
            ins = self.client.post("/api/plugins/install", json={"id": "model-free"})
            self.assertEqual(ins.status_code, 200, ins.text)
            self.assertTrue(ins.json()["ok"])

            # model_free phải đứng ngay sau chatgpt (Codex)
            self.assertEqual(
                config.enabled_providers(),
                ["antigravity", "claude", "chatgpt", "model_free", "deepseek"],
            )

            models_res = self.client.get("/api/models?scope=enabled").json()
            group_ids = [g["provider"] for g in models_res["groups"]]
            self.assertEqual(group_ids, ["antigravity", "claude", "chatgpt", "model_free", "deepseek"])
            mf_group = next(g for g in models_res["groups"] if g["provider"] == "model_free")
            self.assertEqual(mf_group["short"], "Model Free")
            self.assertEqual([m["id"] for m in mf_group["models"]], [
                "kilo-auto/free",
                "openrouter/free",
                "google/gemma-4-31b-it:free",
            ])
            # Context window được đồng bộ vào config.cua_so_ngu_canh
            self.assertEqual(config.cua_so_ngu_canh("model_free", "google/gemma-4-31b-it:free"), 262144)

        # Kiểm tra tự động bật ngay sau Codex khi KURO_ENABLED_PROVIDERS để trống
        config.save_env({"KURO_ENABLED_PROVIDERS": "", "KURO_PROVIDER": "model_free"})
        with mock.patch.object(config, "_cli_available", side_effect=lambda p: p in ("antigravity", "claude", "chatgpt")):
            en_auto = config.enabled_providers()
            self.assertEqual(en_auto[:4], ["model_free", "antigravity", "claude", "chatgpt"])

        # Đặt lại KURO_ENABLED_PROVIDERS rồi test gỡ plugin
        config.save_env({"KURO_ENABLED_PROVIDERS": "antigravity,claude,chatgpt,model_free", "KURO_PROVIDER": "model_free"})
        unins = self.client.post("/api/plugins/uninstall", json={"id": "model-free"})
        self.assertEqual(unins.status_code, 200, unins.text)
        self.assertNotIn("model_free", config.enabled_providers())
        self.assertNotEqual(config.PROVIDER, "model_free")
        r_after = self.client.get("/api/models?scope=enabled").json()
        self.assertNotIn("model_free", [g["provider"] for g in r_after["groups"]])

    def test_bridge_auth_probe_and_count_tokens(self):
        goi.cai("model-free")

        # Thiếu / sai token -> 401
        r_unauth = self.client.post("/api/model-free/v1/messages", json={"model": "kilo-auto/free", "messages": []})
        self.assertEqual(r_unauth.status_code, 401)
        r_bad = self.client.post(
            "/api/model-free/v1/messages",
            headers={"Authorization": "Bearer wrong-token"},
            json={"model": "kilo-auto/free", "messages": []},
        )
        self.assertEqual(r_bad.status_code, 401)

        # Probe model kuro-kiem-tra -> 400 nội bộ không gọi upstream
        r_probe = self.client.post(
            "/api/model-free/v1/messages",
            headers={"x-api-key": config.model_free_bridge_token()},
            json={"model": "kuro-kiem-tra", "max_tokens": 1, "messages": [{"role": "user", "content": "hi"}]},
        )
        self.assertEqual(r_probe.status_code, 400)
        self.assertIn("model probe ok", r_probe.text)

        # count_tokens
        r_tok = self.client.post(
            "/api/model-free/v1/messages/count_tokens",
            headers={"Authorization": f"Bearer {config.model_free_bridge_token()}"},
            json={"model": "kilo-auto/free", "messages": [{"role": "user", "content": "Kiểm toán dầm bê tông"}]},
        )
        self.assertEqual(r_tok.status_code, 200)
        self.assertGreaterEqual(r_tok.json()["input_tokens"], 1)

    def test_custom_anthropic_passthrough_and_openai_fallback(self):
        goi.cai("model-free")
        config.save_env({"KURO_BASE_URL_MODEL_FREE": "http://127.0.0.1:18900", "KURO_AI_KEY_MODEL_FREE": "local-key"})
        seen_urls = []

        # Case 1: Custom endpoint hỗ trợ Anthropic /v1/messages
        async def ant_handler(method, url, kwargs):
            seen_urls.append((method, url))
            return _FakeAsyncResponse(
                200,
                json_data={"id": "msg_1", "type": "message", "role": "assistant", "content": [{"type": "text", "text": "Từ OFM"}]},
            )

        with mock.patch.object(model_free.httpx, "AsyncClient", _make_fake_async_client(ant_handler)):
            res = self.client.post(
                "/api/model-free/v1/messages",
                headers={"x-api-key": config.model_free_bridge_token()},
                json={"model": "custom-free", "messages": [{"role": "user", "content": "hello"}]},
            )
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["content"][0]["text"], "Từ OFM")
            self.assertEqual(seen_urls, [("POST", "http://127.0.0.1:18900/v1/messages")])

        # Case 2: Custom endpoint trả 404 ở /v1/messages -> tự chuyển sang OpenAI /v1/chat/completions
        model_free.clear_cache()
        seen_urls.clear()

        async def oai_fallback_handler(method, url, kwargs):
            seen_urls.append((method, url))
            if url.endswith("/v1/messages"):
                return _FakeAsyncResponse(404, text="Not Found")
            return _FakeAsyncResponse(
                200,
                json_data={
                    "id": "chatcmpl_1",
                    "model": "custom-oai",
                    "choices": [{"message": {"role": "assistant", "content": "Qua OpenAI"}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 3},
                },
            )

        with mock.patch.object(model_free.httpx, "AsyncClient", _make_fake_async_client(oai_fallback_handler)):
            res2 = self.client.post(
                "/api/model-free/v1/messages",
                headers={"x-api-key": config.model_free_bridge_token()},
                json={"model": "custom-oai", "messages": [{"role": "user", "content": "hello"}]},
            )
            self.assertEqual(res2.status_code, 200)
            self.assertEqual(res2.json()["content"][0]["text"], "Qua OpenAI")
            self.assertEqual(
                seen_urls,
                [
                    ("POST", "http://127.0.0.1:18900/v1/messages"),
                    ("POST", "http://127.0.0.1:18900/v1/chat/completions"),
                ],
            )


class ProtocolTranslationUnitTests(unittest.TestCase):
    def test_anthropic_to_openai_request_full(self):
        payload = {
            "model": "kilo-auto/free",
            "system": [{"type": "text", "text": "Bạn là trợ lý kỹ sư.", "cache_control": {"type": "ephemeral"}}],
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Xem ảnh này"},
                        {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "QUJD"}},
                    ],
                },
                {
                    "role": "assistant",
                    "content": [
                        {"type": "thinking", "thinking": "đang nghĩ"},
                        {"type": "text", "text": "Mình sẽ chạy công cụ"},
                        {"type": "tool_use", "id": "tu_1", "name": "tinh_python", "input": {"code": "print(1+1)"}},
                    ],
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "tool_result", "tool_use_id": "tu_1", "content": [{"type": "text", "text": "2"}]},
                        {"type": "text", "text": "Tiếp tục"},
                    ],
                },
            ],
            "tools": [
                {
                    "name": "tinh_python",
                    "description": "Chạy python",
                    "input_schema": {"type": "object", "properties": {"code": {"type": "string"}}, "cache_control": {"type": "ephemeral"}},
                }
            ],
            "tool_choice": {"type": "any"},
            "max_tokens": 4096,
            "stream": False,
        }
        oai = model_free.anthropic_to_openai_request(payload)
        self.assertEqual(oai["model"], "kilo-auto/free")
        self.assertEqual(oai["messages"][0], {"role": "system", "content": "Bạn là trợ lý kỹ sư."})
        self.assertEqual(oai["messages"][1]["content"][1]["image_url"]["url"], "data:image/png;base64,QUJD")
        self.assertEqual(oai["messages"][2]["tool_calls"][0]["function"]["name"], "tinh_python")
        self.assertEqual(oai["messages"][3], {"role": "tool", "tool_call_id": "tu_1", "content": "2"})
        self.assertEqual(oai["messages"][4], {"role": "user", "content": "Tiếp tục"})
        self.assertNotIn("cache_control", oai["tools"][0]["function"]["parameters"])
        self.assertEqual(oai["tool_choice"], "required")

        self.assertEqual(model_free.anthropic_to_openai_request({"tool_choice": {"type": "auto"}})["tool_choice"], "auto")
        self.assertEqual(model_free.anthropic_to_openai_request({"tool_choice": {"type": "none"}})["tool_choice"], "none")
        self.assertEqual(
            model_free.anthropic_to_openai_request({"tool_choice": {"type": "tool", "name": "Read"}})["tool_choice"],
            {"type": "function", "function": {"name": "Read"}},
        )

    def test_openai_to_anthropic_response_and_stream(self):
        non_stream = model_free.openai_to_anthropic_response(
            {
                "id": "chatcmpl-123",
                "model": "kilo-auto/free",
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "reasoning_content": "suy nghĩ",
                            "content": "Đáp án",
                            "tool_calls": [{"id": "call_1", "function": {"name": "Read", "arguments": '{"path":"a.py"}'}}],
                        },
                        "finish_reason": "tool_calls",
                    }
                ],
                "usage": {"prompt_tokens": 12, "completion_tokens": 8},
            },
            "kilo-auto/free",
        )
        self.assertEqual(non_stream["stop_reason"], "tool_use")
        self.assertEqual([b["type"] for b in non_stream["content"]], ["thinking", "text", "tool_use"])
        self.assertEqual(non_stream["content"][2]["input"], {"path": "a.py"})

        sse_lines = [
            ": KILO PROCESSING",
            "",
            'data: {"choices":[{"delta":{"reasoning_content":"nghĩ "},"finish_reason":null}]}',
            'data: {"choices":[{"delta":{"content":"Xin "},"finish_reason":null}]}',
            'data: {"choices":[{"delta":{"content":"chào"},"finish_reason":null}]}',
            'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"id":"call_abc","function":{"name":"tinh_python","arguments":"{\\"x\\":"}}]},"finish_reason":null}]}',
            'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"function":{"arguments":"42}"}}]},"finish_reason":"tool_calls"}]}',
            'data: {"choices":[],"usage":{"prompt_tokens":20,"completion_tokens":9}}',
            "data: [DONE]",
        ]

        async def _collect():
            async def _gen():
                for line in sse_lines:
                    yield line

            chunks = []
            async for ch in model_free.stream_openai_to_anthropic(_gen(), "kilo-auto/free"):
                chunks.append(ch)
            return "".join(chunks)

        streamed = asyncio.run(_collect())
        self.assertIn("event: message_start", streamed)
        self.assertIn('"type": "thinking_delta"', streamed)
        self.assertIn('"type": "text_delta"', streamed)
        self.assertIn('"type": "tool_use"', streamed)
        self.assertIn('"type": "input_json_delta"', streamed)
        self.assertIn('"stop_reason": "tool_use"', streamed)
        self.assertIn("event: message_stop", streamed)


class TuChuyenModel(unittest.TestCase):
    """Tự chuyển model khi chậm: model chọn chậm/429 thì model dự phòng ra chữ trước thắng; đã ra chữ thì không đổi."""

    def _chay(self, kich_ban, ds, hedge=0.3):
        import httpx

        def sse(txt):
            return ("data: " + json.dumps({"choices": [{"delta": {"content": txt}}]}) + "\n\ndata: [DONE]\n\n").encode()

        async def handler(req):
            m = json.loads(req.content)["model"]
            kieu, tre = kich_ban[m]
            if kieu == "429":
                return httpx.Response(429, json={"error": {"message": "quá tải"}})
            await asyncio.sleep(tre)
            return httpx.Response(200, content=sse(f"chào từ {m}"), headers={"content-type": "text/event-stream"})

        async def chay():
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
                m, resp, dem, it, giay = await model_free._dua(c, "http://x/v1/chat/completions", {}, {"stream": True}, ds, hedge)
                await resp.aclose()
                return m, "".join(dem)

        return asyncio.run(chay())

    def setUp(self):
        self._td = dict(model_free._TD)
        model_free._TD.clear()
        self._f = model_free.TOC_DO_FILE
        model_free.TOC_DO_FILE = Path(tempfile.mkdtemp()) / "toc-do.json"

    def tearDown(self):
        model_free._TD.clear()
        model_free._TD.update(self._td)
        model_free.TOC_DO_FILE = self._f

    def test_cham_thi_du_phong_thang(self):
        m, chu = self._chay({"a": ("ok", 2.0), "b": ("ok", 0.05)}, ["a", "b"])
        self.assertEqual(m, "b")
        self.assertIn(json.dumps("chào từ b")[1:-1], chu)   # luồng giữ nguyên JSON đã mã hoá
        self.assertGreater(model_free._TD["a"]["ttft"], 0.2)   # model chậm bị ghi nhận để lần sau xếp xuống

    def test_nhanh_thi_giu_model_chon(self):
        m, _ = self._chay({"a": ("ok", 0.05), "b": ("ok", 0.05)}, ["a", "b"])
        self.assertEqual(m, "a")   # model người dùng chọn ra chữ kịp thì không chạy dự phòng

    def test_429_doi_ngay(self):
        m, _ = self._chay({"a": ("429", 0), "b": ("ok", 0.05)}, ["a", "b"], hedge=30)
        self.assertEqual(m, "b")   # không phải chờ hết hedge
        self.assertIn("loi", model_free._TD["a"])
        # model vừa lỗi: lần sau không đứng đầu, model ưu tiên chất lượng đứng trước model lạ
        ds = model_free.thu_tu_model("a", ["a", "x/la:free", "nvidia/nemotron-3.5-super-vl:free", "liquid/lfm-3-1.7b:free"])
        self.assertEqual(ds[:2], ["nvidia/nemotron-3.5-super-vl:free", "a"])
        self.assertNotIn("liquid/lfm-3-1.7b:free", ds)   # model quá nhỏ không làm dự phòng

    def test_tat_ca_hong(self):
        with self.assertRaises(model_free._LoiCong):
            self._chay({"a": ("429", 0), "b": ("429", 0)}, ["a", "b"])


class GiuModel(unittest.TestCase):
    """Chế độ giu (mặc định): chỉ gọi model đã chọn; chậm thì thêm yêu cầu song song cùng model, 429 thì thử lại."""

    def test_che_do(self):
        for v, kq in (("", "doi"), ("giu", "giu"), ("1", "doi"), ("doi", "doi"), ("0", "0")):
            with mock.patch.dict(os.environ, {"KURO_MODEL_FREE_TU_CHUYEN": v}):
                self.assertEqual(model_free.che_do_tu_chuyen(), kq)

    def test_429_roi_cham_van_cung_model(self):
        import httpx
        goi = []

        async def handler(req):
            goi.append(json.loads(req.content)["model"])
            n = len(goi)
            if n == 1:
                return httpx.Response(429, json={"error": {"message": "quá tải"}})
            await asyncio.sleep(3.0 if n == 2 else 0.05)   # lượt 2 kẹt hàng đợi, lượt 3 nhanh
            body = "data: " + json.dumps({"choices": [{"delta": {"content": f"lượt {n}"}}]}) + "\n\ndata: [DONE]\n\n"
            return httpx.Response(200, content=body.encode(), headers={"content-type": "text/event-stream"})

        async def chay():
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
                m, resp, dem, it, _ = await model_free._dua(c, "http://x/v1/chat/completions", {}, {"stream": True},
                                                            ["a"] * 4, hedge=0.3)
                await resp.aclose()
                return m, "".join(dem)

        with mock.patch.object(model_free, "TOC_DO_FILE", Path(tempfile.mkdtemp()) / "t.json"):
            m, chu = asyncio.run(chay())
        self.assertEqual(m, "a")
        self.assertEqual(set(goi), {"a"})                     # không nhảy sang model khác
        self.assertIn(json.dumps("lượt 3")[1:-1], chu)       # lượt song song nhanh hơn thắng


class ChiModelMienPhi(unittest.TestCase):
    """Chọn nhóm Model Free thì không bao giờ gọi model Claude/trả phí qua cổng Kilo."""

    def test_doi_ten_ngoai_danh_sach(self):
        ds = [{"id": "kilo-auto/free"}, {"id": "nvidia/nemotron-3.5-super-vl:free"}]
        with mock.patch.object(model_free, "list_models", mock.AsyncMock(return_value=ds)):
            chay = lambda ten: asyncio.run(model_free.model_mien_phi(ten))
            self.assertEqual(chay("nvidia/nemotron-3.5-super-vl:free"), "nvidia/nemotron-3.5-super-vl:free")
            with mock.patch.dict(os.environ, {config.model_key("model_free"): "nvidia/nemotron-3.5-super-vl:free"}):
                self.assertEqual(chay("claude-sonnet-4-5"), "nvidia/nemotron-3.5-super-vl:free")   # việc nền của Claude Code
            with mock.patch.dict(os.environ, {config.model_key("model_free"): "anthropic/claude-opus-4"}):
                self.assertEqual(chay("claude-haiku-4-5"), "kilo-auto/free")   # model đã chọn không miễn phí: về mặc định


def _make_minimal_pdf(text: str = "") -> bytes:
    """Tạo PDF hợp lệ tối giản trong bộ nhớ (có chữ nếu text != '', hoặc trang trắng/scan nếu rỗng)."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("latin-1") if text else b""
    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        f"4 0 obj << /Length {len(stream)} >> stream\n".encode() + stream + b"\nendstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offs = [0]
    for o in objs:
        offs.append(len(pdf))
        pdf.extend(o)
    xref = len(pdf)
    pdf.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for off in offs[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode())
    pdf.extend(f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(pdf)


class PdfDocumentImageAndClampTests(unittest.TestCase):
    """Kiểm tra xử lý khối document (PDF có chữ & PDF scan), ảnh trong tool_result, chặn tràn max_tokens và chọn model thị giác."""

    def setUp(self):
        self._meta = dict(model_free._MODEL_META)
        model_free._MODEL_META.clear()

    def tearDown(self):
        model_free._MODEL_META.clear()
        model_free._MODEL_META.update(self._meta)

    def test_pdf_document_in_tool_result_and_user_message(self):
        import base64

        text_pdf_b64 = base64.b64encode(_make_minimal_pdf("Hello Kuro PDF 1234567890")).decode("ascii")
        scan_pdf_b64 = base64.b64encode(_make_minimal_pdf("")).decode("ascii")

        # 1. PDF có lớp chữ trong tool_result -> trích text, không nhồi raw base64
        oai_text = model_free.anthropic_to_openai_request({
            "model": "nvidia/nemotron-3.5-lightning:free",
            "messages": [
                {"role": "assistant", "content": [{"type": "tool_use", "id": "tu_1", "name": "Read", "input": {"file_path": "a.pdf"}}]},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": "tu_1",
                            "content": [
                                {"type": "text", "text": "File:"},
                                {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": text_pdf_b64}},
                            ],
                        }
                    ],
                },
            ],
        })
        tool_msg = next(m for m in oai_text["messages"] if m["role"] == "tool")
        self.assertIn("Hello Kuro PDF 1234567890", tool_msg["content"])
        self.assertNotIn(text_pdf_b64[:30], tool_msg["content"])

        # 2. PDF scan không có lớp chữ -> trả hướng dẫn ngắn dùng ảnh PNG / phong_to_pdf, không nhồi raw base64
        oai_scan = model_free.anthropic_to_openai_request({
            "model": "nvidia/nemotron-3.5-lightning:free",
            "messages": [
                {"role": "assistant", "content": [{"type": "tool_use", "id": "tu_2", "name": "Read", "input": {"file_path": "scan.pdf"}}]},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": "tu_2",
                            "content": [
                                {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": scan_pdf_b64}},
                            ],
                        }
                    ],
                },
            ],
        })
        tool_scan = next(m for m in oai_scan["messages"] if m["role"] == "tool")
        self.assertIn("PDF scan 1 trang", tool_scan["content"])
        self.assertIn(".attachments/pdf_*", tool_scan["content"])
        self.assertNotIn(scan_pdf_b64[:25], json.dumps(oai_scan))

        # 3. Khối document trong user message + khối lạ quá cỡ trong tool_result -> cắt gọn an toàn
        huge_str = "A" * 5000
        oai_doc_user = model_free.anthropic_to_openai_request({
            "model": "kilo-auto/free",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": text_pdf_b64}},
                    ],
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": "tu_3",
                            "content": [{"type": "custom_blob", "data": huge_str}],
                        }
                    ],
                },
            ],
        })
        self.assertIn("Hello Kuro PDF 1234567890", oai_doc_user["messages"][0]["content"])
        self.assertIn("<omitted 5000 chars>", oai_doc_user["messages"][1]["content"])

    def test_tool_result_images_allow_vs_text_only_and_pruning(self):
        img_block = {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "QUJD"}}
        msgs = []
        for idx in range(6):
            msgs.append({"role": "assistant", "content": [{"type": "tool_use", "id": f"tu_{idx}", "name": "Read", "input": {}}]})
            msgs.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"tu_{idx}", "content": [img_block]}]})

        # allow_images=True: giữ ảnh theo sau role=tool và tỉa bớt ảnh cũ chỉ giữ tối đa MAX_IMAGES_PER_TURN ảnh mới nhất
        oai_vis = model_free.anthropic_to_openai_request({"model": "nvidia/nemotron-3.5-super-vl:free", "messages": msgs}, allow_images=True)
        kept_imgs = sum(
            1
            for m in oai_vis["messages"]
            if isinstance(m.get("content"), list)
            for b in m["content"]
            if isinstance(b, dict) and b.get("type") == "image_url"
        )
        self.assertEqual(kept_imgs, model_free.MAX_IMAGES_PER_TURN)
        # Ảnh ở lượt cuối cùng phải còn nguyên
        self.assertEqual(oai_vis["messages"][-1]["role"], "user")
        self.assertEqual(oai_vis["messages"][-1]["content"][1]["image_url"]["url"], "data:image/png;base64,QUJD")

        # allow_images=False (model chỉ nhận text): không phát image_url và có ghi chú rõ
        oai_txt = model_free.anthropic_to_openai_request({"model": "nvidia/nemotron-3.5-lightning:free", "messages": msgs[:2]}, allow_images=False)
        self.assertNotIn("image_url", json.dumps(oai_txt))
        self.assertIn("chỉ hỗ trợ văn bản", oai_txt["messages"][-1]["content"])
        self.assertIn("phong_to_pdf", oai_txt["messages"][-1]["content"])   # model không nhìn được ảnh: chỉ sang bản OCR
        # Chữ OCR của phong_to_pdf phải tới model chỉ-văn-bản nguyên vẹn (cả ↕ và ?)
        ocr = "(OCR ở 300 dpi.)\n0.15: 0.35 1000\n0.55: 0.10 800↕ | 0.80 19↕?"
        oai_ocr = model_free.anthropic_to_openai_request({"model": "nvidia/nemotron-3.5-lightning:free", "messages": [
            msgs[0], {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "tu_0",
                                                   "content": [{"type": "text", "text": ocr}]}]}]}, allow_images=False)
        self.assertIn(ocr, oai_ocr["messages"][-1]["content"])

    def test_max_tokens_clamp_vision_routing_and_error_extract(self):
        # Clamp max_tokens theo max_output_tokens của model
        oai_clamped = model_free.anthropic_to_openai_request(
            {"model": "liquid/lfm-3-1.7b:free", "max_tokens": 32000, "messages": [{"role": "user", "content": "hi"}]},
            max_output_tokens=8192,
        )
        self.assertEqual(oai_clamped["max_tokens"], 8192)

        # Model routing khi request có ảnh: ưu tiên model có thị giác lên trước model text-only
        model_free._MODEL_META["nvidia/nemotron-3.5-lightning:free"] = {"vision": False, "max_output_tokens": 65536, "context_length": 1000000}
        model_free._MODEL_META["nvidia/nemotron-3.5-super-vl:free"] = {"vision": True, "max_output_tokens": 131072, "context_length": 1000000}
        model_free._MODEL_META["reflection/beam-contributor"] = {"vision": False, "max_output_tokens": 131072, "context_length": 1048576}
        order = model_free.thu_tu_model(
            "nvidia/nemotron-3.5-lightning:free",
            ["nvidia/nemotron-3.5-lightning:free", "reflection/beam-contributor", "nvidia/nemotron-3.5-super-vl:free"],
            can_anh=True,
        )
        self.assertEqual(order[0], "nvidia/nemotron-3.5-super-vl:free")

        # _extract_error_message bung được metadata.raw và detail
        raw_kilo = json.dumps({
            "error": {
                "message": "Provider returned error",
                "metadata": {"raw": json.dumps({"error": {"message": "Context length exceeded"}})},
            }
        })
        self.assertIn("Context length exceeded", model_free._extract_error_message(raw_kilo, 400))
        self.assertEqual(model_free._extract_error_message(json.dumps({"detail": "Rejected unsafe upstream"}), 400), "Rejected unsafe upstream")


if __name__ == "__main__":
    unittest.main()
