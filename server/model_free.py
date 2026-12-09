"""Nhà cung cấp Model Free cho Kuro OS:
- Mặc định: lấy danh sách model miễn phí công khai từ Kilo AI public gateway (https://ai-gateway.kilo.ai/api/v1),
  không cần tài khoản hay API key, gửi User-Agent trung thực Kuro-OS/1.0.
- Tuỳ chọn: nối sang cổng local khác (vd OFM standalone http://127.0.0.1:18900 hoặc máy chủ OpenAI/Anthropic-compatible)
  thông qua KURO_BASE_URL_MODEL_FREE và KURO_AI_KEY_MODEL_FREE.
- Cầu chuyển đổi nội bộ Anthropic `/v1/messages` <-> OpenAI `/chat/completions` (stream + non-stream + tool_use)
  để Claude Code chạy trơn tru với đầy đủ công cụ, MCP và skill của Kuro.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
import uuid
from typing import Any, AsyncIterator

import httpx
from fastapi.responses import JSONResponse, Response, StreamingResponse

import config

KILO_BASE = "https://ai-gateway.kilo.ai/api/v1"
DEFAULT_MODEL = "kilo-auto/free"
USER_AGENT = "Kuro-OS/1.0"
KILO_HEADERS = {
    "Accept": "application/json",
    "User-Agent": USER_AGENT,
    "HTTP-Referer": "https://kilo.ai/",
    "X-Title": "Kuro OS",
}

CACHE_TTL = 300.0
_CACHE: dict[str, Any] = {"key": "", "ts": 0.0, "models": [], "error": ""}
_PROTO_CACHE: dict[str, str] = {}


def clear_cache() -> None:
    """Xóa cache danh sách model và bộ nhớ giao thức cổng tuỳ chỉnh."""
    _CACHE.update({"key": "", "ts": 0.0, "models": [], "error": ""})
    _PROTO_CACHE.clear()


def _join_v1(base: str, suffix: str) -> str:
    b = base.strip().rstrip("/")
    s = suffix.lstrip("/")
    if b.endswith("/v1"):
        return f"{b}/{s}"
    return f"{b}/v1/{s}"


def upstream_info() -> dict[str, str]:
    """Đọc cấu hình cổng đích hiện tại (Kilo mặc định hoặc cổng tuỳ chỉnh)."""
    custom_url = os.getenv(config.url_key("model_free"), "").strip().rstrip("/")
    key = config.get_provider_key("model_free").strip()
    if not custom_url:
        return {"mode": "kilo", "base": KILO_BASE, "key": ""}
    return {"mode": "custom", "base": custom_url, "key": key}


def cache_status() -> dict[str, Any]:
    info = upstream_info()
    return {
        "mode": info["mode"],
        "base": info["base"],
        "count": len(_CACHE.get("models") or []),
        "error": _CACHE.get("error") or "",
    }


def _safe_int(val: Any, default: int = 0) -> int:
    try:
        n = int(val)
        return n if n > 0 else default
    except (TypeError, ValueError):
        return default


def _sort_kilo_models(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def _rank(m: dict[str, Any]) -> tuple[int, str]:
        mid = m["id"]
        if mid == DEFAULT_MODEL:
            return (0, "")
        if mid == "openrouter/free":
            return (1, "")
        return (2, (m.get("ten") or mid).lower())

    return sorted(items, key=_rank)


def _update_context_cache(models: list[dict[str, Any]]) -> None:
    for m in models:
        mid = str(m.get("id") or "").strip().lower()
        ctx = _safe_int(m.get("context_length"), 0)
        if mid and ctx > 0:
            config._MODEL_FREE_CONTEXTS[mid] = ctx


async def list_models(force: bool = False) -> list[dict[str, Any]]:
    """Lấy danh sách model miễn phí (cache 5 phút theo cấu hình cổng)."""
    info = upstream_info()
    cache_key = f"{info['mode']}|{info['base']}|{int(bool(info['key']))}"
    now = time.monotonic()
    if not force and _CACHE["key"] == cache_key and _CACHE["models"] and (now - _CACHE["ts"] < CACHE_TTL):
        return list(_CACHE["models"])

    if info["mode"] == "kilo":
        try:
            async with httpx.AsyncClient(timeout=12.0, follow_redirects=False) as client:
                resp = await client.get(f"{KILO_BASE}/models", headers=KILO_HEADERS)
                resp.raise_for_status()
                payload = resp.json()
            raw_list = payload.get("data") if isinstance(payload, dict) else []
            models: list[dict[str, Any]] = []
            seen: set[str] = set()
            for item in raw_list or []:
                if not isinstance(item, dict):
                    continue
                mid = str(item.get("id") or "").strip()
                if not mid or mid in seen:
                    continue
                is_free = (item.get("isFree") is True) or mid.endswith(":free")
                if not is_free:
                    continue
                seen.add(mid)
                ten = str(item.get("name") or mid).strip()
                ctx = _safe_int(item.get("context_length"), 0)
                models.append({
                    "id": mid,
                    "ten": ten,
                    "context_length": ctx,
                    "source": "kilo",
                    "free": True,
                })
            if not models:
                models = [{"id": DEFAULT_MODEL, "ten": "Auto Free (Kilo)", "context_length": 256000, "source": "kilo", "free": True}]
            models = _sort_kilo_models(models)
            _update_context_cache(models)
            _CACHE.update({"key": cache_key, "ts": now, "models": models, "error": ""})
            return list(models)
        except Exception as e:
            _CACHE["error"] = f"{type(e).__name__}: {e}"
            if _CACHE["key"] == cache_key and _CACHE["models"]:
                return list(_CACHE["models"])
            fallback = [{"id": DEFAULT_MODEL, "ten": "Auto Free (Kilo)", "context_length": 256000, "source": "kilo", "free": True}]
            _update_context_cache(fallback)
            return fallback

    # Cổng tuỳ chỉnh (vd OFM standalone / OpenAI-compatible / Anthropic-compatible)
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if info["key"]:
        headers["Authorization"] = f"Bearer {info['key']}"
        headers["x-api-key"] = info["key"]
    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
            resp = await client.get(_join_v1(info["base"], "models"), headers=headers)
            resp.raise_for_status()
            payload = resp.json()
        raw_list = []
        if isinstance(payload, dict):
            raw_list = payload.get("data") or payload.get("models") or []
        elif isinstance(payload, list):
            raw_list = payload
        models = []
        seen = set()
        for item in raw_list or []:
            if isinstance(item, str):
                mid, ten, ctx = item.strip(), item.strip(), 0
            elif isinstance(item, dict):
                mid = str(item.get("id") or item.get("model") or "").strip()
                ten = str(item.get("name") or item.get("display_name") or item.get("ten") or mid).strip()
                ctx = _safe_int(item.get("context_length") or item.get("max_context_tokens"), 0)
            else:
                continue
            if not mid or mid in seen:
                continue
            seen.add(mid)
            models.append({
                "id": mid,
                "ten": ten or mid,
                "context_length": ctx,
                "source": "custom",
                "free": True,
            })
        _update_context_cache(models)
        _CACHE.update({"key": cache_key, "ts": now, "models": models, "error": ""})
        return list(models)
    except Exception as e:
        _CACHE["error"] = f"{type(e).__name__}: {e}"
        if _CACHE["key"] == cache_key and _CACHE["models"]:
            return list(_CACHE["models"])
        return []


def _strip_anthropic_fields(obj: Any) -> Any:
    """Loại bỏ các trường đặc thù Anthropic (như cache_control) khỏi schema/payload."""
    if isinstance(obj, dict):
        return {k: _strip_anthropic_fields(v) for k, v in obj.items() if k != "cache_control"}
    if isinstance(obj, list):
        return [_strip_anthropic_fields(x) for x in obj]
    return obj


def _flatten_text_blocks(val: Any) -> str:
    if isinstance(val, str):
        return val
    if not isinstance(val, list):
        return "" if val is None else json.dumps(val, ensure_ascii=False)
    parts: list[str] = []
    for b in val:
        if isinstance(b, str):
            parts.append(b)
        elif isinstance(b, dict):
            btype = b.get("type")
            if btype == "text" and isinstance(b.get("text"), str):
                parts.append(b["text"])
            elif isinstance(b.get("content"), str):
                parts.append(b["content"])
            elif btype != "thinking" and btype != "redacted_thinking":
                parts.append(json.dumps(b, ensure_ascii=False))
    return "\n".join(p for p in parts if p)


def _flatten_tool_result_content(val: Any) -> str:
    if isinstance(val, str):
        return val
    if isinstance(val, list):
        out: list[str] = []
        for item in val:
            if isinstance(item, str):
                out.append(item)
            elif isinstance(item, dict):
                if item.get("type") == "text" and isinstance(item.get("text"), str):
                    out.append(item["text"])
                elif item.get("type") == "image":
                    out.append("[image]")
                else:
                    out.append(json.dumps(item, ensure_ascii=False))
            else:
                out.append(str(item))
        return "\n".join(out)
    if val is None:
        return ""
    return json.dumps(val, ensure_ascii=False)


def _anthropic_image_to_openai(block: dict[str, Any]) -> dict[str, Any] | None:
    src = block.get("source")
    if not isinstance(src, dict):
        return None
    stype = src.get("type")
    if stype == "base64":
        media = src.get("media_type") or "image/png"
        data = src.get("data") or ""
        return {"type": "image_url", "image_url": {"url": f"data:{media};base64,{data}"}}
    if stype == "url" and src.get("url"):
        return {"type": "image_url", "image_url": {"url": str(src["url"])}}
    return None


def anthropic_to_openai_request(body: dict[str, Any]) -> dict[str, Any]:
    """Chuyển payload Anthropic `/v1/messages` sang OpenAI `/chat/completions`."""
    model = str(body.get("model") or DEFAULT_MODEL).strip() or DEFAULT_MODEL
    oai_msgs: list[dict[str, Any]] = []

    sys_raw = body.get("system")
    sys_txt = _flatten_text_blocks(sys_raw) if sys_raw else ""
    if sys_txt:
        oai_msgs.append({"role": "system", "content": sys_txt})

    for msg in body.get("messages") or []:
        if not isinstance(msg, dict):
            continue
        role = str(msg.get("role") or "user").strip()
        content = msg.get("content")
        if isinstance(content, str):
            oai_msgs.append({"role": role, "content": content})
            continue
        if not isinstance(content, list):
            oai_msgs.append({"role": role, "content": "" if content is None else str(content)})
            continue

        if role == "assistant":
            texts: list[str] = []
            tool_calls: list[dict[str, Any]] = []
            for b in content:
                if not isinstance(b, dict):
                    continue
                btype = b.get("type")
                if btype == "text":
                    t = b.get("text")
                    if isinstance(t, str) and t:
                        texts.append(t)
                elif btype == "tool_use":
                    tc_id = str(b.get("id") or f"call_{uuid.uuid4().hex[:12]}")
                    name = str(b.get("name") or "")
                    inp = b.get("input")
                    args_str = inp if isinstance(inp, str) else json.dumps(inp if inp is not None else {}, ensure_ascii=False)
                    tool_calls.append({
                        "id": tc_id,
                        "type": "function",
                        "function": {"name": name, "arguments": args_str},
                    })
            text_joined = "\n".join(texts)
            out_msg: dict[str, Any] = {
                "role": "assistant",
                "content": text_joined if text_joined else (None if tool_calls else ""),
            }
            if tool_calls:
                out_msg["tool_calls"] = tool_calls
            oai_msgs.append(out_msg)
        else:
            # user (hoặc vai trò khác): tách tool_result thành message role=tool trước, rồi tới phần text/image
            parts: list[dict[str, Any]] = []
            texts = []
            has_image = False
            for b in content:
                if not isinstance(b, dict):
                    continue
                btype = b.get("type")
                if btype == "tool_result":
                    oai_msgs.append({
                        "role": "tool",
                        "tool_call_id": str(b.get("tool_use_id") or ""),
                        "content": _flatten_tool_result_content(b.get("content")),
                    })
                elif btype == "text":
                    t = b.get("text")
                    if isinstance(t, str):
                        texts.append(t)
                        parts.append({"type": "text", "text": t})
                elif btype == "image":
                    img = _anthropic_image_to_openai(b)
                    if img:
                        has_image = True
                        parts.append(img)
            if parts:
                if has_image:
                    oai_msgs.append({"role": role, "content": parts})
                else:
                    oai_msgs.append({"role": role, "content": "\n".join(texts)})

    out: dict[str, Any] = {
        "model": model,
        "messages": oai_msgs,
        "stream": bool(body.get("stream")),
    }
    if isinstance(body.get("max_tokens"), int) and body["max_tokens"] > 0:
        out["max_tokens"] = body["max_tokens"]
    for k in ("temperature", "top_p"):
        if body.get(k) is not None:
            out[k] = body[k]
    if body.get("stop_sequences"):
        out["stop"] = body["stop_sequences"]

    raw_tools = body.get("tools") or []
    oai_tools: list[dict[str, Any]] = []
    for t in raw_tools:
        if not isinstance(t, dict) or not t.get("name"):
            continue
        schema = _strip_anthropic_fields(t.get("input_schema") or {"type": "object", "properties": {}})
        oai_tools.append({
            "type": "function",
            "function": {
                "name": str(t["name"]),
                "description": str(t.get("description") or ""),
                "parameters": schema,
            },
        })
    if oai_tools:
        out["tools"] = oai_tools

    tc = body.get("tool_choice")
    if isinstance(tc, dict):
        tct = tc.get("type")
        if tct == "auto":
            out["tool_choice"] = "auto"
        elif tct == "any":
            out["tool_choice"] = "required"
        elif tct == "none":
            out["tool_choice"] = "none"
        elif tct == "tool" and tc.get("name"):
            out["tool_choice"] = {"type": "function", "function": {"name": str(tc["name"])}}
    elif isinstance(tc, str) and tc in ("auto", "none", "required"):
        out["tool_choice"] = tc

    if out["stream"]:
        out["stream_options"] = {"include_usage": True}
    return out


def map_stop_reason(finish_reason: str | None, has_tool_use: bool = False) -> str:
    if finish_reason == "tool_calls" or has_tool_use:
        return "tool_use"
    if finish_reason == "length":
        return "max_tokens"
    return "end_turn"


def _parse_json_obj(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            val = json.loads(raw)
            return val if isinstance(val, dict) else {"value": val}
        except ValueError:
            return {"raw": raw}
    return {}


def openai_to_anthropic_response(data: dict[str, Any], model: str) -> dict[str, Any]:
    """Chuyển phản hồi JSON OpenAI Chat Completions sang Anthropic Message."""
    choices = data.get("choices") or []
    choice = choices[0] if choices and isinstance(choices[0], dict) else {}
    msg = choice.get("message") if isinstance(choice.get("message"), dict) else {}

    blocks: list[dict[str, Any]] = []
    reasoning = msg.get("reasoning_content") or msg.get("reasoning")
    if isinstance(reasoning, str) and reasoning:
        blocks.append({"type": "thinking", "thinking": reasoning})

    content = msg.get("content")
    if isinstance(content, str) and content:
        blocks.append({"type": "text", "text": content})

    tool_calls = msg.get("tool_calls") or []
    has_tools = False
    for tc in tool_calls:
        if not isinstance(tc, dict):
            continue
        fn = tc.get("function") or {}
        name = str(fn.get("name") or "tool")
        tc_id = str(tc.get("id") or f"toolu_{uuid.uuid4().hex[:16]}")
        blocks.append({
            "type": "tool_use",
            "id": tc_id,
            "name": name,
            "input": _parse_json_obj(fn.get("arguments")),
        })
        has_tools = True

    if not blocks:
        blocks.append({"type": "text", "text": ""})

    usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
    return {
        "id": str(data.get("id") or f"msg_{uuid.uuid4().hex[:20]}"),
        "type": "message",
        "role": "assistant",
        "model": str(data.get("model") or model or DEFAULT_MODEL),
        "content": blocks,
        "stop_reason": map_stop_reason(choice.get("finish_reason"), has_tool_use=has_tools),
        "stop_sequence": None,
        "usage": {
            "input_tokens": int(usage.get("prompt_tokens") or 0),
            "output_tokens": int(usage.get("completion_tokens") or 0),
        },
    }


def _sse(event: str, payload: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _anthropic_error_payload(err_type: str, message: str) -> dict[str, Any]:
    return {"type": "error", "error": {"type": err_type, "message": message}}


def _extract_error_message(raw_text: str, status_code: int) -> str:
    try:
        j = json.loads(raw_text)
        if isinstance(j, dict):
            err = j.get("error")
            if isinstance(err, dict) and err.get("message"):
                return str(err["message"])
            if isinstance(err, str) and err:
                return err
            if j.get("message"):
                return str(j["message"])
    except ValueError:
        pass
    txt = (raw_text or "").strip()
    return txt[:400] if txt else f"HTTP {status_code}"


def _error_type_for_status(status_code: int) -> str:
    if status_code in (401, 403):
        return "authentication_error"
    if status_code == 429:
        return "rate_limit_error"
    if status_code >= 500:
        return "api_error"
    return "invalid_request_error"


async def stream_openai_to_anthropic(lines_iter: AsyncIterator[str], model: str) -> AsyncIterator[str]:
    """Chuyển luồng SSE OpenAI Chat Completions sang chuẩn SSE Anthropic Messages."""
    msg_id = f"msg_{uuid.uuid4().hex[:20]}"
    eff_model = model or DEFAULT_MODEL
    yield _sse("message_start", {
        "type": "message_start",
        "message": {
            "id": msg_id,
            "type": "message",
            "role": "assistant",
            "model": eff_model,
            "content": [],
            "stop_reason": None,
            "stop_sequence": None,
            "usage": {"input_tokens": 0, "output_tokens": 0},
        },
    })

    next_idx = 0
    open_thinking_idx: int | None = None
    open_text_idx: int | None = None
    tool_blocks: dict[int, int] = {}
    open_tool_indices: set[int] = set()
    finish_reason: str | None = None
    input_tokens = 0
    output_tokens = 0

    def close_thinking() -> str | None:
        nonlocal open_thinking_idx
        if open_thinking_idx is None:
            return None
        ev = _sse("content_block_stop", {"type": "content_block_stop", "index": open_thinking_idx})
        open_thinking_idx = None
        return ev

    def close_text() -> str | None:
        nonlocal open_text_idx
        if open_text_idx is None:
            return None
        ev = _sse("content_block_stop", {"type": "content_block_stop", "index": open_text_idx})
        open_text_idx = None
        return ev

    saw_sse = False
    raw_json_lines: list[str] = []

    async for raw_line in lines_iter:
        line = raw_line.rstrip("\r\n")
        if not saw_sse:
            stripped = line.strip()
            if not stripped or stripped.startswith(":"):
                continue
            if stripped.startswith("data:") or stripped.startswith("event:"):
                saw_sse = True
            else:
                raw_json_lines.append(line)
                continue

        stripped = line.strip()
        if not stripped or stripped.startswith(":"):
            continue
        if not stripped.startswith("data:"):
            continue
        data_str = stripped[5:].strip()
        if data_str == "[DONE]":
            break
        try:
            chunk = json.loads(data_str)
        except ValueError:
            continue
        if not isinstance(chunk, dict):
            continue
        if chunk.get("error"):
            err = chunk["error"]
            emsg = err.get("message") if isinstance(err, dict) else str(err)
            yield _sse("error", _anthropic_error_payload("api_error", str(emsg or "Upstream stream error")))
            return

        usage = chunk.get("usage")
        if isinstance(usage, dict):
            if usage.get("prompt_tokens") is not None:
                input_tokens = int(usage.get("prompt_tokens") or 0)
            if usage.get("completion_tokens") is not None:
                output_tokens = int(usage.get("completion_tokens") or 0)

        choices = chunk.get("choices") or []
        if not choices or not isinstance(choices[0], dict):
            continue
        choice = choices[0]
        if choice.get("finish_reason"):
            finish_reason = str(choice["finish_reason"])
        delta = choice.get("delta") if isinstance(choice.get("delta"), dict) else {}

        reasoning = delta.get("reasoning_content") or delta.get("reasoning")
        if isinstance(reasoning, str) and reasoning:
            if ev := close_text():
                yield ev
            if open_thinking_idx is None:
                open_thinking_idx = next_idx
                next_idx += 1
                yield _sse("content_block_start", {
                    "type": "content_block_start",
                    "index": open_thinking_idx,
                    "content_block": {"type": "thinking", "thinking": ""},
                })
            yield _sse("content_block_delta", {
                "type": "content_block_delta",
                "index": open_thinking_idx,
                "delta": {"type": "thinking_delta", "thinking": reasoning},
            })

        text_delta = delta.get("content")
        if isinstance(text_delta, str) and text_delta:
            if ev := close_thinking():
                yield ev
            if open_text_idx is None:
                open_text_idx = next_idx
                next_idx += 1
                yield _sse("content_block_start", {
                    "type": "content_block_start",
                    "index": open_text_idx,
                    "content_block": {"type": "text", "text": ""},
                })
            yield _sse("content_block_delta", {
                "type": "content_block_delta",
                "index": open_text_idx,
                "delta": {"type": "text_delta", "text": text_delta},
            })

        tc_deltas = delta.get("tool_calls") or []
        if tc_deltas:
            if ev := close_thinking():
                yield ev
            if ev := close_text():
                yield ev
            for tc in tc_deltas:
                if not isinstance(tc, dict):
                    continue
                oai_idx = int(tc.get("index", 0))
                fn = tc.get("function") if isinstance(tc.get("function"), dict) else {}
                if oai_idx not in tool_blocks:
                    blk_idx = next_idx
                    next_idx += 1
                    tool_blocks[oai_idx] = blk_idx
                    open_tool_indices.add(blk_idx)
                    yield _sse("content_block_start", {
                        "type": "content_block_start",
                        "index": blk_idx,
                        "content_block": {
                            "type": "tool_use",
                            "id": str(tc.get("id") or f"toolu_{uuid.uuid4().hex[:16]}"),
                            "name": str(fn.get("name") or "tool"),
                            "input": {},
                        },
                    })
                blk_idx = tool_blocks[oai_idx]
                args_part = fn.get("arguments")
                if isinstance(args_part, str) and args_part:
                    yield _sse("content_block_delta", {
                        "type": "content_block_delta",
                        "index": blk_idx,
                        "delta": {"type": "input_json_delta", "partial_json": args_part},
                    })

    # Trường hợp máy chủ trả về một khối JSON duy nhất thay vì SSE
    if not saw_sse and raw_json_lines:
        raw_doc = "\n".join(raw_json_lines).strip()
        try:
            doc = json.loads(raw_doc)
        except ValueError:
            yield _sse("error", _anthropic_error_payload("api_error", f"Phản hồi không hợp lệ: {raw_doc[:200]}"))
            return
        if isinstance(doc, dict) and doc.get("error"):
            yield _sse("error", _anthropic_error_payload("api_error", _extract_error_message(raw_doc, 500)))
            return
        if isinstance(doc, dict):
            converted = openai_to_anthropic_response(doc, eff_model)
            for idx, blk in enumerate(converted["content"]):
                btype = blk.get("type")
                if btype == "thinking":
                    yield _sse("content_block_start", {"type": "content_block_start", "index": idx, "content_block": {"type": "thinking", "thinking": ""}})
                    yield _sse("content_block_delta", {"type": "content_block_delta", "index": idx, "delta": {"type": "thinking_delta", "thinking": blk.get("thinking", "")}})
                    yield _sse("content_block_stop", {"type": "content_block_stop", "index": idx})
                elif btype == "tool_use":
                    yield _sse("content_block_start", {"type": "content_block_start", "index": idx, "content_block": {"type": "tool_use", "id": blk["id"], "name": blk["name"], "input": {}}})
                    yield _sse("content_block_delta", {"type": "content_block_delta", "index": idx, "delta": {"type": "input_json_delta", "partial_json": json.dumps(blk.get("input") or {}, ensure_ascii=False)}})
                    yield _sse("content_block_stop", {"type": "content_block_stop", "index": idx})
                else:
                    yield _sse("content_block_start", {"type": "content_block_start", "index": idx, "content_block": {"type": "text", "text": ""}})
                    if blk.get("text"):
                        yield _sse("content_block_delta", {"type": "content_block_delta", "index": idx, "delta": {"type": "text_delta", "text": blk["text"]}})
                    yield _sse("content_block_stop", {"type": "content_block_stop", "index": idx})
            yield _sse("message_delta", {
                "type": "message_delta",
                "delta": {"stop_reason": converted["stop_reason"], "stop_sequence": None},
                "usage": converted["usage"],
            })
            yield _sse("message_stop", {"type": "message_stop"})
            return

    if ev := close_thinking():
        yield ev
    if ev := close_text():
        yield ev
    for blk_idx in sorted(open_tool_indices):
        yield _sse("content_block_stop", {"type": "content_block_stop", "index": blk_idx})

    delta_usage: dict[str, int] = {"output_tokens": output_tokens}
    if input_tokens > 0:
        delta_usage["input_tokens"] = input_tokens
    yield _sse("message_delta", {
        "type": "message_delta",
        "delta": {
            "stop_reason": map_stop_reason(finish_reason, has_tool_use=bool(tool_blocks)),
            "stop_sequence": None,
        },
        "usage": delta_usage,
    })
    yield _sse("message_stop", {"type": "message_stop"})


def estimate_tokens(body: dict[str, Any]) -> int:
    """Ước lượng bảo thủ số token đầu vào cho `/v1/messages/count_tokens`."""
    try:
        raw = json.dumps(body, ensure_ascii=False)
    except (TypeError, ValueError):
        raw = str(body)
    return max(1, len(raw) // 4)


async def _try_custom_anthropic(base: str, key: str, body: dict[str, Any]) -> Response | None:
    """Thử chuyển tiếp nguyên bản Anthropic `/v1/messages` cho cổng tuỳ chỉnh (vd OFM standalone).
    Trả về None nếu cổng trả 404/405 (chuyển sang đường OpenAI `/chat/completions`).
    """
    endpoint = _join_v1(base, "messages")
    stream = bool(body.get("stream"))
    headers: dict[str, str] = {
        "Content-Type": "application/json",
        "Accept": "text/event-stream" if stream else "application/json",
        "anthropic-version": "2023-06-01",
        "User-Agent": USER_AGENT,
    }
    if key:
        headers["Authorization"] = f"Bearer {key}"
        headers["x-api-key"] = key

    timeout = httpx.Timeout(connect=15.0, read=300.0, write=30.0, pool=15.0)
    client = httpx.AsyncClient(timeout=timeout, follow_redirects=True)
    try:
        req = client.build_request("POST", endpoint, json=body, headers=headers)
        resp = await client.send(req, stream=True)
    except httpx.HTTPError as e:
        await client.aclose()
        return JSONResponse(
            status_code=502,
            content=_anthropic_error_payload("api_error", f"Không kết nối được cổng {base}: {e}"),
        )

    if resp.status_code in (404, 405):
        await resp.aclose()
        await client.aclose()
        _PROTO_CACHE[base] = "openai"
        return None

    _PROTO_CACHE[base] = "anthropic"
    ctype = (resp.headers.get("content-type") or "").lower()
    if resp.status_code < 400 and "text/event-stream" in ctype:
        async def _pass_stream() -> AsyncIterator[bytes]:
            try:
                async for chunk in resp.aiter_bytes():
                    yield chunk
            finally:
                await resp.aclose()
                await client.aclose()

        return StreamingResponse(_pass_stream(), status_code=resp.status_code, media_type="text/event-stream")

    raw = await resp.aread()
    media = resp.headers.get("content-type") or "application/json"
    status = resp.status_code
    await resp.aclose()
    await client.aclose()
    return Response(content=raw, status_code=status, media_type=media)


# ---------- Tự chuyển model khi chậm (chỉ cổng Kilo) ----------
# Model miễn phí lúc 1 s, lúc 45 s mới ra chữ đầu, hay bị 429. Đua xuất phát lệch: model người dùng chọn chạy trước,
# quá HEDGE giây chưa ra chữ thì chạy thêm model dự phòng song song, ai ra chữ trước thì thắng, còn lại bị đóng.
# Chỉ đổi TRƯỚC chữ đầu tiên: đã ra chữ thì không đổi giữa chừng (không lặp, không trộn câu trả lời).
TOC_DO_FILE = config.STATE / "model-free-toc-do.json"
HAN_TONG_S = 75.0            # quá hạn mà chưa model nào ra chữ: báo lỗi
SONG_SONG_TOI_DA = 3
NGHI_KHI_LOI_S = 180.0       # model vừa 429/5xx/quá chậm: tạm không dùng làm dự phòng
# shortcut: chất lượng xếp theo danh sách ghi tay (Kilo không cho điểm chất lượng), đổi khi danh sách free đổi
# hoặc khi có bộ chấm điểm. Model lớn/mạnh trước; model nhỏ và bộ định tuyến không dùng làm dự phòng.
UU_TIEN = ("nvidia/nemotron-3-ultra-550b-a55b:free", "nvidia/nemotron-3.5-super-vl:free", "meta/muse-ember-1.1:free",
           "google/gemma-4-31b-it:free", "reflection/beam-contributor")
KHONG_DU_PHONG = ("1.7b", "nano", "scaledown/", "kilo-auto/", "openrouter/free")
_TD: dict[str, dict[str, float]] = {}   # model -> {"ttft": giây chữ đầu (trung bình trượt), "loi": lúc lỗi gần nhất}


def che_do_tu_chuyen() -> str:
    """doi (mặc định): đảo giữa các model MIỄN PHÍ của Kilo (không bao giờ sang model trả phí/Claude);
    giu: chỉ model đã chọn, chậm thì gửi thêm yêu cầu song song tới chính model đó; 0: tắt (đi thẳng như cũ)."""
    v = os.getenv("KURO_MODEL_FREE_TU_CHUYEN", "doi").strip().lower()
    return {"giu": "giu", "0": "0", "tat": "0"}.get(v, "doi")


def tu_chuyen_bat() -> bool:
    return che_do_tu_chuyen() != "0"


def _nap_toc_do() -> None:
    if not _TD:
        try:
            _TD.update(json.loads(TOC_DO_FILE.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass


def _ghi_toc_do(model: str, ttft: float | None = None, loi: bool = False) -> None:
    d = _TD.setdefault(model, {})
    if ttft is not None:
        d["ttft"] = round(ttft if "ttft" not in d else 0.6 * d["ttft"] + 0.4 * ttft, 2)
    if loi:
        d["loi"] = time.time()
    try:
        TOC_DO_FILE.write_text(json.dumps(_TD, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def thu_tu_model(chon: str, ds: list[str]) -> list[str]:
    """Model người dùng chọn đứng đầu (trừ khi vừa lỗi), sau là dự phòng: ưu tiên chất lượng rồi tốc độ đã đo."""
    _nap_toc_do()
    now = time.time()
    nghi = lambda m: now - _TD.get(m, {}).get("loi", 0) < NGHI_KHI_LOI_S
    def diem(m: str) -> float:   # giây chữ đầu ước lượng + phạt khi không nằm trong nhóm ưu tiên
        return _TD.get(m, {}).get("ttft", 8.0) + (0 if m in UU_TIEN else 6.0)
    du_phong = sorted((m for m in ds if m != chon and not any(k in m for k in KHONG_DU_PHONG) and not nghi(m)), key=diem)
    return ([chon] + du_phong) if not nghi(chon) else (du_phong[:1] + [chon] + du_phong[1:])


class _LoiCong(Exception):
    def __init__(self, status: int, raw: str):
        super().__init__(raw)
        self.status, self.raw = status, raw


def _co_noi_dung(line: str) -> bool | None:
    """Dòng SSE có chữ/suy nghĩ/gọi công cụ -> True; báo lỗi trong luồng -> None (coi như hỏng); khác -> False."""
    s = line.strip()
    if not s.startswith("data:") or s[5:].strip() == "[DONE]":
        return False
    try:
        ch = json.loads(s[5:].strip())
    except ValueError:
        return False
    if not isinstance(ch, dict):
        return False
    if ch.get("error"):
        return None
    c = (ch.get("choices") or [{}])[0] or {}
    d = c.get("delta") if isinstance(c.get("delta"), dict) else {}
    return bool(d.get("content") or d.get("reasoning_content") or d.get("reasoning") or d.get("tool_calls"))


async def _thu(client: httpx.AsyncClient, endpoint: str, headers: dict, oai_body: dict, model: str):
    """Mở luồng tới một model, chờ tới dòng có nội dung đầu tiên. Trả (model, resp, các dòng đã đọc, iterator, giây)."""
    t, resp = time.monotonic(), None
    try:
        resp = await client.send(client.build_request("POST", endpoint, json={**oai_body, "model": model}, headers=headers),
                                 stream=True)
        if resp.status_code >= 400:
            raise _LoiCong(resp.status_code, (await resp.aread()).decode("utf-8", errors="replace"))
        it, dem, json_tho = resp.aiter_lines(), [], False
        async for line in it:
            dem.append(line)
            co = _co_noi_dung(line)
            if co is None:
                raise _LoiCong(502, line)
            if co:
                return model, resp, dem, it, time.monotonic() - t
            json_tho = json_tho or (line.strip().startswith("{"))
        if json_tho:   # cổng trả một khối JSON thay vì SSE: để bộ chuyển đổi xử lý như cũ
            return model, resp, dem, it, time.monotonic() - t
        raise _LoiCong(502, f"{model} trả luồng rỗng")
    except BaseException:
        if resp is not None:
            await resp.aclose()
        raise


async def _dua(client: httpx.AsyncClient, endpoint: str, headers: dict, oai_body: dict, ds: list[str], hedge: float,
               hedge_dau: float | None = None):
    """hedge_dau: chờ bao lâu mới chạy model thứ hai (mặc định = hedge); 0 = chạy song song ngay."""
    cho, dang, loi_cuoi, t0 = list(ds), {}, None, time.monotonic()
    cho_lan_dau = hedge if hedge_dau is None else hedge_dau

    def mo() -> None:
        m = cho.pop(0)
        dang[asyncio.create_task(_thu(client, endpoint, headers, oai_body, m))] = (m, time.monotonic())

    mo()
    try:
        while dang or cho:
            if not dang:
                mo()
            con = HAN_TONG_S - (time.monotonic() - t0)
            if con <= 0:
                break
            them = bool(cho) and len(dang) < SONG_SONG_TOI_DA
            cho_s, cho_lan_dau = (cho_lan_dau, hedge) if cho_lan_dau is not None else (hedge, None)
            xong, _ = await asyncio.wait(dang, timeout=min(cho_s, con) if them else con, return_when=asyncio.FIRST_COMPLETED)
            if not xong:
                for m, bd in dang.values():   # chậm: ghi nhận để lần sau xếp xuống (bỏ lần chạy song song ngay, 0 s)
                    if time.monotonic() - bd > 0.1:
                        _ghi_toc_do(m, ttft=time.monotonic() - bd)
                if them:
                    mo()
                continue
            thang = None
            for task in xong:
                m, _ = dang.pop(task)
                try:
                    kq = task.result()
                except _LoiCong as e:
                    loi_cuoi = e
                    _ghi_toc_do(m, loi=e.status == 429 or e.status >= 500)
                    continue
                except httpx.HTTPError as e:
                    loi_cuoi = _LoiCong(502, f"Lỗi kết nối tới {m}: {e}")
                    _ghi_toc_do(m, loi=True)
                    continue
                if thang is None:
                    thang = kq
                else:
                    await kq[1].aclose()
            if thang:
                _ghi_toc_do(thang[0], ttft=thang[4])
                return thang
            if cho and len(dang) < SONG_SONG_TOI_DA:   # có model hỏng: thay ngay, không chờ
                if isinstance(loi_cuoi, _LoiCong) and loi_cuoi.status == 429 and cho[0] == m:
                    await asyncio.sleep(2.0)   # cùng model vừa 429: chờ chút rồi thử lại, khỏi dội liên tục
                mo()
    finally:
        for task in dang:
            task.cancel()
    raise loi_cuoi or _LoiCong(504, f"Chưa model miễn phí nào trả lời sau {HAN_TONG_S:.0f} giây.")


async def _luong_tu_chuyen(client: httpx.AsyncClient, endpoint: str, headers: dict, oai_body: dict,
                           req_model: str, body: dict) -> Response:
    doi = che_do_tu_chuyen() == "doi"
    # giu: các lượt dự phòng là CHÍNH model đã chọn (hàng đợi miễn phí mỗi lượt một khác); doi: model khác
    ds = thu_tu_model(req_model, [x["id"] for x in await list_models()]) if doi else [req_model] * (SONG_SONG_TOI_DA + 1)
    hedge = min(15.0, 5.0 + estimate_tokens(body) / 10000)   # lời nhắc dài cần thêm thời gian đọc trước khi ra chữ
    # đã đo được model chọn chậm gấp đôi model dự phòng tốt nhất: chạy song song ngay, khỏi chờ hedge mỗi lần gọi
    t_chon, t_du = (_TD.get(m, {}).get("ttft") for m in (ds + [""])[:2])
    hedge_dau = 0.0 if doi and t_chon and t_du and t_chon >= max(2 * t_du, 8.0) else None
    try:
        model, resp, dem, it, _ = await _dua(client, endpoint, headers, oai_body, ds, hedge, hedge_dau)
    except _LoiCong as e:
        await client.aclose()
        return JSONResponse(status_code=e.status, content=_anthropic_error_payload(
            _error_type_for_status(e.status), _extract_error_message(e.raw, e.status)))

    async def noi() -> AsyncIterator[str]:
        for line in dem:
            yield line
        async for line in it:
            yield line

    async def _stream_out() -> AsyncIterator[bytes]:
        try:
            async for chunk in stream_openai_to_anthropic(noi(), req_model):
                yield chunk.encode("utf-8")
        finally:
            await resp.aclose()
            await client.aclose()

    return StreamingResponse(_stream_out(), status_code=200, media_type="text/event-stream",
                             headers={"x-kuro-model-free": model})


async def model_mien_phi(ten: str) -> str:
    """Cổng Kilo còn bán cả model trả phí (Claude, GPT...). Claude Code tự gọi tên claude-sonnet/haiku khi người dùng
    để "Model mặc định" hoặc cho việc nền: đổi mọi tên ngoài danh sách miễn phí về model miễn phí đã chọn."""
    ds = {x["id"] for x in await list_models()}
    if ten in ds or (not ds and ten.endswith(":free")):   # không tải được danh sách: vẫn giữ tên miễn phí người dùng chọn
        return ten
    chon = (os.getenv(config.model_key("model_free"), "") or "").strip()
    return chon if chon in ds else DEFAULT_MODEL


async def handle_messages(body: dict[str, Any]) -> Response:
    """Điểm vào thống nhất cho POST `/api/model-free/v1/messages`."""
    req_model = str(body.get("model") or DEFAULT_MODEL).strip() or DEFAULT_MODEL
    if req_model == "kuro-kiem-tra":
        return JSONResponse(
            status_code=400,
            content=_anthropic_error_payload("invalid_request_error", "model probe ok"),
        )

    info = upstream_info()
    mode, base, key = info["mode"], info["base"], info["key"]
    if mode == "kilo":
        req_model = await model_mien_phi(req_model)
        body = {**body, "model": req_model}

    if mode == "custom" and _PROTO_CACHE.get(base) != "openai":
        direct = await _try_custom_anthropic(base, key, body)
        if direct is not None:
            return direct

    oai_body = anthropic_to_openai_request(body)
    endpoint = _join_v1(base, "chat/completions")
    stream = bool(oai_body.get("stream"))

    headers: dict[str, str] = {
        "Content-Type": "application/json",
        "Accept": "text/event-stream" if stream else "application/json",
        "User-Agent": USER_AGENT,
    }
    if mode == "kilo":
        headers.update(KILO_HEADERS)
    elif key:
        headers["Authorization"] = f"Bearer {key}"

    timeout = httpx.Timeout(connect=15.0, read=300.0, write=30.0, pool=15.0)
    client = httpx.AsyncClient(timeout=timeout, follow_redirects=(mode == "custom"))

    if stream and mode == "kilo" and tu_chuyen_bat():
        return await _luong_tu_chuyen(client, endpoint, headers, oai_body, req_model, body)

    if stream:
        try:
            req = client.build_request("POST", endpoint, json=oai_body, headers=headers)
            resp = await client.send(req, stream=True)
        except httpx.HTTPError as e:
            await client.aclose()
            return JSONResponse(
                status_code=502,
                content=_anthropic_error_payload("api_error", f"Lỗi kết nối tới cổng Model Free ({base}): {e}"),
            )
        if resp.status_code >= 400:
            raw_err = (await resp.aread()).decode("utf-8", errors="replace")
            status = resp.status_code
            await resp.aclose()
            await client.aclose()
            return JSONResponse(
                status_code=status,
                content=_anthropic_error_payload(_error_type_for_status(status), _extract_error_message(raw_err, status)),
            )

        async def _stream_out() -> AsyncIterator[bytes]:
            try:
                async for chunk in stream_openai_to_anthropic(resp.aiter_lines(), req_model):
                    yield chunk.encode("utf-8")
            finally:
                await resp.aclose()
                await client.aclose()

        return StreamingResponse(_stream_out(), status_code=200, media_type="text/event-stream")

    try:
        resp = await client.post(endpoint, json=oai_body, headers=headers)
        if resp.status_code >= 400:
            return JSONResponse(
                status_code=resp.status_code,
                content=_anthropic_error_payload(_error_type_for_status(resp.status_code), _extract_error_message(resp.text, resp.status_code)),
            )
        data = resp.json()
        return JSONResponse(status_code=200, content=openai_to_anthropic_response(data, req_model))
    except httpx.HTTPError as e:
        return JSONResponse(
            status_code=502,
            content=_anthropic_error_payload("api_error", f"Lỗi kết nối tới cổng Model Free ({base}): {e}"),
        )
    except ValueError as e:
        return JSONResponse(
            status_code=502,
            content=_anthropic_error_payload("api_error", f"Phản hồi JSON không hợp lệ từ {base}: {e}"),
        )
    finally:
        await client.aclose()
