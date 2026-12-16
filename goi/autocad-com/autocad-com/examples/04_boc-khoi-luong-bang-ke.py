# -*- coding: utf-8 -*-
"""Vi du 04: boc va soat moi bang ke vat tu trong ban ve dang mo, xuat Excel (CHI DOC ban ve).

Chay:
    python examples/04_boc-khoi-luong-bang-ke.py "ten-file" [duong-dan.xlsx] [ten-block-khung-ten]
Excel gom 3 sheet: Tong hop (moi bang mot dong), Soat chi tiet (tung dong), Can xem lai (loi).
Neu ban ve co khung ten la block co thuoc tinh, truyen ten block de gan bang vao to ban ve.
"""
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from acadcom import Acad, read, bom  # noqa: E402

cad = Acad()
doc = cad.find(sys.argv[1]) if len(sys.argv) > 1 else cad.active
out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.cwd() / f"khoi-luong-{Path(doc.Name).stem}.xlsx"
frame_block = tuple(sys.argv[3:]) or ()

print("Dang doc bang trong:", doc.Name)
tabs = read.tables(doc)
frames = read.title_blocks(doc, frame_block) if frame_block else []
print(f"Thay {len(tabs)} bang, {len(frames)} khung ten")

wb = Workbook()
H = Font(bold=True, color="FFFFFF")
FILL = PatternFill("solid", fgColor="1F4E78")
WARN = PatternFill("solid", fgColor="FFF2CC")


def head(ws, cols, widths):
    ws.append(cols)
    for i, w in enumerate(widths, 1):
        c = ws.cell(ws.max_row, i)
        c.font, c.fill = H, FILL
        c.alignment = Alignment(wrap_text=True)
        ws.column_dimensions[c.column_letter].width = w


s1 = wb.active
s1.title = "Tong hop"
head(s1, ["Bảng", "Handle", "Tờ bản vẽ", "Dòng đầu bảng", "Tổng ghi (kg)", "Cộng lại các dòng (kg)", "Số nhận xét"],
     [6, 10, 30, 40, 14, 16, 10])
s2 = wb.create_sheet("Soat chi tiet")
head(s2, ["Bảng", "Dòng", "Mô tả", "Dày", "Rộng", "Dài", "SL", "KL chi tiết ghi", "KL tổng ghi", "KL chi tiết tính lại", "Nhận xét"],
     [6, 6, 30, 7, 8, 9, 6, 12, 12, 12, 60])
s3 = wb.create_sheet("Can xem lai")
head(s3, ["Bảng", "Handle", "Dòng", "Hạng mục", "Nội dung"], [6, 10, 6, 28, 90])

so_bang = 0
for k, t in enumerate(tabs, 1):
    res = bom.check_table(t["rows"])
    if not res["la_bang_ke"]:
        continue
    so_bang += 1
    f = read.frame_of(t["x"], t["y"], frames)
    to = " | ".join(v for v in f["attrs"].values() if v.strip())[:60] if f else ""
    s1.append([k, t["handle"], to, t["rows"][0][0], res["tong_ghi"], round(res["tong_cong"], 2), len(res["nhan_xet"])])
    for it in res["items"]:
        s2.append([k, it["dong"], it["mo_ta"], it["day"], it["rong"], it["dai"], it["sl"], it["kct"], it["ktg"],
                   round(it["tinh_lai"], 2) if it["tinh_lai"] else None, it["nhan_xet"]])
        if it["nhan_xet"]:
            for c in s2[s2.max_row]:
                c.fill = WARN
    for dong, muc, nd in res["nhan_xet"]:
        s3.append([k, t["handle"], dong, muc, nd])
        print(f"  Bang {k} dong {dong}: {muc}: {nd}")

wb.save(out)
print(f"\n{so_bang} bang ke, {s3.max_row - 1} diem can xem lai. Da ghi: {out}")
