# -*- coding: utf-8 -*-
"""So hai tep PDF (hai dot ban ve) theo tung trang: ma bam, so trang, do lech anh.

Dung o Buoc 1-2 khi hai tep cung ten/cung loai nhung nghi la hai dot khac nhau.
KHONG tin 'Lan xuat ban/Lan chinh sua' tren khung ten: hai tep co the cung 01/00 ma noi dung bang khac nhau.
Ket qua cho biet trang nao khac; noi dung khac gi phai doc bang mat/OCR o trang do (ocr_trang_pdf.py).
Vi du:
  python so_hai_pdf.py A.pdf B.pdf -o so.json
  python so_hai_pdf.py A.pdf B.pdf --dpi 100 --nguong 0.002
Can: pymupdf, numpy.
"""
import argparse, hashlib, json, sys


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('a'); ap.add_argument('b')
    ap.add_argument('--dpi', type=int, default=100)
    ap.add_argument('--nguong', type=float, default=0.002, help='ti le diem anh khac (>) coi la trang khac')
    ap.add_argument('--do-sang', type=int, default=40, help='chenh lech muc xam coi la diem khac')
    ap.add_argument('-o', '--ra')
    a = ap.parse_args()
    import fitz, numpy as np
    A = fitz.open(a.a); B = fitz.open(a.b)
    kq = {'a': a.a, 'b': a.b, 'sha256_a': sha(a.a), 'sha256_b': sha(a.b), 'so_trang_a': len(A), 'so_trang_b': len(B), 'trang': []}
    kq['trung_ma_bam'] = kq['sha256_a'] == kq['sha256_b']
    print('Ma bam trung:', kq['trung_ma_bam'], '| so trang', len(A), len(B))
    if kq['trung_ma_bam']:
        print('Hai tep giong het nhau.')
    else:
        def img(p):
            px = p.get_pixmap(dpi=a.dpi, colorspace=fitz.csGRAY)
            return np.frombuffer(px.samples, dtype=np.uint8).reshape(px.h, px.w).astype(float)
        cacheB = {}
        for i, pa in enumerate(A, 1):
            IA = img(pa); best = None
            for j, pb in enumerate(B, 1):
                if j not in cacheB:
                    cacheB[j] = img(pb)
                IB = cacheB[j]
                if IB.shape != IA.shape:
                    continue
                dtb = float(np.abs(IA - IB).mean())
                if best is None or dtb < best[1]:
                    best = (j, dtb)
            if best is None:
                kq['trang'].append({'trang_a': i, 'trang_b_gan_nhat': None, 'ghi_chu': 'khong co trang cung kho giay'}); continue
            tl = float((np.abs(IA - cacheB[best[0]]) > a.do_sang).mean())
            o = {'trang_a': i, 'trang_b_gan_nhat': best[0], 'sai_khac_tb': round(best[1], 3), 'ti_le_diem_khac': round(tl, 5), 'khac': tl > a.nguong}
            kq['trang'].append(o)
            print('A%d ~ B%d: diem khac %.3f%% %s' % (i, best[0], tl * 100, '<-- KHAC' if o['khac'] else ''), flush=True)
    if a.ra:
        json.dump(kq, open(a.ra, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Da ghi', a.ra)


if __name__ == '__main__':
    sys.exit(main())
