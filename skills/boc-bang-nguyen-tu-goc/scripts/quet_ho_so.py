# -*- coding: utf-8 -*-
"""Quet ho so nguon (READ-ONLY): kich thuoc, ngay tep, SHA-256, so trang PDF, so trang co chu nhung / chi la anh scan, ten sheet Excel.

Dung o Buoc 1 cua quy trinh boc (hoi so va dot). Khong ghi gi vao thu muc nguon.
Vi du:
  python quet_ho_so.py "D:/ho so/BVTC" -r -o quet.json
  python quet_ho_so.py a.pdf b.xlsx --khong-hash
Can: PyMuPDF (pip install pymupdf) cho PDF; openpyxl cho Excel (tuy chon).
"""
import argparse, datetime, hashlib, json, os, sys

PDF_EXT = {'.pdf'}
XL_EXT = {'.xlsx', '.xlsm'}
KHAC = {'.docx', '.dwg', '.dxf', '.csv', '.ifc', '.mpp', '.zip'}


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def quet_pdf(path, mau_trang):
    try:
        import fitz
    except ImportError:
        return {'loi': 'Chua cai PyMuPDF: pip install pymupdf'}
    d = fitz.open(path)
    n = len(d); co_chu = 0; chi_anh = 0; mau = []
    for i, p in enumerate(d, 1):
        t = p.get_text().strip()
        if t:
            co_chu += 1
            if len(mau) < mau_trang:
                mau.append({'trang': i, 'chu': ' | '.join(t.split('\n')[:6])[:200]})
        elif p.get_images():
            chi_anh += 1
    kt = d[0].rect if n else None
    return {'so_trang': n, 'trang_co_chu_nhung': co_chu, 'trang_chi_la_anh': chi_anh,
            'kho_giay_trang_1_pt': [round(kt.width), round(kt.height)] if kt else None,
            'metadata': {k: v for k, v in d.metadata.items() if v}, 'mau_chu': mau}


def quet_xlsx(path):
    try:
        import openpyxl
    except ImportError:
        return {'loi': 'Chua cai openpyxl'}
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    return {'sheet': [{'ten': ws.title, 'dong': ws.max_row, 'cot': ws.max_column} for ws in wb.worksheets]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('duong_dan', nargs='+', help='tep hoac thu muc')
    ap.add_argument('-r', '--de-quy', action='store_true', help='quet thu muc con (mac dinh 1 cap)')
    ap.add_argument('-o', '--ra', help='ghi ket qua JSON vao tep nay')
    ap.add_argument('--khong-hash', action='store_true', help='bo qua SHA-256 (tep lon)')
    ap.add_argument('--mau-trang', type=int, default=3, help='so trang mau chu nhung moi PDF')
    a = ap.parse_args()
    ds = []
    for p in a.duong_dan:
        if os.path.isdir(p):
            if a.de_quy:
                for r, _, fs in os.walk(p):
                    ds += [os.path.join(r, f) for f in fs]
            else:
                ds += [os.path.join(p, f) for f in os.listdir(p) if os.path.isfile(os.path.join(p, f))]
        else:
            ds.append(p)
    kq = []
    for p in sorted(ds):
        e = os.path.splitext(p)[1].lower()
        if e not in PDF_EXT | XL_EXT | KHAC:
            continue
        st = os.stat(p)
        o = {'tep': os.path.basename(p), 'duong_dan': os.path.abspath(p), 'kich_thuoc_byte': st.st_size,
             'ngay_tep': datetime.datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d')}
        if not a.khong_hash:
            o['sha256'] = sha256(p)
        if e in PDF_EXT:
            o.update(quet_pdf(p, a.mau_trang))
        elif e in XL_EXT:
            o.update(quet_xlsx(p))
        kq.append(o)
        print('%s | %s | %s B | %s' % (o['tep'][:60], o.get('so_trang', ''), o['kich_thuoc_byte'], o['ngay_tep']), flush=True)
    if a.ra:
        json.dump(kq, open(a.ra, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Da ghi', a.ra)


if __name__ == '__main__':
    sys.exit(main())
