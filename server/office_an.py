# -*- coding: utf-8 -*-
"""Chạy Microsoft Excel / Word ngầm trên Windows Desktop ẩn để xuất PDF và tính công thức
mà không bật hộp thoại 'Publishing...' hay làm ảnh hưởng cửa sổ Office người dùng đang mở.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import gc
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from contextlib import contextmanager
from pathlib import Path

_DESKTOP_ALL = 0x000F01FF
_OBJID_NATIVEOM = -16
_RPC_E_CHANGED_MODE = -2147417850
_EXCEL_EXTS = {".xlsx", ".xls", ".xlsm", ".xlsb"}
_WORD_EXTS = {".docx", ".doc", ".rtf"}
_PPT_EXTS = {".pptx", ".ppt"}


def _tim_office_exe(progid: str) -> str | None:
    """Đọc đường dẫn tệp .exe của Office từ Registry HKCR\\<ProgID>\\CLSID -> LocalServer32."""
    if sys.platform != "win32":
        return None
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, f"{progid}\\CLSID") as k:
            clsid, _ = winreg.QueryValueEx(k, "")
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, f"CLSID\\{clsid}\\LocalServer32") as k:
            srv, _ = winreg.QueryValueEx(k, "")
    except OSError:
        return None

    srv = srv.strip()
    if srv.startswith('"'):
        parts = srv.split('"')
        exe = parts[1] if len(parts) > 1 else ""
    else:
        idx = srv.lower().find(".exe")
        exe = srv[: idx + 4] if idx != -1 else srv.split()[0]
    return exe if exe and Path(exe).is_file() else None


def _tao_min_xlsx(path: Path) -> None:
    """Tạo tệp .xlsx tối giản hợp lệ bằng zipfile chuẩn (không cần openpyxl)."""
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            "</Types>",
        )
        z.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="xl/workbook.xml"/>'
            "</Relationships>",
        )
        z.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>',
        )
        z.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            'Target="worksheets/sheet1.xml"/>'
            "</Relationships>",
        )
        z.writestr(
            "xl/worksheets/sheet1.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData/></worksheet>',
        )


def _tao_min_docx(path: Path) -> None:
    """Tạo tệp .docx tối giản hợp lệ bằng zipfile chuẩn (không cần python-docx)."""
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>",
        )
        z.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="word/document.xml"/>'
            "</Relationships>",
        )
        z.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p/></w:body></w:document>",
        )


def _release_raw_com(ptr_val: int) -> int:
    """Gọi IUnknown::Release (slot 2 của vtable) để cân bằng refcount sau ObjectFromAddress."""
    vtbl = ctypes.cast(ptr_val, ctypes.POINTER(ctypes.c_void_p))[0]
    release_fn = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(
        ctypes.cast(vtbl, ctypes.POINTER(ctypes.c_void_p))[2]
    )
    return release_fn(ptr_val)


@contextmanager
def _dong_co_init():
    """Khởi tạo COM trên luồng hiện tại an toàn, chỉ CoUninitialize nếu chính nó khởi tạo."""
    import pythoncom
    import pywintypes

    can_uninit = False
    try:
        pythoncom.CoInitialize()
        can_uninit = True
    except pywintypes.com_error as e:
        if e.hresult != _RPC_E_CHANGED_MODE:
            raise
    try:
        yield
    finally:
        if can_uninit:
            pythoncom.CoUninitialize()


class _BoAnCuaSoTheoPid:
    """Lớp dự phòng khi không tạo được desktop ẩn: ẩn nhanh mọi cửa sổ hiện lên thuộc PID."""

    def __init__(self, pid: int):
        self.pid = pid
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)

    def __enter__(self):
        if self.pid:
            self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb):
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=1.0)

    def _loop(self):
        import win32con
        import win32gui
        import win32process

        while not self._stop.is_set():
            try:
                def _cb(hwnd, _):
                    try:
                        _, p = win32process.GetWindowThreadProcessId(hwnd)
                        if p == self.pid and win32gui.IsWindowVisible(hwnd):
                            win32gui.ShowWindow(hwnd, win32con.SW_HIDE)
                    except Exception:
                        pass
                    return True

                win32gui.EnumWindows(_cb, None)
            except Exception:
                pass
            self._stop.wait(0.015)


def _chay_office_desktop_an(
    progid: str,
    args: str,
    main_cls: str,
    child_cls: str,
    timeout: float = 25.0,
):
    """Khởi chạy Office trên desktop Windows ẩn và marshal Application về luồng hiện tại."""
    import pythoncom
    import win32api
    import win32com.client
    import win32gui
    import win32process

    exe = _tim_office_exe(progid)
    if not exe:
        raise FileNotFoundError(f"Không tìm thấy tệp thực thi cho {progid}")

    u32 = ctypes.windll.user32
    oleacc = ctypes.windll.oleacc
    oleacc.AccessibleObjectFromWindow.argtypes = [
        wt.HWND,
        wt.DWORD,
        ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    oleacc.AccessibleObjectFromWindow.restype = ctypes.c_long

    desk_name = f"KuroOffice_{os.getpid()}_{time.time_ns()}"
    hdesk = u32.CreateDesktopW(desk_name, None, None, 0, _DESKTOP_ALL, None)
    if not hdesk:
        raise OSError(f"CreateDesktopW thất bại (err={ctypes.GetLastError()})")

    hproc = None
    try:
        si = win32process.STARTUPINFO()
        si.lpDesktop = desk_name
        cmd = f'"{exe}" {args}'
        hproc, hthr, pid, _ = win32process.CreateProcess(
            None, cmd, None, None, False, 0, None, None, si
        )
        win32api.CloseHandle(hthr)

        box: dict[str, object] = {}

        def _worker():
            try:
                if not u32.SetThreadDesktop(hdesk):
                    raise OSError(f"SetThreadDesktop thất bại (err={ctypes.GetLastError()})")
                pythoncom.CoInitialize()
                try:
                    t0 = time.time()
                    target = None
                    while time.time() - t0 < timeout:
                        def _cb(hwnd, _):
                            nonlocal target
                            _, p = win32process.GetWindowThreadProcessId(hwnd)
                            if p == pid and win32gui.GetClassName(hwnd) == main_cls:
                                def _ccb(ch, _):
                                    nonlocal target
                                    if win32gui.GetClassName(ch) == child_cls:
                                        target = ch
                                    return True

                                win32gui.EnumChildWindows(hwnd, _ccb, None)
                            return True

                        win32gui.EnumWindows(_cb, None)
                        if target:
                            break
                        time.sleep(0.08)
                    if not target:
                        raise TimeoutError(
                            f"Không tìm thấy cửa sổ {main_cls}/{child_cls} cho {progid} (pid={pid})"
                        )

                    pdisp = ctypes.c_void_p()
                    hr = -1
                    for _ in range(50):
                        hr = oleacc.AccessibleObjectFromWindow(
                            target,
                            _OBJID_NATIVEOM,
                            bytes(pythoncom.IID_IDispatch),
                            ctypes.byref(pdisp),
                        )
                        if hr == 0 and pdisp.value:
                            break
                        time.sleep(0.08)
                    if hr != 0 or not pdisp.value:
                        raise OSError(f"AccessibleObjectFromWindow lỗi hr={hex(hr & 0xFFFFFFFF)}")

                    pyunk = pythoncom.ObjectFromAddress(pdisp.value, pythoncom.IID_IDispatch)
                    _release_raw_com(pdisp.value)
                    win_obj = win32com.client.Dispatch(pyunk)
                    app_obj = win_obj.Application
                    box["stream"] = pythoncom.CoMarshalInterThreadInterfaceInStream(
                        pythoncom.IID_IDispatch, app_obj._oleobj_
                    )
                    del app_obj, win_obj, pyunk
                finally:
                    pythoncom.CoUninitialize()
            except Exception as e:
                box["err"] = e

        th = threading.Thread(target=_worker)
        th.start()
        th.join(timeout + 5.0)
        if th.is_alive():
            raise TimeoutError(f"Hết thời gian kết nối COM {progid} trên desktop ẩn")
        if "err" in box:
            raise box["err"]  # type: ignore[misc]
        if "stream" not in box:
            raise RuntimeError(f"Không nhận được COM stream cho {progid}")

        app_disp = pythoncom.CoGetInterfaceAndReleaseStream(box["stream"], pythoncom.IID_IDispatch)
        app = win32com.client.Dispatch(app_disp)
        return app, hproc, pid, hdesk
    except Exception:
        if hproc is not None:
            try:
                win32api.TerminateProcess(hproc, 1)
            except Exception:
                pass
            try:
                win32api.CloseHandle(hproc)
            except Exception:
                pass
        u32.CloseDesktop(hdesk)
        raise


class _ComProxy:
    """Bọc COM Application để thu hồi sạch refcount ngay khi thoát context manager."""

    def __init__(self, app):
        object.__setattr__(self, "_app", app)

    def _giai_phong(self):
        object.__setattr__(self, "_app", None)

    def __getattr__(self, name: str):
        app = object.__getattribute__(self, "_app")
        if app is None:
            raise RuntimeError("Đối tượng Office đã đóng sau khi thoát context manager")
        return getattr(app, name)

    def __setattr__(self, name: str, value) -> None:
        app = object.__getattribute__(self, "_app")
        if app is None:
            raise RuntimeError("Đối tượng Office đã đóng sau khi thoát context manager")
        setattr(app, name, value)


def _don_tien_trinh(hproc, hdesk) -> None:
    """Đợi tiến trình Office thoát sạch tối đa 2 giây, ép đóng nếu còn giữ ref COM rồi chờ đóng hẳn."""
    import win32api
    import win32event

    u32 = ctypes.windll.user32
    try:
        if hproc is not None:
            if win32event.WaitForSingleObject(hproc, 2000) != 0:
                try:
                    win32api.TerminateProcess(hproc, 0)
                    win32event.WaitForSingleObject(hproc, 3000)
                except Exception:
                    pass
            try:
                win32api.CloseHandle(hproc)
            except Exception:
                pass
    finally:
        if hdesk:
            try:
                u32.CloseDesktop(hdesk)
            except Exception:
                pass


@contextmanager
def excel_an(timeout: float = 25.0):
    """Mở Microsoft Excel chạy ngầm hoàn toàn trên desktop ẩn; tự động đóng sạch khi thoát."""
    import win32com.client
    import win32process

    with _dong_co_init():
        tmp_dir = Path(tempfile.mkdtemp(prefix="kuro_xl_an_"))
        boot_xlsx = tmp_dir / "_boot.xlsx"
        _tao_min_xlsx(boot_xlsx)

        xl = None
        proxy = None
        hproc = None
        hdesk = None
        hider = None
        try:
            try:
                xl, hproc, _, hdesk = _chay_office_desktop_an(
                    "Excel.Application",
                    f'/x /r "{boot_xlsx}"',
                    "XLMAIN",
                    "EXCEL7",
                    timeout=timeout,
                )
            except Exception:
                xl = win32com.client.DispatchEx("Excel.Application")
                xl.Visible = False
                pid = 0
                try:
                    _, pid = win32process.GetWindowThreadProcessId(xl.Hwnd)
                except Exception:
                    pass
                hider = _BoAnCuaSoTheoPid(pid)
                hider.__enter__()

            for attr, val in (("DisplayAlerts", False), ("ScreenUpdating", False), ("EnableEvents", False)):
                try:
                    setattr(xl, attr, val)
                except Exception:
                    pass

            if hproc is not None:
                try:
                    for wb_i in list(xl.Workbooks):
                        wb_i.Close(False)
                except Exception:
                    pass

            proxy = _ComProxy(xl)
            yield proxy
        finally:
            if proxy is not None:
                proxy._giai_phong()
                proxy = None
            if xl is not None:
                try:
                    for wb_i in list(xl.Workbooks):
                        try:
                            wb_i.Close(False)
                        except Exception:
                            pass
                except Exception:
                    pass
                try:
                    xl.Quit()
                except Exception:
                    pass
                xl = None
                gc.collect()
            if hider is not None:
                hider.__exit__(None, None, None)
            _don_tien_trinh(hproc, hdesk)
            shutil.rmtree(tmp_dir, ignore_errors=True)


@contextmanager
def word_an(timeout: float = 25.0):
    """Mở Microsoft Word chạy ngầm hoàn toàn trên desktop ẩn; tự động đóng sạch khi thoát."""
    import win32com.client
    import win32process

    with _dong_co_init():
        tmp_dir = Path(tempfile.mkdtemp(prefix="kuro_wd_an_"))
        boot_docx = tmp_dir / "_boot.docx"
        _tao_min_docx(boot_docx)

        wd = None
        proxy = None
        hproc = None
        hdesk = None
        hider = None
        try:
            try:
                wd, hproc, _, hdesk = _chay_office_desktop_an(
                    "Word.Application",
                    f'/n /q "{boot_docx}"',
                    "OpusApp",
                    "_WwG",
                    timeout=timeout,
                )
            except Exception:
                wd = win32com.client.DispatchEx("Word.Application")
                wd.Visible = False
                pid = 0
                try:
                    _, pid = win32process.GetWindowThreadProcessId(wd.ActiveWindow.Hwnd)
                except Exception:
                    pass
                hider = _BoAnCuaSoTheoPid(pid)
                hider.__enter__()

            for attr, val in (("DisplayAlerts", 0), ("ScreenUpdating", False)):
                try:
                    setattr(wd, attr, val)
                except Exception:
                    pass
            try:
                wd.Options.PrintBackground = False
            except Exception:
                pass

            if hproc is not None:
                try:
                    for d_i in list(wd.Documents):
                        d_i.Close(False)
                except Exception:
                    pass

            proxy = _ComProxy(wd)
            yield proxy
        finally:
            if proxy is not None:
                proxy._giai_phong()
                proxy = None
            if wd is not None:
                try:
                    for d_i in list(wd.Documents):
                        try:
                            d_i.Close(False)
                        except Exception:
                            pass
                except Exception:
                    pass
                try:
                    wd.Quit(0)
                except Exception:
                    pass
                wd = None
                gc.collect()
            if hider is not None:
                hider.__exit__(None, None, None)
            _don_tien_trinh(hproc, hdesk)
            shutil.rmtree(tmp_dir, ignore_errors=True)


def tim_soffice() -> str | None:
    """Tìm đường dẫn LibreOffice soffice trên PATH hoặc thư mục cài đặt chuẩn Windows."""
    hit = shutil.which("soffice") or shutil.which("libreoffice")
    if hit:
        return hit
    for p in (
        Path(r"C:\Program Files\LibreOffice\program\soffice.exe"),
        Path(r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"),
    ):
        if p.is_file():
            return str(p)
    return None


def xuat_pdf_libreoffice(files: list[Path], out_dir: Path, timeout: int = 180) -> list[Path]:
    """Chuyển danh sách tệp sang PDF bằng LibreOffice chế độ headless, không bật cửa sổ."""
    soffice = tim_soffice()
    if not soffice:
        raise FileNotFoundError("Không tìm thấy LibreOffice (soffice.exe)")
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), *[str(f) for f in files]]
    r = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if r.returncode != 0:
        raise RuntimeError(f"LibreOffice chuyển PDF thất bại: {(r.stderr or r.stdout).strip()}")
    outs = [out_dir / f"{f.stem}.pdf" for f in files]
    missing = [str(p) for p in outs if not p.is_file()]
    if missing:
        raise RuntimeError(f"LibreOffice không tạo được PDF: {', '.join(missing)}")
    return outs


def _dich_pdf(src: Path, out: Path | None, nhieu_tep: bool) -> Path:
    if out is None:
        return src.with_suffix(".pdf")
    if not nhieu_tep and out.suffix.lower() == ".pdf":
        return out
    return out / f"{src.stem}.pdf"


def xuat_pdf(inputs, out=None, sheet: str | None = None, cong_cu: str = "auto") -> list[Path]:
    """Chuyển 1 hoặc nhiều tệp Word/Excel/PowerPoint sang PDF hoàn toàn chạy ngầm.

    inputs: đường dẫn hoặc danh sách đường dẫn tệp đầu vào.
    out: đường dẫn .pdf đích (khi chỉ có 1 tệp) hoặc thư mục đích (None = cùng thư mục gốc).
    sheet: tên sheet nếu chỉ xuất 1 sheet trong tệp Excel.
    cong_cu: 'auto' | 'office' | 'libreoffice'.
    """
    raw_list = [inputs] if isinstance(inputs, (str, os.PathLike)) else list(inputs)
    if not raw_list:
        return []
    files = [Path(f).resolve() for f in raw_list]
    for f in files:
        if not f.is_file():
            raise FileNotFoundError(f"Không thấy tệp đầu vào: {f}")

    out_path = Path(out).resolve() if out is not None else None
    nhieu = len(files) > 1
    results: list[Path | None] = [None] * len(files)

    if cong_cu == "libreoffice":
        if sheet is not None:
            raise ValueError("Tham số --sheet chỉ hỗ trợ khi xuất bằng Excel (office/auto)")
        if out_path is not None and not nhieu and out_path.suffix.lower() == ".pdf":
            with tempfile.TemporaryDirectory(prefix="kuro_lo_pdf_") as tmp:
                outs = xuat_pdf_libreoffice(files, Path(tmp))
                out_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(outs[0]), str(out_path))
                return [out_path]
        nhom_dir: dict[Path, list[tuple[int, Path]]] = {}
        for idx, f in enumerate(files):
            d = out_path if out_path is not None else f.parent
            nhom_dir.setdefault(d, []).append((idx, f))
        for d, items in nhom_dir.items():
            outs = xuat_pdf_libreoffice([f for _, f in items], d)
            for (idx, _), p in zip(items, outs):
                results[idx] = p
        return [p for p in results if p is not None]

    co_word = sys.platform == "win32" and _tim_office_exe("Word.Application") is not None
    co_excel = sys.platform == "win32" and _tim_office_exe("Excel.Application") is not None

    word_items: list[tuple[int, Path, Path]] = []
    excel_items: list[tuple[int, Path, Path]] = []
    lo_items: list[tuple[int, Path, Path]] = []

    for idx, f in enumerate(files):
        ext = f.suffix.lower()
        dest = _dich_pdf(f, out_path, nhieu)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if ext in _WORD_EXTS:
            if cong_cu == "office" or co_word:
                word_items.append((idx, f, dest))
            else:
                lo_items.append((idx, f, dest))
        elif ext in _EXCEL_EXTS:
            if cong_cu == "office" or co_excel:
                excel_items.append((idx, f, dest))
            else:
                lo_items.append((idx, f, dest))
        elif ext in _PPT_EXTS:
            if cong_cu == "office":
                raise ValueError("PowerPoint chưa hỗ trợ desktop ẩn; dùng cong_cu='auto' hoặc 'libreoffice'")
            lo_items.append((idx, f, dest))
        else:
            raise ValueError(f"Định dạng chưa hỗ trợ xuất PDF: {f.suffix}")

    if word_items:
        with word_an() as wd:
            for idx, f, dest in word_items:
                doc = wd.Documents.Open(str(f), ReadOnly=True)
                try:
                    try:
                        doc.ExportAsFixedFormat(str(dest), 17)
                    except Exception:
                        try:
                            doc.SaveAs2(str(dest), FileFormat=17)
                        except Exception:
                            doc.SaveAs(str(dest), FileFormat=17)
                finally:
                    doc.Close(False)
                results[idx] = dest

    if excel_items:
        with excel_an() as xl:
            for idx, f, dest in excel_items:
                wb = xl.Workbooks.Open(str(f), UpdateLinks=0, ReadOnly=True)
                try:
                    xl.CalculateFull()
                except Exception:
                    pass
                try:
                    if sheet is not None:
                        ws = wb.Worksheets(sheet)
                        ws.ExportAsFixedFormat(0, str(dest), 0, True, False)
                    else:
                        wb.ExportAsFixedFormat(0, str(dest), 0, True, False)
                finally:
                    wb.Close(False)
                results[idx] = dest

    if lo_items:
        with tempfile.TemporaryDirectory(prefix="kuro_lo_pdf_") as tmp:
            outs = xuat_pdf_libreoffice([f for _, f, _ in lo_items], Path(tmp))
            for (idx, _, dest), src_pdf in zip(lo_items, outs):
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src_pdf), str(dest))
                results[idx] = dest

    return [p for p in results if p is not None]


def main(argv: list[str] | None = None) -> int:
    if sys.platform == "win32":
        for s in (sys.stdout, sys.stderr):
            try:
                s.reconfigure(encoding="utf-8")
            except Exception:
                pass
    ap = argparse.ArgumentParser(description="Chuyển Word/Excel/PowerPoint sang PDF chạy ngầm (ẩn desktop)")
    ap.add_argument("inputs", nargs="+", help="Đường dẫn tệp đầu vào (.docx, .xlsx, .pptx...)")
    ap.add_argument("--out", default=None, help="Đường dẫn tệp .pdf đích (1 tệp) hoặc thư mục đích")
    ap.add_argument("--sheet", default=None, help="Tên sheet Excel cần xuất (nếu chỉ xuất 1 sheet)")
    ap.add_argument("--engine", choices=["auto", "office", "libreoffice"], default="auto", help="Bộ chuyển đổi")
    args = ap.parse_args(argv)
    outs = xuat_pdf(args.inputs, out=args.out, sheet=args.sheet, cong_cu=args.engine)
    for p in outs:
        print(str(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
