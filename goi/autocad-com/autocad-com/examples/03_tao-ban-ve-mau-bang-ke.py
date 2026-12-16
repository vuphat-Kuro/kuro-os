# -*- coding: utf-8 -*-
"""Vi du 03: tao ban ve moi co 2 bang ke vat tu mau de tap boc khoi luong (vi du 04).

Bang mau co cai san 4 loi de vi du 04 bat:
  - mot dong ghi sai khoi luong 1 chi tiet
  - mot dong mo ta khac cot quy cach
  - mot dong tong khac So luong x KL chi tiet
  - dong tong cua bang ghi lech so voi cong cac dong
Chay: python examples/03_tao-ban-ve-mau-bang-ke.py
"""
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from acadcom import Acad, retry, vec  # noqa: E402

RHO = 7.85e-6
HEAD = ["TT", "Mô tả", "Dày (mm)", "Rộng (mm)", "Dài (mm)", "Số lượng", "KL chi tiết (kg)", "KL tổng (kg)", "Vật liệu"]
WIDTH = [600, 3200, 1100, 1100, 1300, 1100, 1500, 1500, 1200]


def plate(tt, t, w, l, n, desc=None, kct=None, ktg=None):
    k = round(t * w * l * RHO, 2) if kct is None else kct
    g = round(k * n, 2) if ktg is None else ktg
    return [str(tt), desc or f"PL{t}x{w}x{l}", str(t), str(w), str(l), f"{n:02d}", f"{k:.2f}", f"{g:.2f}", "SS400"]


BANG = {
    "BẢNG KÊ DẦM CHÍNH MẪU (1 DẦM)": [
        plate(1, 12, 500, 12000, 1),
        plate(2, 8, 900, 12000, 2),
        plate(3, 12, 500, 12000, 1),
        plate(4, 6, 160, 880, 24, kct=7.00),                    # loi: KL chi tiet sai (dung 6.63)
        plate(5, 10, 200, 300, 4, desc="PL10x200x350"),         # loi: mo ta khac quy cach
        plate(6, 16, 300, 400, 2, ktg=40.00),                   # loi: tong khac SL x KL
    ],
    "BẢNG KÊ DẦM BIÊN MẪU (1 DẦM)": [
        plate(1, 10, 300, 2400, 1),
        plate(2, 8, 420, 2400, 2),
        plate(3, 6, 200, 420, 3),
        plate(4, 14, 200, 200, 4),
    ],
}

cad = Acad()
cad.new_drawing()
cad.text_font("Arial")
cad.layer("BANG-KE", 7)
y = 0.0
for ti, (title, rows) in enumerate(BANG.items()):
    nrow = len(rows) + 3  # tieu de, dong cot, du lieu, dong tong
    tb = retry(lambda: cad.ms.AddTable(vec(0, y, 0), nrow, len(HEAD), 450, 1200))
    for c, w in enumerate(WIDTH):
        retry(lambda: tb.SetColumnWidth(c, w))
    retry(lambda: tb.SetText(0, 0, title))
    for c, h in enumerate(HEAD):
        retry(lambda: tb.SetText(1, c, h))
    total = 0.0
    for r, row in enumerate(rows, start=2):
        for c, v in enumerate(row):
            retry(lambda: tb.SetText(r, c, v))
        total += float(row[7])
    if ti == 0:
        total += 25.0  # loi: dong tong ghi lech 25 kg
    retry(lambda: tb.SetText(nrow - 1, 0, "Tổng khối lượng"))
    retry(lambda: tb.SetText(nrow - 1, 7, f"{total:.2f}"))
    y -= nrow * 450 + 2000
cad.zoom_all()
print("Da tao ban ve mau voi", len(BANG), "bang ke:", cad.doc.Name)
print("Tiep theo: python examples/04_boc-khoi-luong-bang-ke.py", cad.doc.Name.replace(".dwg", ""))
