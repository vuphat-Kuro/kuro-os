"""Giả lập phần plugin xuất đối tượng (định dạng pldd/nguon_txt.py) từ một DXF, để kiểm lõi đọc tệp đối tượng mà không cần AutoCAD.
Dùng: python gia_lap_xuat_doi_tuong.py <ban_ve.dxf> <cau_hinh.json> <tep_ra.txt>"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'scripts'))
import ezdxf
import pldd_cli
from pldd import nguon_txt


def sach(t):
    return t.replace('\t', ' ').replace('\r', ' ').replace('\n', ' ')


def main(dxf, cau_hinh, ra):
    with open(cau_hinh, encoding='utf-8') as f:
        hs = pldd_cli.tai_ho_so(json.load(f)['ho_so_nhan_dang'])
    can = set(nguon_txt.cac_layer_can(hs))
    n = 0
    with open(ra, 'w', encoding='utf-8') as f:
        f.write('PLDD_DOI_TUONG 1\t%s\n' % dxf)
        for e in ezdxf.readfile(dxf).modelspace():
            ly, t = e.dxf.layer, e.dxftype()
            if ly not in can:
                continue
            if t == 'TEXT':
                f.write('T\t%s\t%r\t%r\t%s\n' % (ly, e.dxf.insert.x, e.dxf.insert.y, sach(e.dxf.text)))
            elif t == 'MTEXT':
                f.write('M\t%s\t%r\t%r\t%s\n' % (ly, e.dxf.insert.x, e.dxf.insert.y, sach(e.text)))
            elif t == 'LWPOLYLINE':
                f.write('P\t%s\t%d\t%d\t%s\n' % (ly, 1 if e.closed else 0, e.dxf.color, ';'.join('%r,%r' % (float(p[0]), float(p[1])) for p in e.get_points('xy'))))
            elif t == 'LINE':
                f.write('L\t%s\t%r\t%r\t%r\t%r\n' % (ly, e.dxf.start.x, e.dxf.start.y, e.dxf.end.x, e.dxf.end.y))
            elif t == 'CIRCLE':
                f.write('C\t%s\t%r\t%r\n' % (ly, e.dxf.center.x, e.dxf.center.y))
            else:
                continue
            n += 1
    print('Da xuat', n, 'doi tuong ->', ra)


if __name__ == '__main__':
    main(*sys.argv[1:4])
