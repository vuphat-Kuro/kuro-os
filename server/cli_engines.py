"""Bộ não ngoài Claude Code: ChatGPT (qua `codex`) và Google Antigravity (`agy`).

Chạy chính chương trình của hãng, dùng tài khoản đã đăng nhập trên máy, giống Javis. Cờ dòng lệnh và
định dạng sự kiện ĐO THẬT trên codex-cli 0.156.1 và agy 1.3.3 (31/10/2026), không đoán:

- codex `exec --json`: thread.started{thread_id}; item.completed{item.type=agent_message, text};
  item.started{item.type=command_execution|file_change|mcp_tool_call|web_search}; turn.failed/error.
  `exec resume <id>` không nhận -C/-s, nên sandbox truyền bằng `-c sandbox_mode=...` cho cả hai đường.
- agy `-p --output-format stream-json`: init{conversation_id}; step_update{step_type=agent_response,
  text_delta} hoặc {step_type=tool, tool_name, state}; result{status, response}. Dòng không phải JSON
  (vd "a tool required the command permission ... auto-denied") giữ lại làm ghi chú, không nuốt im.

Quyền chạy lệnh: chỉ khi KURO_ALLOWED_TOOLS có Bash (cùng luật với đường Claude). Đã thử trên Windows:
sandbox "elevated" của codex lỗi quyền (mã 5) trên máy thường. Codex ghi tệp bằng lệnh shell nên cho ghi (Write/Edit)
cũng phải bật sandbox "unelevated": thiếu nó codex coi như chỉ đọc (Kuro + Codex không ghi được tệp nào, gặp 30/11/2026).
Đo lại 01/12/2026 trên codex 0.156.1: "unelevated" CHẶN ghi ra ngoài thư mục làm việc ("quyền truy cập bị từ chối"),
nên kho mạng được bảo vệ; thư mục làm việc nằm trên kho mạng thì chạy chỉ đọc (run()).
"""
import asyncio
import json
import os
import sys
import re
import shutil
import subprocess
from pathlib import Path

import chon_vo
import config
import tiet_kiem
import tien_do
import dinh_tuyen

HOOK_AGY = Path.home() / ".gemini" / "config" / "hooks.json"   # agy nạp hooks.json toàn máy ở đây
MCP_AGY = Path.home() / ".gemini" / "config" / "mcp_config.json"
_AGY_MCP_OK = False


def _kuro_python() -> Path:
    py = Path(sys.executable)
    if py.with_name("python.exe").is_file():   # Kuro Desktop chạy pythonw; MCP stdio dùng python.exe cùng venv
        py = py.with_name("python.exe")
    return py


def lenh_kuro_mcp(cong: int | None = None) -> list[str]:
    """Lệnh bật bộ công cụ Kuro cho AI ngoài: cầu nối Rust (chuyển về Kuro đang chạy), không dùng được thì Python như trước."""
    cau = chon_vo.cau_mcp(config.ROOT)
    return [str(cau), "mcp"] + ([str(cong)] if cong else []) if cau else [str(_kuro_python()), str(Path(__file__).with_name("kuro_mcp.py"))]


def dam_bao_mcp_agy(force: bool = False) -> bool:
    """Đảm bảo agy đã đăng ký MCP server `kuro` (lenh_kuro_mcp) trong mcp_config.json của người dùng."""
    global _AGY_MCP_OK
    agy_bin = find("agy")
    if not agy_bin:
        return False
    if not force and _AGY_MCP_OK:
        return True
    lenh = lenh_kuro_mcp()
    norm = lambda p: os.path.normcase(os.path.normpath(str(p)))
    try:
        if MCP_AGY.is_file():
            data = json.loads(MCP_AGY.read_text(encoding="utf-8-sig"))
            cfg = (data.get("mcpServers") or {}).get("kuro")
            if isinstance(cfg, dict) and not cfg.get("disabled"):
                args = cfg.get("args") or []
                env = cfg.get("env") or {}
                if ([norm(x) for x in (cfg.get("command") or "", *args)] == [norm(x) for x in lenh]
                        and env.get("KURO_MCP_RELOAD_ENV") == "1"):
                    _AGY_MCP_OK = True
                    return True
    except (OSError, ValueError):
        pass
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        r = subprocess.run(
            [agy_bin, "mcp", "add", "--env", "KURO_MCP_RELOAD_ENV=1", "kuro", *lenh],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=20, creationflags=flags,
        )
        if r.returncode != 0:
            err = (r.stderr or r.stdout or "").strip()[:300]
            print(f"[agy-mcp] đăng ký thất bại (mã {r.returncode}): {err}")
            return False
        subprocess.run(
            [agy_bin, "mcp", "enable", "kuro"],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=15, creationflags=flags,
        )
        _AGY_MCP_OK = True
        return True
    except Exception as e:
        print(f"[agy-mcp] lỗi đăng ký MCP kuro: {e}")
        return False


def go_hook_agy():
    """Gỡ hook chặn xóa kho mạng của Kuro khỏi hooks.json của agy, giữ nguyên hook khác của người dùng.
    Bản 8ebf487 cài hook trả {} khi không chặn; agy bắt buộc có "decision" nên coi là từ chối và chặn MỌI tool
    (cả đọc tệp trong dự án). Tạm gỡ cho tới khi hook agy_chan_xoa.py được thử với agy thật."""
    try:
        data = json.loads(HOOK_AGY.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return
    if data.pop("kuro-chan-xoa-kho-mang", None) is not None:
        HOOK_AGY.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def find(binary: str) -> str | None:
    # Trình cài agy thả vào %LOCALAPPDATA%\agy\bin, không chắc nằm trong PATH của tiến trình Kuro.
    extra = Path(os.getenv("LOCALAPPDATA", "")) / "agy" / "bin" / "agy.exe"
    return shutil.which(binary) or (str(extra) if binary == "agy" and extra.is_file() else None)


_models: dict[str, list[dict]] = {}


async def models(kind: str) -> list[dict]:
    """Model mà tài khoản đăng nhập trên máy được dùng, lấy từ chính CLI (agy 1.3.3: dòng "slug<TAB>tên").
    Không giữ bảng model chép tay: Google đổi tên model liên tục. Chỉ agy có lệnh liệt kê; codex chưa có."""
    if kind != "agy" or not find("agy"):
        return []
    if kind not in _models:
        proc = await asyncio.create_subprocess_exec(
            find("agy"), "models", stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            out, _ = await asyncio.wait_for(proc.communicate(), 60)
        except TimeoutError:
            proc.kill()
            return []
        found = [dict(zip(("id", "ten"), l.strip().split("\t", 1)))
                 for l in out.decode("utf-8", "replace").splitlines() if "\t" in l]
        if found:   # lỗi mạng thì lần sau hỏi lại, không nhớ danh sách rỗng
            _models[kind] = found
        return found
    return _models[kind]


_CODEX_EFFORT = {
    "low": "low", "off": "low",
    "medium": "medium", "standard": "medium",
    "high": "high",
    "xhigh": "xhigh", "max": "xhigh",
}
_AGY_LEVEL_FALLBACK = {
    "low": ("low", "medium"),
    "off": ("low", "medium"),
    "medium": ("medium", "high", "low"),
    "standard": ("medium", "high", "low"),
    "high": ("high", "medium", "low"),
    "xhigh": ("xhigh", "high", "medium"),
    "max": ("xhigh", "high", "medium"),
}


async def agy_model_for_thinking(model: str | None, thinking: str | None) -> str | None:
    """agy: mức suy nghĩ nằm trong hậu tố tên model (-low/-medium/-high/-xhigh). Không có biến thể thì giữ nguyên model."""
    m = re.match(r"^(.*)-(low|medium|high|xhigh)$", model or "")
    cands = _AGY_LEVEL_FALLBACK.get((thinking or "").strip().lower())
    if not m or not cands:
        return model
    ids = {x["id"] for x in await models("agy")}
    for lv in cands:
        cand = f"{m.group(1)}-{lv}"
        if cand in ids:
            return cand
    return model


async def cleanup_stale_agy_default(avail: list[dict] | None = None) -> bool:
    """Nếu KURO_MODEL_ANTIGRAVITY trong .env là model đã bị Google gỡ khỏi `agy`, xóa về mặc định của agy."""
    cur = config.get_provider_model("antigravity").strip()
    if not cur:
        return False
    items = avail if avail is not None else await models("agy")
    if not items:
        return False
    if cur.lower() not in {x["id"].lower() for x in items}:
        config.save_env({"KURO_MODEL_ANTIGRAVITY": ""})
        print(f"[model] Antigravity model '{cur}' không còn trên agy -> chuyển về mặc định của agy")
        return True
    return False


async def resolve_agy_model(model: str | None = None, thinking: str | None = None, clean_env: bool = True) -> str:
    """Chuẩn hóa model cho `agy`; trả về '' (mặc định của agy) nếu rỗng hoặc model không còn tồn tại trên `agy`."""
    raw = (config.get_provider_model("antigravity") if model is None else model).strip()
    if not raw:
        return ""
    avail = await models("agy")
    if avail:
        id_map = {x["id"].lower(): x["id"] for x in avail}
        if raw.lower() not in id_map:
            if clean_env:
                await cleanup_stale_agy_default(avail)
            return ""
        canonical = id_map[raw.lower()]
        if thinking:
            return (await agy_model_for_thinking(canonical, thinking)) or canonical
        return canonical
    if thinking:
        return (await agy_model_for_thinking(raw, thinking)) or raw
    return raw


KURO_MCP_TOOLS = ["doc_skill_nganh", "tinh_nhanh", "tinh_python", "tim_skill", "doc_skill", "chay_ma_kho", "phong_to_pdf",
                  "luu_khoi_luong", "hen_nhac", "tien_do", "tra_nao", "ghi_nho", "giao_viec"]   # = kuro_mcp.TOOLS


def kuro_mcp_args() -> list[str]:
    """Cờ -c cho codex: bộ công cụ Kuro (stdio), xem lenh_kuro_mcp."""
    lenh, *doi_so = [x.replace("\\", "/") for x in lenh_kuro_mcp(config.PORT)]
    giu = dinh_tuyen.cong_cu(dinh_tuyen.NHOM_LUOT.get())[1]   # định tuyến (specs/011): chỉ công cụ nhóm cần
    ds = ", ".join(f'"{t}"' for t in KURO_MCP_TOOLS if giu is None or t in giu)
    return ["-c", f'mcp_servers.kuro.command="{lenh}"',
            "-c", f"mcp_servers.kuro.args={json.dumps(doi_so, ensure_ascii=False)}",
            "-c", f"mcp_servers.kuro.enabled_tools=[{ds}]",
            # approval_policy=never từ chối MCP tool cần duyệt (Codex gọi được nhưng bị chặn, thử 26/11/2026):
            # công cụ của chính Kuro thì cho chạy luôn
            "-c", 'mcp_servers.kuro.default_tools_approval_mode="approve"'] + [
        # Codex chạy MCP trong môi trường riêng (không thừa hưởng biến của Kuro): truyền thẳng cài đặt chuyển việc
        x for k in ("KURO_TEN", "KURO_GIAO_VIEC_DIR") if os.getenv(k, "").strip()
        for x in ("-c", f"mcp_servers.kuro.env.{k}={json.dumps(os.getenv(k).strip())}")]


def _codex_mcp_args(mcp_servers: dict | None) -> list[str]:
    """Chuyển các MCP server của plugin đã bật (state/mcp.json) thành cờ `-c mcp_servers.<ten>.*` cho Codex."""
    if not mcp_servers:
        return []
    out: list[str] = []
    for name, cfg in mcp_servers.items():
        if name in ("kuro", "context-mode") or not re.fullmatch(r"[A-Za-z0-9_-]+", str(name)):
            continue
        if not isinstance(cfg, dict) or not cfg.get("command"):
            continue
        cmd_val = str(cfg["command"]).replace("\\", "/")
        args_val = [str(a).replace("\\", "/") for a in (cfg.get("args") or [])]
        out += [
            "-c", f"mcp_servers.{name}.command={json.dumps(cmd_val)}",
            "-c", f"mcp_servers.{name}.args={json.dumps(args_val)}",
            "-c", f'mcp_servers.{name}.default_tools_approval_mode="approve"',
        ]
        for ek, ev in (cfg.get("env") or {}).items():
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", str(ek)):
                out += ["-c", f"mcp_servers.{name}.env.{ek}={json.dumps(str(ev))}"]
    return out


def mcp_ngoai_args(prompt: str, resume: str | None) -> list[str]:
    """Cờ -c cho codex: MCP ngoài người dùng đã cài (Revit, AutoCAD... trong state/mcp.json), cùng luật nạp-khi-cần
    với đường Claude (engine.mcp_cho_luot). Chỉ MCP chạy lệnh (stdio); tool được duyệt sẵn như MCP của Kuro."""
    import engine   # nhập muộn: engine nhập cli_engines
    out = []
    for ten, c in engine.mcp_cho_luot(prompt, resume)[0].items():
        if not c.get("command") or not re.fullmatch(r"[A-Za-z0-9_-]+", ten):   # tên phải là khoá TOML trần
            continue
        k = f"mcp_servers.{ten}"
        out += ["-c", f"{k}.command={json.dumps(c['command'])}", "-c", f"{k}.args={json.dumps(c.get('args') or [])}",
                "-c", f'{k}.default_tools_approval_mode="approve"']
        out += [x for a, b in (c.get("env") or {}).items() for x in ("-c", f"{k}.env.{a}={json.dumps(str(b))}")]
    return out


def _cmd(kind: str, prompt: str, resume: str | None, shell: bool, model: str | None = None, write: bool = True, provider: str | None = None,
         thinking: str | None = None, mcp_servers: dict | None = None) -> tuple[list[str], bytes | None]:
    """Trả (lệnh, dữ liệu stdin). Cả codex và agy đều nhận prompt qua stdin để tránh giới hạn dòng lệnh Windows (WinError 206)."""
    prov = provider or ("antigravity" if kind == "agy" else "chatgpt" if kind == "codex" else None)
    chosen_model = config.get_provider_model(prov) if model is None else model
    if kind == "codex":
        cmd = [find("codex"), "exec"] + (["resume", resume] if resume else []) + [
            # --ignore-user-config: không nạp MCP và cấu hình cá nhân trong ~/.codex (đăng nhập vẫn giữ), cùng
            # nguyên tắc setting_sources=["project"] của đường Claude
            "--json", "--skip-git-repo-check", "--ignore-user-config", "-c", "approval_policy=\"never\"",
            "-c", f"sandbox_mode=\"{'workspace-write' if (shell or write) else 'read-only'}\""]
        if shell or write:   # elevated lỗi quyền trên máy thường; unelevated chạy được (xem ghi chú đầu file)
            cmd += ["-c", "windows.sandbox=\"unelevated\""]
        if dinh_tuyen.cong_cu(dinh_tuyen.NHOM_LUOT.get())[2]:
            cmd += tiet_kiem.codex_args(shell)   # context-mode: cất kết quả dài vào kho tìm kiếm, bớt token
        cmd += tiet_kiem.headroom_codex_args()   # Headroom: nén ngữ cảnh qua proxy (đăng nhập ChatGPT vẫn đi được)
        cmd += kuro_mcp_args()               # skill ngành + tinh_python của Kuro: AI nào cũng dùng được như Claude
        cmd += _codex_mcp_args(mcp_servers) if mcp_servers is not None else mcp_ngoai_args(prompt, resume)   # MCP plugin & MCP ngoài (Revit, AutoCAD...) đã cài
        if thinking in _CODEX_EFFORT:
            cmd += ["-c", f'model_reasoning_effort="{_CODEX_EFFORT[thinking]}"']
        if chosen_model:
            cmd += ["-m", chosen_model]
        return cmd + ["-"], prompt.encode("utf-8")
    cmd = [find("agy"), "--input-format", "stream-json", "--output-format", "stream-json"]
    if resume:
        cmd += ["--conversation", resume]
    if chosen_model:
        cmd += ["--model", chosen_model]
    if shell or write:   # headless không hỏi được: cần cờ này để agy thực thi lệnh shell hoặc write_file
        cmd.append("--dangerously-skip-permissions")
    payload = json.dumps({"event": "user", "message": {"role": "user", "content": prompt}}, ensure_ascii=False) + "\n"
    return cmd, payload.encode("utf-8")


def _codex_event(e: dict, st: dict):
    t, it = e.get("type"), e.get("item") or {}
    if t == "thread.started":
        st["id"] = e.get("thread_id")
    elif t == "item.completed" and it.get("type") == "agent_message":
        txt = (it.get("text") or "").strip()
        if txt:
            yield {"type": "text", "text": ("\n\n" if st["text"] else "") + txt}
            st["text"] = True
    elif t == "item.started" and it.get("type") == "mcp_tool_call" and it.get("tool") == "tien_do":
        if buoc := tien_do.chuan_hoa((it.get("arguments") or {}).get("buoc")):   # khung tiến trình (specs/007)
            yield {"type": "tien_do", "buoc": buoc}
    elif t == "item.started" and it.get("type") not in (None, "agent_message", "reasoning"):
        yield {"type": "tool", "name": it["type"], "input": {}}
    elif t == "turn.completed" and isinstance(e.get("usage"), dict):
        u = e["usage"]
        inp = int(u.get("input_tokens") or 0)
        cached = int(u.get("cached_input_tokens") or 0)
        out = int(u.get("output_tokens") or 0)
        if inp or out:
            st["usage"] = {
                "input_tokens": inp,
                "cache_read_tokens": cached,
                "output_tokens": out,
                "total_tokens": inp + out,
                "source": "codex-stream",
            }
            yield {"type": "usage", "usage": st["usage"]}
    elif t in ("turn.failed", "error"):
        st["error"] = str((e.get("error") or {}).get("message") or e.get("message") or e)[:500]


def _normalize_agy_usage(u: dict) -> dict | None:
    if not isinstance(u, dict):
        return None
    inp = int(u.get("input_tokens") or 0)
    cache = int(u.get("cache_read_tokens") or 0)
    out = int(u.get("output_tokens") or 0)
    think = int(u.get("thinking_tokens") or 0)
    tot = int(u.get("total_tokens") or 0)
    if not (inp or cache or out or tot):
        return None
    # Khi cache_read_tokens được tách riêng, tổng ngữ cảnh thực = input + cache_read + output
    ctx_total = max(tot, inp + cache + out) if cache else max(tot, inp + out)
    return {
        "input_tokens": inp,
        "cache_read_tokens": cache,
        "output_tokens": out,
        "thinking_tokens": think,
        "total_tokens": ctx_total,
        "source": "agy-stream",
    }


def _agy_event(e: dict, st: dict):
    ev = e.get("event")
    if ev == "init":
        st["id"] = e.get("conversation_id")
        init_obj = e.get("init") or {}
        if isinstance(init_obj.get("tools"), list):
            st["init_tools"] = [str(x) for x in init_obj["tools"] if x]
    elif ev == "step_update":
        s = e.get("step_update") or {}
        if s.get("step_type") == "agent_response" and s.get("text_delta"):
            st["text"] = True
            yield {"type": "text", "text": s["text_delta"]}
        elif s.get("step_type") == "tool" and s.get("state") == "ACTIVE" and s.get("step_index") not in st["tools"]:
            st["tools"].add(s.get("step_index"))
            yield {"type": "tool", "name": s.get("tool_name") or "tool", "input": {}}
        if s.get("state") == "DONE" and isinstance(s.get("usage"), dict):
            norm = _normalize_agy_usage(s["usage"])
            if norm:
                st["usage"] = norm
                yield {"type": "usage", "usage": norm}
    elif ev == "result":
        r = e.get("result") or {}
        if not st["usage"] and isinstance(r.get("usage"), dict):
            norm = _normalize_agy_usage(r["usage"])
            if norm:
                st["usage"] = norm
        if r.get("status") != "SUCCESS":
            st["error"] = f"{r.get('status')}: {r.get('error') or r.get('response') or ''}"[:500]
        elif r.get("denied_actions") and not st["text"] and not r.get("response"):
            # Đo thật: tool bị từ chối thì agy dừng lượt, status vẫn SUCCESS, response rỗng, lý do nằm ở stderr
            names = ", ".join(a.get("display_name") or a.get("action", "") for a in r["denied_actions"])
            st["error"] = (f"AI dừng vì bị chặn quyền ({names}). Muốn cho phép thì thêm Bash ở ⚙ Cài đặt > "
                           "Tool được phép.")
        elif not st["text"] and r.get("response"):
            st["text"] = True
            yield {"type": "text", "text": r["response"]}


def _han_im_lang() -> float | None:
    """Số giây tối đa CLI được im lặng giữa hai dòng stdout (KURO_CLI_IM_LANG_S, mặc định 1800; 0 = không giới hạn)."""
    try:
        s = float(os.getenv("KURO_CLI_IM_LANG_S", "") or 1800)
    except ValueError:
        s = 1800.0
    return s if s > 0 else None


def _diet_cay(proc) -> None:
    """Dừng CLI cùng mọi tiến trình con. Windows: codex/agy cài qua npm là shim cmd.exe -> node -> codex.exe,
    terminate() chỉ diệt shim, bản thật vẫn chạy tiếp (đốt token, giữ tệp) nên phải taskkill /T."""
    if proc.returncode is not None:
        return
    if os.name == "nt":
        try:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, timeout=5,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except Exception:
            pass
    try:
        proc.terminate()
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


async def run(kind: str, prompt: str, resume: str | None, cwd: str | None = None, model: str | None = None, provider: str | None = None,
              thinking: str | None = None, mcp_servers: dict | None = None):
    """Sinh sự kiện cùng khuôn với engine.run_turn; final mang mã hội thoại trần, engine gắn tiền tố id AI."""
    if not find(kind):
        yield {"type": "error", "text": f"Chưa cài `{kind}` trên máy này. Xem hướng dẫn ở ⚙ Cài đặt."}
        yield {"type": "final", "text": ""}
        return
    can_shell = "Bash" in config.ALLOWED_TOOLS
    can_write = "Write" in config.ALLOWED_TOOLS or "Edit" in config.ALLOWED_TOOLS
    if cwd and config.la_kho_mang(cwd):   # sandbox chỉ chặn NGOÀI thư mục làm việc: dự án trên kho mạng thì chỉ đọc
        can_shell = can_write = False
    cmd, stdin = _cmd(kind, prompt, resume, shell=can_shell, model=model, write=can_write, provider=provider, thinking=thinking,
                      mcp_servers=mcp_servers)
    if kind == "agy":
        go_hook_agy()
        await asyncio.to_thread(dam_bao_mcp_agy)
    st = {"id": None, "text": False, "error": "", "tools": set(), "notes": [], "usage": None, "init_tools": []}
    work_dir = cwd or str(config.BRAIN)
    proc = await asyncio.create_subprocess_exec(
        *cmd, cwd=work_dir, limit=16 * 1024 * 1024, env={**os.environ, **tiet_kiem.ENV, "KURO_AGY": "1"},   # chỉ đổi allow/ask của agy_chan_xoa.py; hook agy CHƯA cài nên KHÔNG chặn được gì
        stdin=subprocess.PIPE if stdin else subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    parse = _codex_event if kind == "codex" else _agy_event
    # Đọc stderr song song: CLI ghi quá bộ đệm ống (~64 KB) mà không ai đọc thì nó treo, stdout cũng đứng theo.
    err_task = asyncio.create_task(proc.stderr.read())
    han = _han_im_lang()
    try:
        if stdin:
            try:
                proc.stdin.write(stdin)
                await proc.stdin.drain()
                proc.stdin.close()
            except OSError:   # CLI chết trước khi đọc hết prompt (BrokenPipe/ConnectionReset): lý do nằm ở stderr bên dưới
                pass
        while True:
            try:
                raw = await asyncio.wait_for(proc.stdout.readline(), han)
            except asyncio.TimeoutError:   # CLI treo (chờ mạng, chờ hỏi quyền...): không để lượt kẹt mãi
                yield {"type": "error", "text": f"`{kind}` im lặng quá {int(han)} giây nên Kuro đã dừng nó. Thử lại, hoặc "
                                                "đặt KURO_CLI_IM_LANG_S lớn hơn (0 = không giới hạn) nếu việc thật sự dài."}
                yield {"type": "final", "text": "", "claude_id": st["id"]}
                return
            if not raw:
                break
            line = raw.decode("utf-8", "replace").strip()
            try:
                e = json.loads(line)
            except ValueError:
                if line:
                    st["notes"].append(line)
                continue
            if not isinstance(e, dict):   # dòng JSON không phải object (số, chuỗi, mảng): bỏ qua, không để parser vỡ
                continue
            for out in parse(e, st):
                yield out
        err = (await err_task).decode("utf-8", "replace")
        code = await proc.wait()
        # Không bao giờ trả bong bóng rỗng: không có chữ thì phải có lý do (stderr, dòng lạ, hoặc câu mặc định).
        if (code or not st["text"]) and not st["error"]:
            st["error"] = (err.strip().splitlines() or st["notes"] or
                           [f"{kind} thoát mã {code}" if code else "AI không trả lời gì."])[-1][:500]
        if st["error"]:
            if kind == "agy":
                err_low = st["error"].lower()
                if "invalid model" in err_low or "not recognized as a known model" in err_low:
                    _models.pop("agy", None)   # lượt sau hỏi lại agy, model cũ bị loại khỏi phiên
                    if model and not st["text"]:   # Google đổi tên model (vd bỏ Gemini 4 Neon): chạy lại bằng mặc định
                        yield {"type": "text", "text": f"_(Model `{model}` không còn trên Antigravity: Kuro chạy lại "
                                                       "bằng model mặc định của agy. Chọn model mới ở ô chọn model.)_\n\n"}
                        # model="" (không phải None): None sẽ lấy lại đúng model hỏng đang lưu trong cài đặt
                        async for ev in run(kind, prompt, resume, cwd, "", provider, None, mcp_servers):
                            yield ev
                        return
            yield {"type": "error", "text": st["error"]}
        final_ev = {"type": "final", "text": "", "claude_id": st["id"]}   # engine gắn tiền tố <id AI>:
        if st["usage"]:
            final_ev["usage"] = st["usage"]
        if st["init_tools"]:
            final_ev["init_tools"] = st["init_tools"]
        yield final_ev
    finally:
        if not err_task.done():
            err_task.cancel()
        _diet_cay(proc)   # shortcut: taskkill chạy đồng bộ (~0,1 s) trong finally, đổi sang luồng phụ nếu thấy giật giao diện
