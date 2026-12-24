"""Đọc tệp đối tượng do plugin AutoCAD xuất thẳng từ bản vẽ đang mở (không qua DXF), trả đối tượng có cùng giao diện
ezdxf mà các bộ đọc dcv, tdtn dùng (query, dxf.layer, dxf.insert, dxf.text, get_points, closed, ...).

Định dạng (UTF-8, mỗi dòng một đối tượng, ngăn bằng TAB; tọa độ là số thực dạng R của .NET, dấu chấm thập phân):
  PLDD_DOI_TUONG 1<TAB>đường dẫn bản vẽ
  T  layer  x  y  chữ            (TEXT, điểm chèn = điểm căn chỉnh thứ nhất như mã 10 của DXF)
  M  layer  x  y  nội dung        (MTEXT, nội dung thô)
  P  layer  kín(0/1)  màu ACI  x,y;x,y;...   (LWPOLYLINE)
  L  layer  x1  y1  x2  y2        (LINE)
  C  layer  x  y                  (CIRCLE, tâm)
Chữ đã thay TAB, xuống dòng bằng dấu cách khi xuất."""
from types import SimpleNamespace as NS

LOAI = {'T': 'TEXT', 'M': 'MTEXT', 'P': 'LWPOLYLINE', 'L': 'LINE', 'C': 'CIRCLE'}


class DoiTuong:
    def __init__(self, loai, dxf, text=None, pts=None, closed=False):
        self.loai, self.dxf, self.text, self._pts, self.closed = loai, dxf, text, pts, closed

    def dxftype(self):
        return self.loai

    def get_points(self, _fmt='xy'):
        return self._pts


class KhongGianMoHinh(list):
    def query(self, loai):
        return [e for e in self if e.loai == loai]


def _diem(x, y):
    return NS(x=float(x), y=float(y))


def doc(duong_dan):
    msp = KhongGianMoHinh()
    with open(duong_dan, encoding='utf-8-sig') as f:
        dau = f.readline()
        if not dau.startswith('PLDD_DOI_TUONG'):
            raise ValueError('Không phải tệp đối tượng của plugin: ' + duong_dan)
        for dong in f:
            p = dong.rstrip('\r\n').split('\t')
            k = p[0]
            if k == 'T':
                msp.append(DoiTuong('TEXT', NS(layer=p[1], insert=_diem(p[2], p[3]), text=p[4])))
            elif k == 'M':
                msp.append(DoiTuong('MTEXT', NS(layer=p[1], insert=_diem(p[2], p[3])), text=p[4]))
            elif k == 'P':
                pts = [tuple(float(v) for v in q.split(',')) for q in p[4].split(';') if q]
                msp.append(DoiTuong('LWPOLYLINE', NS(layer=p[1], color=int(p[3])), pts=pts, closed=p[2] == '1'))
            elif k == 'L':
                msp.append(DoiTuong('LINE', NS(layer=p[1], start=_diem(p[2], p[3]), end=_diem(p[4], p[5]))))
            elif k == 'C':
                msp.append(DoiTuong('CIRCLE', NS(layer=p[1], center=_diem(p[2], p[3]))))
    return msp


def cac_layer_can(hs):
    """Các layer bộ đọc cần, để plugin chỉ xuất đúng các layer này (bản vẽ lớn có hàng trăm nghìn đối tượng)."""
    out = set()

    def gom(v):
        if isinstance(v, str):
            out.add(v)
        elif isinstance(v, list):
            for x in v:
                gom(x)
        elif isinstance(v, dict):
            for x in v.values():
                gom(x)
    gom(hs.get('layer', {}))
    gom(hs.get('duong', {}))
    for v in hs.get('vat_lieu', {}).values():
        out.add(v['layer'])
    return sorted(out)
