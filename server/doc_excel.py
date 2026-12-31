"""Đọc Excel nhanh (xlsx, xlsm, xls, xlsb), chỉ đọc giá trị đã tính, không ghi. Lõi Rust: vo/src/doc_excel.rs (specs/017 phần C).

Trong script:  sys.path.insert(0, os.environ["KURO_ROOT"] + "/server"); from doc_excel import ds_sheet, doc
  ds_sheet(tep)                 -> [{"ten": "KL", "vung": "A1:H120", "so_o": 812}, ...]
  doc(tep, "KL", "B5:H40")      -> [(5, {"B": "Bê tông", "H": 12.5}), ...]   số dòng và chữ cột đúng như Excel, bỏ ô trống
Gõ lệnh:  python doc_excel.py <tệp> [trang tính] [vùng]
"""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import chon_vo

GOC = Path(__file__).resolve().parent.parent


def _rust(*doi_so: str) -> list | None:
    try:
        r = subprocess.run([str(chon_vo.ban_sao(GOC)), "doc-excel", *doi_so], capture_output=True, stdin=subprocess.DEVNULL,
                           timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return [json.loads(x) for x in r.stdout.splitlines()] if r.returncode == 0 else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _python(tep: str, sheet: str | None):
    """Đường lui: cùng khuôn với Rust nhưng giá trị đã là kiểu Python. Trả {tên trang: [(dòng, {cột: giá trị})]}."""
    if tep.lower().endswith(".xls"):
        import xlrd
        wb = xlrd.open_workbook(tep)
        doi = {xlrd.XL_CELL_DATE: lambda v: _ngay(v, "d", wb.datemode), xlrd.XL_CELL_BOOLEAN: bool,
               xlrd.XL_CELL_ERROR: lambda v: xlrd.error_text_from_code.get(v, "#N/A"),
               xlrd.XL_CELL_NUMBER: lambda v: int(v) if v.is_integer() and abs(v) < 1e15 else v}
        for ws in [wb.sheet_by_name(sheet)] if sheet else wb.sheets():
            yield ws.name, [(i + 1, {j + 1: doi.get(c.ctype, lambda v: v)(c.value) for j, c in enumerate(ws.row(i)) if c.value != ""})
                            for i in range(ws.nrows)]
        return
    import openpyxl
    wb = openpyxl.load_workbook(tep, read_only=True, data_only=True)
    try:
        for ten in [sheet] if sheet else wb.sheetnames:
            ws = wb[ten]
            yield ten, [(i, {j: v for j, v in enumerate(d, 1) if v not in (None, "")})
                        for i, d in enumerate(ws.iter_rows(min_row=1, min_col=1, values_only=True) if hasattr(ws, "iter_rows") else (), 1)]
    finally:
        wb.close()


def _ngay(v, kieu: str, he_1904: bool = False):
    from openpyxl.utils.datetime import MAC_EPOCH, WINDOWS_EPOCH, from_excel
    if kieu == "i":
        return dt.datetime.fromisoformat(v)
    return from_excel(v, MAC_EPOCH if he_1904 else WINDOWS_EPOCH, timedelta=kieu == "t")


def ds_sheet(tep) -> list[dict]:
    from openpyxl.utils import get_column_letter as cot
    ds = _rust(str(tep))
    if ds is None:
        ds = []
        for ten, dong in _python(str(tep), None):
            co = [(i, j) for i, o in dong for j in o]
            ds.append([ten, *(f(x[k] for x in co) for f in (min, max) for k in (0, 1)), len(co)] if co else [ten, 1, 1, 1, 1, 0])
    return [{"ten": t, "vung": f"{cot(c0)}{d0}:{cot(c1)}{d1}" if n else "", "so_o": n} for t, d0, c0, d1, c1, n in ds]


def doc(tep, sheet: str, vung: str = "") -> list[tuple[int, dict]]:
    from openpyxl.utils import get_column_letter as cot, range_boundaries
    c0, d0, c1, d1 = [x or m for x, m in zip(range_boundaries(vung) if vung else (None,) * 4, (1, 1, 1 << 20, 1 << 21))]
    ds = _rust(str(tep), sheet)
    try:
        dong = None if ds is None else [(i, {j: _ngay(v, k) if k else v for j, k, v in o}) for i, o in ds if d0 <= i <= d1]
    except (ValueError, OverflowError):
        dong = None
    if dong is None:
        dong = next(_python(str(tep), sheet))[1]
    ra = [(i, {cot(j): v for j, v in o.items() if c0 <= j <= c1}) for i, o in dong if d0 <= i <= d1]
    return [x for x in ra if x[1]]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for x in doc(*sys.argv[1:4]) if len(sys.argv) > 2 else ds_sheet(sys.argv[1]):
        print(json.dumps(x, ensure_ascii=False, default=str))
