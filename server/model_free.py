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
import base64
import json
import os
import re
import time
import uuid
from typing import Any, AsyncIterator, Callable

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

MAX_DOC_CHARS = 60_000
MAX_DOC_PAGES = 50
MAX_TOOL_RESULT_CHARS = 120_000
MAX_IMAGES_PER_TURN = 4
MAX_IMAGE_BASE64_BYTES = 4_000_000

CACHE_TTL = 300.0
_CACHE: dict[str, Any] = {"key": "", "ts": 0.0, "models": [], "error": ""}
_PROTO_CACHE: dict[str, str] = {}
_MODEL_META: dict[str, dict[str, Any]] = {}


def clear_cache() -> None:
    """Xóa cache danh sách model và bộ nhớ giao thức cổng tuỳ chỉnh."""
    _CACHE.update({"key": "", "ts": 0.0, "models": [], "error": ""})
    _PROTO_CACHE.clear()
    _MODEL_META.clear()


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
        if mid:
            _MODEL_META[mid] = {
                "vision": bool(m.get("vision")),
                "max_output_tokens": _safe_int(m.get("max_output_tokens"), 0),
                "context_length": ctx,
            }


def _model_supports_vision(model_id: str) -> bool:
    key = (model_id or "").strip().lower()
    meta = _MODEL_META.get(key)
    if meta is not None and "vision" in meta:
        return bool(meta["vision"])
    return any(k in key for k in ("-vl", "omni", "gemma-4", "muse-ember", "particle-1", "openrouter/free"))


def _model_max_output(model_id: str) -> int:
    key = (model_id or "").strip().lower()
    meta = _MODEL_META.get(key)
    return int(meta.get("max_output_tokens") or 0) if meta else 0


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
                arch = item.get("architecture") if isinstance(item.get("architecture"), dict) else {}
                mods = [str(x).lower() for x in (arch.get("input_modalities") or [])]
                vision = "image" in mods
                top = item.get("top_provider") if isinstance(item.get("top_provider"), dict) else {}
                max_out = _safe_int(top.get("max_completion_tokens") or item.get("max_completion_tokens"), 0)
                models.append({
                    "id": mid,
                    "ten": ten,
                    "context_length": ctx,
                    "vision": vision,
                    "max_output_tokens": max_out,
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
            if _CACHE["key"] == cache_key and _CACHE["models"]:
                cu = list(_CACHE["models"])
            else:
                cu = [{"id": DEFAULT_MODEL, "ten": "Auto Free (Kilo)", "context_length": 256000, "source": "kilo", "free": True}]
                _update_context_cache(cu)
            # nhớ kết quả lỗi 60 giây: không để mỗi yêu cầu chờ lại timeout 12 giây khi /models sập
            _CACHE.update({"key": cache_key, "ts": now - CACHE_TTL + 60, "models": cu, "error": f"{type(e).__name__}: {e}"})
            return list(cu)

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


def _extract_pdf_bytes(raw_bytes: bytes) -> tuple[int, str]:
    """Trích xuất lớp chữ từ PDF bytes bằng pypdfium2 (tận dụng bộ đổi TCVN3 của doc_pdf nếu có)."""
    import pypdfium2 as pdfium
    try:
        import doc_pdf as _doc_pdf
    except Exception:
        _doc_pdf = None

    pdf = pdfium.PdfDocument(raw_bytes)
    try:
        total_pages = len(pdf)
        parts: list[str] = []
        total_len = 0
        for i in range(min(total_pages, MAX_DOC_PAGES)):
            pg = pdf[i]
            if _doc_pdf is not None:
                try:
                    lines = _doc_pdf._chu_trang(pg)
                    txt = "\n".join(lines).strip()
                except Exception:
                    txt = pg.get_textpage().get_text_range().strip()
            else:
                txt = pg.get_textpage().get_text_range().strip()
            if txt:
                block = f"--- Trang {i + 1} ---\n{txt}"
                parts.append(block)
                total_len += len(block)
                if total_len >= MAX_DOC_CHARS:
                    break
        combined = "\n\n".join(parts)
        if len(combined) > MAX_DOC_CHARS:
            combined = combined[:MAX_DOC_CHARS]
        return total_pages, combined.strip()
    finally:
        pdf.close()


def _extract_document_block(block: dict[str, Any]) -> str:
    """Chuyển khối Anthropic `document` (PDF/text/binary) thành văn bản gọn, tuyệt đối không đẩy raw base64 vào OpenAI."""
    src = block.get("source")
    if not isinstance(src, dict):
        return "[Tài liệu đính kèm không hợp lệ]"
    stype = str(src.get("type") or "").lower()
    media = str(src.get("media_type") or "").lower()
    data = src.get("data")

    if stype == "text" and isinstance(data, str):
        if len(data) > MAX_DOC_CHARS:
            return data[:MAX_DOC_CHARS] + "\n[...đã cắt bớt nội dung tài liệu quá dài...]"
        return data

    if stype == "base64" and isinstance(data, str):
        try:
            raw = base64.b64decode(data, validate=False)
        except Exception:
            return f"[Tài liệu {media or 'base64'} không giải mã được]"

        if media == "application/pdf":
            try:
                num_pages, txt = _extract_pdf_bytes(raw)
            except Exception as e:
                return f"[PDF ({len(raw) / 1048576:.1f} MB): không đọc được nội dung ({type(e).__name__}); cổng Model Free không nhận trực tiếp PDF base64.]"
            if len(txt) >= 20:
                note = "\n[...đã cắt bớt vì tài liệu dài...]" if (num_pages > MAX_DOC_PAGES or len(txt) >= MAX_DOC_CHARS) else ""
                return f"[PDF {num_pages} trang - văn bản trích xuất]\n{txt}{note}"
            return (
                f"[PDF scan {num_pages} trang ({len(raw) / 1048576:.1f} MB): không có lớp chữ nhúng và cổng Model Free (OpenAI) "
                "không nhận trực tiếp khối PDF base64. Hãy mở các ảnh PNG từng trang đã được Kuro tách sẵn trong thư mục "
                ".attachments/pdf_* (xem đường dẫn ở tin nhắn đầu), hoặc dùng công cụ phong_to_pdf / Python OCR thay vì Read trực tiếp tệp .pdf.]"
            )

        if media.startswith("text/") or media in ("application/json", "application/xml"):
            txt = raw.decode("utf-8", errors="replace")
            if len(txt) > MAX_DOC_CHARS:
                return txt[:MAX_DOC_CHARS] + "\n[...đã cắt bớt nội dung tài liệu quá dài...]"
            return txt

        return f"[Tài liệu {media or 'binary'} ({len(raw) / 1024:.0f} KB): cổng Model Free không hỗ trợ gửi trực tiếp dữ liệu nhị phân base64.]"

    return f"[Tài liệu {media or stype or 'unknown'} - không hỗ trợ chuyển trực tiếp qua cổng OpenAI]"


def _sanitize_unknown_block(item: Any) -> Any:
    """Cắt bỏ mọi chuỗi base64/dữ liệu quá dài khỏi block lạ để tránh phình payload gây 400."""
    if isinstance(item, dict):
        return {k: _sanitize_unknown_block(v) for k, v in item.items()}
    if isinstance(item, list):
        return [_sanitize_unknown_block(x) for x in item]
    if isinstance(item, str) and len(item) > 2000:
        return f"<omitted {len(item)} chars>"
    return item


def _cap_tool_text(text: str) -> str:
    if len(text) > MAX_TOOL_RESULT_CHARS:
        return text[:MAX_TOOL_RESULT_CHARS] + "\n[...đã cắt bớt nội dung công cụ quá dài để tránh lỗi 400...]"
    return text


def _split_tool_result_content(val: Any) -> tuple[str, list[dict[str, Any]]]:
    if isinstance(val, str):
        return _cap_tool_text(val), []
    if isinstance(val, list):
        out: list[str] = []
        images: list[dict[str, Any]] = []
        for item in val:
            if isinstance(item, str):
                out.append(item)
            elif isinstance(item, dict):
                itype = item.get("type")
                if itype == "text" and isinstance(item.get("text"), str):
                    out.append(item["text"])
                elif itype == "document":
                    out.append(_extract_document_block(item))
                elif itype == "image":
                    img = _anthropic_image_to_openai(item)
                    if img:
                        images.append(img)
                    out.append("[Ảnh đính kèm từ công cụ]")
                else:
                    out.append(json.dumps(_sanitize_unknown_block(item), ensure_ascii=False))
            else:
                out.append(str(item))
        return _cap_tool_text("\n".join(out)), images
    if val is None:
        return "", []
    return _cap_tool_text(json.dumps(_sanitize_unknown_block(val), ensure_ascii=False)), []


def _flatten_tool_result_content(val: Any) -> str:
    txt, _ = _split_tool_result_content(val)
    return txt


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


def _prune_old_images(oai_msgs: list[dict[str, Any]]) -> None:
    """Giữ tối đa MAX_IMAGES_PER_TURN ảnh và MAX_IMAGE_BASE64_BYTES ưu tiên các lượt mới nhất."""
    kept_count = 0
    kept_bytes = 0
    for msg in reversed(oai_msgs):
        content = msg.get("content")
        if not isinstance(content, list):
            continue
        for i in range(len(content) - 1, -1, -1):
            b = content[i]
            if not isinstance(b, dict) or b.get("type") != "image_url":
                continue
            url_str = str((b.get("image_url") or {}).get("url") or "")
            sz = len(url_str)
            if kept_count < MAX_IMAGES_PER_TURN and (kept_count == 0 or kept_bytes + sz <= MAX_IMAGE_BASE64_BYTES):
                kept_count += 1
                kept_bytes += sz
            else:
                content[i] = {"type": "text", "text": "[ảnh ở lượt trước đã rút gọn]"}


def anthropic_to_openai_request(
    body: dict[str, Any],
    *,
    allow_images: bool = True,
    max_output_tokens: int = 0,
) -> dict[str, Any]:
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
                    res_txt, res_imgs = _split_tool_result_content(b.get("content"))
                    if res_imgs and not allow_images:
                        res_txt = _cap_tool_text(
                            res_txt
                            + "\n[Model hiện tại chỉ hỗ trợ văn bản nên không xem trực tiếp được ảnh; "
                            "hãy chuyển sang model có thị giác như Nemotron 3.5 Super VL / Gemma 4 31B; ảnh trang PDF thì gọi công cụ phong_to_pdf để nhận "
                            "chữ và số máy đọc (OCR), ảnh khác thì dùng Python]"
                        )
                    oai_msgs.append({
                        "role": "tool",
                        "tool_call_id": str(b.get("tool_use_id") or ""),
                        "content": res_txt,
                    })
                    if res_imgs and allow_images:
                        if not parts:
                            lead = "Ảnh trả về từ công cụ ở trên:"
                            texts.append(lead)
                            parts.append({"type": "text", "text": lead})
                        parts.extend(res_imgs)
                        has_image = True
                elif btype == "document":
                    doc_txt = _extract_document_block(b)
                    texts.append(doc_txt)
                    parts.append({"type": "text", "text": doc_txt})
                elif btype == "text":
                    t = b.get("text")
                    if isinstance(t, str):
                        texts.append(t)
                        parts.append({"type": "text", "text": t})
                elif btype == "image":
                    if allow_images:
                        img = _anthropic_image_to_openai(b)
                        if img:
                            has_image = True
                            parts.append(img)
                    else:
                        txt_note = "[Ảnh đính kèm - model hiện tại chỉ hỗ trợ văn bản]"
                        texts.append(txt_note)
                        parts.append({"type": "text", "text": txt_note})
            if parts:
                if has_image:
                    oai_msgs.append({"role": role, "content": parts})
                else:
                    oai_msgs.append({"role": role, "content": "\n".join(texts)})

    if allow_images:
        _prune_old_images(oai_msgs)

    out: dict[str, Any] = {
        "model": model,
        "messages": oai_msgs,
        "stream": bool(body.get("stream")),
    }
    if isinstance(body.get("max_tokens"), int) and body["max_tokens"] > 0:
        out["max_tokens"] = min(body["max_tokens"], max_output_tokens) if max_output_tokens > 0 else body["max_tokens"]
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
    if finish_reason == "length":   # bị cắt giữa lệnh gọi công cụ: tham số JSON cụt, không được báo là tool_use hoàn chỉnh
        return "max_tokens"
    if finish_reason == "tool_calls" or has_tool_use:
        return "tool_use"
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
            base_msg = ""
            raw_detail = ""
            if isinstance(err, dict):
                base_msg = str(err.get("message") or "").strip()
                raw_meta = (err.get("metadata") or {}).get("raw") if isinstance(err.get("metadata"), dict) else None
                if isinstance(raw_meta, str) and raw_meta.strip():
                    try:
                        inner = json.loads(raw_meta)
                        if isinstance(inner, dict):
                            ie = inner.get("error")
                            raw_detail = str(
                                (ie.get("message") if isinstance(ie, dict) else ie)
                                or inner.get("message")
                                or inner.get("detail")
                                or ""
                            ).strip()
                    except ValueError:
                        raw_detail = raw_meta.strip()[:200]
            elif isinstance(err, str) and err.strip():
                base_msg = err.strip()
            if not base_msg:
                base_msg = str(j.get("message") or j.get("detail") or "").strip()
            if base_msg and raw_detail and raw_detail not in base_msg:
                return f"{base_msg}: {raw_detail}"[:400]
            if raw_detail or base_msg:
                return (raw_detail or base_msg)[:400]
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


def _uoc_token_vao(oai_body: dict[str, Any]) -> int:
    """Ước lượng token vào (4 ký tự/token, bỏ ảnh base64) để dùng khi cổng không trả usage."""
    try:
        return len(re.sub(r'data:image/[^"]+', "", json.dumps(oai_body, ensure_ascii=False))) // 4
    except (TypeError, ValueError):
        return 0


async def stream_openai_to_anthropic(lines_iter: AsyncIterator[str], model: str, input_uoc: int = 0) -> AsyncIterator[str]:
    """Chuyển luồng SSE OpenAI Chat Completions sang chuẩn SSE Anthropic Messages.
    input_uoc: số token vào ước lượng, chỉ dùng khi cổng không trả usage (để ngưỡng nén ngữ cảnh vẫn chạm)."""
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
                try:
                    oai_idx = int(tc["index"])
                except (KeyError, TypeError, ValueError):
                    # cổng không gửi index (hoặc null): có id là lệnh mới, không id là phần nối của lệnh gần nhất
                    oai_idx = max(tool_blocks, default=-1) + 1 if tc.get("id") else max(tool_blocks, default=0)
                fn =tc.get("function") if isinstance(tc.get("function"), dict) else {}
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

    input_tokens = input_tokens or input_uoc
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


def _body_has_images(body: dict[str, Any]) -> bool:
    for msg in body.get("messages") or []:
        if not isinstance(msg, dict):
            continue
        content = msg.get("content")
        if not isinstance(content, list):
            continue
        for b in content:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "image":
                return True
            if b.get("type") == "tool_result" and isinstance(b.get("content"), list):
                if any(isinstance(x, dict) and x.get("type") == "image" for x in b["content"]):
                    return True
    return False


def thu_tu_model(chon: str, ds: list[str], *, can_anh: bool = False) -> list[str]:
    """Model người dùng chọn đứng đầu (trừ khi vừa lỗi), sau là dự phòng: ưu tiên chất lượng rồi tốc độ đã đo."""
    _nap_toc_do()
    now = time.time()
    nghi = lambda m: now - _TD.get(m, {}).get("loi", 0) < NGHI_KHI_LOI_S
    def diem(m: str) -> float:   # giây chữ đầu ước lượng + phạt khi không nằm trong nhóm ưu tiên
        return _TD.get(m, {}).get("ttft", 8.0) + (0 if m in UU_TIEN else 6.0)
    du_phong = sorted((m for m in ds if m != chon and not any(k in m for k in KHONG_DU_PHONG) and not nghi(m)), key=diem)
    if can_anh:
        du_anh = [m for m in du_phong if _model_supports_vision(m)]
        du_khac = [m for m in du_phong if not _model_supports_vision(m)]
        if _model_supports_vision(chon) and not nghi(chon):
            return [chon] + du_anh + du_khac
        if du_anh:
            return du_anh + ([chon] if not nghi(chon) else []) + du_khac
        return ([chon] + du_phong) if not nghi(chon) else (du_phong[:1] + [chon] + du_phong[1:])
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


async def _thu(
    client: httpx.AsyncClient,
    endpoint: str,
    headers: dict,
    oai_body: dict,
    model: str,
    tao_body: Callable[[str], dict[str, Any]] | None = None,
):
    """Mở luồng tới một model, chờ tới dòng có nội dung đầu tiên. Trả (model, resp, các dòng đã đọc, iterator, giây)."""
    t, resp = time.monotonic(), None
    payload = tao_body(model) if tao_body else {**oai_body, "model": model}
    try:
        resp = await client.send(client.build_request("POST", endpoint, json=payload, headers=headers), stream=True)
        if resp.status_code >= 400:
            raw_err = (await resp.aread()).decode("utf-8", errors="replace")
            try:
                p_bytes = len(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
            except Exception:
                p_bytes = 0
            print(f"[model-free] HTTP {resp.status_code} model={model} bytes={p_bytes}: {_extract_error_message(raw_err, resp.status_code)[:220]}")
            raise _LoiCong(resp.status_code, raw_err)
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
               hedge_dau: float | None = None, tao_body: Callable[[str], dict[str, Any]] | None = None):
    """hedge_dau: chờ bao lâu mới chạy model thứ hai (mặc định = hedge); 0 = chạy song song ngay."""
    cho, dang, loi_cuoi, t0 = list(ds), {}, None, time.monotonic()
    cho_lan_dau = hedge if hedge_dau is None else hedge_dau

    def mo() -> None:
        m = cho.pop(0)
        dang[asyncio.create_task(_thu(client, endpoint, headers, oai_body, m, tao_body=tao_body))] = (m, time.monotonic())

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
    has_images = _body_has_images(body)
    khoa_san = (_model_supports_vision(req_model), _model_max_output(req_model))   # khoá của oai_body đã dựng, lấy trước await
    # giu: các lượt dự phòng là CHÍNH model đã chọn (hàng đợi miễn phí mỗi lượt một khác); doi: model khác
    ds = (
        # chặn độ dài: một lời nhắc hỏng (400/quá ngữ cảnh) không bị gửi lần lượt tới cả danh sách model
        thu_tu_model(req_model, [x["id"] for x in await list_models()], can_anh=has_images)[:SONG_SONG_TOI_DA + 2]
        if doi
        else [req_model] * (SONG_SONG_TOI_DA + 1)
    )
    hedge = min(15.0, 5.0 + estimate_tokens(body) / 10000)   # lời nhắc dài cần thêm thời gian đọc trước khi ra chữ
    # đã đo được model chọn chậm gấp đôi model dự phòng tốt nhất: chạy song song ngay, khỏi chờ hedge mỗi lần gọi
    t_chon, t_du = (_TD.get(m, {}).get("ttft") for m in (ds + [""])[:2])
    hedge_dau = 0.0 if doi and t_chon and t_du and t_chon >= max(2 * t_du, 8.0) else None

    built_cache: dict[tuple[bool, int], dict[str, Any]] = {khoa_san: oai_body}   # khỏi chuyển đổi (trích PDF) lần hai

    def tao_body(m: str) -> dict[str, Any]:
        allow_img = _model_supports_vision(m)
        max_out = _model_max_output(m)
        key_b = (allow_img, max_out)
        base_b = built_cache.get(key_b)
        if base_b is None:
            base_b = anthropic_to_openai_request(body, allow_images=allow_img, max_output_tokens=max_out)
            built_cache[key_b] = base_b
        return {**base_b, "model": m}

    try:
        model, resp, dem, it, _ = await _dua(client, endpoint, headers, oai_body, ds, hedge, hedge_dau, tao_body=tao_body)
    except _LoiCong as e:
        await client.aclose()
        emsg = _extract_error_message(e.raw, e.status)
        print(f"[model-free] failover failed HTTP {e.status} model={req_model}: {emsg[:220]}")
        return JSONResponse(status_code=e.status, content=_anthropic_error_payload(
            _error_type_for_status(e.status), emsg))

    async def noi() -> AsyncIterator[str]:
        for line in dem:
            yield line
        async for line in it:
            yield line

    async def _stream_out() -> AsyncIterator[bytes]:
        try:
            async for chunk in stream_openai_to_anthropic(noi(), req_model, input_uoc=_uoc_token_vao(oai_body)):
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
    if ten in ds or (ten.endswith(":free") and _CACHE["error"]):   # không tải được danh sách: vẫn giữ tên miễn phí người dùng chọn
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

    if mode == "kilo":
        oai_body = anthropic_to_openai_request(
            body,
            allow_images=_model_supports_vision(req_model),
            max_output_tokens=_model_max_output(req_model),
        )
    else:
        oai_body = anthropic_to_openai_request(body, allow_images=True)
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
            emsg = _extract_error_message(raw_err, status)
            print(f"[model-free] HTTP {status} model={req_model} endpoint={endpoint}: {emsg[:220]}")
            return JSONResponse(
                status_code=status,
                content=_anthropic_error_payload(_error_type_for_status(status), emsg),
            )

        async def _stream_out() -> AsyncIterator[bytes]:
            try:
                async for chunk in stream_openai_to_anthropic(resp.aiter_lines(), req_model, input_uoc=_uoc_token_vao(oai_body)):
                    yield chunk.encode("utf-8")
            finally:
                await resp.aclose()
                await client.aclose()

        return StreamingResponse(_stream_out(), status_code=200, media_type="text/event-stream")

    try:
        resp = await client.post(endpoint, json=oai_body, headers=headers)
        if resp.status_code >= 400:
            emsg = _extract_error_message(resp.text, resp.status_code)
            print(f"[model-free] HTTP {resp.status_code} model={req_model} endpoint={endpoint}: {emsg[:220]}")
            return JSONResponse(
                status_code=resp.status_code,
                content=_anthropic_error_payload(_error_type_for_status(resp.status_code), emsg),
            )
        data = resp.json()
        if not isinstance(data, dict) or (data.get("error") and not data.get("choices")):
            # HTTP 200 kèm thân lỗi (vd giới hạn tốc độ): báo lỗi, không trả câu trả lời rỗng "thành công"
            return JSONResponse(status_code=502, content=_anthropic_error_payload(
                "api_error", _extract_error_message(resp.text, 502)))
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
