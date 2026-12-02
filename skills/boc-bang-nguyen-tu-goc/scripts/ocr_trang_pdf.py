# -*- coding: utf-8 -*-
"""OCR cac trang PDF scan, giu toa do, gom thanh dong theo toa do y, do dong bi sot.

Dung o Buoc 6 (doc bang tu anh) va Buoc 3-4 (kiem tong, do sot). Chay nen duoc: ~10-15 giay moi trang A3 o 200 dpi.
LUU Y: RapidOCR ban mac dinh doc dung SO va MA nhung hay MAT DAU tieng Viet; ten tieng Viet lay tu chu nhung hoac doc anh.
Vi du:
  python ocr_trang_pdf.py ban_ve.pdf --trang 44 48 -o ocr.json
  python ocr_trang_pdf.py ban_ve.pdf --trang 44 --vung 0.55,0.45,1,0.9 --dpi 400 --dong
Toa do trong JSON la pixel o he 'dpi' da chon, goc tren-trai trang (neu co --vung thi cong lai goc vung).
Can: pymupdf, numpy, rapidocr-onnxruntime.
"""
import argparse, json, statistics, sys


def gom_dong(items, ytol):
    its = []
    for b, t, s in items:
        xs = b[0::2]; ys = b[1::2]
        its.append((sum(ys) / 4, min(xs), t))
    its.sort()
    out = []
    for y, x, t in its:
        if out and abs(out[-1][0] - y) < ytol:
            out[-1][1].append((x, t))
        else:
            out.append([y, [(x, t)]])
    return [(round(y), sorted(c)) for y, c in out]


def do_sot(dong, he_so=1.6):
    ys = [y for y, _ in dong]
    if len(ys) < 4:
        return []
    kc = [b - a for a, b in zip(ys, ys[1:])]
    tv = statistics.median(kc)
    return [{'sau_dong_y': ys[i], 'ti_le_khoang_cach': round(k / tv, 1)} for i, k in enumerate(kc) if k > he_so * tv]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('pdf')
    ap.add_argument('--trang', nargs='+', type=int, required=True, help='so trang (tu 1)')
    ap.add_argument('--dpi', type=int, default=200)
    ap.add_argument('--vung', help='x0,y0,x1,y1 ti le 0-1 tinh tu goc tren-trai')
    ap.add_argument('--ytol', type=float, default=12, help='nguong gom dong (pixel)')
    ap.add_argument('--dong', action='store_true', help='in cac dong da gom')
    ap.add_argument('-o', '--ra', help='ghi JSON')
    a = ap.parse_args()
    import fitz, numpy as np
    from rapidocr_onnxruntime import RapidOCR
    ocr = RapidOCR(box_thresh=0.3, unclip_ratio=2.0, text_score=0.3)
    d = fitz.open(a.pdf); kq = {}
    for tr in a.trang:
        p = d[tr - 1]; clip = None; ox = oy = 0.0
        if a.vung:
            x0, y0, x1, y1 = [float(v) for v in a.vung.split(',')]
            w, h = p.rect.width, p.rect.height
            clip = fitz.Rect(x0 * w, y0 * h, x1 * w, y1 * h)
            ox, oy = clip.x0 * a.dpi / 72, clip.y0 * a.dpi / 72
        pix = p.get_pixmap(dpi=a.dpi, clip=clip)
        im = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)[:, :, :3]
        r, _ = ocr(im)
        items = []
        for b, t, s in (r or []):
            bb = []
            for pt in b:
                bb += [round(float(pt[0]) + ox, 1), round(float(pt[1]) + oy, 1)]
            items.append([bb, t, round(float(s), 3)])
        dong = gom_dong(items, a.ytol)
        kq[str(tr)] = {'dpi': a.dpi, 'vung': a.vung, 'so_muc': len(items), 'items': items, 'nghi_sot_dong': do_sot(dong)}
        print('trang', tr, '-', len(items), 'muc,', len(dong), 'dong, nghi sot:', kq[str(tr)]['nghi_sot_dong'], flush=True)
        if a.dong:
            for y, c in dong:
                print('  y=%d | %s' % (y, ' | '.join('%d:%s' % (x, t) for x, t in c)))
    if a.ra:
        json.dump(kq, open(a.ra, 'w', encoding='utf-8'), ensure_ascii=False)
        print('Da ghi', a.ra)


if __name__ == '__main__':
    sys.exit(main())
