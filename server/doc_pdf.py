"""Kuro mở sẵn PDF người dùng gửi (thả vào khung chat hoặc dán đường dẫn) để AI nào cũng bóc được khối lượng.

Vì sao làm ở máy chủ: codex chỉ đọc tệp bằng lệnh shell, tắt Bash là không đọc được PDF. Bản vẽ CAD xuất PDF
thì số kích thước và bảng thống kê thường là nét chữ SHX, không trích ra chữ được, nên ngoài phần chữ còn xuất
ảnh PNG từng trang (144 dpi, đọc rõ số 2.5 mm trên khổ A3) để AI xem. Chữ font TCVN3 ("mÆt c¾t") đổi sang Unicode.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

import chon_vo
import config
import goi
import workspace_rules

# Bảng TCVN3 (ABC) -> Unicode, lấy từ goi/pkttc-cad/texthub-cad/nguon/texthub_s1/data/charsets.csv (bộ chữ thường, không tính font chữ hoa "H")
_TCVN3 = str.maketrans(
    "¡¢£¤¥¦§¨©ª«¬\xad®µ¶·¸¹»¼½¾ÆÇÈÉÊËÌÎÏÐÑÒÓÔÕÖ×ØÜÝÞßáâãäåæçèéêëìíîïñòóôõö÷øùúûüýþ",
    "ĂÂÊÔƠƯĐăâêôơưđàảãáạằẳẵắặầẩẫấậèẻẽéẹềểễếệìỉĩíịòỏõóọồổỗốộờởỡớợùủũúụừửữứựỳỷỹýỵ")
# Đường dẫn ổ đĩa hoặc UNC kết thúc .pdf; tìm chồng lấn để "C:\x và D:\y.pdf" vẫn bắt được D:\y.pdf
_PDF = re.compile(r'(?=((?:[A-Za-z]:\\|\\\\)[^"\n<>|*?\[\]]*?\.pdf)(?![\w.]))', re.I)
SCALE = 2           # 72 dpi x 2
MAX_TRANG = 150
MAX_CHU = 20_000    # chữ đưa thẳng vào câu hỏi; bản đủ nằm trong chu.txt
MAX_PDF = 3
DPI_PHONG = 300     # phóng to một vùng: số 1.8 mm trên A1 vẫn rõ
MAX_PX = 2000       # cạnh dài ảnh phóng to
# Máy đọc chữ (OCR, RapidOCR - mô hình nằm sẵn trong gói, không tải gì khi chạy). Đo 30/12/2026 trên bản vẽ A3 trụ P31-P33
# (số là nét SHX, bảng là ảnh dán từ Excel): đọc đúng 10/10 dòng bảng và đủ 8 số kích thước, kể cả số ghi dọc.
OCR_DPI = 300
OCR_MAX_PX = 3400   # cạnh dài ảnh đưa vào OCR: cả trang A3 còn ~205 dpi, hai lượt đọc ~14 s
OCR_NGO = 0.8       # độ tin dưới mức này thì đánh dấu ? để AI soát lại trên ảnh
_MAY_OCR = None
_KHOA_OCR = threading.Lock()   # mỗi lúc một lượt đọc: OCR ăn hết nhân CPU, chạy chồng chỉ chậm thêm


# Nhận TCVN3 theo TÊN FONT của từng ký tự (VnAvantH, .VnTime, ABCDEF+VnArialNarrowH...), không đoán theo chữ: đoán
# theo chữ từng làm hỏng Unicode chuẩn ("CÔNG" -> "CỄNG") vì Ô, Ì, Ý cũng là mã TCVN3. Font đuôi H là bộ chữ hoa.
_FONT_TCVN3 = re.compile(r"^(?:[A-Z]{6}\+)?\.?Vn", re.I)
_KIEU = re.compile(r"(Bold|Italic|Oblique|Medium|Light|Black|Narrow|Condensed|Regular|MT|PS|[-,])+$", re.I)


def la_tcvn3(font: str) -> bool:
    return bool(_FONT_TCVN3.match(font or ""))


def doi_ky_tu(c: str, font: str) -> str:
    """Chữ đọc từ PDF (một ký tự, hoặc một đoạn cùng font): đổi sang Unicode nếu nằm trong font TCVN3, giữ nguyên nếu font Unicode."""
    if not la_tcvn3(font):
        return c
    c = c.replace("￾", "\xad")    # pdfium báo mã 0xAD (chữ "ư" của TCVN3) như gạch nối mềm
    c = c.translate(_TCVN3)
    return c.upper() if _KIEU.sub("", font.split("+")[-1]).endswith("H") else c


def _chu_trang(trang) -> list[str]:
    """Các dòng chữ của một trang, ký tự font TCVN3 đã đổi sang Unicode."""
    import ctypes
    import pypdfium2.raw as raw
    tp = trang.get_textpage()
    buf, co = ctypes.create_string_buffer(128), ctypes.c_int()
    out = []
    for i in range(tp.count_chars()):
        c = chr(raw.FPDFText_GetUnicode(tp.raw, i))
        dai = raw.FPDFText_GetFontInfo(tp.raw, i, buf, 128, ctypes.byref(co))
        out.append(doi_ky_tu(c, buf.value.decode("latin-1") if dai else ""))
    return _dong("".join(out))


def _dong(chu: str) -> list[str]:
    # pdfium trả ký tự ngoài bảng mã cơ bản (👉, chữ toán) thành hai nửa UTF-16: ghép lại thành một ký tự. Để nguyên hai nửa
    # thì ghi chu.txt lỗi, cả tệp PDF không mở được. Nửa lẻ (tệp hỏng) thành dấu �.
    chu = chu.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")
    return [d.strip() for d in chu.splitlines() if d.strip()]


def _chu_rust(tep: Path) -> list[str] | None:
    """Chữ một trang do vo/kuro-vo.exe trích sẵn (specs/022): các đoạn [tên font, chữ]. None: chưa có hoặc hỏng, Python tự trích."""
    try:
        return _dong("".join(doi_ky_tu(c, font) for font, c in json.loads(tep.read_bytes())))
    except (OSError, ValueError, TypeError):
        return None


def tim_pdf(text: str) -> list[Path]:
    out = []
    for m in _PDF.finditer(text or ""):
        p = Path(m.group(1).strip())
        if p not in out and p.is_file():
            out.append(p)
    return out[:MAX_PDF]


def thu_muc(p: Path, ws_dir) -> Path:
    """Thư mục ảnh của một PDF trong dự án; cùng tệp, cùng ngày sửa thì dùng lại."""
    st = p.stat()
    key = hashlib.sha1(f"{p.resolve()}|{st.st_size}|{st.st_mtime_ns}".encode()).hexdigest()[:10]
    # dự án trên kho mạng (chỉ đọc): ảnh trang lưu ở máy, không tạo thư mục trên kho
    goc = config.STATE / "attachments" if config.la_kho_mang(ws_dir) else workspace_rules.attachments_dir(Path(ws_dir))
    out = goc / f"pdf_{key}"
    out.mkdir(parents=True, exist_ok=True)
    return out


def _vung(vung) -> tuple[float, float, float, float]:
    """'x0,y0,x1,y1' tính từ góc TRÊN-TRÁI theo tỉ lệ 0-1 của trang (hoặc %, vd 50,60,100,100)."""
    so = [float(v) for v in (re.split(r"[,;\s]+", vung.strip()) if isinstance(vung, str) else vung) if str(v) != ""]
    if len(so) != 4:
        raise ValueError("vung phải có 4 số x0,y0,x1,y1 (tỉ lệ 0-1 tính từ góc trên-trái trang)")
    if max(so) > 1:
        so = [v / 100 for v in so]
    x0, y0, x1, y1 = (min(max(v, 0.0), 1.0) for v in so)
    x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
    if x1 - x0 < 0.01 or y1 - y0 < 0.01:
        raise ValueError("vung quá nhỏ (cần rộng/cao tối thiểu 1% trang)")
    return x0, y0, x1, y1


def co_ocr() -> bool:
    import importlib.util
    return os.getenv("KURO_OCR", "1").strip() != "0" and importlib.util.find_spec("rapidocr") is not None


def _may_ocr():
    """Máy OCR dùng chung, nạp ở lần gọi đầu; None nếu máy chưa cài (rapidocr trong requirements-ky-thuat.txt)."""
    global _MAY_OCR
    if not co_ocr():
        return None
    if _MAY_OCR is None:
        try:
            from rapidocr import RapidOCR
            _MAY_OCR = RapidOCR(params={"Global.max_side_len": OCR_MAX_PX, "Global.log_level": "error"})
            _cat_o_chu_nhanh()
        except Exception:
            _MAY_OCR = False
    return _MAY_OCR or None


def _cat_o_chu_nhanh() -> None:
    """RapidOCR nắn từng ô chữ từ CẢ trang (đo: 746 ô mất 9 trên 22 giây). Cắt sẵn vùng quanh ô rồi mới nắn: chữ đọc ra y hệt."""
    import numpy as np
    import rapidocr.main as rm
    goc = getattr(rm, "get_rotate_crop_image", None)
    if goc is None or getattr(goc, "kuro", False):   # bản RapidOCR khác không có hàm này: chạy như thường
        return

    def cat(img, diem):
        x0, y0 = np.maximum(np.floor(diem.min(0)).astype(int) - 8, 0)   # chừa 8 điểm cho phép nội suy ở mép
        x1, y1 = np.ceil(diem.max(0)).astype(int) + 9
        return goc(img[y0:y1, x0:x1], (diem - (x0, y0)).astype(diem.dtype))
    cat.kuro = True
    rm.get_rotate_crop_image = cat


def _doc_ocr(anh, may) -> list[tuple[float, float, float, str, bool, bool]]:
    """Chữ trên ảnh PIL: (x tâm, y tâm, cao - đều theo tỉ lệ 0-1 của ảnh, chữ, là chữ ghi dọc, máy không chắc).
    Đọc hai lượt: ảnh gốc, rồi ảnh xoay 90 độ để bắt số kích thước ghi dọc mà lượt đầu hay bỏ sót."""
    import numpy as np
    a = np.array(anh.convert("RGB"))[:, :, ::-1]
    cao, rong = a.shape[:2]

    def o_chu(kq):
        if kq is None or getattr(kq, "boxes", None) is None:
            return
        for hop, chu, tin in zip(kq.boxes, kq.txts, kq.scores):
            xs, ys = [float(p[0]) for p in hop], [float(p[1]) for p in hop]
            yield min(xs), min(ys), max(xs), max(ys), str(chu).strip(), float(tin)

    luot1 = [o for o in o_chu(may(a)) if o[4]]
    # xoay theo chiều kim đồng hồ: điểm (xr, yr) trên ảnh xoay là (yr, cao - xr) trên ảnh gốc
    doc = [((y0 + y1) / 2, cao - (x0 + x1) / 2, chu, tin)
           for x0, y0, x1, y1, chu, tin in o_chu(may(np.ascontiguousarray(np.rot90(a, k=-1))))
           if len(chu) > 1 and (x1 - x0) > 1.3 * (y1 - y0)]   # bỏ chữ vốn nằm ngang (lượt đầu đã đọc) và nét đơn nhận nhầm
    ra = []
    for x0, y0, x1, y1, chu, tin in luot1:
        dung = len(chu) > 1 and (y1 - y0) > 1.2 * (x1 - x0)
        # chữ ghi dọc: lượt xoay đọc chuẩn hơn (đo: lượt đầu đọc "800" thành "80"), có thì bỏ bản lượt đầu;
        # không có thì giữ nhưng đánh dấu ? để AI soát trên ảnh
        if dung and any(x0 <= cx <= x1 and y0 <= cy <= y1 for cx, cy, _, _ in doc):
            continue
        ra.append(((x0 + x1) / 2 / rong, (y0 + y1) / 2 / cao, (y1 - y0) / cao, chu, dung, dung or tin < OCR_NGO))
    return ra + [(cx / rong, cy / cao, 0.0, chu, True, tin < OCR_NGO) for cx, cy, chu, tin in doc]


def _xep_dong(chu: list, x0: float, y0: float, x1: float, y1: float) -> str:
    """Xếp chữ OCR của một vùng thành dòng từ trên xuống, trái sang phải; vị trí đổi về tỉ lệ 0-1 trên TRANG."""
    if not chu:
        return ""
    chu = sorted(chu, key=lambda c: c[1])
    cao = sorted(c[2] for c in chu if not c[4]) or [0.01]
    nguong = cao[len(cao) // 2] * 0.6   # cùng dòng khi lệch dưới 0,6 chiều cao chữ
    dong, y_dong = [], None
    for c in chu:
        if y_dong is None or c[1] - y_dong > nguong:
            dong.append([])
        y_dong = c[1]
        dong[-1].append(c)
    ra = []
    for d in dong:
        d.sort(key=lambda c: c[0])
        ra.append(f"{y0 + d[0][1] * (y1 - y0):.2f}: " + " | ".join(
            f"{x0 + cx * (x1 - x0):.2f} {t}{'↕' if doc else ''}{'?' if ngo else ''}" for cx, _, _, t, doc, ngo in d))
    return "\n".join(ra)


def _ocr_vung(pg, x0: float, y0: float, x1: float, y1: float) -> str | None:
    """Chữ máy đọc được trong một vùng của trang, kèm dòng đầu ghi độ phân giải; None nếu máy chưa cài OCR."""
    may = _may_ocr()
    if not may:
        return None
    w, h = pg.get_size()
    scale = min(OCR_DPI / 72, OCR_MAX_PX / max((x1 - x0) * w, (y1 - y0) * h))
    with _KHOA_OCR:
        anh = pg.render(scale=scale, crop=(x0 * w, (1 - y1) * h, (1 - x1) * w, y0 * h)).to_pil()
        dong = _xep_dong(_doc_ocr(anh, may), x0, y0, x1, y1)
    dpi = round(scale * 72)
    thap = " Vùng rộng nên số nhỏ có thể sót: cần chắc thì gọi lại với vùng nhỏ hơn." if dpi < 150 else ""
    return f"(OCR ở {dpi} dpi.{thap})\n" + (dong or "(máy không thấy chữ nào trong vùng này)")


def phong_to(pdf_path: str, trang: int, vung, dpi: int, ws_dir) -> str:
    """Xuất PNG một vùng của trang ở độ phân giải cao để đọc số nhỏ; trả lời cho AI kèm đường dẫn ảnh
    và chữ máy đọc được (OCR) trong vùng đó nếu máy có cài."""
    import pypdfium2 as pdfium
    p = Path(str(pdf_path).strip().strip('"'))
    if p.suffix.lower() != ".pdf" or not p.is_file():
        raise ValueError(f"không thấy tệp PDF '{pdf_path}'")
    x0, y0, x1, y1 = _vung(vung)
    pdf = pdfium.PdfDocument(str(p))
    try:
        n = len(pdf)
        if not 1 <= int(trang) <= n:
            raise ValueError(f"trang {trang} không có, PDF có {n} trang")
        pg = pdf[int(trang) - 1]
        w, h = pg.get_size()   # điểm (1/72 inch), đã tính xoay trang
        scale = min(max(int(dpi or DPI_PHONG), 72), 600) / 72
        scale = min(scale, MAX_PX / max((x1 - x0) * w, (y1 - y0) * h))   # chặn ảnh quá lớn: tốn token mà AI cũng thu nhỏ lại
        out = thu_muc(p, ws_dir) / f"vung_t{int(trang):03d}_{x0:.2f}-{y0:.2f}-{x1:.2f}-{y1:.2f}_{round(scale * 72)}.png"
        if not out.is_file():
            # crop của pdfium tính theo điểm, cắt từ mép trái, dưới, phải, trên của trang đã xoay
            anh = pg.render(scale=scale, crop=(x0 * w, (1 - y1) * h, (1 - x1) * w, y0 * h)).to_pil()
            tam = out.with_suffix(".tmp")
            anh.save(tam, format="PNG")
            tam.replace(out)
        tep_ocr = out.with_suffix(".ocr.txt")   # cùng vùng thì dùng lại, khỏi đọc lần nữa
        if not co_ocr():
            ocr = None
        elif tep_ocr.is_file():
            ocr = tep_ocr.read_text(encoding="utf-8")
        else:
            ocr = _ocr_vung(pg, x0, y0, x1, y1)
            if ocr:
                tep_ocr.write_text(ocr, encoding="utf-8")
    finally:
        pdf.close()
    dau = f"Ảnh phóng to trang {trang}, vùng {x0:.2f},{y0:.2f} -> {x1:.2f},{y1:.2f} ({round(scale * 72)} dpi): {out}\n"
    if not ocr:
        return dau + "Mở ảnh này bằng công cụ xem ảnh (Claude: Read; Codex: view_image; AI khác: công cụ xem tệp của mình) rồi đọc số."
    return (dau + "Chữ máy đọc được trong vùng. Mỗi dòng: `y: x chữ | x chữ`, x và y là vị trí trên TRANG (tỉ lệ 0-1 từ góc "
            "trên-trái, dùng lại được làm vung); ↕ = chữ ghi dọc; ? = máy không chắc; chữ tiếng Việt có thể sai dấu. "
            f"{ocr}\n"
            "Cách dùng: lấy SỐ từ bản OCR này. Mở ảnh (Claude: Read; Codex: view_image; AI khác: công cụ xem tệp của mình) "
            "khi cần biết số thuộc chi tiết nào hoặc để đối chiếu; không xem được ảnh thì ghép số theo vị trí x, y và ghi "
            "rõ là chưa đối chiếu ảnh. Số có dấu ?, số bị thiếu, hoặc ảnh và OCR lệch nhau: phóng to vùng nhỏ hơn quanh vị trí đó "
            "rồi mới kết luận, không đoán.")


# Dấu hiệu ký tự mã TCVN3 thuần (không xuất hiện trong tiếng Việt Unicode, trừ ×, Ø, ®) khi trích chữ thô
_NGHI_TCVN3 = re.compile(r"[¡¢£¤¥¦§¨©ª«¬µ¶·¸¹»¼½¾ÆÇËÎÏÐÑÖÜÞßäåæëîïñö÷üþ]")


def pdfcraft_cli() -> Path | None:
    """Trả về đường dẫn pdfcraft-cli.exe khi plugin PdfCraft đang bật trong Kuro và đã cài trên máy."""
    if not goi.da_bat("pdfcraft"):
        return None
    roots = [
        Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Programs" / "PdfCraft",
        *[Path(x) / "PdfCraft" for x in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")) if x],
    ]
    for r in roots:
        if r.is_dir():
            hit = next(r.rglob("pdfcraft-cli.exe"), None)
            if hit:
                return hit
    w = shutil.which("pdfcraft-cli.exe") or shutil.which("pdfcraft-cli")
    return Path(w) if w else None


def _chay_pdfcraft(cli: Path, args: list[str], timeout: int = 60) -> str:
    r = subprocess.run(
        [str(cli), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if r.returncode != 0:
        err = (r.stderr or r.stdout or f"mã thoát {r.returncode}").strip().splitlines()[-1]
        raise RuntimeError(f"pdfcraft-cli lỗi: {err}")
    return r.stdout


def _doc_bang_pdfcraft(cli: Path, p: Path, out: Path) -> tuple[int, int, list[list[str]]]:
    """Đọc số trang, xuất ảnh PNG từng trang và trích chữ bằng PdfCraft CLI."""
    info = json.loads(_chay_pdfcraft(cli, ["info", str(p)], timeout=30))
    n = int(info.get("pages") or info.get("pdf_pages") or 0)
    if n <= 0:
        raise RuntimeError("PdfCraft không đọc được số trang PDF.")
    m = min(n, MAX_TRANG)
    dpi = str(72 * SCALE)
    for i in range(m):
        anh = out / f"trang_{i + 1:03d}.png"
        if not anh.is_file():
            tam = out / f"_tmp_trang_{i + 1:03d}.png"
            try:
                _chay_pdfcraft(cli, ["render", str(p), "--page", str(i + 1), "--dpi", dpi, "--out", str(tam)], timeout=45)
                tam.replace(anh)
            finally:
                tam.unlink(missing_ok=True)
    raw_txt = _chay_pdfcraft(cli, ["text", str(p)], timeout=90)
    pages_raw = raw_txt.split("\f")
    trang_chu = [[d.strip() for d in (pages_raw[i] if i < len(pages_raw) else "").splitlines() if d.strip()] for i in range(m)]
    # Bản vẽ CAD cũ dùng font TCVN3: nếu chữ trích thô có mã TCVN3, dùng bộ đổi theo tên font của pypdfium2
    mau_chu = "\n".join(d for t in trang_chu[:5] for d in t)[:2000]
    if mau_chu and _NGHI_TCVN3.search(mau_chu):
        try:
            import pypdfium2 as pdfium
            pdf = pdfium.PdfDocument(str(p))
            try:
                trang_chu = [_chu_trang(pdf[i]) for i in range(min(m, len(pdf)))]
            finally:
                pdf.close()
        except Exception:
            pass
    return n, m, trang_chu


def _ve_trang_rust(p: Path, out: Path, m: int) -> subprocess.Popen | None:
    """Bật vo/kuro-vo.exe xuất ảnh nhiều trang cùng lúc (specs/020). Hỏng thì thôi: bên gọi vẽ nốt trang còn thiếu bằng Python."""
    try:
        import pypdfium2_raw
        dll = Path(pypdfium2_raw.__file__).with_name("pdfium.dll")
        return subprocess.Popen(
            [str(chon_vo.ban_sao(Path(__file__).resolve().parent.parent)), "ve-pdf", str(dll), str(p), str(out), str(m), str(SCALE)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (ImportError, OSError):
        return None


def _doc_bang_pdfium(p: Path, out: Path) -> tuple[int, int, list[list[str]]]:
    import pypdfium2 as pdfium   # đi kèm pdfplumber; nạp muộn để Kuro vẫn chạy khi máy chưa cài
    pdf = pdfium.PdfDocument(str(p))
    try:
        n = len(pdf)
        m = min(n, MAX_TRANG)
        ds_anh = [out / f"trang_{i + 1:03d}.png" for i in range(m)]
        ds_chu = [a.with_suffix(".chu") for a in ds_anh]
        # cùng tệp, cùng ngày sửa thì dùng lại ảnh và chữ đã xuất
        con = None if all(a.is_file() for a in ds_anh + ds_chu) else _ve_trang_rust(p, out, m)
        if con:
            con.wait()
        # Rust trích chữ cùng lúc xuất ảnh, nhiều trang một lượt; trang nào nó không ghi được thì trích ở đây như cũ
        trang_chu = [_chu_trang(pdf[i]) if (chu := _chu_rust(t)) is None else chu for i, t in enumerate(ds_chu)]
        for i, anh in enumerate(ds_anh):
            if not anh.is_file():
                tam = anh.with_suffix(".tmp")
                pdf[i].render(scale=SCALE).to_pil().save(tam, format="PNG")
                tam.replace(anh)
    finally:
        pdf.close()
    return n, m, trang_chu


def doc(p: Path, ws_dir) -> str:
    out = thu_muc(p, ws_dir)
    cong_cu = ""
    cli = pdfcraft_cli()
    if cli:
        try:
            n, m, trang_chu = _doc_bang_pdfcraft(cli, p, out)
            cong_cu = "PdfCraft"
        except Exception:
            n, m, trang_chu = _doc_bang_pdfium(p, out)
    else:
        n, m, trang_chu = _doc_bang_pdfium(p, out)
    toan_bo = gop_trang(trang_chu)
    (out / "chu.txt").write_text(toan_bo, encoding="utf-8")
    cat = toan_bo[:MAX_CHU] + (f"\n... (còn nữa, xem {out / 'chu.txt'})" if len(toan_bo) > MAX_CHU else "")
    thieu = f" Chỉ xuất {m}/{n} trang đầu." if m < n else ""
    tieu_de = f"[Kuro đã mở sẵn PDF bằng {cong_cu}: {p} - {n} trang]" if cong_cu else f"[Kuro đã mở sẵn PDF: {p} - {n} trang]"
    ghi_chu_pm = (
        "- PdfCraft đang bật làm công cụ xử lý PDF mặc định: cần trích trang, gộp, tách, xoay, xóa trang, chú thích hay "
        "tìm chữ trong PDF hãy dùng MCP `pdfcraft` hoặc `pdfcraft-cli` (không dùng OCR của PdfCraft cho PDF quét tiếng Việt).\n"
    ) if cong_cu == "PdfCraft" else ""
    return (f"\n\n{tieu_de}\n"
            f"- Ảnh từng trang (PNG 144 dpi): {out}\\trang_001.png ... trang_{m:03d}.png.{thieu}\n"
            f"{ghi_chu_pm}"
            "- Số kích thước, bảng thống kê trên bản vẽ CAD thường là nét vẽ nên KHÔNG có trong phần chữ dưới đây: "
            "muốn bóc khối lượng phải mở ẢNH trang đó và đọc số trên ảnh, không đoán. Mở ảnh thẳng bằng công cụ xem "
            "ảnh (Claude: Read; Codex: view_image; AI khác: công cụ xem tệp của mình), không cần liệt kê danh sách công cụ. Chỉ mở trang cần cho việc "
            "đang làm (mỗi ảnh ~4k token). Ghi rõ số trang và tên hình chiếu cho mỗi con số.\n"
            + ("- Đọc số (kích thước, bảng thống kê): gọi công cụ phong_to_pdf (pdf, trang, vung = x0,y0,x1,y1 tỉ lệ 0-1 "
               "từ góc trên-trái; cả trang là 0,0,1,1). Công cụ trả về ảnh 300 dpi của vùng VÀ chữ máy đọc được (OCR) kèm "
               "vị trí: lấy số từ bản OCR rồi đối chiếu với ảnh, chỗ lệch hoặc có dấu ? thì phóng to vùng nhỏ hơn, không "
               "đoán. Bảng nhiều số thì đọc bản OCR trước, đỡ phải mở nhiều ảnh.\n" if co_ocr() else
               "- Số nhỏ, mờ, bảng thống kê dày chữ: gọi công cụ phong_to_pdf (pdf, trang, vung = x0,y0,x1,y1 tỉ lệ 0-1 "
               "từ góc trên-trái) để có ảnh 300 dpi đúng vùng đó, không đoán số.\n") +
            "- Bóc xong mỗi bảng khối lượng: gọi luu_khoi_luong để ghi ra Excel trong dự án (không mất số khi nén "
            "ngữ cảnh hay đổi AI), báo đường dẫn tệp cho người dùng.\n"
            f"- Chữ trích được (TCVN3 đã đổi sang Unicode):\n{cat}")


def gop_trang(trang_chu: list[list[str]]) -> str:
    """Ghép chữ các trang; dòng lặp ở nhiều trang (khung tên, ô ký) chỉ ghi một lần ở đầu: bản vẽ 59 trang giảm 59%."""
    import collections
    dem = collections.Counter(d for t in trang_chu for d in set(t))
    lap = [d for d, c in dem.items() if c >= max(3, len(trang_chu) * 0.3)]
    bo = set(lap)
    phan = [f"--- Lặp lại ở nhiều trang (khung tên, ghi chú chung) ---\n" + "\n".join(lap)] if lap else []
    phan += [f"--- Trang {i + 1} ---\n" + "\n".join(d for d in t if d not in bo) for i, t in enumerate(trang_chu)]
    return "\n".join(phan)


def khoi(text: str, ws_dir, da_gui: set | None = None) -> str:
    """Phần nối thêm vào câu hỏi gửi AI cho mọi PDF có trong tin nhắn; không có PDF thì chuỗi rỗng.
    da_gui: các PDF đã trích trong hội thoại AI này; nhắc lại đường dẫn thì chỉ gửi một dòng trỏ tới chu.txt (đỡ token)."""
    ra = []
    for p in tim_pdf(text):
        try:
            khoa = str(thu_muc(p, ws_dir))   # theo tệp + cỡ + ngày sửa: tệp đổi thì trích lại
            if da_gui is not None and khoa in da_gui:
                ra.append(f"\n\n[PDF {p}: Kuro đã trích ở lượt trước của hội thoại này nên không gửi lại. "
                          f"Cần xem lại chữ thì đọc {khoa}\\chu.txt; ảnh từng trang ở cùng thư mục.]")
                continue
            ra.append(doc(p, ws_dir))
            if da_gui is not None:
                da_gui.add(khoa)
        except ImportError:
            ra.append(f"\n\n[Kuro chưa mở được PDF {p}: máy thiếu thư viện pypdfium2, chạy setup.bat để cài]")
        except Exception as e:   # PDF hỏng/có mật khẩu: báo cho AI biết, không làm hỏng cả lượt chat
            ra.append(f"\n\n[Kuro không mở được PDF {p}: {e}]")
    return "".join(ra)
