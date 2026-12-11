"""Cấu hình đọc từ .env, và tạo khung brain lần đầu chạy."""
import ctypes
import difflib
import hashlib
import json
import os
import re
import secrets
import shutil
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _path(key: str, default: str) -> Path:
    p = Path(os.getenv(key) or default)
    return p if p.is_absolute() else ROOT / p


STATE = _path("KURO_STATE_DIR", "state")
BRAIN = _path("KURO_BRAINS_DIR", "brains") / (os.getenv("KURO_BRAIN") or "Brain Default")
# Mặc định chỉ máy này dùng. Bật cho điện thoại (0.0.0.0) ở hộp /remote; thiết bị khác vẫn phải có mã ghép trong QR.
# Dòng để trống trong .env (KURO_PORT=) cho chuỗi rỗng chứ không phải mặc định: không được làm Kuro sập lúc import.
HOST = os.getenv("KURO_HOST") or "127.0.0.1"
_cong = (os.getenv("KURO_PORT") or "").strip()
PORT = int(_cong) if _cong.isdigit() else 7788
MCP_FILE = STATE / "mcp.json"
REMINDERS_FILE = STATE / "reminders.json"

# Đường dẫn dữ liệu dùng chung mạng Phương Thành
DATA_KTTC = os.getenv("KURO_DATA_KTTC", r"\\phuongthanhtranconsin.data.com\12.KỸ THUẬT THI CÔNG")
DATA_HD_DU_AN = os.getenv("KURO_DATA_HD_DU_AN", r"\\phuongthanhtranconsin.data.com\4.HÀNH CHÍNH QUẢN TRỊ\HỢP ĐỒNG KINH TẾ - HỢP ĐỒNG DỰ ÁN\HĐ các Dự án")
DATA_HD_THAU_PHU = os.getenv("KURO_DATA_HD_THAU_PHU", r"\\phuongthanhtranconsin.data.com\4.HÀNH CHÍNH QUẢN TRỊ\HỢP ĐỒNG KINH TẾ - HỢP ĐỒNG DỰ ÁN\Hợp đồng kinh tế - Linh\HỢP ĐỒNG")
DATA_PUBLIC_KTTC = os.getenv("KURO_DATA_PUBLIC_KTTC", r"\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG")
_MAC_DINH_KHO_DUOC_PHEP = (r"\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\NGHIA",)


def _doc_kho_mang_duoc_phep() -> list[str]:
    raw = os.getenv("KURO_KHO_MANG_DUOC_PHEP")
    if raw is None:
        return list(_MAC_DINH_KHO_DUOC_PHEP)
    return [x.strip() for x in raw.split(";") if x.strip()]


KHO_MANG_DUOC_PHEP: list[str] = _doc_kho_mang_duoc_phep()


def goc_kho_mang() -> set[str]:
    """Tên máy chủ kho mạng chung (chữ thường), lấy từ các đường dẫn UNC DATA_*."""
    return {d.lstrip("\\").split("\\")[0].lower() for d in (DATA_KTTC, DATA_HD_DU_AN, DATA_HD_THAU_PHU, DATA_PUBLIC_KTTC)
            if d.startswith("\\\\")}


def _chuan_hoa_unc(p, bang_map: dict[str, str] | None = None) -> str:
    """Chuẩn hóa đường dẫn về dạng UNC (nếu có ổ map) và xử lý '..' để so khớp vùng ngoại lệ."""
    s = str(p).strip().replace("/", "\\")
    if not s:
        return ""
    if bang_map is not None:
        s_low = s.lower()
        best_drv, best_unc = "", ""
        for drive, unc in bang_map.items():
            d_clean = drive.replace("/", "\\").rstrip("\\")
            d_low = d_clean.lower()
            if (s_low == d_low or s_low.startswith(d_low + "\\")) and len(d_clean) > len(best_drv):
                best_drv, best_unc = d_clean, unc.replace("/", "\\").rstrip("\\")
        if best_drv:
            s = best_unc + s[len(best_drv):]
    elif not s.startswith("\\\\"):
        # UNC thì KHÔNG resolve(): máy ngoài mạng công ty resolve UNC treo >25 s và trả sai "E:\máy-chủ\..." (đo 02/12/2026)
        try:
            s = str(Path(s).resolve())
        except OSError:
            pass
    return os.path.normpath(s).rstrip("\\")


def duoc_phep_tren_kho_mang(p, bang_map: dict[str, str] | None = None) -> bool:
    """Đường dẫn nằm trong danh sách thư mục ngoại lệ được phép thao tác đủ quyền (xóa, sửa, tạo) trên kho mạng."""
    if not KHO_MANG_DUOC_PHEP:
        return False
    s_low = _chuan_hoa_unc(p, bang_map).lower()
    if not s_low:
        return False
    for allow in KHO_MANG_DUOC_PHEP:
        a_low = _chuan_hoa_unc(allow, bang_map).lower()
        if a_low and (s_low == a_low or s_low.startswith(a_low + "\\")):
            return True
    return False


def la_kho_mang(p) -> bool:
    """Đường dẫn nằm trên kho mạng chung công ty (Kuro cấm xóa), trừ các thư mục ngoại lệ được phép."""
    if duoc_phep_tren_kho_mang(p):
        return False
    s = _chuan_hoa_unc(p).lower()   # ổ map (Y:) resolve về UNC; UNC giữ nguyên, không treo
    return any(g in s for g in goc_kho_mang())


_O_MANG_TAM: dict = {"han": 0.0, "bang": {}}


def _o_mang_da_map() -> dict[str, str]:
    """Bảng ánh xạ ổ đĩa mạng đã map trên Windows: {'X:\\\\': '\\\\\\\\server\\\\share'}."""
    if os.name != "nt":
        return {}
    if time.monotonic() < _O_MANG_TAM["han"]:   # realpath ổ mạng chậm (treo khi mất mạng): nhớ 60 giây
        return dict(_O_MANG_TAM["bang"])
    out: dict[str, str] = {}
    k32 = ctypes.windll.kernel32
    mask = k32.GetLogicalDrives()
    for i in range(26):
        if not (mask & (1 << i)):
            continue
        drive = f"{chr(65 + i)}:\\"
        if k32.GetDriveTypeW(drive) != 4:   # DRIVE_REMOTE
            continue
        try:
            real = os.path.realpath(drive).rstrip("\\")
        except OSError:
            continue
        if real.startswith("\\\\"):
            out[drive] = real
    _O_MANG_TAM.update(han=time.monotonic() + 60, bang=dict(out))
    return out


def doi_unc_sang_o_map(duong_dan: str, bang_map: dict[str, str] | None = None) -> str:
    """Đổi đường dẫn UNC sang ổ đĩa đã map (vd X:\\...) để --add-dir của Claude CLI nhận và tin cậy cả UNC."""
    if not duong_dan or not duong_dan.startswith("\\\\"):
        return duong_dan
    norm = duong_dan.replace("/", "\\").rstrip("\\")
    norm_low = norm.lower()
    bmap = _o_mang_da_map() if bang_map is None else bang_map
    best_drive, best_unc = "", ""
    for drive, unc in bmap.items():
        unc_clean = unc.replace("/", "\\").rstrip("\\")
        unc_low = unc_clean.lower()
        if (norm_low == unc_low or norm_low.startswith(unc_low + "\\")) and len(unc_clean) > len(best_unc):
            best_drive, best_unc = drive, unc_clean
    if not best_drive:
        return duong_dan
    du = norm[len(best_unc):]
    if not du:
        return best_drive.rstrip("\\") + "\\"
    return best_drive.rstrip("\\") + du


# Chặn cứng xóa trên kho mạng, dùng chung cho hook của Claude Code (engine.py) và của agy (agy_chan_xoa.py).
# shortcut: dò theo chữ, không bắt được đường dẫn ghép từ nhiều mảnh; cần chắc tuyệt đối thì bỏ quyền xóa NTFS của tài khoản trên kho.
# shortcut: chưa bắt Path.replace, VBA Kill (dễ chặn oan str.replace) và os.path.dirname, Split-Path (đi lên thư mục cha); cần thì bỏ quyền NTFS như trên.
LENH_XOA = re.compile(r"(?i)\b(rm|rmdir|rd|del|erase|ri|mv|move|move-item|remove-item|unlink|rmtree|send2trash)\b"
                      r"|delete|/(mir|purge|mov)\b|os\.remove"
                      r"|os\.(renames?|replace|removedirs)|\.rename\((?!\s*(columns|index|mapper)\s*=|\s*\{)"
                      r"|(rm|rmdir|unlink|rename)sync|\b(rename-item|rni|ren)\b|move(file|folder)")
_KY_TU_O = re.compile(r"(?<!\w)([a-zA-Z]):")
_MSYS_O = re.compile(r"(?<![\w/\\:])/([a-zA-Z])/")
DUOI_MA = (".py", ".ps1", ".psm1", ".bat", ".cmd", ".vbs", ".js", ".sh", ".bas", ".ipynb")
TU_CHOI_XOA_KHO = ("Kuro bị cấm xóa hay di chuyển tệp trên kho mạng công ty, kể cả khi người dùng yêu cầu. "
                   "Không thử cách khác: báo người dùng tự xóa bằng tay và ghi rõ đường dẫn.")


def _go_vung_duoc_phep(text: str, bang_map: dict[str, str] | None = None) -> str:
    """Gỡ các đường dẫn thuộc vùng ngoại lệ KHO_MANG_DUOC_PHEP khỏi chuỗi trước khi kiểm tra nhắc kho mạng."""
    if not KHO_MANG_DUOC_PHEP or not text:
        return text
    # .parent.mkdir chỉ tạo thư mục, không xóa được gì: không tính là đi ngược lên thư mục cha
    if re.search(r'(?:^|[\s"\'/\\])\.\.(?:$|[\s"\'/\\;,)&|])|\.parents?\b(?!\.mkdir\b)', text):
        return text
    bmap = _o_mang_da_map() if bang_map is None else bang_map
    patterns: list[str] = []
    allowed_drives: set[str] = set()
    tail = r"(?=$|[\"'/\\\r\n|<>])"   # dấu cách , ; & ) hợp lệ trong tên thư mục (NGHIA 2025, NGHIA - Copy): không coi là hết đường dẫn
    for allow in KHO_MANG_DUOC_PHEP:
        allow_clean = allow.strip().replace("/", "\\").rstrip("\\")
        if allow_clean.startswith("\\\\"):
            parts = [seg for seg in allow_clean.lstrip("\\").split("\\") if seg]
            if len(parts) >= 2:
                patterns.append(r"[\\/]{2,}" + r"[\\/]+".join(re.escape(seg) for seg in parts) + tail)
        mapped = doi_unc_sang_o_map(allow_clean, bmap)
        m_drv = re.match(r"^([A-Za-z]):[\\/](.+)$", mapped)
        if m_drv:
            drv, rest = m_drv.group(1), m_drv.group(2)
            sub_parts = [seg for seg in rest.replace("/", "\\").split("\\") if seg]
            if sub_parts:
                allowed_drives.add(drv.upper())
                patterns.append(r"(?<!\w)" + re.escape(drv) + r":[\\/]+" + r"[\\/]+".join(re.escape(seg) for seg in sub_parts) + tail)
                patterns.append(r"(?<![\w/\\])/" + re.escape(drv) + r"/+" + r"/+".join(re.escape(seg) for seg in sub_parts) + tail)
    out = text
    matched = False
    for pat in sorted(patterns, key=len, reverse=True):
        out, n = re.subn(pat, " ", out, flags=re.I)
        if n:
            matched = True
    if matched and allowed_drives:
        # Cho phép cụm đổi định dạng hiển thị giữa MSYS /x/ và Windows X:\ (kể cả 'X:' + bs / f'X:{bs}') trong lệnh đã nhắm đúng vùng ngoại lệ
        for drv in allowed_drives:
            d = re.escape(drv)
            x_expr = rf"(?:r?['\"]{d}:[\\/]*['\"](?:\s*\+\s*(?:[\w.()]+|r?['\"][\\/]+['\"]))*|f['\"]{d}:\{{[^}}]+\}}['\"])"
            rep_pat = (
                rf"\.replace\(\s*['\"]/{d}/['\"]\s*,\s*{x_expr}\s*\)"
                rf"|\.replace\(\s*{x_expr}\s*,\s*['\"]/{d}/['\"]\s*\)"
            )
            out = re.sub(rep_pat, " ", out, flags=re.I)
    return out


def nhac_kho_mang(text: str) -> bool:
    """Chuỗi có nhắc tới kho mạng (ngoài vùng KHO_MANG_DUOC_PHEP): tên máy chủ, hoặc ổ map tới kho (X:, Y:...)."""
    con_lai = _go_vung_duoc_phep(text)
    low = con_lai.lower()
    drives = {m.upper() for m in _KY_TU_O.findall(con_lai)} | {m.upper() for m in _MSYS_O.findall(con_lai)}
    return (any(g in low for g in goc_kho_mang())
            or any(la_kho_mang(f"{o}:\\") for o in drives))


def xoa_tren_kho_mang(text: str) -> bool:
    """Lệnh/mã vừa có động từ xóa hay di chuyển vừa nhắc tới kho mạng."""
    return bool(LENH_XOA.search(text)) and nhac_kho_mang(text)


# AI chạy Kuro. Mọi hãng đều đi qua Claude Code (giữ nguyên skill, agent, tool): hãng khác Claude được trỏ tới
# bằng ANTHROPIC_BASE_URL vì họ có cổng tương thích Anthropic. URL lấy từ tài liệu chính thức của từng hãng.
PROVIDERS = {
    "antigravity": {"ten": "Google Antigravity (agy)", "short": "AGY", "group": "cli", "cli": "agy",
                    "goi_y": "Không cần key. Cài: mở PowerShell gõ: irm https://antigravity.google/cli/install.ps1 | iex, "
                             "rồi gõ agy một lần để đăng nhập Google. Muốn AI tự chạy lệnh thì thêm Bash ở Tool được phép."},
    "claude": {"ten": "Tài khoản Claude (gói Pro/Max)", "short": "Claude", "group": "cli",
               "goi_y": "Không cần key. Mở PowerShell gõ: claude auth login"},
    # Bộ não chạy bằng chương trình riêng của hãng (server/cli_engines.py), không qua Claude Code.
    "chatgpt": {"ten": "Tài khoản ChatGPT (qua Codex)", "short": "Codex", "group": "cli", "cli": "codex",
                "goi_y": "Không cần key. Cài: npm install -g @openai/codex, rồi mở PowerShell gõ: codex login "
                         "và chọn Sign in with ChatGPT. Muốn AI tự chạy script tính toán thì thêm Bash ở Tool được phép."},
    "model_free": {
        "ten": "Model Free (Kilo Free & cổng miễn phí)",
        "short": "Model Free",
        "group": "api",
        "plugin": "model-free",
        "model": "kilo-auto/free",
        "goi_y": "Mặc định dùng Kilo AI public free pool (miễn phí, không cần tài khoản hay API key). "
                 "Để trống Địa chỉ máy chủ và API key để dùng ngay. Muốn nối cổng local khác (vd OFM standalone "
                 "http://127.0.0.1:18900 hoặc máy chủ OpenAI/Anthropic-compatible): điền Địa chỉ máy chủ (và API key nếu cần). "
                 "Lưu ý: gói free công khai có thể bị nhà cung cấp ghi log prompt, không gửi dữ liệu mật công ty.",
    },
    "anthropic": {"ten": "Anthropic API key", "short": "Anthropic", "group": "api", "key": True,
                  "goi_y": "Lấy key ở console.anthropic.com. Tính tiền theo token."},
    "openrouter": {"ten": "OpenRouter (GPT, Gemini, Claude... một key)", "short": "OpenRouter", "group": "api",
                   "url": "https://openrouter.ai/api", "key": True,
                   "goi_y": "Lấy key ở openrouter.ai/keys. Model: chép tên ở openrouter.ai/models; để trống = Claude."},
    "deepseek": {"ten": "DeepSeek", "short": "DeepSeek", "group": "api", "url": "https://api.deepseek.com/anthropic", "key": True,
                 "goi_y": "Lấy key ở platform.deepseek.com. Tên model xem ở api-docs.deepseek.com."},
    "zai": {"ten": "GLM (Z.ai)", "short": "GLM", "group": "api", "url": "https://api.z.ai/api/anthropic", "key": True,
            "goi_y": "Lấy key ở z.ai. Tên model GLM xem ở docs.z.ai."},
    "kimi": {"ten": "Kimi (Moonshot)", "short": "Kimi", "group": "api", "url": "https://api.moonshot.ai/anthropic", "key": True,
             "goi_y": "Lấy key ở platform.kimi.ai. Tên model xem ở trang Kimi."},
    # FreeLLMAPI (MIT, github.com/tashfeenahmed/freellmapi): cổng gộp gói miễn phí của nhiều hãng (Gemini, Groq...),
    # có cổng Anthropic /v1/messages nên chạy trong Claude Code như mọi hãng ở đây: đủ tool, MCP (Revit...), skill.
    # Model "auto" = để FreeLLMAPI chọn model miễn phí còn lượt; có thể đổi sang auto:smart, auto:fast, tên model.
    "freellmapi": {"ten": "FreeLLMAPI trên máy (gộp AI miễn phí)", "short": "FreeLLM", "group": "api",
                   # app desktop (gói freellmapi cài) nghe 127.0.0.1:31415 (đo 01/12/2026, v0.16.55); Docker/mã nguồn: 3001
                   "url": "http://127.0.0.1:31415", "key": True, "model": "auto", "may_cuc_bo": "FreeLLMAPI",
                   "exe": r"%LOCALAPPDATA%\Programs\freellmapi-desktop\FreeLLMAPI.exe",   # chưa chạy thì Kuro tự mở
                   "goi_y": "Cài gói FreeLLMAPI trong mục Gói tiện ích (hoặc Microsoft Store), mở app, thêm key miễn phí "
                            "(Gemini, Groq...) ở trang Keys, chép unified key (freellmapi-...) dán vào đây. Model: auto."},
    "ollama": {"ten": "Ollama trên máy (miễn phí, chạy offline)", "short": "Ollama", "group": "api",
               "url": "http://localhost:11434", "may_cuc_bo": "Ollama",
               "goi_y": "Cài Ollama (ollama.com) bản 0.14 trở lên, tải model rồi điền tên, vd qwen3-coder."},
    "custom": {"ten": "Máy chủ khác tương thích Anthropic", "short": "Custom", "group": "api", "key": True,
               "goi_y": "Điền địa chỉ, key và model."},
}
_MODEL_ENVS = ("ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL",
               "ANTHROPIC_DEFAULT_HAIKU_MODEL", "CLAUDE_CODE_SUBAGENT_MODEL")


def key_key(provider: str) -> str:
    """Mỗi hãng API một khóa API key riêng trong .env để bật nhiều hãng song song không bị ghi đè."""
    return f"KURO_AI_KEY_{(provider or 'claude').upper()}"


def url_key(provider: str) -> str:
    """Mỗi hãng một khóa Base URL riêng trong .env."""
    return f"KURO_BASE_URL_{(provider or 'claude').upper()}"


def get_provider_model(provider: str | None = None) -> str:
    """Lấy model mặc định của một provider cụ thể (fallback MODEL toàn cục nếu cùng provider hiện hành)."""
    if provider is None:
        return MODEL
    prov = provider or "claude"
    cur = PROVIDER or "claude"
    val = os.getenv(model_key(prov), "")
    return val if (val or prov != cur) else MODEL


def get_provider_key(provider: str | None = None) -> str:
    """Lấy API key của một provider cụ thể (ưu tiên khóa riêng KURO_AI_KEY_<PROVIDER>, fallback KURO_AI_KEY cũ)."""
    if provider is None:
        prov = PROVIDER or "claude"
        return os.getenv(key_key(prov), "") or AI_KEY
    prov = provider or "claude"
    val = os.getenv(key_key(prov), "")
    if val:
        return val
    if prov == (PROVIDER or "claude"):
        return AI_KEY
    return ""


def get_provider_url(provider: str | None = None) -> str:
    """Lấy địa chỉ máy chủ của một provider cụ thể (ưu tiên khóa riêng, fallback KURO_BASE_URL cũ)."""
    if provider is None:
        prov = PROVIDER or "claude"
        return os.getenv(url_key(prov), "") or BASE_URL
    prov = provider or "claude"
    # Claude Code tự nối /v1/messages: địa chỉ kiểu OpenAI dán từ app khác (…/api/v1) thành /v1/v1/messages -> bỏ đuôi /v1
    val = os.getenv(url_key(prov), "").strip().rstrip("/").removesuffix("/v1")
    if val:
        return val
    if prov == (PROVIDER or "claude"):
        return BASE_URL
    return ""


def provider_env(model_override: str | None = None, provider: str | None = None) -> dict[str, str]:
    """Biến môi trường cho tiến trình Claude Code theo AI đã chọn; đè lên biến sẵn có của máy."""
    prov = PROVIDER if provider is None else provider
    p = PROVIDERS.get(prov) or PROVIDERS["claude"]
    if prov in ("", "claude") or p.get("cli"):
        return {}
    if prov == "model_free":
        eff_model = model_override or get_provider_model(prov) or p.get("model", "")
        env = {
            "ANTHROPIC_BASE_URL": model_free_bridge_url(),
            "ANTHROPIC_AUTH_TOKEN": model_free_bridge_token(),
            "ANTHROPIC_API_KEY": "",
        }
        return env | ({k: eff_model for k in _MODEL_ENVS} if eff_model else {})
    ai_key = get_provider_key(provider)
    if prov == "anthropic":
        return {"ANTHROPIC_API_KEY": ai_key}
    # API_KEY rỗng để Claude Code không quay về đăng nhập Anthropic; model con và model nền cũng phải là model
    # của hãng đó, nếu không Claude Code sẽ gọi tên claude-haiku mà hãng không có.
    base_url = get_provider_url(provider)
    eff_model = model_override or get_provider_model(provider) or p.get("model", "")
    env = {"ANTHROPIC_BASE_URL": base_url or p.get("url", ""), "ANTHROPIC_AUTH_TOKEN": ai_key or "ollama",
           "ANTHROPIC_API_KEY": ""}
    return env | ({k: eff_model for k in _MODEL_ENVS} if eff_model else {})


# Bí danh model mà Claude Code nhận (dùng thật từ bản 1.0); tên đầy đủ "claude-..." cũng hợp lệ.
CLAUDE_MODELS = [
    {"id": "", "ten": "Mặc định"},
    {"id": "opus", "ten": "Opus 5.5"},
    {"id": "sonnet", "ten": "Sonnet 5.5"},
    {"id": "fable", "ten": "Fable 5.2"},
    {"id": "haiku", "ten": "Haiku 5.5"},
]


def model_key(provider: str) -> str:
    """Mỗi AI một khóa model riêng trong .env; AI chưa chọn coi là claude."""
    return f"KURO_MODEL_{(provider or 'claude').upper()}"


def model_error(provider: str, model: str, agy_models: list[dict]) -> str:
    """Câu lỗi tiếng Việt nếu model không dùng được với AI có danh sách; rỗng nếu hợp lệ hoặc không kiểm được."""
    provider = provider or "claude"
    if not model:
        return ""
    if provider == "claude":
        ids = [m["id"] for m in CLAUDE_MODELS if m["id"]]
        if model in ids or model.startswith("claude-"):
            return ""
        goi_y = ", ".join(ids) + " (hoặc tên bắt đầu claude-)"
    elif provider == "antigravity" and agy_models:   # không lấy được danh sách thì không chặn
        ids = [m["id"] for m in agy_models]
        if model.lower() in (i.lower() for i in ids):   # đo thật: agy 1.3.3 nhận tên không phân biệt hoa thường
            return ""
        goi_y = ", ".join(difflib.get_close_matches(model, ids, n=3, cutoff=0.4) or ids[:5])
    else:
        return ""
    return f'Model "{model}" không dùng được với {PROVIDERS[provider]["ten"]}. Chọn: Mặc định, {goi_y}.'


def migrate_model() -> None:
    """Máy cài bản cũ có một KURO_MODEL chung: hợp lệ với AI đang chọn thì chuyển sang khóa của AI đó, rồi xoá trắng.
    Antigravity coi là hợp lệ vì lúc khởi động chưa lấy được danh sách (lúc lưu lần sau mới chặn)."""
    old = os.getenv("KURO_MODEL", "")
    if not old:
        return
    keep = not model_error(PROVIDER, old, []) and not os.getenv(model_key(PROVIDER))
    save_env(({model_key(PROVIDER): old} if keep else {}) | {"KURO_MODEL": ""})
    print(f"[model] chuyển KURO_MODEL cũ '{old}': " + (f"giữ cho {PROVIDER or 'claude'}" if keep else "bỏ (không hợp lệ)"))


def migrate_provider_creds() -> None:
    """Chuyển KURO_AI_KEY / KURO_BASE_URL dùng chung của bản cũ sang khóa riêng cho hãng đang chọn."""
    prov = PROVIDER
    if not prov or prov not in PROVIDERS:
        return
    updates = {}
    old_key = os.getenv("KURO_AI_KEY", "")
    if old_key and PROVIDERS[prov].get("key") and not os.getenv(key_key(prov)):
        updates[key_key(prov)] = old_key
    old_url = os.getenv("KURO_BASE_URL", "")
    if old_url and not PROVIDERS[prov].get("cli") and prov != "claude" and not os.getenv(url_key(prov)):
        updates[url_key(prov)] = old_url
    if updates:
        save_env(updates)


_MODEL_FREE_BRIDGE_TOKEN = secrets.token_urlsafe(24)
_MODEL_FREE_CONTEXTS: dict[str, int] = {}
_CLI_PROVIDER_ORDER = ("antigravity", "claude", "chatgpt")


def model_free_bridge_token() -> str:
    return _MODEL_FREE_BRIDGE_TOKEN


def model_free_bridge_url() -> str:
    return f"http://127.0.0.1:{PORT}/api/model-free"


def plugin_da_cai(gid: str) -> bool:
    """Kiểm tra nhanh plugin đã cài trong state/goi-cai.json (tránh import goi gây vòng lặp)."""
    if not gid:
        return False
    f = STATE / "goi-cai.json"
    if not f.is_file():
        return False
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
        return isinstance(data, dict) and gid in data
    except (OSError, ValueError):
        return False


def provider_kha_dung(provider: str) -> bool:
    """Nhà cung cấp chỉ khả dụng khi không gắn plugin hoặc plugin tương ứng đã được cài."""
    info = PROVIDERS.get(provider)
    if not info:
        return False
    req_plugin = info.get("plugin")
    return plugin_da_cai(req_plugin) if req_plugin else True


def insert_provider_after_cli(providers: list[str], prov: str) -> list[str]:
    """Chèn nhà cung cấp ngay sau nhóm CLI cuối cùng (AGY, Claude, Codex), giữ thứ tự và không trùng lặp."""
    clean = [p for p in dict.fromkeys(providers) if p and p != prov]
    last_cli_idx = -1
    for i, p in enumerate(clean):
        if p in _CLI_PROVIDER_ORDER:
            last_cli_idx = i
    pos = last_cli_idx + 1 if last_cli_idx >= 0 else 0
    clean.insert(pos, prov)
    return clean


def _cli_available(provider: str) -> bool:
    """Kiểm tra nhanh CLI của hãng đã cài sẵn trên máy chưa (không chặn I/O)."""
    if provider == "claude":
        return bool(shutil.which("claude"))
    if provider == "antigravity":
        extra = Path(os.getenv("LOCALAPPDATA", "")) / "agy" / "bin" / "agy.exe"
        return bool(shutil.which("agy") or extra.is_file())
    if provider == "chatgpt":
        return bool(shutil.which("codex"))
    return False


def enabled_providers() -> list[str]:
    """Danh sách nhà cung cấp AI đang bật đồng thời để chọn nhanh ngay trong khung chat.

    - Nếu người dùng đã lưu KURO_ENABLED_PROVIDERS trong .env: dùng đúng danh sách đó (lọc theo plugin đã cài, luôn giữ PROVIDER mặc định nếu khả dụng).
    - Nếu chưa từng cấu hình: tự động bật PROVIDER mặc định + các CLI đã cài sẵn trên máy (agy, claude, codex),
      các nhà cung cấp đi kèm plugin đã cài (như model_free ngay sau Codex), và các hãng API đã có sẵn key riêng trong .env.
    """
    raw = os.getenv("KURO_ENABLED_PROVIDERS", "").strip()
    out: list[str] = []
    if raw:
        for item in raw.split(","):
            p = item.strip()
            if p in PROVIDERS and provider_kha_dung(p) and p not in out:
                out.append(p)
    else:
        if PROVIDER in PROVIDERS and provider_kha_dung(PROVIDER):
            out.append(PROVIDER)
        for p in _CLI_PROVIDER_ORDER:
            if p not in out and _cli_available(p):
                out.append(p)
        for p, info in PROVIDERS.items():
            if p not in out and info.get("plugin") and plugin_da_cai(info["plugin"]):
                out.append(p)
        for p, info in PROVIDERS.items():
            if p not in out and info.get("key") and provider_kha_dung(p) and os.getenv(key_key(p)):
                out.append(p)
    if PROVIDER in PROVIDERS and provider_kha_dung(PROVIDER) and PROVIDER not in out:
        out.insert(0, PROVIDER)
    if not out:
        out.append("claude")
    return out


def load_runtime() -> None:
    """Các giá trị sửa được lúc đang chạy (mục Cài đặt), đọc lại từ os.environ."""
    global MODEL, ALLOWED_TOOLS, TG_TOKEN, TG_OWNERS, PROVIDER, AI_KEY, BASE_URL, ENABLED_PROVIDERS, DATA_KTTC, DATA_HD_DU_AN, DATA_HD_THAU_PHU, DATA_PUBLIC_KTTC, KHO_MANG_DUOC_PHEP
    if not os.getenv("ANTHROPIC_API_KEY"):
        os.environ.pop("ANTHROPIC_API_KEY", None)   # dòng trống trong .env không được che phiên đăng nhập Claude
    PROVIDER = os.getenv("KURO_PROVIDER", "")       # trống = chưa chọn: giao diện mở màn hình chọn AI
    AI_KEY = os.getenv("KURO_AI_KEY", "")
    BASE_URL = os.getenv("KURO_BASE_URL", "")
    MODEL = os.getenv(model_key(PROVIDER), "")      # luôn là model của AI đang chọn (specs/001)
    ENABLED_PROVIDERS = enabled_providers()
    # Tool không có trong danh sách này bị CLI từ chối (permission_mode=dontAsk): quyền được chặn bằng code.
    ALLOWED_TOOLS = [t.strip() for t in os.getenv(
        "KURO_ALLOWED_TOOLS", "Read,Glob,Grep,Write,Edit,WebSearch,WebFetch,Bash,mcp__kuro__tinh_python").split(",") if t.strip()]
    TG_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TG_OWNERS = {int(x) for x in os.getenv("TELEGRAM_OWNER_IDS", "").replace(" ", "").split(",") if re.fullmatch(r"-?\d+", x)}
    DATA_KTTC = os.getenv("KURO_DATA_KTTC", r"\\phuongthanhtranconsin.data.com\12.KỸ THUẬT THI CÔNG")
    DATA_HD_DU_AN = os.getenv("KURO_DATA_HD_DU_AN", r"\\phuongthanhtranconsin.data.com\4.HÀNH CHÍNH QUẢN TRỊ\HỢP ĐỒNG KINH TẾ - HỢP ĐỒNG DỰ ÁN\HĐ các Dự án")
    DATA_HD_THAU_PHU = os.getenv("KURO_DATA_HD_THAU_PHU", r"\\phuongthanhtranconsin.data.com\4.HÀNH CHÍNH QUẢN TRỊ\HỢP ĐỒNG KINH TẾ - HỢP ĐỒNG DỰ ÁN\Hợp đồng kinh tế - Linh\HỢP ĐỒNG")
    DATA_PUBLIC_KTTC = os.getenv("KURO_DATA_PUBLIC_KTTC", r"\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG")
    KHO_MANG_DUOC_PHEP = _doc_kho_mang_duoc_phep()


load_runtime()

_PROV_ALT = "|".join(PROVIDERS)
# Khóa sửa từ giao diện: tên -> (bí mật?, regex hợp lệ). Bí mật chỉ trả về dạng che, không bao giờ trả nguyên văn.
SETTINGS = {
    "KURO_PROVIDER": (False, f"({_PROV_ALT})?"),
    "KURO_ENABLED_PROVIDERS": (False, rf"(({_PROV_ALT})(,({_PROV_ALT}))*)?"),
    "KURO_AI_KEY": (True, r"[\w.:-]*"),
    "KURO_BASE_URL": (False, r"(https?://[\w.:/-]+)?"),
    "KURO_MODEL": (False, r"[\w.:/\[\]-]*"),
    "KURO_ALLOWED_TOOLS": (False, r"[\w-]+(,[\w-]+)*"),
    "KURO_PONYTAIL": (False, r"(lite|full|ultra|off)?"),
    "KURO_TEN": (False, r"[^\r\n]{0,60}"),            # tên người dùng: xưng hô + thư mục chuyển việc (specs/010)
    "KURO_OBSIDIAN_VAULT": (False, r"[^\r\n]*"),   # thư mục kho Obsidian riêng cho Sổ tay (specs/008)
    "TELEGRAM_BOT_TOKEN": (True, r"(\d+:[\w-]+)?"),
    "TELEGRAM_OWNER_IDS": (False, r"(\d+(,\d+)*)?"),
    "KURO_HOST": (False, r"(127\.0\.0\.1|0\.0\.0\.0)?"),
    "KURO_DATA_KTTC": (False, r".*"),
    "KURO_DATA_HD_DU_AN": (False, r".*"),
    "KURO_DATA_HD_THAU_PHU": (False, r".*"),
    "KURO_DATA_PUBLIC_KTTC": (False, r".*"),
    "KURO_KHO_MANG_DUOC_PHEP": (False, r".*"),
}
for _p in PROVIDERS:
    SETTINGS[model_key(_p)] = (False, r"[\w.:/\[\]-]*")
    SETTINGS[key_key(_p)] = (True, r"[\w.:-]*")
    SETTINGS[url_key(_p)] = (False, r"(https?://[\w.:/-]+)?")


def remote_token() -> str:
    """Mã ghép điện thoại: tạo một lần, lưu ở state/, chỉ đưa ra qua mã QR trên máy này."""
    f = STATE / "remote_token.txt"
    if not f.exists():
        f.write_text(secrets.token_urlsafe(24), encoding="utf-8")
    return f.read_text(encoding="utf-8").strip()


def save_env(updates: dict[str, str]) -> None:
    """Ghi khóa vào .env (giữ chú thích và thứ tự, khóa mới thêm cuối file) rồi áp dụng ngay."""
    env = ROOT / ".env"
    lines = env.read_text(encoding="utf-8").splitlines() if env.exists() else []
    left = dict(updates)
    for i, line in enumerate(lines):
        k = line.split("=", 1)[0].strip()
        if k in left and not line.lstrip().startswith("#"):
            lines[i] = f"{k}={left.pop(k)}"
    lines += [f"{k}={v}" for k, v in left.items()]
    env.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.environ.update(updates)
    load_runtime()

BRAIN_CLAUDE_MD = """# Brain của Kuro

Thư mục này mở được bằng Obsidian (một vault): mọi tệp là Markdown thường, người và Kuro cùng đọc, cùng ghi.

- `memory/MEMORY.md`: mục lục ký ức, mỗi dòng `- [Tiêu đề](facts/<slug>.md): mô tả ngắn`.
  Link GIỮA CÁC TỆP TRONG BRAIN (MEMORY.md, facts/, wiki/) luôn tương đối như vậy, không dùng `file:///` (Obsidian không nối được).
  Luật này không áp dụng cho câu trả lời chat: tệp kết quả vẫn ghi đường dẫn tuyệt đối hoặc `file:///` như cũ.
- Gặp thông tin bền vững về người dùng (nghề, dự án, sở thích, quyết định) thì ghi một file
  `memory/facts/<slug>.md` (frontmatter `type: user|preference|business|decision`) và thêm 1 dòng vào MEMORY.md.
  Trùng thì sửa file cũ, không tạo bản sao.
- `sources/`: tài liệu gốc người dùng đưa vào, chỉ đọc.
- `wiki/`: tri thức đã chưng cất (quy trình, bài học, biện pháp mẫu), liên kết bằng `[[tên-ghi-chú]]`.
- `wiki/_graphify/`: graphify sinh lại mỗi lần build, KHÔNG sửa tay. Ghi chú trong `wiki/` chỉ link sang.
- graphify (lớp máy): dựng đồ thị từ `sources/` bằng
  `/graphify sources --obsidian --obsidian-dir wiki/_graphify` (lần sau thêm `--update`).
  Có `graphify-out/graph.json` thì chạy `graphify query "<câu hỏi>"` trước khi đọc tràn `sources/`.
  Trích tài liệu tốn token: chỉ chạy khi người dùng yêu cầu, theo lô. Không trỏ graphify vào kho mạng công ty.
- `DuAn_KhoiTao/`: thư mục dự án mặc định khi người dùng chưa chọn dự án (tệp kết quả, `tinh-toan/`). Không phải tri thức của não, không ghi ký ức vào đây.
- Skill nằm ở `.claude/skills/<slug>/SKILL.md`.
"""


def ensure_dirs() -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    for sub in ("memory/facts", "sources", "wiki", ".claude/skills", "agents", "agents/quy-trinh"):
        (BRAIN / sub).mkdir(parents=True, exist_ok=True)
    mem = BRAIN / "memory" / "MEMORY.md"
    if not mem.exists():
        mem.write_text("# Ký ức\n\n", encoding="utf-8")
    md = BRAIN / "CLAUDE.md"
    if not md.exists():
        md.write_text(BRAIN_CLAUDE_MD, encoding="utf-8")
    migrate_model()
    migrate_provider_creds()
    sync_bundled()


def _hash(p: Path) -> str:
    h = hashlib.sha256()
    files = [p] if p.is_file() else [f for f in p.rglob("*") if f.is_file() and "__pycache__" not in f.parts]
    for f in sorted(files):
        h.update(f.relative_to(p.parent).as_posix().encode())
        h.update(f.read_bytes())
    return h.hexdigest()


def la_agent_chuan_pkttc(p: Path) -> bool:
    """Kiểm tra tệp định nghĩa agent (.md) có gắn cờ chuẩn Phòng KT-TC (`chuan_pkttc: true`) trong frontmatter không."""
    if not p.is_file() or p.suffix.lower() != ".md":
        return False
    try:
        raw = p.read_text(encoding="utf-8", errors="ignore").replace("\r\n", "\n")
    except OSError:
        return False
    if not raw.startswith("---\n"):
        return False
    parts = raw.split("---\n", 2)
    if len(parts) < 3:
        return False
    return bool(re.search(r"(?im)^\s*chuan_pkttc\s*:\s*(?:true|yes|1)\s*$", parts[1]))


def _doc_json(p: Path) -> dict:
    """Đọc tệp trạng thái JSON dạng dict; thiếu, cụt (mất điện lúc đang ghi) hay sai kiểu thì coi như rỗng."""
    try:
        d = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def sync_bundled() -> None:
    """Chép skill/agent đi kèm mã nguồn vào brain; bản mới (sau cap-nhat.bat) thay bản cũ.

    Bản người dùng đã tự sửa thì giữ nguyên (dấu vân tay lưu ở state/goi-kem.json),
    trừ các agent gắn cờ `chuan_pkttc: true` (luôn ép đồng bộ bản chuẩn mới nhất từ mã nguồn
    và sao lưu bản sửa cục bộ cũ vào `agents/_backup_chuan_pkttc/`).
    """
    log = STATE / "goi-kem.json"
    seen = _doc_json(log)
    pairs = [(s.parent, BRAIN / ".claude" / "skills" / s.parent.name) for s in (ROOT / "skills").glob("*/SKILL.md")]
    agent_srcs = list((ROOT / "agents").glob("*.md"))
    chuan_slugs = {a.stem for a in agent_srcs if la_agent_chuan_pkttc(a)}
    pairs += [(a, BRAIN / "agents" / a.name) for a in agent_srcs]
    qt_dir = ROOT / "agents" / "quy-trinh"
    if qt_dir.is_dir():
        pairs += [
            (f, BRAIN / "agents" / "quy-trinh" / f.name)
            for f in sorted(qt_dir.iterdir())
            if f.is_file() and (f.suffix.lower() == ".html" or f.name.lower().endswith(".archify.md"))
        ]
    goi = STATE / "goi-cai.json"   # gói tiện ích tùy chọn (server/goi.py): chỉ gói người dùng đã yêu cầu cài
    cai = _doc_json(goi)
    manifests = {}
    for mf in (ROOT / "goi").glob("*/goi.json"):
        try:
            manifests[mf.parent.name] = json.loads(mf.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    thay = {old: nid for nid, m in manifests.items() for old in m.get("thay_the") or []}   # goi.json: "thay_the": ["id cu", ...]
    doi = False
    for gid in [k for k, v in cai.items() if v.get("nguon") != "external" and k not in manifests]:
        # Gói tích hợp đã bị gỡ khỏi mã nguồn: dọn skill mồ côi; nếu có gói thay thế thì bật gói đó (vd 'autocad', 'texthub' -> 'pkttc-cad')
        g = cai.pop(gid)
        for s in g.get("skills") or ([g["skill"]] if g.get("skill") else []):
            shutil.rmtree(BRAIN / ".claude" / "skills" / s, ignore_errors=True)
        nid = thay.get(gid)
        if nid and nid not in cai and (os.environ.get("KURO_MO_KHOA_CAI") or not manifests[nid].get("khoa_cai")):   # gói thay thế đang khóa cài thì không tự bật
            cai[nid] = {"agents": [], "mcp": [], "nguon": "builtin", "cai_luc": datetime.now().isoformat(timespec="seconds")}
        doi = True
    for gid, g in cai.items():   # gói tích hợp thêm/bớt skill ở bản mới: lấy theo goi.json hiện tại
        m = manifests.get(gid)
        if m and g.get("nguon") != "external":
            want = [x for x in dict.fromkeys([m.get("skill", "")] + list(m.get("skills") or [])) if x]
            if want != (g.get("skills") or []):
                g["skills"], g["skill"] = want, want[0] if want else ""
                doi = True
    if doi:
        goi.write_text(json.dumps(cai, indent=1, ensure_ascii=False), encoding="utf-8")
    for gid, g in cai.items():
        base = (STATE / "plugins" / gid) if g.get("nguon") == "external" else (ROOT / "goi" / gid)
        skills = g.get("skills") or ([g["skill"]] if g.get("skill") else [])
        for s in skills:
            if (base / s).is_dir():
                pairs.append((base / s, BRAIN / ".claude" / "skills" / s))
        for a in (g.get("agents") or []):
            if (base / "agents" / a).is_file():
                pairs.append((base / "agents" / a, BRAIN / "agents" / a))
    for src, dst in pairs:
        key, new = f"{src.parent.name}/{src.name}", _hash(src)
        ep_dong_bo = (
            (src.parent == ROOT / "agents" and src.stem in chuan_slugs)
            or (
                src.parent == ROOT / "agents" / "quy-trinh"
                and any(src.name in (f"{slug}.html", f"{slug}.archify.md") for slug in chuan_slugs)
            )
        )
        if dst.exists():
            cur = _hash(dst)
            if cur == new:
                seen[key] = new
                continue
            if seen.get(key) != cur:
                if not ep_dong_bo:
                    print(f"[goi-kem] giữ bản bạn đã sửa: {dst.name}")
                    continue
                if dst.is_file() and dst.suffix.lower() == ".md":
                    bk_dir = BRAIN / "agents" / "_backup_chuan_pkttc"
                    bk_dir.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(dst, bk_dir / f"{dst.stem}_{datetime.now():%Y%m%d_%H%M%S}.md")
                print(f"[goi-kem] đồng bộ chuẩn Phòng KT-TC: {dst.name}")
            shutil.rmtree(dst) if dst.is_dir() else dst.unlink()
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst) if src.is_dir() else shutil.copy2(src, dst)
        seen[key] = new
    log.write_text(json.dumps(seen, indent=1, ensure_ascii=False), encoding="utf-8")


def cua_so_ngu_canh(provider: str | None = None, model: str | None = None) -> int:
    """Cửa sổ ngữ cảnh khi Claude Code không biết (AI chạy bằng CLI riêng, model ngoài họ Claude) hoặc hỏi lỗi.
    Nguồn: Claude 5.x đo thật bằng Claude Code; Codex đo bằng `codex debug models`; Agy do người dùng chốt 1M;
    DeepSeek, GLM, Kimi lấy từ tài liệu chính thức (api-docs.deepseek.com, docs.z.ai, platform.kimi.ai), tra 2026-11.
    Đặt KURO_CONTEXT_WINDOW_<AI viết hoa> trong .env để ghi đè."""
    prov = (provider or PROVIDER or "claude").lower()
    mod = (model or get_provider_model(prov) or "").lower()
    ov = os.getenv(f"KURO_CONTEXT_WINDOW_{prov.upper()}", "").strip()
    if ov.isdigit() and int(ov) > 0:
        return int(ov)
    if prov == "antigravity":
        return 1_000_000
    if prov == "model_free":
        ctx = _MODEL_FREE_CONTEXTS.get(mod)
        return ctx if ctx and ctx > 0 else 256_000
    if prov in ("claude", "anthropic") or mod.startswith("claude") or mod in ("opus", "sonnet", "haiku", "fable"):
        return 200_000 if re.match(r"claude-(?:(?:opus|sonnet|haiku)-)?[34](?:[-.]|$)", mod) else 1_000_000
    if prov == "chatgpt" or "gpt" in mod:
        return 272_000
    if prov == "deepseek" or "deepseek" in mod:
        return 1_048_576
    if prov == "zai" or "glm" in mod:
        return 1_000_000 if re.search(r"glm-5\.[23]", mod) else 200_000
    if prov == "kimi" or "kimi" in mod:
        return 1_048_576 if "k3" in mod else 262_144
    if "gemini" in mod:
        return 1_000_000
    if prov == "ollama":
        return 32_000
    return 200_000


def nguong_ngu_canh(provider: str | None = None, model: str | None = None) -> int:
    """Token mỗi lần gọi mà Kuro coi là quá nặng: báo đỏ và lượt sau tự mở hội thoại mới với AI.
    Mặc định 80% cửa sổ của model đang dùng (ngữ cảnh không bao giờ chạm 100%); KURO_NGUONG_NGU_CANH=<phần trăm> để chỉnh.
    Ngưỡng cố định 100k cũ quá thấp với model 1M: đọc vài trang PDF là nhảy hội thoại sau 1-2 câu (phản hồi 26/11/2026)."""
    try:
        pt = float(os.getenv("KURO_NGUONG_NGU_CANH", "80"))
    except ValueError:
        pt = 80.0
    return int(cua_so_ngu_canh(provider, model) * min(max(pt, 10.0), 95.0) / 100)
