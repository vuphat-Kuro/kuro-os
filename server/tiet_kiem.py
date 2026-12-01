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
  trỏ Claude Code (tài khoản Claude hoặc Anthropic API key) qua đó. Proxy chưa lên/chết thì lượt đó đi thẳng, không hỏng chat.
  Codex/agy/hãng khác không qua Headroom (Codex đăng nhập ChatGPT không đi api.openai.com).
"""
import functools
import os
import re
import shutil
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
                    "Vẫn giữ luật kho mạng: không xoá, không ghi vào \\\\phuongthanhtranconsin.data.com.")
    if shell and shutil.which("rtk"):
        out += ("\n\n## Lệnh shell gọn (RTK)\nCó sẵn `rtk`: chạy lệnh qua nó để đầu ra ngắn, vd `rtk git status`, "
                "`rtk grep mẫu thư_mục`, `rtk read tệp`, `rtk ls`, `rtk find`, `rtk log tệp.log`, `rtk err lệnh`.")
    return out


# ---- Headroom: proxy nén ngữ cảnh cho đường Claude Code ----
HEADROOM_ENV = {"HEADROOM_BEACON": "off", "DO_NOT_TRACK": "1"}   # không gửi số liệu ẩn danh ra ngoài
HEADROOM_HANG = ("claude", "anthropic")   # đi thẳng api.anthropic.com: proxy Headroom chuyển tiếp được (đã thử tài khoản Claude)
_headroom = {"proc": None, "url": None}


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
    with open(config.STATE / "headroom.log", "ab") as log:
        _headroom["proc"] = subprocess.Popen([headroom_exe(), "proxy", "--port", cong], env={**os.environ, **HEADROOM_ENV},
                                             stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


async def headroom_kiem() -> str | None:
    """Đầu lượt: proxy trả /readyz 200 thì nhớ địa chỉ cho headroom_env(); chưa có thì mở và lượt này đi thẳng."""
    _headroom["url"] = None
    if not headroom_bat():
        return None
    url = f"http://127.0.0.1:{os.getenv('KURO_HEADROOM_PORT', '8787').strip() or '8787'}"
    try:
        async with httpx.AsyncClient(timeout=2) as c:
            if (await c.get(url + "/readyz")).status_code == 200:
                _headroom["url"] = url
                return url
    except httpx.HTTPError:
        pass
    headroom_mo()
    return None


def headroom_env(provider: str | None) -> dict[str, str]:
    """ANTHROPIC_BASE_URL trỏ vào proxy cho Claude/Anthropic khi proxy đã sẵn sàng (headroom_kiem gọi trước)."""
    prov = provider or config.PROVIDER or "claude"
    return {"ANTHROPIC_BASE_URL": _headroom["url"]} if _headroom["url"] and prov in HEADROOM_HANG else {}
