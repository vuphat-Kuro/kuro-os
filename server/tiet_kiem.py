"""Tiết kiệm token cho mọi AI của Kuro (Claude, ChatGPT/Codex, Antigravity).

- Trả lời gọn (KURO_TRA_LOI_GON, mặc định bật): luật văn phong rút từ caveman 4.1.0 (github.com/JuliusBrussee/caveman),
  viết lại bằng tiếng Việt: bỏ rào đón, giữ nguyên số liệu, đơn vị, đường dẫn, điều khoản.
- context-mode (github.com/mksglu/context-mode, đã duyệt 2.1.7: không telemetry, không đọc key): MCP cất kết quả dài
  vào kho tìm kiếm FTS5 thay vì nhét cả vào ngữ cảnh. ctx_execute/ctx_batch chạy mã tuỳ ý nên chỉ mở khi Kuro bật Bash.
  Tìm server.mjs ở KURO_CONTEXT_MODE hoặc plugin Claude Code đã cài; KURO_CONTEXT_MODE=0 để tắt.
- RTK (github.com/rtk-ai/rtk, đã duyệt 0.49: telemetry tắt sẵn, bản build không có địa chỉ gửi): rút gọn đầu ra lệnh
  shell. Chỉ có ích khi Kuro bật Bash; Kuro đặt RTK_TELEMETRY_DISABLED=1 cho tiến trình con.
- Ponytail (KURO_PONYTAIL=lite|full|ultra|off, mặc định full; MIT, github.com/DietrichGebert/ponytail, chép skill bản
  ebd8654 vào server/ponytail): luật "viết ít mã nhất mà đủ" cho script tính toán, mã Revit/AutoCAD/Excel AI viết.
  Benchmark của tác giả trên Claude Code: -53% mã, -45% token. Chỉ là khối chữ trong prompt, không chạy gì.
- Headroom (KURO_HEADROOM=1 mặc định, cần `headroom` cài bằng gói headroom; Apache-2.0, github.com/headroomlabs-ai/headroom,
  đã thử 0.40.0): proxy nén kết quả công cụ (log, JSON, bảng) trước khi gửi lên Anthropic, tác giả đo -21..57%. Kuro tự
  mở `headroom proxy` ở 127.0.0.1:KURO_HEADROOM_PORT (8787) với beacon ẩn danh TẮT (mặc định của Headroom là bật), rồi
  trỏ MỌI bộ não qua đó (đo thật 01/12/2026): Claude (tài khoản/API key) bằng ANTHROPIC_BASE_URL; hãng khác chạy trong
  Claude Code (OpenRouter, DeepSeek, GLM, Kimi, FreeLLMAPI, Ollama, tuỳ chỉnh) thêm header x-headroom-base-url = địa chỉ
  hãng (ANTHROPIC_CUSTOM_HEADERS), proxy chuyển tiếp đúng nơi; Codex (đăng nhập ChatGPT) bằng -c openai_base_url.
  agy: chưa được - Headroom chỉ đi với Antigravity khi dùng nhà cung cấp tuỳ chỉnh, không đi đường đăng nhập Google
  (và tài khoản agy máy này đang bị Google khoá, 403 PERMISSION_DENIED). Proxy chưa lên/chết thì lượt đó đi thẳng.
"""
import functools
import os
import re
import shutil
import socket
import subprocess
from pathlib import Path

import httpx

import config

CTX_DOC = ["ctx_index", "ctx_search", "ctx_stats"]
CTX_CHAY_MA = ["ctx_execute", "ctx_batch"]
ENV = {"RTK_TELEMETRY_DISABLED": "1"}

TRA_LOI_GON = """

## Trả lời gọn (tiết kiệm token)
- Kết luận hoặc việc cần làm đi đầu, lý do sau. Không chào hỏi, không rào đón, không nhắc lại câu hỏi, không tóm tắt lại ở cuối, không câu kết xã giao.
- Câu ngắn, một ý một câu. Từ ngắn, đúng thuật ngữ ngành; không tự chế viết tắt.
- Số liệu, đơn vị, mác vật liệu, số hiệu điều khoản, đường dẫn, lệnh, mã: giữ NGUYÊN VĂN. Không bỏ chữ "không", "chưa", "chỉ", "trừ".
- Đang gọi công cụ: không viết chữ giữa các lần gọi thường lệ; chỉ một dòng khi đổi bước và một dòng kết quả.
- Bảng hoặc danh sách thay cho đoạn văn dài. Rõ ràng thắng ngắn gọn: thiếu chữ mà hiểu sai thì viết đủ."""


def gon() -> bool:
    return os.getenv("KURO_TRA_LOI_GON", "1").strip() != "0"


def _phien_ban(p: Path) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", p.parent.name)) or (0,)


@functools.cache
def _node_du_moi() -> bool:
    """context-mode 2.x cần Node >= 24.15."""
    node = shutil.which("node")
    if not node:
        return False
    try:
        v = subprocess.run([node, "-v"], capture_output=True, text=True, timeout=10,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        so = tuple(int(x) for x in re.findall(r"\d+", v)[:2])
        return so >= (24, 15)
    except (OSError, subprocess.SubprocessError, ValueError):
        return False


@functools.cache
def context_mode() -> str | None:
    """Đường dẫn server.mjs của context-mode, None nếu tắt hoặc máy chưa có."""
    chon = os.getenv("KURO_CONTEXT_MODE", "").strip()
    if chon == "0":
        return None
    if chon:
        ung_vien = [Path(chon)]
    else:
        goc = Path.home() / ".claude" / "plugins" / "cache" / "context-mode" / "context-mode"
        ung_vien = sorted(goc.glob("*/server.mjs"), key=_phien_ban, reverse=True)
    for p in ung_vien:
        if p.is_file() and _node_du_moi():
            return str(p)
    return None


def ctx_tools(shell: bool) -> list[str]:
    return CTX_DOC + (CTX_CHAY_MA if shell else []) if context_mode() else []


def mcp_claude(shell: bool) -> tuple[dict, list[str]]:
    """(mcp_servers, allowed_tools) thêm cho đường Claude."""
    srv = context_mode()
    if not srv:
        return {}, []
    return ({"context-mode": {"command": "node", "args": [srv, "--agent", "claude-code"]}},
            [f"mcp__context-mode__{t}" for t in ctx_tools(shell)])


def codex_args(shell: bool) -> list[str]:
    """Cờ -c cho codex exec: nạp context-mode và chỉ bật đúng các tool được phép."""
    srv = context_mode()
    if not srv:
        return []
    ds = ", ".join(f'"{t}"' for t in ctx_tools(shell))
    return ["-c", 'mcp_servers.context-mode.command="node"',
            "-c", f'mcp_servers.context-mode.args=["{srv.replace(chr(92), "/")}", "--agent", "codex"]',
            "-c", f"mcp_servers.context-mode.enabled_tools=[{ds}]",
            # approval_policy=never từ chối MCP tool cần duyệt; danh sách tool đã lọc theo quyền Bash ở trên
            "-c", 'mcp_servers.context-mode.default_tools_approval_mode="approve"']


PONYTAIL_MUC = ("lite", "full", "ultra")


@functools.cache
def ponytail(muc: str) -> str:
    """Luật Ponytail theo mức, lọc như hooks/ponytail-instructions.js: bỏ frontmatter, chỉ giữ dòng bảng của mức đang
    chọn; bỏ dòng nói lệnh /ponytail (Kuro không có lệnh đó). Mức lạ hoặc off: rỗng."""
    if muc not in PONYTAIL_MUC:
        return ""
    try:
        body = (Path(__file__).parent / "ponytail" / "SKILL.md").read_text(encoding="utf-8")
    except OSError:
        return ""
    body = re.sub(r"^---.*?---\s*", "", body, flags=re.S)
    giu = []
    for d in body.splitlines():
        m = re.match(r"^\|\s*\*\*(.+?)\*\*\s*\|", d)
        if (m and m.group(1).strip().lower() in PONYTAIL_MUC and m.group(1).strip().lower() != muc) or "/ponytail" in d:
            continue
        giu.append(d)
    luat = "\n".join(giu).replace("# Ponytail\n", "", 1).strip()
    return (f"\n\n## Viết mã gọn (Ponytail, mức {muc}: áp dụng khi viết script tính toán, mã Revit/AutoCAD/Dynamo/Excel, "
            f"sửa mã; câu trả lời vẫn bằng tiếng Việt)\n{luat}")


def huong_dan(shell: bool) -> str:
    """Khối hướng dẫn nối vào system prompt (Claude) hoặc lượt đầu (Codex/agy)."""
    out = TRA_LOI_GON if gon() else ""
    out += ponytail(os.getenv("KURO_PONYTAIL", "full").strip().lower())
    if context_mode():
        out += ("\n\n## Kết quả dài (context-mode)\nTệp hay kết quả dài (văn bản, log, bảng xuất CSV/MD): dùng ctx_index cất "
                "vào kho rồi ctx_search lấy đúng đoạn cần, đừng đọc cả tệp vào hội thoại.")
        if shell:
            out += (" Cần lọc/đếm/tổng hợp dữ liệu lớn thì chạy bằng ctx_execute và chỉ in kết quả, không in dữ liệu thô. "
                    "Vẫn giữ luật kho mạng: không xoá, không ghi vào \\\\phuongthanhtranconsin.data.com (trừ các thư mục ngoại lệ được phép trong cấu hình).")
    if shell and shutil.which("rtk"):
        out += ("\n\n## Lệnh shell gọn (RTK)\nCó sẵn `rtk`: chạy lệnh qua nó để đầu ra ngắn, vd `rtk git status`, "
                "`rtk grep mẫu thư_mục`, `rtk read tệp`, `rtk ls`, `rtk find`, `rtk log tệp.log`, `rtk err lệnh`.")
    return out


# ---- Headroom: proxy nén ngữ cảnh cho đường Claude Code ----
HEADROOM_ENV = {"HEADROOM_BEACON": "off", "DO_NOT_TRACK": "1"}   # không gửi số liệu ẩn danh ra ngoài
HEADROOM_HANG = ("claude", "anthropic")   # đích mặc định của proxy (api.anthropic.com): không cần header
_headroom = {"proc": None, "url": None, "cho_phep": None}   # cho_phep: các địa chỉ hãng proxy do Kuro mở được phép tới


def _goc(url: str) -> str:
    """http(s)://host[:cổng] của một địa chỉ (bỏ đường dẫn), dạng Headroom so khớp danh sách cho phép."""
    from urllib.parse import urlsplit
    u = urlsplit(url)
    return f"{u.scheme}://{u.netloc}".lower() if u.scheme and u.netloc else ""


def _dich_hang(prov: str) -> str:
    """Địa chỉ hãng mà Claude Code gọi tới (rỗng: Claude/Anthropic mặc định, hoặc bộ não chạy CLI riêng)."""
    info = config.PROVIDERS.get(prov) or {}
    if prov in HEADROOM_HANG or info.get("cli"):
        return ""
    if prov == "model_free":
        return config.model_free_bridge_url().rstrip("/")
    return (config.get_provider_url(prov) or info.get("url") or "").rstrip("/")


def _cong_dang_mo(cong: str) -> bool:
    """Kiểm tra cổng proxy cục bộ đã có tiến trình khác lắng nghe chưa."""
    try:
        with socket.create_connection(("127.0.0.1", int(cong)), timeout=0.3):
            return True
    except (OSError, ValueError):
        return False


def headroom_exe() -> str | None:
    """headroom.exe: PATH hoặc ~/.local/bin (uv tool install đặt ở đó; Kuro mở từ lối tắt có thể thiếu PATH này)."""
    p = shutil.which("headroom") or Path.home() / ".local" / "bin" / "headroom.exe"
    return str(p) if p and Path(p).is_file() else None


def headroom_bat() -> bool:
    return os.getenv("KURO_HEADROOM", "1").strip() != "0" and bool(headroom_exe())


def headroom_mo() -> None:
    """Mở `headroom proxy` chạy nền (nếu chưa mở); log ở state/headroom.log."""
    p = _headroom["proc"]
    if not headroom_bat() or (p and p.poll() is None):
        return
    cong = os.getenv("KURO_HEADROOM_PORT", "8787").strip() or "8787"
    if _cong_dang_mo(cong):
        # Đã có tiến trình Headroom chạy sẵn từ trước: không mở trùng và không ghi đè cho_phep.
        return
    # Proxy chặn đích 127.0.0.1 (chống SSRF) trừ khi có danh sách cho phép; có danh sách thì CHỈ đích trong đó được qua,
    # nên ghi đủ địa chỉ mọi hãng Kuro biết (kể cả FreeLLMAPI, Ollama chạy trên máy).
    goc = {_goc(u) for u in ["https://api.anthropic.com", "https://api.openai.com", "https://chatgpt.com",
                             *(_dich_hang(p) for p in config.PROVIDERS)] if u}
    goc.discard("")
    _headroom["cho_phep"] = goc
    with open(config.STATE / "headroom.log", "ab") as log:
        _headroom["proc"] = subprocess.Popen([headroom_exe(), "proxy", "--port", cong],
                                             env={**os.environ, **HEADROOM_ENV, "HEADROOM_ALLOWED_BASE_URLS": ",".join(sorted(goc))},
                                             stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def headroom_tat() -> None:
    """Tắt tiến trình Headroom do chính Kuro mở khi thoát server (tránh giữ danh sách cho phép cũ qua lần cập nhật)."""
    p = _headroom.get("proc")
    _headroom["proc"] = None
    _headroom["url"] = None
    _headroom["cho_phep"] = None
    if p is not None and p.poll() is None:
        try:
            p.terminate()
            p.wait(timeout=3)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass


async def headroom_kiem() -> str | None:
    """Đầu lượt: proxy trả /readyz 200 thì nhớ địa chỉ cho headroom_env(); chưa có thì mở và lượt này đi thẳng."""
    if not headroom_bat():
        _headroom["url"] = None
        return None
    url = f"http://127.0.0.1:{os.getenv('KURO_HEADROOM_PORT', '8787').strip() or '8787'}"
    url_ok = None
    try:
        async with httpx.AsyncClient(timeout=2) as c:
            if (await c.get(url + "/readyz")).status_code == 200:
                url_ok = url
    except httpx.HTTPError:
        pass
    # Gán MỘT lần sau khi kiểm: xóa trước rồi mới await thì phiên khác đang dựng lượt đọc thấy rỗng và đi thẳng, trượt cache
    _headroom["url"] = url_ok
    if not url_ok:
        headroom_mo()
    return url_ok


def _qua_duoc(dich: str) -> bool:
    """Proxy chuyển tiếp được tới `dich` không: proxy Kuro mở thì phải nằm trong danh sách cho phép; proxy mở sẵn từ
    trước (không biết danh sách) thì chỉ đích https công khai (127.0.0.1 bị chặn)."""
    p = _headroom["proc"]
    # Danh sách chỉ đúng khi proxy đang nghe là của Kuro. Kuro mở proxy mà cổng đã bị proxy khác chiếm (vd headroom
    # agent của Claude Code) thì proxy của Kuro thoát ngay: coi như proxy lạ, kẻo cầu 127.0.0.1 bị từ chối "unsafe upstream".
    cho = _headroom["cho_phep"] if p and p.poll() is None else None
    return _goc(dich) in cho if cho is not None else dich.startswith("https://")


def headroom_env(provider: str | None) -> dict[str, str]:
    """Biến môi trường cho Claude Code đi qua proxy (headroom_kiem gọi trước). Claude/Anthropic: chỉ đổi
    ANTHROPIC_BASE_URL. Hãng khác: proxy + header x-headroom-base-url = địa chỉ hãng. Không qua được: rỗng (đi thẳng)."""
    prov = provider or config.PROVIDER or "claude"
    url = _headroom["url"]
    if not url or (config.PROVIDERS.get(prov) or {}).get("cli"):
        return {}
    if prov in HEADROOM_HANG:
        return {"ANTHROPIC_BASE_URL": url}
    dich = _dich_hang(prov)
    if not dich or not _qua_duoc(dich):
        return {}
    return {"ANTHROPIC_BASE_URL": url, "ANTHROPIC_CUSTOM_HEADERS": f"x-headroom-base-url: {dich}"}


def headroom_codex_args() -> list[str]:
    """Cờ cho `codex exec`: đăng nhập ChatGPT vẫn đi qua proxy khi đặt openai_base_url (đo thật 01/12/2026, 0.156)."""
    url = _headroom["url"]
    return ["-c", f'openai_base_url="{url}/v1"'] if url else []
