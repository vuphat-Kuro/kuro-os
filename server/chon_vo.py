"""Chọn vỏ cửa sổ: mặc định mở vo/kuro-vo.exe, hỏng kiểu gì cũng quay về vỏ Python; KURO_VO=python thì luôn dùng vỏ Python (specs/016, 018)."""
import hashlib
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

_cau_da_thu: dict[str, tuple] = {}   # đường dẫn -> tệp gốc lúc thử chạy được


def _cai_dat(goc: Path, ten: str, mac_dinh: str) -> str:
    gia_tri = os.getenv(ten, "").strip()
    if not gia_tri and (goc / ".env").is_file():
        for dong in (goc / ".env").read_text(encoding="utf-8", errors="replace").splitlines():
            k, _, v = dong.partition("=")
            if k.strip() == ten:
                gia_tri = v.strip().strip("\"'")
                break
    return gia_tri or mac_dinh


def _nha_cong(cong: int) -> None:
    """Tắt Kuro vỏ Python (hoặc máy chủ mồ côi) đang giữ cổng. Vỏ Rust đang mở thì để yên: nó tự lên trước hoặc nhường chỗ."""
    import ctypes
    k32 = ctypes.WinDLL("kernel32")
    k32.OpenMutexW.restype = ctypes.c_void_p
    tay_cam = k32.OpenMutexW(0x00100000, False, f"Local\\KuroOS_Vo_{cong}")   # SYNCHRONIZE; tên như vo/src/cua_so.rs
    if tay_cam:
        k32.CloseHandle(ctypes.c_void_p(tay_cam))
        return
    import updater
    if not updater._is_port_free(cong):
        updater.free_port(cong)


def _chay(lenh: list, goc: Path, nhat_ky: Path, han: float) -> str:
    """Bật vỏ, chờ dòng HIEN. Trả "" là xong, không thì là lý do hỏng. Thoát mã 0 = Kuro đã mở sẵn, vỏ vừa đưa nó lên trước."""
    with open(nhat_ky, "a", encoding="utf-8") as f:
        vo = subprocess.Popen(lenh, cwd=str(goc), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=f)
    dong: list[bytes] = []
    doc = threading.Thread(target=lambda: dong.append(vo.stdout.readline()), daemon=True)
    doc.start()
    doc.join(han)
    if dong and dong[0].startswith(b"HIEN"):
        return ""
    try:
        ma = vo.wait(timeout=1 if dong else 0)
        return "" if ma == 0 else f"vỏ Rust tự tắt, mã {ma}"
    except subprocess.TimeoutExpired:
        vo.kill()      # máy chủ nằm trong Job của vỏ nên tắt theo
        vo.wait()
        return f"vỏ Rust không báo đã hiện cửa sổ sau {han:.0f} giây"


def ban_sao(goc: Path) -> Path:
    """Bản sao của vo/kuro-vo.exe để chạy, tên có mã nội dung. Chạy thẳng tệp trong repo thì Windows khoá nó, git pull hỏng."""
    tep = goc / "vo" / "kuro-vo.exe"
    cho = goc / "state" / "vo"
    cho.mkdir(parents=True, exist_ok=True)
    ban = cho / f"kuro-vo-{hashlib.sha256(tep.read_bytes()).hexdigest()[:12]}.exe"
    if not ban.is_file():
        tam = ban.with_suffix(f".{os.getpid()}")
        shutil.copyfile(tep, tam)
        os.replace(tam, ban)
    for cu in cho.glob("kuro-vo-*"):
        if cu != ban:
            try:
                cu.unlink()
            except OSError:
                pass     # còn đang chạy, lần sau dọn
    return ban


def cau_mcp(goc: Path) -> Path | None:
    """vo/kuro-vo.exe ở đường dẫn cố định để khai cho Codex/agy (agy giữ đường dẫn này cả khi Kuro tắt). None: dùng Python."""
    tep, dich = goc / "vo" / "kuro-vo.exe", goc / "state" / "vo" / "kuro-mcp.exe"
    if os.name != "nt":
        return None
    try:
        st = tep.stat()
        if _cau_da_thu.get(str(dich)) == (st.st_mtime_ns, st.st_size) and dich.is_file():
            return dich
        noi_dung = tep.read_bytes()
        if not dich.is_file() or dich.read_bytes() != noi_dung:
            dich.parent.mkdir(parents=True, exist_ok=True)
            tam = dich.with_suffix(f".{os.getpid()}")
            tam.write_bytes(noi_dung)
            if dich.is_file():     # đang chạy thì không ghi đè được nhưng đổi tên được; ban_sao dọn sau
                os.replace(dich, dich.with_name(f"kuro-vo-cu-{time.time_ns()}.exe"))
            os.replace(tam, dich)
        # Hết đầu vào ngay nên tự thoát mã 0. Máy chặn tệp lạ thì hỏng ở đây chứ không phải giữa lượt của Codex
        subprocess.run([str(dich), "mcp"], stdin=subprocess.DEVNULL, capture_output=True, timeout=10, check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
        _cau_da_thu[str(dich)] = (st.st_mtime_ns, st.st_size)
        return dich
    except (OSError, subprocess.SubprocessError):
        return None


def mo_rust(goc: Path, han: float = 8.0) -> bool:
    """True: vỏ Rust đã lên, tiến trình này thoát được. False: mở vỏ Python như thường."""
    tep = goc / "vo" / "kuro-vo.exe"
    if os.name != "nt" or _cai_dat(goc, "KURO_VO", "rust").lower() != "rust" or not tep.is_file():
        return False
    nhat_ky = goc / "state" / "vo-rust.log"
    try:
        ban = ban_sao(goc)
        ma, hong = ban.stem[-12:], ban.with_name("hong.txt")
        if hong.is_file() and hong.read_text(encoding="utf-8").strip() == ma:
            return False     # bản này từng hỏng: không bắt người dùng chờ lại, có bản mới mới thử
        cong = _cai_dat(goc, "KURO_PORT", "7788")
        _nha_cong(int(cong) if cong.isdigit() else 7788)
        ly_do = _chay([str(ban)], goc, nhat_ky, han)
        if not ly_do:
            return True
        hong.write_text(ma, encoding="utf-8")
        ly_do += ". Từ giờ mở vỏ Python tới khi có bản vỏ Rust mới; muốn thử lại thì xoá state/vo/hong.txt"
    except Exception as e:   # noqa: BLE001 - vỏ Rust là phần thêm, lỗi gì cũng không được chặn Kuro mở
        ly_do = f"{type(e).__name__}: {e}"
    try:
        with open(nhat_ky, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {ly_do}\n")
    except OSError:
        pass
    return False
