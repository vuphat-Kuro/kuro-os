"""
Kuro OS - Ứng dụng Desktop chạy trực tiếp trên Windows (Native Windows App)
Sử dụng Microsoft Edge WebView2 (qua pywebview) để hiển thị giao diện mượt mà,
tương tác trực tiếp với hệ điều hành Windows: mở hộp thoại chọn thư mục,
thao tác tệp tin không bị hạn chế bởi cơ chế sandbox của trình duyệt web.
"""

import sys
import os

# Thiết lập UTF-8 toàn cục cho Windows tránh lỗi UnicodeDecodeError cp1252
os.environ["PYTHONUTF8"] = "1"
os.environ["PYTHONIOENCODING"] = "utf-8"

from pathlib import Path

# Thư mục gốc Kuro và thư mục server
ROOT = Path(__file__).resolve().parent
SERVER_DIR = ROOT / "server"
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


PET_W, PET_H = 150, 150                    # = GOC trong dashboard/pet.js: hình anh Nghĩa vẽ 512x512 (vuông)
PET_CO = (0.6, 0.8, 1.0, 1.2, 1.4)        # 5 cỡ pet trong menu, mặc định mức 3 (cỡ 5: khung hình < 30 MB)


def _cai_dat_pet(saved) -> dict:
    """Cài đặt pet đọc từ state/floating_window.json, giá trị lạ thì về mặc định."""
    s = saved if isinstance(saved, dict) else {}
    co = s.get("co")
    toa_do = lambda v: v if isinstance(v, int) and not isinstance(v, bool) else None
    return {"x": toa_do(s.get("x")), "y": toa_do(s.get("y")),
            "co": co if isinstance(co, int) and not isinstance(co, bool) and 1 <= co <= len(PET_CO) else 3,
            "hien": s.get("hien") if isinstance(s.get("hien"), bool) else True}


LENH_NHANH_TEP = ROOT / "state" / "pet-lenh-nhanh.txt"
LENH_NHANH_MAU = ROOT / "vo" / "lenh-nhanh-mau.txt"   # dùng chung với vỏ Rust


def _doc_lenh_nhanh(tep=None) -> list[tuple[str, str]]:
    """(tên, câu hỏi mẫu) từ tệp lệnh nhanh; chưa có tệp thì tạo từ mẫu mặc định."""
    tep = tep or LENH_NHANH_TEP
    try:
        noi_dung = tep.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        tep.parent.mkdir(parents=True, exist_ok=True)
        noi_dung = LENH_NHANH_MAU.read_text(encoding="utf-8")
        tep.write_text(noi_dung, encoding="utf-8")
    ra = []
    for dong in noi_dung.splitlines():
        if dong.strip() and not dong.lstrip().startswith("#") and "|" in dong:
            ten, mau = dong.split("|", 1)
            if ten.strip() and mau.strip():
                ra.append((ten.strip(), mau.strip()))
    return ra[:20]


def _dien_mau(mau: str, copy: str = "", luc=None) -> str:
    import datetime as _dt
    luc = luc or _dt.datetime.now()
    return mau.replace("{thang}", f"{luc.month:02d}").replace("{nam}", str(luc.year)).replace("{copy}", copy[:6000])


def _kep_vao_man_hinh(x, y, w, h, vx, vy, vw, vh) -> tuple[int, int]:
    """Kéo cửa sổ w x h vào trong màn hình ảo (vx, vy, vw, vh), chừa ít nhất toàn bộ thân pet."""
    return max(vx, min(x, vx + vw - w)), max(vy, min(y, vy + vh - h))


# Đảm bảo stdout và stderr luôn tồn tại và dùng UTF-8 (tránh crash UnicodeEncodeError cp1252 trên Windows)
if sys.stdout is None or sys.stderr is None:
    try:
        log_dir = ROOT / "state"
        log_dir.mkdir(exist_ok=True)
        gui_log = open(log_dir / "desktop.log", "a", encoding="utf-8", buffering=1)
        if sys.stdout is None:
            sys.stdout = gui_log
        if sys.stderr is None:
            sys.stderr = gui_log
    except Exception:
        pass
for _stream in (sys.stdout, sys.stderr):
    try:
        if _stream and hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

if __name__ == "__main__":
    import chon_vo    # trước khi nạp webview: vỏ Rust không cần nó
    if chon_vo.mo_rust(ROOT):
        sys.exit(0)

# Đặt AppUserModelID cho Windows để Taskbar hiển thị đúng Icon Kuro thay vì icon mặc định của Python
if sys.platform == "win32":
    import ctypes
    try:
        myappid = 'kuro.os.infrastructure.assistant.desktop.v1'
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception as e:
        print(f"[Desktop App] Không đặt được AppUserModelID: {e}")

import json
import threading
import time
import urllib.request

# Nạp an toàn pywebview, tự động cài đặt nếu môi trường thiếu thư viện
webview = None
try:
    import webview
except ImportError:
    try:
        import subprocess
        print("[Desktop App] Đang bổ sung gói pywebview cho ứng dụng Desktop...")
        py_exe = sys.executable
        no_win = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.run([py_exe, "-m", "pip", "install", "pywebview", "pywin32", "pythonnet"], check=False, creationflags=no_win)
        import webview
    except Exception as e:
        print(f"[Desktop App] Không nạp được pywebview: {e}")
        webview = None

_UI_THEME_FILE = ROOT / "state" / "ui_theme.txt"
_FLOATING_LAYOUT_FILE = ROOT / "state" / "floating_window.json"
_TITLEBAR_PALETTE = {
    "light": {
        "dark": False,
        "bg": "#dfe6f0",
        "caption": 0x00F0E6DF,  # #dfe6f0 (COLORREF 0x00BBGGRR)
        "text": 0x00361B0E,     # #0e1b36
        "border": 0x00E4D2C5,   # #c5d2e4
        "rgb": (223, 230, 240),
    },
    "dark": {
        "dark": True,
        "bg": "#1c1c1c",
        "caption": 0x001C1C1C,  # #1c1c1c (COLORREF 0x00BBGGRR), khớp nền xám đen của giao diện
        "text": 0x00ECECEC,     # #ececec
        "border": 0x002E2E2E,   # #2e2e2e
        "rgb": (28, 28, 28),
    },
}


def _normalize_ui_theme(theme: str | None) -> str:
    return "dark" if str(theme or "").strip().lower() == "dark" else "light"


def _load_saved_ui_theme() -> str:
    try:
        if _UI_THEME_FILE.is_file():
            return _normalize_ui_theme(_UI_THEME_FILE.read_text(encoding="utf-8", errors="ignore"))
    except Exception:
        pass
    return "light"


def _save_ui_theme(theme: str):
    try:
        _UI_THEME_FILE.parent.mkdir(parents=True, exist_ok=True)
        _UI_THEME_FILE.write_text(_normalize_ui_theme(theme), encoding="utf-8")
    except Exception:
        pass


def _get_native_form(window):
    if window is None:
        return None
    native = getattr(window, "native", None)
    if native is not None:
        return native
    try:
        from webview.platforms import winforms
        uid = getattr(window, "uid", None)
        if uid and uid in winforms.BrowserView.instances:
            return winforms.BrowserView.instances[uid]
    except Exception:
        pass
    return None


def _get_window_hwnd(window) -> int:
    native = _get_native_form(window)
    if native is not None:
        try:
            handle = getattr(native, "Handle", None)
            if handle is not None:
                hwnd = int(handle.ToInt64()) if hasattr(handle, "ToInt64") else int(handle.ToInt32())
                if hwnd:
                    return hwnd
        except Exception:
            pass
    if sys.platform != "win32":
        return 0
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        target_pid = os.getpid()
        found = [0]

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def _enum_cb(hwnd, _lparam):
            if not user32.IsWindowVisible(hwnd):
                return True
            pid = wintypes.DWORD(0)
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == target_pid and user32.GetParent(hwnd) == 0:
                found[0] = int(hwnd)
                return False
            return True

        user32.EnumWindows(_enum_cb, 0)
        return found[0]
    except Exception:
        return 0


def _apply_windows_titlebar_theme(window, theme: str = "light") -> bool:
    """Đồng bộ màu thanh tiêu đề cửa sổ Windows 10/11 (DWM) theo chế độ Sáng/Tối của Kuro OS."""
    if sys.platform != "win32":
        return False
    norm = _normalize_ui_theme(theme)
    pal = _TITLEBAR_PALETTE[norm]
    hwnd = _get_window_hwnd(window)
    if not hwnd:
        return False
    try:
        import ctypes
        from ctypes import wintypes
        dwmapi = ctypes.windll.dwmapi
        user32 = ctypes.windll.user32

        dwmapi.DwmSetWindowAttribute.argtypes = [
            wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD
        ]
        dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long
        user32.SetWindowPos.argtypes = [
            wintypes.HWND, wintypes.HWND,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT
        ]
        user32.SetWindowPos.restype = wintypes.BOOL

        # 1. Bật/tắt chế độ tối cho thanh tiêu đề & bộ nút -, □, × (Win 10 20H1+ & Win 11)
        dark_val = ctypes.c_int(1 if pal["dark"] else 0)
        res = dwmapi.DwmSetWindowAttribute(
            hwnd, 20, ctypes.byref(dark_val), ctypes.sizeof(dark_val)
        )
        if res != 0:
            dwmapi.DwmSetWindowAttribute(
                hwnd, 19, ctypes.byref(dark_val), ctypes.sizeof(dark_val)
            )

        # 2. Đặt chính xác màu nền, màu chữ và màu viền trên Windows 11 (build >= 22000)
        for attr, colorref in ((35, pal["caption"]), (36, pal["text"]), (34, pal["border"])):
            c_val = ctypes.c_uint32(colorref)
            dwmapi.DwmSetWindowAttribute(
                hwnd, attr, ctypes.byref(c_val), ctypes.sizeof(c_val)
            )

        # 3. Đồng bộ màu nền khung WinForms để không bị loang trắng khi kéo giãn cửa sổ
        native = _get_native_form(window)
        if native is not None:
            try:
                import System
                from System.Drawing import Color
                r, g, b = pal["rgb"]
                target_color = Color.FromArgb(r, g, b)

                def _set_bg():
                    try:
                        native.BackColor = target_color
                    except Exception:
                        pass

                if getattr(native, "InvokeRequired", False):
                    native.BeginInvoke(System.Action(_set_bg))
                else:
                    _set_bg()
            except Exception:
                pass

        # 4. Ép vẽ lại khung cửa sổ để thanh tiêu đề đổi màu tức thì
        SWP_NOSIZE = 0x0001
        SWP_NOMOVE = 0x0002
        SWP_NOZORDER = 0x0004
        SWP_NOACTIVATE = 0x0010
        SWP_FRAMECHANGED = 0x0020
        user32.SetWindowPos(
            hwnd, 0, 0, 0, 0, 0,
            SWP_NOSIZE | SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED
        )
        try:
            dwmapi.DwmFlush()
        except Exception:
            pass
        return True
    except Exception as e:
        print(f"[DesktopApi] Không cập nhật được màu thanh tiêu đề: {e}")
        return False


class FloatingWindowController:
    """
    Điều khiển chế độ Bóng chat nổi trên cùng 1 cửa sổ Kuro Desktop (Single Window Morph):
    - 2 trạng thái: full <-> mini (370x510 nổi trên CAD); Kuro pet là cửa sổ riêng (PetController)
    - Phím tắt toàn cục Windows: Alt + K (hoạt động ngay cả khi đang vẽ trong AutoCAD/Revit)
    - Tự làm mờ mượt khi rời chuột (Auto-Dim bằng Win32 WS_EX_LAYERED), rê chuột vào tự rõ 100%
    """

    GWL_EXSTYLE = -20
    WS_EX_LAYERED = 0x00080000
    LWA_ALPHA = 0x00000002

    HWND_TOPMOST = -1
    SWP_NOSIZE = 0x0001
    SWP_NOMOVE = 0x0002
    SWP_NOACTIVATE = 0x0010
    SWP_FRAMECHANGED = 0x0020

    WM_NCLBUTTONDOWN = 0x00A1
    WM_HOTKEY = 0x0312
    WM_QUIT = 0x0012

    HTCAPTION = 2
    HT_EDGE_MAP = {
        "left": 10,
        "right": 11,
        "top": 12,
        "top-left": 13,
        "top-right": 14,
        "bottom": 15,
        "bottom-left": 16,
        "bottom-right": 17,
    }

    MOD_ALT = 0x0001
    MOD_NOREPEAT = 0x4000
    VK_K = 0x4B
    HOTKEY_ID = 0x4B52  # 'KR'

    DWMWA_WINDOW_CORNER_PREFERENCE = 33
    DWMWCP_DEFAULT = 0
    DWMWCP_DONOTROUND = 1
    DWMWCP_ROUND = 2

    def __init__(self, initial_theme: str = "light"):
        self.window = None
        self.mode = "full"  # full | mini
        self.theme = _normalize_ui_theme(initial_theme)
        self.auto_dim = True
        self.dim_opacity = 0.72
        self.pet = _cai_dat_pet(None)   # vị trí, cỡ, ẩn/hiện của Kuro pet (PetController đọc/ghi)
        self._current_alpha = 255
        self._hwnd = 0
        self._stop_event = threading.Event()
        self._started = False
        self._hotkey_thread_id = 0
        self._last_toggle_ts = 0.0
        self._win32_ready = False
        self._user32 = None
        self._gdi32 = None
        self._dwmapi = None
        self._RECT = None
        self._POINT = None

        if sys.platform == "win32":
            self._init_win32()
        self._layout = self._load_state()

    def _init_win32(self):
        try:
            import ctypes
            from ctypes import wintypes

            class RECT(ctypes.Structure):
                _fields_ = [
                    ("left", ctypes.c_long),
                    ("top", ctypes.c_long),
                    ("right", ctypes.c_long),
                    ("bottom", ctypes.c_long),
                ]

            class POINT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

            self._RECT = RECT
            self._POINT = POINT
            u32 = ctypes.windll.user32
            g32 = ctypes.windll.gdi32
            dwm = ctypes.windll.dwmapi

            u32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
            u32.GetWindowLongW.restype = ctypes.c_long
            u32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
            u32.SetWindowLongW.restype = ctypes.c_long
            u32.SetLayeredWindowAttributes.argtypes = [
                wintypes.HWND, wintypes.COLORREF, wintypes.BYTE, wintypes.DWORD
            ]
            u32.SetLayeredWindowAttributes.restype = wintypes.BOOL
            u32.SetWindowPos.argtypes = [
                wintypes.HWND, wintypes.HWND,
                ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT,
            ]
            u32.SetWindowPos.restype = wintypes.BOOL
            u32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
            u32.GetWindowRect.restype = wintypes.BOOL
            u32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
            u32.GetCursorPos.restype = wintypes.BOOL
            u32.GetForegroundWindow.argtypes = []
            u32.GetForegroundWindow.restype = wintypes.HWND
            u32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
            u32.GetAncestor.restype = wintypes.HWND
            u32.ReleaseCapture.argtypes = []
            u32.ReleaseCapture.restype = wintypes.BOOL
            u32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
            u32.SendMessageW.restype = ctypes.c_ssize_t
            u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
            u32.PostMessageW.restype = wintypes.BOOL
            u32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HRGN, wintypes.BOOL]
            u32.SetWindowRgn.restype = ctypes.c_int
            u32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
            u32.RegisterHotKey.restype = wintypes.BOOL
            u32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
            u32.UnregisterHotKey.restype = wintypes.BOOL
            u32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
            u32.PostThreadMessageW.restype = wintypes.BOOL
            u32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
            u32.SystemParametersInfoW.restype = wintypes.BOOL

            g32.CreateEllipticRgn.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
            g32.CreateEllipticRgn.restype = wintypes.HRGN
            g32.CreateRectRgn.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
            g32.CreateRectRgn.restype = wintypes.HRGN
            g32.CombineRgn.argtypes = [wintypes.HRGN, wintypes.HRGN, wintypes.HRGN, ctypes.c_int]
            g32.CombineRgn.restype = ctypes.c_int
            g32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
            g32.DeleteObject.restype = wintypes.BOOL
            u32.GetDpiForWindow.argtypes = [wintypes.HWND]
            u32.GetDpiForWindow.restype = wintypes.UINT
            u32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
            u32.IsWindowVisible.argtypes = [wintypes.HWND]

            dwm.DwmSetWindowAttribute.argtypes = [
                wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD
            ]
            dwm.DwmSetWindowAttribute.restype = ctypes.c_long

            self._user32 = u32
            self._gdi32 = g32
            self._dwmapi = dwm
            self._win32_ready = True
        except Exception as e:
            print(f"[Floating] Không khởi tạo được Win32 API: {e}")

    def attach(self, window):
        self.window = window

    def set_theme(self, theme: str):
        self.theme = _normalize_ui_theme(theme)

    def _invoke_ui(self, fn, wait: bool = False):
        native = _get_native_form(self.window)
        if native is None:
            return
        try:
            import System
            action = System.Action(fn)
            if getattr(native, "InvokeRequired", False):
                if wait:
                    native.Invoke(action)
                else:
                    native.BeginInvoke(action)
            else:
                fn()
        except Exception as e:
            print(f"[Floating] Lỗi invoke UI: {e}")

    def _get_work_area(self) -> tuple[int, int]:
        if self._win32_ready and self._RECT is not None:
            try:
                import ctypes
                rc = self._RECT()
                if self._user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rc), 0):
                    w = int(rc.right - rc.left)
                    h = int(rc.bottom - rc.top)
                    if w > 300 and h > 300:
                        return w, h
            except Exception:
                pass
        return 1920, 1040

    def _default_layout(self) -> dict:
        sw, sh = self._get_work_area()
        mini_w, mini_h = 370, 510
        full_w = min(1340, max(960, sw - 80))
        full_h = min(880, max(620, sh - 60))
        return {
            "full": {
                "x": max(20, (sw - full_w) // 2),
                "y": max(20, (sh - full_h) // 2),
                "w": full_w,
                "h": full_h,
            },
            "mini": {
                "x": max(20, sw - mini_w - 24),
                "y": max(20, sh - mini_h - 24),
                "w": mini_w,
                "h": mini_h,
            },
        }

    def _load_state(self) -> dict:
        base = self._default_layout()
        try:
            if _FLOATING_LAYOUT_FILE.is_file():
                saved = json.loads(_FLOATING_LAYOUT_FILE.read_text(encoding="utf-8"))
                for k in ("full", "mini"):
                    if isinstance(saved.get(k), dict):
                        base[k].update(saved[k])
                if isinstance(saved.get("auto_dim"), bool):
                    self.auto_dim = saved["auto_dim"]
                if isinstance(saved.get("dim_opacity"), (int, float)):
                    self.dim_opacity = max(0.45, min(1.0, float(saved["dim_opacity"])))
                self.pet = _cai_dat_pet(saved.get("pet"))
        except Exception:
            pass
        return base

    def _save_state(self):
        try:
            _FLOATING_LAYOUT_FILE.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "full": self._layout["full"],
                "mini": self._layout["mini"],
                "auto_dim": self.auto_dim,
                "dim_opacity": self.dim_opacity,
                "pet": self.pet,
            }
            _FLOATING_LAYOUT_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _snapshot_current_bounds(self):
        native = _get_native_form(self.window)
        if native is None:
            return
        try:
            from System.Windows.Forms import FormWindowState
            if native.WindowState == FormWindowState.Normal:
                b = native.Bounds
                if b.Width >= 50 and b.Height >= 50:
                    self._layout[self.mode] = {
                        "x": int(b.X),
                        "y": int(b.Y),
                        "w": int(b.Width),
                        "h": int(b.Height),
                    }
                    self._save_state()
        except Exception:
            pass

    def _clamp_bounds(self, x: int, y: int, w: int, h: int) -> tuple[int, int, int, int]:
        try:
            from System.Windows.Forms import Screen
            from System.Drawing import Rectangle
            wa = Screen.FromRectangle(Rectangle(int(x), int(y), int(w), int(h))).WorkingArea
            w = max(56, min(int(w), int(wa.Width)))
            h = max(56, min(int(h), int(wa.Height)))
            x = max(int(wa.Left), min(int(x), int(wa.Right) - w))
            y = max(int(wa.Top), min(int(y), int(wa.Bottom) - h))
            return x, y, w, h
        except Exception:
            return int(x), int(y), int(w), int(h)

    def _ensure_layered(self, hwnd: int):
        if not self._win32_ready or not hwnd:
            return
        ex = self._user32.GetWindowLongW(hwnd, self.GWL_EXSTYLE)
        if not (ex & self.WS_EX_LAYERED):
            self._user32.SetWindowLongW(hwnd, self.GWL_EXSTYLE, ex | self.WS_EX_LAYERED)

    def _set_alpha(self, alpha: int):
        """Đặt độ mờ an toàn trên UI thread qua WinForms Form.Opacity (tránh xung đột cross-thread với WebView2)."""
        if not self._win32_ready or self.window is None:
            return
        alpha = max(60, min(255, int(alpha)))
        if alpha == self._current_alpha:
            return
        self._current_alpha = alpha
        op_val = round(alpha / 255.0, 3)

        def _apply_op():
            native = _get_native_form(self.window)
            if native is None:
                return
            try:
                native.Opacity = op_val
            except Exception:
                pass

        self._invoke_ui(_apply_op, wait=False)

    def _set_corner_preference(self, hwnd: int, pref: int):
        if not self._win32_ready or not hwnd:
            return
        try:
            import ctypes
            val = ctypes.c_int(pref)
            self._dwmapi.DwmSetWindowAttribute(
                hwnd, self.DWMWA_WINDOW_CORNER_PREFERENCE, ctypes.byref(val), ctypes.sizeof(val)
            )
        except Exception:
            pass

    def _apply_region(self, hwnd: int, circular: bool = False):
        """Bỏ vùng cắt của cửa sổ chính (bản cũ có chế độ bong bóng cắt tròn)."""
        if not self._win32_ready or not hwnd:
            return
        try:
            self._user32.SetWindowRgn(hwnd, 0, True)
        except Exception as e:
            print(f"[Floating] Lỗi áp vùng cửa sổ: {e}")

    def get_state(self) -> dict:
        return {
            "mode": self.mode,
            "auto_dim": self.auto_dim,
            "dim_opacity": self.dim_opacity,
        }

    def set_mode(self, new_mode: str, focus_input: bool = False, notify_js: bool = True) -> dict:
        if new_mode == "bubble":   # bản cũ còn gọi chế độ bong bóng: nay là chat nhỏ (pet thay bong bóng)
            new_mode = "mini"
        if not self._win32_ready or self.window is None or new_mode not in ("full", "mini"):
            return {"ok": False, "mode": self.mode}


        def _apply():
            native = _get_native_form(self.window)
            if native is None:
                return
            from System.Drawing import Point, Size
            from System.Windows.Forms import FormBorderStyle, FormWindowState

            self._snapshot_current_bounds()
            self.mode = new_mode

            if native.WindowState == FormWindowState.Minimized:
                native.WindowState = FormWindowState.Normal

            cfg = self._layout[new_mode]
            if new_mode == "full":
                x, y, w, h = self._clamp_bounds(cfg["x"], cfg["y"], max(960, cfg["w"]), max(620, cfg["h"]))
                native.SuspendLayout()
                native.TopMost = False
                native.FormBorderStyle = FormBorderStyle.Sizable
                native.MinimumSize = Size(960, 620)
                native.Location = Point(x, y)
                native.Size = Size(w, h)
                native.ResumeLayout(True)

                hwnd = _get_window_hwnd(self.window)
                self._hwnd = hwnd or self._hwnd
                self._apply_region(hwnd, circular=False)
                self._set_corner_preference(hwnd, self.DWMWCP_DEFAULT)
                _apply_windows_titlebar_theme(self.window, self.theme)
                self._current_alpha = 255
                try:
                    native.Opacity = 1.0
                except Exception:
                    pass
                native.Activate()

            elif new_mode == "mini":
                x, y, w, h = self._clamp_bounds(cfg["x"], cfg["y"], max(310, cfg["w"]), max(340, cfg["h"]))
                native.SuspendLayout()
                native.WindowState = FormWindowState.Normal
                native.MinimumSize = Size(310, 340)
                native.FormBorderStyle = getattr(FormBorderStyle, "None")
                native.Location = Point(x, y)
                native.Size = Size(w, h)
                native.TopMost = True
                native.ResumeLayout(True)

                hwnd = _get_window_hwnd(self.window)
                self._hwnd = hwnd or self._hwnd
                self._apply_region(hwnd, circular=False)
                self._set_corner_preference(hwnd, self.DWMWCP_ROUND)
                self._user32.SetWindowPos(
                    hwnd, self.HWND_TOPMOST, 0, 0, 0, 0,
                    self.SWP_NOMOVE | self.SWP_NOSIZE | self.SWP_FRAMECHANGED
                )
                self._current_alpha = 255
                try:
                    native.Opacity = 1.0
                except Exception:
                    pass
                if focus_input:
                    native.Activate()


        self._invoke_ui(_apply, wait=False)

        # Chỉ đẩy evaluate_js (trên thread nền, tuyệt đối không chạy trên UI thread) khi kích từ Hotkey Alt+K
        if notify_js:
            js_focus = "true" if (focus_input and new_mode == "mini") else "false"
            js_code = f"window.__applyKuroFloatingMode && window.__applyKuroFloatingMode({json.dumps(new_mode)}, {js_focus});"

            def _notify_js():
                time.sleep(0.03)
                try:
                    if self.window is not None:
                        self.window.evaluate_js(js_code)
                except Exception:
                    pass

            threading.Thread(target=_notify_js, daemon=True, name="kuro-floating-js-sync").start()
        return {"ok": True, "mode": new_mode}

    def cycle_hotkey_mode(self):
        """Alt + K: full <-> mini (tự focus vào ô chat khi bung mini)."""
        now = time.monotonic()
        if now - self._last_toggle_ts < 0.18:
            return
        self._last_toggle_ts = now
        if self.mode == "full":
            self.set_mode("mini", focus_input=True, notify_js=True)
        else:
            self.set_mode("full", focus_input=True, notify_js=True)

    def start_drag(self) -> bool:
        if not self._win32_ready or self.mode == "full":
            return False

        def _do():
            hwnd = _get_window_hwnd(self.window)
            if not hwnd:
                return
            self._user32.ReleaseCapture()
            self._user32.PostMessageW(hwnd, self.WM_NCLBUTTONDOWN, self.HTCAPTION, 0)

        self._invoke_ui(_do, wait=False)
        return True

    def start_resize(self, edge: str = "bottom-right") -> bool:
        if not self._win32_ready or self.mode != "mini":
            return False
        ht = self.HT_EDGE_MAP.get(edge, 17)

        def _do():
            hwnd = _get_window_hwnd(self.window)
            if not hwnd:
                return
            self._user32.ReleaseCapture()
            self._user32.PostMessageW(hwnd, self.WM_NCLBUTTONDOWN, ht, 0)

        self._invoke_ui(_do, wait=False)
        return True

    def set_auto_dim(self, enabled: bool, opacity: float | None = None) -> dict:
        self.auto_dim = bool(enabled)
        if opacity is not None:
            self.dim_opacity = max(0.45, min(1.0, float(opacity)))
        self._save_state()
        if not self.auto_dim or self.mode == "full":
            self._set_alpha(255)
        return self.get_state()

    def start_background(self):
        if not self._win32_ready or self._started:
            return
        self._started = True

        # Lấy sẵn HWND và gắn sự kiện ResizeEnd trên UI thread để lưu vị trí sau khi kéo/resize
        def _bind_native():
            self._hwnd = _get_window_hwnd(self.window)
            native = _get_native_form(self.window)
            if native is not None:
                try:
                    def _on_resize_end(_sender, _args):
                        self._snapshot_current_bounds()
                    native.ResizeEnd += _on_resize_end
                except Exception:
                    pass

        self._invoke_ui(_bind_native, wait=False)
        threading.Thread(target=self._hotkey_loop, daemon=True, name="kuro-floating-hotkey").start()
        threading.Thread(target=self._auto_dim_loop, daemon=True, name="kuro-floating-autodim").start()

    def stop_background(self):
        self._stop_event.set()
        if self._win32_ready and self._hotkey_thread_id:
            try:
                self._user32.PostThreadMessageW(self._hotkey_thread_id, self.WM_QUIT, 0, 0)
            except Exception:
                pass

    def _hotkey_loop(self):
        import ctypes
        from ctypes import wintypes
        self._hotkey_thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
        ok = self._user32.RegisterHotKey(None, self.HOTKEY_ID, self.MOD_ALT | self.MOD_NOREPEAT, self.VK_K)
        if not ok:
            print("[Floating] Không đăng ký được phím tắt toàn cục Alt+K (có thể bị phần mềm khác chiếm).")
            return
        msg = wintypes.MSG()
        try:
            while not self._stop_event.is_set():
                ret = self._user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if ret <= 0:
                    break
                if msg.message == self.WM_HOTKEY and msg.wParam == self.HOTKEY_ID:
                    self.cycle_hotkey_mode()
        finally:
            try:
                self._user32.UnregisterHotKey(None, self.HOTKEY_ID)
            except Exception:
                pass

    def _auto_dim_loop(self):
        import ctypes
        pt = self._POINT()
        rc = self._RECT()
        while not self._stop_event.is_set():
            time.sleep(0.05)
            if self.window is None:
                continue
            if self.mode == "full" or not self.auto_dim:
                if self._current_alpha != 255:
                    self._set_alpha(255)
                continue

            hwnd = self._hwnd
            if not hwnd:
                continue

            hovered = False
            if self._user32.GetCursorPos(ctypes.byref(pt)) and self._user32.GetWindowRect(hwnd, ctypes.byref(rc)):
                hovered = (rc.left <= pt.x <= rc.right) and (rc.top <= pt.y <= rc.bottom)

            fg = self._user32.GetForegroundWindow()
            focused = bool(fg) and ((fg == hwnd) or (self._user32.GetAncestor(fg, 2) == hwnd))

            if hovered or (focused and self.mode == "mini"):
                target = 255
            else:
                target = int(round(255 * self.dim_opacity))

            cur = self._current_alpha
            if cur != target:
                step = 24
                nxt = target if abs(target - cur) <= step else (cur + step if target > cur else cur - step)
                self._set_alpha(nxt)


class PetController:
    """Kuro pet (specs/004, 005): cửa sổ phân lớp Win32 riêng (UpdateLayeredWindow), chạy song song cửa sổ chính, luôn
    nổi, không lấy tiêu điểm, không có nút taskbar, trong suốt từng điểm ảnh (chỗ trong suốt cho chuột bấm xuyên qua).
    Khung hình do cửa sổ chính vẽ (dashboard/pet.js) rồi gửi sang (DesktopApi.pet_khung). Thả tệp lên pet, chụp vùng
    màn hình, hỏi thứ vừa copy, bong bóng báo (cửa sổ phân lớp thứ hai).
    Đo 2026-11-30: cửa sổ WebView2 làm pet KHÔNG trong suốt được (transparent=True, TransparencyKey, SetWindowRgn đều
    để lại khung tối vì WebView2 vẽ bằng DirectComposition), nên pet không dùng WebView2."""

    WS_POPUP = 0x80000000
    WS_EX = 0x80000 | 0x80 | 0x8 | 0x08000000   # LAYERED | TOOLWINDOW (không nút taskbar) | TOPMOST | NOACTIVATE
    WM_DESTROY, WM_TIMER, WM_LBUTTONDOWN, WM_RBUTTONDOWN, WM_RBUTTONUP, WM_MOUSEACTIVATE = 0x2, 0x113, 0x201, 0x204, 0x205, 0x21
    WM_DROPFILES = 0x233
    WM_KHUNG, WM_VE, WM_BONG = 0x8001, 0x8002, 0x8003   # WM_APP + n: luồng khác báo khung mới / vẽ lại / bong bóng
    SW_HIDE, SW_SHOWNOACTIVATE = 0, 4
    TRANG_THAI = ("ranh", "nghi", "lam", "viet", "tin_moi", "lo", "noi")   # do cửa sổ chính báo (noi: đang điều khiển CAD)
    DONG_TAC_JS = ("nhac", "cap_nhat", "an", "ket_noi", "yeu", "vay")      # động tác một lần cửa sổ chính được gọi
    MOT_LAN = ("vay", "nhay", "ngo", "yeu")                          # rảnh lâu thì chọn ngẫu nhiên một động tác
    NGU_SAU_S = 300

    def __init__(self, floating: "FloatingWindowController"):
        self.f = floating
        self.hwnd = self.hwnd_bb = 0
        self.trang_thai = "ranh"
        self.khung: dict = {}         # tên -> [(hbitmap, ms)]
        self.co = (0, 0)              # cỡ khung hình hiện tại (px thật)
        self._cho = self._cho_bb = None
        self._bb = None               # (hbitmap, w, h) bong bóng đang hiện
        self._i = 0
        self._phu = None              # động tác một lần đang chạy
        self._phu_luc = self._ranh_tu = time.time()
        self._keo = self._cho_chup = False
        self._luong = None
        self._mdc = None
        self._menu = None             # ContextMenuStrip dùng lại (luồng UI WinForms; không Dispose trong Closed)
        self._menu_timer = None       # Timer canh bấm ra ngoài / Esc khi menu đang mở
        self._menu_prev = [False, False]
        self._menu_mo = False         # cờ menu đang mở (đọc từ luồng kuro-pet)
        self._menu_dong_luc = 0.0     # time.monotonic() lúc menu vừa đóng (tránh bấm tắt thành mở lại)
        self._rdown_da_mo = False     # trạng thái menu lúc nhấn chuột phải xuống pet

    @property
    def cai(self) -> dict:
        return self.f.pet

    def san_sang(self) -> bool:
        return bool(self.hwnd and self.khung)

    # ---------- Win32
    def _api(self):
        import ctypes
        from ctypes import wintypes as w
        u, g, sh = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32"), ctypes.WinDLL("shell32")
        LRESULT = ctypes.c_ssize_t
        self.WNDPROC = ctypes.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
        u.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        u.DefWindowProcW.restype = LRESULT
        u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                      ctypes.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
        u.CreateWindowExW.restype = w.HWND
        u.UpdateLayeredWindow.argtypes = [w.HWND, w.HDC, ctypes.POINTER(w.POINT), ctypes.POINTER(w.SIZE), w.HDC,
                                          ctypes.POINTER(w.POINT), w.COLORREF, ctypes.c_void_p, w.DWORD]
        u.SetTimer.argtypes = [w.HWND, ctypes.c_size_t, w.UINT, ctypes.c_void_p]
        u.KillTimer.argtypes = [w.HWND, ctypes.c_size_t]
        u.DragDetect.argtypes = [w.HWND, w.POINT]
        u.SendMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        u.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        u.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
        u.IsWindowVisible.argtypes = [w.HWND]
        u.GetWindowRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]
        u.GetDpiForWindow.argtypes = [w.HWND]
        u.LoadCursorW.argtypes = [w.HINSTANCE, ctypes.c_void_p]
        u.LoadCursorW.restype = w.HANDLE
        g.CreateCompatibleDC.argtypes = [w.HDC]
        g.CreateCompatibleDC.restype = w.HDC
        g.SelectObject.argtypes = [w.HDC, w.HGDIOBJ]
        g.SelectObject.restype = w.HGDIOBJ
        g.DeleteObject.argtypes = [w.HGDIOBJ]
        g.CreateDIBSection.argtypes = [w.HDC, ctypes.c_void_p, w.UINT, ctypes.POINTER(ctypes.c_void_p), w.HANDLE, w.DWORD]
        g.CreateDIBSection.restype = w.HBITMAP
        sh.DragAcceptFiles.argtypes = [w.HWND, w.BOOL]
        sh.DragQueryFileW.argtypes = [w.HANDLE, w.UINT, w.LPWSTR, w.UINT]
        sh.DragQueryFileW.restype = w.UINT
        sh.DragFinish.argtypes = [w.HANDLE]
        self._u, self._g, self._sh, self._w, self._c = u, g, sh, w, ctypes

    def tao(self):
        """Gọi khi trang chính tải xong (spec 004 SC-001: không làm chậm lúc mở app)."""
        if self._luong is None and self.f._win32_ready:
            self._luong = threading.Thread(target=self._chay, daemon=True, name="kuro-pet")
            self._luong.start()

    def _chay(self):
        try:
            self._api()
            w, c = self._w, self._c

            class WNDCLASSEXW(c.Structure):
                _fields_ = [("cbSize", w.UINT), ("style", w.UINT), ("lpfnWndProc", self.WNDPROC), ("cbClsExtra", c.c_int),
                            ("cbWndExtra", c.c_int), ("hInstance", w.HINSTANCE), ("hIcon", w.HICON), ("hCursor", w.HANDLE),
                            ("hbrBackground", w.HBRUSH), ("lpszMenuName", w.LPCWSTR), ("lpszClassName", w.LPCWSTR),
                            ("hIconSm", w.HICON)]
            self._proc = self.WNDPROC(self._wndproc)   # giữ tham chiếu, không thì Python dọn mất -> crash
            wc = WNDCLASSEXW(cbSize=c.sizeof(WNDCLASSEXW), lpfnWndProc=self._proc, lpszClassName="KuroPet",
                             hCursor=self._u.LoadCursorW(None, 32649))   # IDC_HAND
            self._u.RegisterClassExW(c.byref(wc))
            tao = lambda ten: self._u.CreateWindowExW(self.WS_EX, "KuroPet", ten, self.WS_POPUP, 0, 0, 1, 1,
                                                      None, None, None, None)
            self.hwnd, self.hwnd_bb = tao("Kuro pet"), tao("Kuro pet - bong bóng")
            self._sh.DragAcceptFiles(self.hwnd, True)
            self._mdc = self._g.CreateCompatibleDC(None)
            threading.Thread(target=self._xin_khung, daemon=True).start()
            msg = w.MSG()
            while self._u.GetMessageW(c.byref(msg), None, 0, 0) > 0:
                self._u.TranslateMessage(c.byref(msg))
                self._u.DispatchMessageW(c.byref(msg))
        except Exception as e:
            self.hwnd = 0
            print(f"[Pet] Không tạo được Kuro pet: {e}")

    def _co_px(self) -> tuple[int, int]:
        k = (self._u.GetDpiForWindow(self.hwnd) or 96) / 96
        c = PET_CO[self.cai["co"] - 1]
        return round(PET_W * c * k), round(PET_H * c * k)

    def _js(self, js: str, cho: float = 0):
        """Chạy JS ở cửa sổ chính (luồng riêng: evaluate_js chặn tới khi có kết quả)."""
        def _chay():
            if cho:
                time.sleep(cho)
            try:
                return self.f.window.evaluate_js(js)
            except Exception:
                return None
        threading.Thread(target=_chay, daemon=True).start()

    def _xin_khung(self):
        """Nhờ cửa sổ chính vẽ khung hình đúng cỡ (dashboard/pet.js). Thử lại vài lần nếu trang chưa sẵn sàng."""
        w, h = self._co_px()
        js = (f"(typeof window.__petVeKhung === 'function' && !!(window.pywebview && window.pywebview.api && "
              f"window.pywebview.api.pet_khung)) ? (window.__petVeKhung({w}, {h}), true) : false")
        for _ in range(20):
            try:
                if self.f.window is not None and self.f.window.evaluate_js(js):
                    return
            except Exception:
                pass
            time.sleep(0.5)
        print("[Pet] Cửa sổ chính không vẽ được khung hình pet")

    def _bitmap(self, png_b64: str, w: int, h: int):
        """PNG base64 -> bitmap BGRA nhân trước alpha (định dạng UpdateLayeredWindow cần)."""
        import base64, io
        from PIL import Image
        im = Image.open(io.BytesIO(base64.b64decode(png_b64))).convert("RGBa")
        if im.size != (w, h):
            im = im.resize((w, h))
        du_lieu = im.tobytes("raw", "BGRa")
        bmi = (self._c.c_int32 * 11)(40, w, -h, 1 | (32 << 16), 0, 0, 0, 0, 0, 0, 0)   # BITMAPINFOHEADER, từ trên xuống
        bits = self._c.c_void_p()
        hb = self._g.CreateDIBSection(None, self._c.byref(bmi), 0, self._c.byref(bits), None, 0)
        self._c.memmove(bits, du_lieu, len(du_lieu))
        return hb

    def nhan_khung(self, w: int, h: int, ra: dict):
        moi = {ten: [(self._bitmap(k["png"], w, h), max(60, int(k.get("ms") or 300))) for k in ds]
               for ten, ds in ra.items() if ds}
        if "ranh" not in moi:
            return False
        self._cho = ((w, h), moi)
        self._u.PostMessageW(self.hwnd, self.WM_KHUNG, 0, 0)
        return True

    def nhan_bong_bong(self, png: str, w: int, h: int, ms: int):
        if not self.san_sang() or not self.cai["hien"]:
            return False
        self._cho_bb = (self._bitmap(png, w, h), w, h, max(2000, int(ms or 8000)))
        self._u.PostMessageW(self.hwnd, self.WM_BONG, 0, 0)
        return True

    def _wndproc(self, hwnd, msg, wp, lp):
        try:
            if msg == self.WM_TIMER:
                if wp == 1:
                    self._buoc()
                elif wp == 3:
                    self._an_bong_bong()
                return 0
            if msg == self.WM_KHUNG:
                self._nhan_cho()
                return 0
            if msg == self.WM_VE:
                self._i = 0
                self._ve()
                return 0
            if msg == self.WM_BONG:
                self._hien_bong_bong()
                return 0
            if msg == self.WM_MOUSEACTIVATE:
                return 3   # MA_NOACTIVATE: bấm vào pet không lấy tiêu điểm của AutoCAD/Kuro
            if msg == self.WM_LBUTTONDOWN:
                if hwnd == self.hwnd_bb:
                    self._dong_menu()
                    self._an_bong_bong()
                    self.mo_kuro("mini")
                    self._js("window.__petBamBongBong && window.__petBamBongBong()", cho=0.5)
                    return 0
                da_mo = self._menu_dang_hoac_vua_dong()
                pt = self._w.POINT()
                self._u.GetCursorPos(self._c.byref(pt))
                if self._u.DragDetect(hwnd, pt):
                    self._dong_menu()
                    self._keo_di()
                elif da_mo:
                    self._dong_menu()
                else:
                    self.menu()
                return 0
            if msg == self.WM_RBUTTONDOWN and hwnd == self.hwnd:
                self._rdown_da_mo = self._menu_dang_hoac_vua_dong()
                return 0
            if msg == self.WM_RBUTTONUP and hwnd == self.hwnd:
                da_mo = self._rdown_da_mo or self._menu_dang_hoac_vua_dong()
                self._rdown_da_mo = False
                if da_mo:
                    self._dong_menu()
                else:
                    self.menu()
                return 0
            if msg == self.WM_DROPFILES:
                self._nhan_tep(wp)
                return 0
            if msg == self.WM_DESTROY and hwnd == self.hwnd:
                self._u.PostQuitMessage(0)
                return 0
        except Exception as e:
            print(f"[Pet] Lỗi xử lý thông điệp {msg}: {e}")
        return self._u.DefWindowProcW(hwnd, msg, wp, lp)

    # ---------- vẽ
    def _dang_hien(self) -> str:
        """Khung đang hiện: bị kéo > động tác một lần > chờ chụp > ngủ (rảnh lâu) > trạng thái Kuro báo."""
        if self._keo:
            return "keo"
        if self._phu:
            return self._phu
        if self._cho_chup:
            return "nghe"
        if self.trang_thai == "ranh" and time.time() - self._ranh_tu > self.NGU_SAU_S and "ngu" in self.khung:
            return "ngu"
        return self.trang_thai

    def _buoc(self):
        import random
        ten = self._dang_hien()
        n = len(self.khung.get(ten) or self.khung["ranh"])
        self._i += 1
        if self._phu and self._i >= n:   # hết động tác một lần
            self._phu, self._i = None, 0
        elif (ten == "ranh" and self._i % n == 0 and time.time() - self._phu_luc > 25 and random.random() < 0.35):
            co = [t for t in self.MOT_LAN if t in self.khung]
            if co:
                self._phu, self._phu_luc, self._i = random.choice(co), time.time(), 0
        self._ve()

    def _ve(self):
        ds = self.khung.get(self._dang_hien()) or self.khung.get("ranh")
        if not ds:
            return
        hb, ms = ds[self._i % len(ds)]
        self._day_len(self.hwnd, hb, self.co, (self.cai["x"], self.cai["y"]))
        self._u.SetTimer(self.hwnd, 1, ms, None)

    def _day_len(self, hwnd, hb, co, vi_tri):
        w, c = self._w, self._c
        self._g.SelectObject(self._mdc, hb)
        blend = (c.c_ubyte * 4)(0, 0, 255, 1)   # AC_SRC_OVER, 0, alpha 255, AC_SRC_ALPHA
        self._u.UpdateLayeredWindow(hwnd, None, c.byref(w.POINT(*vi_tri)), c.byref(w.SIZE(*co)),
                                    self._mdc, c.byref(w.POINT(0, 0)), 0, c.byref(blend), 2)   # ULW_ALPHA

    def _nhan_cho(self):
        """Luồng cửa sổ: thay bộ khung hình, đặt chỗ (lần đầu hoặc đổi cỡ giữ chân pet), hiện pet."""
        if not self._cho:
            return
        (w, h), moi = self._cho
        self._cho = None
        cu, (w0, h0) = self.khung, self.co
        self.khung, self.co = moi, (w, h)
        for ds in cu.values():
            for hb, _ in ds:
                self._g.DeleteObject(hb)
        if w0 and self.cai["x"] is not None:
            x, y = self.cai["x"] + (w0 - w) // 2, self.cai["y"] + h0 - h
        elif self.cai["x"] is not None:
            x, y = self.cai["x"], self.cai["y"]
        else:
            sw, sh = self.f._get_work_area()
            x, y = sw - w - 24, sh - h - 6   # mặc định: góc phải dưới, đứng trên taskbar
        gm = self._u.GetSystemMetrics
        self.cai["x"], self.cai["y"] = _kep_vao_man_hinh(x, y, w, h, gm(76), gm(77), gm(78), gm(79))
        self._i = 0
        self._ve()
        if self.cai["hien"]:
            self._u.ShowWindow(self.hwnd, self.SW_SHOWNOACTIVATE)

    def _hien_bong_bong(self):
        if not self._cho_bb:
            return
        hb, w, h, ms = self._cho_bb
        self._cho_bb = None
        self._an_bong_bong()
        self._bb = (hb, w, h)
        pw, ph = self.co
        gm = self._u.GetSystemMetrics   # bong bóng trên-trái đầu pet, đuôi chỉ xuống pet
        x, y = _kep_vao_man_hinh(self.cai["x"] + int(pw * 0.62) - w, self.cai["y"] + int(ph * 0.06) - h, w, h,
                                 gm(76), gm(77), gm(78), gm(79))
        self._day_len(self.hwnd_bb, hb, (w, h), (x, y))
        self._u.ShowWindow(self.hwnd_bb, self.SW_SHOWNOACTIVATE)
        self._u.SetTimer(self.hwnd, 3, ms, None)

    def _an_bong_bong(self):
        self._u.KillTimer(self.hwnd, 3)
        self._u.ShowWindow(self.hwnd_bb, self.SW_HIDE)
        if self._bb:
            self._g.DeleteObject(self._bb[0])
            self._bb = None

    # ---------- thao tác trên pet
    def _keo_di(self):
        """Kéo pet (vòng kéo của Windows, chặn tới khi thả chuột) rồi lưu vị trí. Pet giật mình khi bị kéo."""
        self._keo, self._ranh_tu = True, time.time()
        self._an_bong_bong()
        self._i = 0
        self._ve()
        try:
            self._u.ReleaseCapture()
            self._u.SendMessageW(self.hwnd, 0x00A1, 2, 0)   # WM_NCLBUTTONDOWN, HTCAPTION
            rc = self._w.RECT()
            self._u.GetWindowRect(self.hwnd, self._c.byref(rc))
            self.cai["x"], self.cai["y"] = rc.left, rc.top
            self.f._save_state()
        finally:
            self._keo = False
            self._ve()

    def _nhan_tep(self, hdrop):
        """Thả tệp lên pet: pet 'ăn' tệp, mở chat nhỏ, đường dẫn vào ô chat như khi dán tệp copy từ Explorer."""
        try:
            n = self._sh.DragQueryFileW(hdrop, 0xFFFFFFFF, None, 0)
            tep = []
            for i in range(n):
                buf = self._c.create_unicode_buffer(self._sh.DragQueryFileW(hdrop, i, None, 0) + 1)
                self._sh.DragQueryFileW(hdrop, i, buf, len(buf))
                tep.append(buf.value)
        finally:
            self._sh.DragFinish(hdrop)
        if tep:
            self._mot_lan("an")
            self.gan_cho_kuro("tep", tep)

    def dong_tac(self, ten: str) -> bool:
        """Cửa sổ chính gọi một động tác một lần (nhắc việc, có bản mới, tệp mới...)."""
        if ten not in self.DONG_TAC_JS or ten not in self.khung:
            return False
        self._phu, self._phu_luc, self._i, self._ranh_tu = ten, time.time(), 0, time.time()
        self._u.PostMessageW(self.hwnd, self.WM_VE, 1, 0)
        return True

    def _mot_lan(self, ten: str):
        if ten in self.khung:
            self._phu, self._phu_luc, self._i, self._ranh_tu = ten, time.time(), 0, time.time()
            self._ve()

    def gan_cho_kuro(self, loai: str, du_lieu):
        """Mở chat nhỏ rồi gắn tệp (đường dẫn), ảnh (PNG base64) hoặc đoạn chữ vào ô chat; người dùng tự gõ và gửi."""
        ham = {"tep": "__petGanTep", "anh": "__petGanAnh", "chu": "__petHoiDoan"}[loai]
        self.mo_kuro("mini")
        self._js(f"window.{ham} && window.{ham}({json.dumps(du_lieu)})", cho=0.45)

    def chup_man_hinh(self):
        """Công cụ khoanh vùng của Windows (ms-screenclip:) rồi chờ ảnh vào clipboard; máy không có thì chụp cả màn hình."""
        import ctypes
        from PIL import ImageGrab
        u = ctypes.windll.user32
        self._cho_chup = True
        self._u.PostMessageW(self.hwnd, self.WM_VE, 0, 0)
        try:
            truoc = u.GetClipboardSequenceNumber()
            anh = None
            try:
                os.startfile("ms-screenclip:")
                het = time.time() + 60
                while time.time() < het and anh is None:
                    time.sleep(0.3)
                    if u.GetClipboardSequenceNumber() != truoc:
                        time.sleep(0.2)
                        g = ImageGrab.grabclipboard()
                        anh = g if hasattr(g, "save") else None
            except OSError:
                anh = ImageGrab.grab(all_screens=True)
            if anh is not None:
                self.gan_cho_kuro("anh", _png_b64(anh))
        finally:
            self._cho_chup = False
            self._u.PostMessageW(self.hwnd, self.WM_VE, 0, 0)

    def hoi_thu_vua_copy(self):
        """Tệp copy trong Explorer -> đường dẫn; ảnh -> gắn ảnh; chữ -> trích dẫn vào ô chat."""
        from PIL import ImageGrab
        g = ImageGrab.grabclipboard()
        if isinstance(g, list) and g:
            self.gan_cho_kuro("tep", [str(p) for p in g])
        elif hasattr(g, "save"):
            self.gan_cho_kuro("anh", _png_b64(g))
        else:
            chu = _doc_clipboard_chu()
            if chu.strip():
                self.gan_cho_kuro("chu", chu[:6000])
            else:
                self._js(f"window.__petBongBong && window.__petBongBong({json.dumps('Clipboard đang trống: copy chữ, ảnh hoặc tệp rồi bấm lại.')}, 'canh', 5000)")

    def lenh_nhanh(self, mau: str):
        """Câu hỏi mẫu điền sẵn vào chat nhỏ; người dùng sửa rồi tự gửi."""
        self.mo_kuro("mini")
        self._js(f"window.__petDien && window.__petDien({json.dumps(_dien_mau(mau, _doc_clipboard_chu()))})", cho=0.45)

    def sua_lenh_nhanh(self):
        _doc_lenh_nhanh()   # chưa có tệp thì tạo từ mẫu
        try:
            os.startfile(str(LENH_NHANH_TEP))
        except OSError as e:
            print(f"[Pet] Không mở được {LENH_NHANH_TEP}: {e}")

    def noi_cau_hoi(self):
        """Chat nhỏ + bật nhập giọng nói của Windows (Win+H) vào ô chat."""
        import ctypes
        self.mo_kuro("mini")
        time.sleep(0.8)
        kb = ctypes.windll.user32.keybd_event
        kb(0x5B, 0, 0, 0); kb(0x48, 0, 0, 0); kb(0x48, 0, 2, 0); kb(0x5B, 0, 2, 0)   # Win + H

    def kiem_tra_ket_noi(self):
        """AutoCAD (cả Civil 3D), Revit, Tekla, Navisworks đang mở chưa: Kuro chỉ điều khiển được app đang mở."""
        import psutil
        ten = {p.info["name"].lower() for p in psutil.process_iter(["name"]) if p.info["name"]}
        app = [("AutoCAD / Civil 3D", "acad.exe"), ("Revit", "revit.exe"), ("Tekla", "teklastructures.exe"),
               ("Navisworks", "roamer.exe")]
        mo = [nhan for nhan, exe in app if exe in ten]
        chua = [nhan for nhan, exe in app if exe not in ten]
        self.dong_tac("ket_noi")
        chu = (f"🔌 Đang mở: {', '.join(mo)}. Kuro điều khiển được." if mo else "🔌 Chưa mở AutoCAD/Revit/Tekla/Navisworks.") + (
            f" Chưa mở: {', '.join(chua)}." if mo and chua else "")
        self._js(f"window.__petBongBong && window.__petBongBong({json.dumps(chu)}, 'xong', 8000)")

    # ---------- điều khiển từ cửa sổ chính / menu
    def gui_trang_thai(self, t: str):
        if t in self.TRANG_THAI and t != self.trang_thai:
            self.trang_thai, self._ranh_tu = t, time.time()
            if self.hwnd:
                self._u.PostMessageW(self.hwnd, self.WM_VE, 0, 0)

    def hien(self, bat: bool) -> bool:
        self.cai["hien"] = bool(bat)
        self.f._save_state()
        if self.san_sang():
            self._u.ShowWindow(self.hwnd, self.SW_SHOWNOACTIVATE if bat else self.SW_HIDE)
            if not bat:
                self._dong_menu()
                self._u.ShowWindow(self.hwnd_bb, self.SW_HIDE)
        return self.cai["hien"]

    def doi_co(self, buoc: int):
        co = max(1, min(len(PET_CO), self.cai["co"] + buoc))
        if co != self.cai["co"]:
            self.cai["co"] = co
            self.f._save_state()
            threading.Thread(target=self._xin_khung, daemon=True).start()

    def mo_lich_su_thong_bao(self):
        """Mở cửa sổ Kuro và bật bảng Trung tâm & Lịch sử thông báo của Pet."""
        self.mo_kuro("full")
        self._js("window.__moLichSuThongBao && window.__moLichSuThongBao()", cho=0.35)

    def mo_kuro(self, mode: str):
        """Mở cửa sổ chính (đầy đủ hoặc chat nhỏ), đưa lên trước, đặt con trỏ vào ô chat, tắt báo tin mới."""
        def _len_truoc():
            native = _get_native_form(self.f.window)
            if native is not None:
                from System.Windows.Forms import FormWindowState
                if native.WindowState == FormWindowState.Minimized:
                    native.WindowState = FormWindowState.Normal
                native.Activate()
        self._ranh_tu = time.time()
        self.f.set_mode(mode, focus_input=True, notify_js=True)
        self.f._invoke_ui(_len_truoc)
        self._js("window.__petMoKuro && window.__petMoKuro()", cho=0.15)

    def _menu_dang_hoac_vua_dong(self, nguong_s: float = 0.15) -> bool:
        return bool(self._menu_mo or (time.monotonic() - self._menu_dong_luc < nguong_s))

    def _dong_menu(self):
        if not self._menu_mo:
            return
        self._menu_mo = False
        self._menu_dong_luc = time.monotonic()

        def _close():
            m = self._menu
            if m is not None and not m.IsDisposed and m.Visible:
                m.Close()
        self.f._invoke_ui(_close)

    def menu(self):
        """Bảng tuỳ chọn khi bấm vào pet: menu Windows ở con trỏ chuột."""
        self._ranh_tu = time.time()

        def _show():
            try:
                import ctypes
                from ctypes import wintypes
                from System.Windows.Forms import ContextMenuStrip, Cursor, Timer, ToolStripMenuItem, ToolStripSeparator
                from System.Drawing import Font, FontStyle

                u32 = ctypes.WinDLL("user32")
                u32.SetForegroundWindow.argtypes = [wintypes.HWND]
                u32.SetForegroundWindow.restype = wintypes.BOOL
                u32.GetAsyncKeyState.argtypes = [ctypes.c_int]
                u32.GetAsyncKeyState.restype = ctypes.c_short

                def _btn_down():
                    return any((u32.GetAsyncKeyState(vk) & 0x8000) != 0 for vk in (1, 2, 4))

                def _esc_down():
                    return (u32.GetAsyncKeyState(0x1B) & 0x8000) != 0

                def _on_tick(s, e):
                    try:
                        m_cur = self._menu
                        if m_cur is None or m_cur.IsDisposed or not m_cur.Visible:
                            self._menu_mo = False
                            if self._menu_timer is not None:
                                self._menu_timer.Stop()
                            return
                        esc = _esc_down()
                        if esc and not self._menu_prev[1]:
                            m_cur.Close()
                            return
                        btn = _btn_down()
                        if btn and not self._menu_prev[0] and not _diem_trong_menu(m_cur, Cursor.Position):
                            m_cur.Close()
                            return
                        self._menu_prev[0], self._menu_prev[1] = btn, esc
                    except Exception:
                        pass

                def _on_closed(s, e):
                    if self._menu_timer is not None:
                        try:
                            self._menu_timer.Stop()
                        except Exception:
                            pass
                    self._menu_mo = False
                    self._menu_dong_luc = time.monotonic()

                if self._menu is None or self._menu.IsDisposed:
                    m = ContextMenuStrip()
                    m.ShowImageMargin = False
                    m.AutoClose = True
                    if self._menu_timer is None:
                        t = Timer()
                        t.Interval = 25
                        t.Tick += _on_tick
                        self._menu_timer = t
                    m.Closed += _on_closed
                    self._menu = m
                m = self._menu

                if m.Visible:
                    m.Close()
                m.Items.Clear()

                def them(chu, fn, bat=True, dam=False):
                    it = m.Items.Add(chu)
                    it.Enabled = bat
                    if dam:
                        it.Font = Font(it.Font, FontStyle.Bold)
                    it.Click += lambda s, e: threading.Thread(target=fn, daemon=True).start()

                co = self.cai["co"]
                them("🖥  Mở Kuro", lambda: self.mo_kuro("full"), dam=True)
                them("💬  Mở chat nhỏ", lambda: self.mo_kuro("mini"))
                them("🔔  Lịch sử thông báo", self.mo_lich_su_thong_bao)
                them("🎤  Nói câu hỏi (giọng nói Windows)", self.noi_cau_hoi)
                m.Items.Add(ToolStripSeparator())
                nhanh = ToolStripMenuItem("⚡  Lệnh nhanh")
                for ten, mau in _doc_lenh_nhanh():
                    con = nhanh.DropDownItems.Add(ten)
                    con.Click += (lambda mau: lambda s, e: threading.Thread(target=self.lenh_nhanh, args=(mau,),
                                                                             daemon=True).start())(mau)
                nhanh.DropDownItems.Add(ToolStripSeparator())
                sua = nhanh.DropDownItems.Add("✏️  Sửa danh sách lệnh nhanh (Notepad)")
                sua.Click += lambda s, e: threading.Thread(target=self.sua_lenh_nhanh, daemon=True).start()
                m.Items.Add(nhanh)
                them("📷  Chụp màn hình hỏi Kuro", self.chup_man_hinh)
                them("📋  Hỏi về thứ vừa copy (chữ, ảnh, tệp)", self.hoi_thu_vua_copy)
                them("🔌  Kiểm tra AutoCAD / Revit", self.kiem_tra_ket_noi)
                m.Items.Add(ToolStripSeparator())
                them("➕  Phóng to", lambda: self.doi_co(1), co < len(PET_CO))
                them("➖  Thu nhỏ", lambda: self.doi_co(-1), co > 1)
                them("🙈  Ẩn Kuro pet (bật lại bằng nút Pet trên thanh trên cùng)", lambda: self.hien(False))

                self._menu_mo = True
                m.Show(Cursor.Position)
                try:
                    u32.SetForegroundWindow(int(m.Handle.ToInt64()))
                except Exception:
                    pass
                self._menu_prev = [_btn_down(), _esc_down()]
                self._menu_timer.Start()
            except Exception as e:
                print(f"[Pet] Lỗi menu: {e}")
        self.f._invoke_ui(_show)


def _diem_trong_menu(menu, pt) -> bool:
    """Kiểm tra điểm chuột (Cursor.Position) có nằm trong menu chính hoặc menu con đang mở không."""
    if menu is None or menu.IsDisposed or not menu.Visible:
        return False
    if menu.Bounds.Contains(pt):
        return True
    for it in menu.Items:
        if getattr(it, "HasDropDownItems", False) and _diem_trong_menu(getattr(it, "DropDown", None), pt):
            return True
    return False


def _png_b64(anh) -> str:
    import base64, io
    b = io.BytesIO()
    anh.save(b, format="PNG")
    return base64.b64encode(b.getvalue()).decode()


def _doc_clipboard_chu() -> str:
    """Chữ Unicode trong clipboard (CF_UNICODETEXT); không có thì chuỗi rỗng."""
    import ctypes
    from ctypes import wintypes as w
    u, k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
    u.GetClipboardData.restype = w.HANDLE
    k.GlobalLock.argtypes = [w.HGLOBAL]
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalUnlock.argtypes = [w.HGLOBAL]
    if not u.OpenClipboard(None):
        return ""
    try:
        h = u.GetClipboardData(13)
        p = k.GlobalLock(h) if h else None
        if not p:
            return ""
        try:
            return ctypes.wstring_at(p)
        finally:
            k.GlobalUnlock(h)
    finally:
        u.CloseClipboard()


class DesktopApi:
    """Cầu nối API giữa JavaScript giao diện và hệ điều hành Windows."""
    def __init__(self, floating: FloatingWindowController | None = None):
        self._window = None
        self._floating = floating
        self._pet: PetController | None = None

    def set_window(self, window):
        self._window = window
        if self._floating is not None:
            self._floating.attach(window)

    def is_desktop_app(self) -> bool:
        """Xác nhận đây là ứng dụng Native Desktop."""
        return True

    def set_titlebar_theme(self, theme: str = "light") -> bool:
        """Đồng bộ màu thanh tiêu đề Windows native theo giao diện Sáng/Tối."""
        norm = _normalize_ui_theme(theme)
        _save_ui_theme(norm)
        if self._floating is not None:
            self._floating.set_theme(norm)
        return _apply_windows_titlebar_theme(self._window, norm)

    def set_floating_mode(self, mode: str = "full", focus_input: bool = False) -> dict:
        """Chuyển chế độ hiển thị: full | mini."""
        if self._floating is None:
            return {"ok": False, "mode": "full"}
        return self._floating.set_mode(mode, focus_input=bool(focus_input), notify_js=False)

    def get_floating_state(self) -> dict:
        """Lấy trạng thái bóng chat hiện tại (mode, auto_dim, dim_opacity)."""
        if self._floating is None:
            return {"mode": "full", "auto_dim": True, "dim_opacity": 0.72}
        return self._floating.get_state()

    def pet_trang_thai(self, t: str = "ranh") -> bool:
        """Cửa sổ chính báo Kuro đang làm gì: ranh | nghi | lam | viet | tin_moi."""
        if self._pet is not None:
            self._pet.gui_trang_thai(t)
        return self._pet is not None

    def pet_khung(self, w: int, h: int, ra: dict) -> bool:
        """dashboard/pet.js gửi khung hình pet đã vẽ (PNG base64 theo trạng thái)."""
        return bool(self._pet is not None and self._pet.nhan_khung(int(w), int(h), ra))

    def pet_dong_tac(self, ten: str) -> bool:
        """Động tác một lần của pet do giao diện gọi: nhac, cap_nhat, an, ket_noi, yeu, vay."""
        return bool(self._pet is not None and self._pet.san_sang() and self._pet.dong_tac(str(ten)))

    def pet_bong_bong(self, png: str, w: int, h: int, ms: int = 8000) -> bool:
        """dashboard/pet.js gửi bong bóng chữ đã vẽ (PNG base64) để hiện cạnh pet."""
        return bool(self._pet is not None and self._pet.nhan_bong_bong(png, int(w), int(h), int(ms)))

    def pet_hien(self, bat: bool | None = None) -> bool | None:
        """Ẩn/hiện Kuro pet (nút trên thanh trên cùng); bat=None chỉ hỏi trạng thái. None = máy không có pet."""
        if self._pet is None or not self._pet.san_sang():
            return None
        return self._pet.cai["hien"] if bat is None else self._pet.hien(bool(bat))

    def start_window_drag(self) -> bool:
        """Kéo di chuyển cửa sổ frameless ở chế độ Mini hoặc Bong bóng."""
        return bool(self._floating and self._floating.start_drag())

    def start_window_resize(self, edge: str = "bottom-right") -> bool:
        """Đổi kích thước cửa sổ ở chế độ Mini."""
        return bool(self._floating and self._floating.start_resize(edge))

    def set_floating_auto_dim(self, enabled: bool = True, opacity: float | None = None) -> dict:
        """Bật/tắt và chỉnh mức tự làm mờ khi rời chuột."""
        if self._floating is None:
            return {"mode": "full", "auto_dim": True, "dim_opacity": 0.72}
        return self._floating.set_auto_dim(enabled, opacity)

    def choose_folder(self, initial_dir: str = "") -> str:
        """
        Mở trực tiếp hộp thoại chọn thư mục NATIVE của Windows bằng Edge WebView2.
        Không qua Browser Sandbox, không lo deadlock, mượt 100%.
        """
        if not self._window:
            return ""
        try:
            start_dir = initial_dir if initial_dir and os.path.isdir(initial_dir) else ""
            res = self._window.create_file_dialog(
                dialog_type=webview.FOLDER_DIALOG,
                directory=start_dir
            )
            if res and len(res) > 0:
                selected = str(res[0])
                if os.path.isdir(selected):
                    return selected
        except Exception as e:
            print(f"[DesktopApi] Lỗi chọn thư mục: {e}")
        return ""

    def open_in_explorer(self, folder_path: str = ""):
        """Mở thư mục trong Windows Explorer desktop."""
        try:
            p = folder_path if folder_path and os.path.isdir(folder_path) else str(ROOT)
            os.startfile(p)
            return True
        except Exception as e:
            print(f"[DesktopApi] Lỗi mở Explorer: {e}")
            return False

    def get_clipboard_files(self) -> list[str]:
        """Lấy danh sách đường dẫn file từ Clipboard Windows khi người dùng copy file."""
        try:
            from system_clipboard import get_clipboard_files
            return get_clipboard_files()
        except Exception as e:
            print(f"[DesktopApi] Lỗi đọc clipboard: {e}")
            return []

    def reload_app(self, hard: bool = True) -> bool:
        """Tải lại giao diện ngay trên cửa sổ Kuro Desktop (Ctrl+F5 / F5 / Ctrl+R) không cần tắt mở lại app."""
        if not self._window:
            return False
        try:
            import config
            port = getattr(config, "PORT", 7788)
            base_url = f"http://127.0.0.1:{port}/"
            target_url = f"{base_url}?theme={_load_saved_ui_theme()}" + (f"&_r={int(time.time() * 1000)}" if hard else "")
            self._window.load_url(target_url)
            return True
        except Exception as e:
            print(f"[DesktopApi] Lỗi tải lại cửa sổ: {e}")
            return False


def _read_kuro_port() -> int:
    """Đọc KURO_PORT từ môi trường hoặc .env (mặc định 7788)."""
    val = os.getenv("KURO_PORT", "").strip()
    if not val:
        env_file = ROOT / ".env"
        if env_file.is_file():
            try:
                for line in env_file.read_text(encoding="utf-8", errors="replace").splitlines():
                    s = line.strip()
                    if s.startswith("KURO_PORT="):
                        val = s.split("=", 1)[1].strip().strip('"').strip("'")
                        break
            except Exception:
                pass
    try:
        return int(val) if val else 7788
    except ValueError:
        return 7788


def _luu_trang() -> dict:
    """Tham số để trang nhớ cài đặt (bề rộng cột trái, chấm chưa đọc...) qua các lần tắt mở; mặc định pywebview xoá hết.
    Không tạo được thư mục thì chạy riêng tư như cũ, không để Kuro vì thế mà không mở được."""
    d = ROOT / (os.getenv("KURO_STATE_DIR") or "state") / "webview-py"
    try:
        d.mkdir(parents=True, exist_ok=True)
    except OSError:
        return {}
    return {"private_mode": False, "storage_path": str(d)}


def _cho_trang_ghi_xong(han: float = 3.0) -> None:
    """Chờ WebView2 tự tắt trước khi thoát: thoát ngang thì thay đổi trong vài giây cuối của trang bị mất."""
    try:
        import psutil
        psutil.wait_procs([p for p in psutil.Process().children(recursive=True) if "webview2" in p.name().lower()], timeout=han)
    except Exception:
        pass


def _is_port_free(port: int) -> bool:
    import socket
    for host in ("127.0.0.1", "0.0.0.0"):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind((host, port))
        except OSError:
            return False
        finally:
            s.close()
    return True


def _kill_other_kuro_desktop_processes():
    """Kết thúc các tiến trình app_desktop.py cũ khác (bỏ qua chính tiến trình này và tiến trình cha venv launcher)."""
    import subprocess
    my_pid = os.getpid()
    parent_pid = os.getppid()
    skip = {my_pid, parent_pid}
    no_win = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    pids: set[int] = set()
    try:
        import psutil
        # Lọc theo tên trước: đọc cmdline của mọi tiến trình (~440 trên máy thường) mất ~3s, làm Kuro mở chậm 6-8s
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                pid = proc.info.get("pid")
                if not pid or pid in skip or not (proc.info.get("name") or "").lower().startswith("python"):
                    continue
                cmd = " ".join(proc.cmdline() or []).lower()
                if "app_desktop.py" in cmd:
                    pids.add(pid)
            except Exception:
                pass
    except Exception:
        pass
    for pid in pids:
        try:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, creationflags=no_win)
        except Exception:
            pass


def free_port(port: int = 7788, wait_s: float = 6.0):
    """Giải phóng cổng nếu có tiến trình cũ chiếm giữ và đợi cổng thực sự được nhả (tránh WinError 10048)."""
    if _is_port_free(port):
        return   # mở bình thường (Kuro đã tắt hẳn): bỏ quét tiến trình, tiết kiệm 1.5-3s lúc mở app
    _kill_other_kuro_desktop_processes()
    try:
        import subprocess
        no_win = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        pids: set[int] = set()
        skip = {os.getpid(), os.getppid()}
        # Ưu tiên psutil nếu có, ổn định hơn netstat trên mọi bản Windows
        try:
            import psutil
            for conn in psutil.net_connections(kind="tcp"):
                if conn.laddr and conn.laddr.port == port and conn.status == psutil.CONN_LISTEN and conn.pid:
                    if conn.pid not in skip:
                        pids.add(conn.pid)
        except Exception:
            pass
        if not pids:
            cmd = f'netstat -ano | findstr /r /c:":{port} .*LISTENING"'
            out = subprocess.check_output(cmd, shell=True, text=True, encoding="utf-8", errors="ignore", creationflags=no_win)
            for line in out.strip().splitlines():
                parts = line.strip().split()
                if len(parts) >= 5 and parts[-1].isdigit():
                    pid = int(parts[-1])
                    if pid > 0 and pid not in skip:
                        pids.add(pid)
        for pid in pids:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, creationflags=no_win)
    except Exception:
        pass

    deadline = time.time() + wait_s
    while time.time() < deadline:
        if _is_port_free(port):
            return
        time.sleep(0.2)


# Opener bỏ qua HTTP Proxy của Windows khi gọi localhost (tránh lỗi trên máy công ty bật proxy/VPN)
_LOCAL_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def is_server_running(port: int = 7788) -> bool:
    url = f"http://127.0.0.1:{port}/health"
    try:
        with _LOCAL_OPENER.open(url, timeout=1.0) as req:
            return req.status == 200
    except Exception:
        return False


_SERVER_ERROR: str | None = None
_UVICORN_SERVER = None


def run_fastapi_server():
    """Khởi chạy server uvicorn nền và ghi nhận lỗi nếu không khởi động được."""
    global _SERVER_ERROR, _UVICORN_SERVER
    try:
        import uvicorn
        from server.main import app
        import config   # cùng module server.main đã nạp
        # Mặc định chỉ máy này; bật cho điện thoại ở hộp /remote (KURO_HOST=0.0.0.0), điện thoại cần mã ghép trong QR
        cfg = uvicorn.Config(app, host=config.HOST, port=config.PORT, log_level="warning")
        srv = uvicorn.Server(cfg)
        _UVICORN_SERVER = srv
        srv.run()
    except BaseException as e:
        import traceback
        tb = traceback.format_exc()
        _SERVER_ERROR = f"{type(e).__name__}: {e}\n\n{tb}"
        try:
            (ROOT / "state").mkdir(parents=True, exist_ok=True)
            with open(ROOT / "state" / "desktop_server_error.log", "w", encoding="utf-8") as f:
                f.write(tb)
        except Exception:
            pass


def main():
    try:
        # Khóa khởi động trên Windows để tránh 2 lần nhấp đúp liên tiếp tranh cổng 7788 cùng lúc
        _startup_mutex = None
        if sys.platform == "win32":
            try:
                import ctypes
                _startup_mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\KuroOS_Desktop_Startup")
                if _startup_mutex:
                    ctypes.windll.kernel32.WaitForSingleObject(_startup_mutex, 8000)
            except Exception:
                _startup_mutex = None

        # Ẩn console của tiến trình con (claude...) và gom chúng vào job: tắt Kuro Desktop thì cả cây con tắt theo
        try:
            import winproc
            winproc.an_cua_so()
            winproc.gop_tien_trinh_con()
        except Exception as e:
            print(f"[Kuro Desktop] Bỏ qua winproc: {e}")

        port = _read_kuro_port()
        app_url = f"http://127.0.0.1:{port}"

        # 0. Giải phóng cổng & tắt tiến trình app_desktop.py cũ trước khi khởi chạy server mới
        free_port(port)

        # 1. Đảm bảo CHÍNH server của tiến trình này đã bind cổng thành công (không nhầm với tiến trình cũ đang tắt)
        print(f"[Kuro Desktop] Đang khởi động máy chủ Kuro OS cục bộ (cổng {port})...")
        server_thread = threading.Thread(target=run_fastapi_server, daemon=True)
        server_thread.start()
        ready = False
        for _ in range(150):
            if _SERVER_ERROR or not server_thread.is_alive():
                break
            time.sleep(0.2)
            if _UVICORN_SERVER is not None and getattr(_UVICORN_SERVER, "started", False) and is_server_running(port):
                ready = True
                break

        if _startup_mutex and sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.kernel32.ReleaseMutex(_startup_mutex)
                ctypes.windll.kernel32.CloseHandle(_startup_mutex)
            except Exception:
                pass

        if not ready:
            detail = (_SERVER_ERROR or f"Máy chủ cục bộ không phản hồi tại {app_url} sau 30 giây.").strip()
            short_detail = detail.splitlines()[0] if _SERVER_ERROR else detail
            if "No module named" in detail or "python-multipart" in detail:
                hint = "\n\nGợi ý khắc phục: Chạy lại tệp cap-nhat.bat hoặc setup.bat để cài đủ thư viện Python."
            elif "10048" in detail:
                hint = f"\n\nGợi ý khắc phục: Cổng {port} đang bị ứng dụng khác chiếm giữ. Chạy tat-kuro.bat rồi mở lại."
            else:
                hint = "\n\nXem chi tiết tại tệp state\\desktop_server_error.log, hoặc chạy cap-nhat.bat / run-app.bat để xem log."
            if sys.platform == "win32":
                import ctypes
                ctypes.windll.user32.MessageBoxW(
                    0,
                    f"Kuro OS chưa khởi động được máy chủ cục bộ:\n\n{short_detail}{hint}",
                    "Kuro OS - Lỗi khởi động máy chủ",
                    16
                )
            os._exit(1)

        # 2. Khởi tạo cầu nối API và Cửa sổ ứng dụng Windows
        if webview is None:
            print("[Kuro Desktop] Mở giao diện trên trình duyệt web...")
            import webbrowser
            webbrowser.open(app_url)
            if sys.platform == "win32":
                import ctypes
                try:
                    ctypes.windll.user32.MessageBoxW(
                        0,
                        "Kuro OS đã khởi động máy chủ thành công và mở trên trình duyệt web.\n\n"
                        "Để hiển thị dưới dạng cửa sổ ứng dụng Windows chuyên dụng, bạn hãy nhấp đúp chạy lại tệp setup.bat nhé.",
                        "Kuro OS Desktop",
                        64
                    )
                except Exception:
                    pass
            while True:
                time.sleep(1)

        initial_theme = _load_saved_ui_theme()
        floating = FloatingWindowController(initial_theme=initial_theme)
        api = DesktopApi(floating=floating)
        pet = PetController(floating)
        api._pet = pet
        icon_path = (ROOT / "kuro_logo.ico").resolve()
        icon_str = str(icon_path) if icon_path.is_file() else None

        window = webview.create_window(
            title="Kuro OS - Trợ lý Kỹ sư Hạ tầng",
            # Màu Sáng/Tối lưu ở tệp chung với thanh tiêu đề: báo cho trang qua địa chỉ
            url=f"{app_url}/?theme={initial_theme}",
            width=1340,
            height=880,
            min_size=(960, 620),
            background_color=_TITLEBAR_PALETTE[initial_theme]["bg"],
            text_select=True,
            zoomable=True,
            js_api=api
        )
        api.set_window(window)

        def on_loaded():
            # Pet tạo sau khi trang chính tải xong: không làm chậm lúc mở app (spec 004 SC-001)
            pet.tao()

        def on_shown():
            theme_now = _load_saved_ui_theme()
            floating.set_theme(theme_now)
            _apply_windows_titlebar_theme(window, theme_now)
            floating.start_background()

        def on_closed():
            # Hủy đăng ký phím tắt toàn cục. Đường thoát chính là sau webview.start(); nếu nó kẹt thì thoát dứt khoát tại đây
            floating.stop_background()
            time.sleep(3)
            os._exit(0)

        window.events.shown += on_shown
        window.events.loaded += on_loaded
        window.events.closed += on_closed

        # 3. Khởi chạy cửa sổ ứng dụng Windows Native (Edge WebView2)
        webview.start(
            debug=False,
            icon=icon_str,
            **_luu_trang()
        )
        floating.stop_background()
        _cho_trang_ghi_xong()
        os._exit(0)
    except Exception as e:
        import traceback
        err_msg = traceback.format_exc()
        try:
            with open(ROOT / "state" / "desktop_error.log", "a", encoding="utf-8") as f:
                f.write(err_msg + "\n")
        except Exception:
            pass
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, f"Lỗi khởi chạy Kuro OS:\n{e}\n\nXem chi tiết tại state/desktop_error.log", "Kuro OS Error", 16)
        os._exit(1)


if __name__ == "__main__":
    main()
