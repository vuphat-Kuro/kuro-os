"""Hàm hình học và tiện ích dùng chung cho các kiểu bản vẽ."""
import numpy as np
from shapely.geometry import LineString


def polys(geo, min_area=1e-6):
    """Các đa giác thành phần có diện tích lớn hơn min_area (bỏ đường, điểm sinh ra khi giao hình)."""
    if geo is None or geo.is_empty:
        return []
    return [g for g in getattr(geo, 'geoms', [geo]) if g.geom_type == 'Polygon' and g.area > min_area]


def day_toi_da(geo, n=41):
    """Chiều dày đứng lớn nhất của một hình (dây cung dọc dài nhất, dò n vị trí)."""
    if geo is None or geo.is_empty:
        return 0.0
    x0, y0, x1, y1 = geo.bounds
    if x1 - x0 < 1e-6:
        return 0.0
    m = 0.0
    for x in np.linspace(x0, x1, n):
        m = max(m, LineString([(x, y0 - 1), (x, y1 + 1)]).intersection(geo).length)
    return float(m)


def y_tai(pts, x, tol=1e-9):
    """Cao độ của đường gấp khúc pts tại hoành độ x; ngoài hai đầu thì lấy cao độ đầu gần nhất."""
    for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
        if abs(x2 - x1) > 1e-12 and min(x1, x2) - tol <= x <= max(x1, x2) + tol:
            return y1 + (y2 - y1) * (x - x1) / (x2 - x1)
    return pts[0][1] if x < pts[0][0] else pts[-1][1]


def doc_day(quy_tac):
    """Chiều dày lớp lần lượt từ trên xuống. Cú pháp '0.2' | '3@0.2,0.3' | [0.25, 0.15]; số cuối lặp mãi."""
    if isinstance(quy_tac, (list, tuple)):
        ds = [float(v) for v in quy_tac]
    else:
        ds = []
        for tp in str(quy_tac).split(','):
            n, _, v = tp.rpartition('@')
            ds += [float(v)] * (int(n) if n else 1)
    assert ds and all(d > 0 for d in ds), f'Chiều dày lớp không hợp lệ: {quy_tac}'
    i = 0
    while True:
        yield ds[min(i, len(ds) - 1)]
        i += 1


def kl_trung_binh(ds, f, km=lambda it: it['km']):
    """Khối lượng theo trung bình mặt cắt: sum((S_i + S_i+1)/2 * (km_i+1 - km_i)); f(it) trả diện tích tại TN."""
    return sum((f(a) + f(b)) / 2 * (km(b) - km(a)) for a, b in zip(ds[:-1], ds[1:]))


def fmt_km(km_val):
    k = int(km_val // 1000)
    return f'Km{k}+{km_val - k * 1000.0:06.2f}'


if __name__ == '__main__':   # tự kiểm nhanh
    g = doc_day('2@0.2,0.3'); assert [next(g) for _ in range(4)] == [0.2, 0.2, 0.3, 0.3]
    assert abs(y_tai([(0, 0), (10, 1)], 5) - 0.5) < 1e-12
    assert kl_trung_binh([{'km': 0, 's': 2}, {'km': 10, 's': 4}], lambda it: it['s']) == 30
    assert fmt_km(4222.94) == 'Km4+222.94'
    print('hinh.py: DAT')
