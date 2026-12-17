"""Tự kiểm lõi pldd bằng hình học dựng sẵn (không cần bản vẽ, không cần AutoCAD). Chạy sau mọi sửa lõi:
    python tu_kiem.py        -> in 'TU KIEM: DAT' khi mọi phép kiểm đúng."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely.geometry import Polygon, box
from pldd import hinh, tdtn


def kiem_song_song():
    # lớp K98 dày 0,30 m, rộng 10 m, mặt trên dốc 2% về phía trái: 2 lớp 0,15 m, tổng = diện tích vùng (K2)
    g = Polygon([(-12, 1.0), (-2, 1.2), (-2, 0.9), (-12, 0.7)])
    ls, k9 = tdtn.phan_lop_song_song(g, 'TRAI', [0.15, 0.15], 0.05)
    assert len(ls) == 2, ls
    assert abs(sum(l['area'] for l in ls) - g.area) < 1e-6
    assert all(abs(l['area'] - 1.5) < 1e-6 for l in ls), [l['area'] for l in ls]
    assert ls[0]['pts'][0][0] == -12 and abs(ls[0]['pts'][0][1] - 1.0) < 1e-9   # điểm 1 = mép ngoài (xa tim)
    assert k9 <= 1.5e-3


def kiem_gop_lop_mong():
    # dày 0,34 m chia [0.16, 0.16, 0.16]: phần dư 0,02 m < t_min gộp vào lớp 2
    g = box(1, 0, 11, 0.34)
    ls, _ = tdtn.phan_lop_song_song(g, 'PHAI', [0.16, 0.16, 0.16], 0.05)
    assert len(ls) == 2 and ls[-1]['gop'] and abs(ls[-1]['area'] - 1.8) < 1e-6, [(l['area'], l['gop']) for l in ls]


def kiem_le_nen():
    # tham chiếu (K98) nằm trên đoạn x 2..10, đáy tại y = 0; vùng đắp: lề x 10..12 cao tới 0,30 và nền dưới đáy dày 0,50
    k98 = box(2, 0, 10, 0.3)
    dap = Polygon([(2, -0.5), (12, -0.5), (12, 0.30), (10, 0.30), (10, 0), (2, 0)])
    ls, k9 = tdtn.phan_lop_le_nen(dap, k98, 'PHAI', 0.25, 0.25, 0.06, 0.05)
    assert abs(sum(l['area'] for l in ls) - dap.area) < 1e-6
    assert ls[0]['nhom'] == 'LE' and ls[-1]['nhom'] == 'NEN', [l['nhom'] for l in ls]
    assert [l['stt'] for l in ls] == list(range(1, len(ls) + 1))
    assert k9 <= 1.5e-3


def kiem_hinh():
    g = hinh.doc_day('2@0.2,0.3')
    assert [next(g) for _ in range(4)] == [0.2, 0.2, 0.3, 0.3]
    assert hinh.kl_trung_binh([{'km': 0, 's': 2}, {'km': 10, 's': 4}], lambda it: it['s']) == 30
    assert abs(hinh.day_toi_da(box(0, 0, 3, 0.4)) - 0.4) < 1e-9


if __name__ == '__main__':
    for f in (kiem_hinh, kiem_song_song, kiem_gop_lop_mong, kiem_le_nen):
        f(); print('  đạt:', f.__name__)
    print('TU KIEM: DAT')
