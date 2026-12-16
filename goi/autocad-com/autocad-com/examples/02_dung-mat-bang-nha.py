# -*- coding: utf-8 -*-
"""Vi du 02: dung 4 mat bang nha pho 8 x 20 m (ham de xe + 3 tang) trong ban ve moi.

Phuong an so bo de minh hoa cach Claude dung ban ve qua COM; kich thuoc la gia dinh, khong phai thiet ke.
Chay: python examples/02_dung-mat-bang-nha.py   (khoang 10 giay, nhin AutoCAD se thay nha hien dan)
"""
import math
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from shapely.geometry import box
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from acadcom import Acad  # noqa: E402

EXT, INT = 200, 110          # day tuong ngoai, tuong ngan (mm)
STEP = 14000                 # khoang cach giua cac mat bang
cad = Acad()

LAYERS = {"A-AXIS": (1, "CENTER", 13), "A-WALL": (7, "Continuous", 40), "A-WALL-HATCH": (8, "Continuous", 9),
          "A-COLS": (2, "Continuous", 50), "A-DOOR": (4, "Continuous", 25), "A-WIND": (3, "Continuous", 25),
          "A-STAIR": (6, "Continuous", 25), "A-RAILING": (6, "Continuous", 25), "A-FURN": (8, "Continuous", 15),
          "A-FLOR": (9, "Continuous", 9), "A-SITE": (1, "DASHDOT", 50), "A-BEAM": (4, "DASHED", 30),
          "A-DIM": (3, "Continuous", 18), "A-TEXT": (7, "Continuous", 18), "A-GRID-BUBBLE": (2, "Continuous", 30)}


def lay(name):
    c, lt, lw = LAYERS[name]
    cad.layer(name, c, lt, lw)


def W(x1, y1, x2, y2, t, ops=()):
    """Tuong thang truc dung/ngang. ops: (vi tri bat dau theo truc tuong, be rong, loai, phia mo +1/-1).
    loai: door, door2 (2 canh), wind (cua so), open (lo trong)."""
    return (x1, y1, x2, y2, t, list(ops))


def draw_walls(walls):
    polys, cuts = [], []
    for x1, y1, x2, y2, t, ops in walls:
        h = t / 2
        if y1 == y2:
            polys.append(box(min(x1, x2) - h, y1 - h, max(x1, x2) + h, y1 + h))
            cuts += [box(a, y1 - h - 1, a + w, y1 + h + 1) for a, w, k, s in ops]
        else:
            polys.append(box(x1 - h, min(y1, y2) - h, x1 + h, max(y1, y2) + h))
            cuts += [box(x1 - h - 1, a, x1 + h + 1, a + w) for a, w, k, s in ops]
    g = unary_union(polys)
    if cuts:
        g = g.difference(unary_union(cuts))
    parts = [p.simplify(0) for p in (g.geoms if hasattr(g, "geoms") else [g])]
    lay("A-WALL-HATCH")
    for p in parts:
        cad.solid_hatch([list(p.exterior.coords)[:-1]] + [list(r.coords)[:-1] for r in p.interiors])
    lay("A-WALL")
    for p in parts:
        cad.pline(list(p.exterior.coords)[:-1], closed=True)
        for r in p.interiors:
            cad.pline(list(r.coords)[:-1], closed=True)
    for x1, y1, x2, y2, t, ops in walls:
        h, horiz = t / 2, y1 == y2
        for a, w, k, s in ops:
            if k == "open":
                continue
            if k == "wind":
                lay("A-WIND")
                for d in (-h, 0, h):
                    if horiz:
                        cad.line(a, y1 + d, a + w, y1 + d)
                    else:
                        cad.line(x1 + d, a, x1 + d, a + w)
                continue
            lay("A-DOOR")
            leaves = [(a, w, 1)] if k == "door" else [(a, w / 2, 1), (a + w, w / 2, -1)]
            for hp, lw, dirn in leaves:
                H, u, n = ((hp, y1 + s * h), (dirn, 0), (0, s)) if horiz else ((x1 + s * h, hp), (0, dirn), (s, 0))
                cad.line(H[0], H[1], H[0] + n[0] * lw, H[1] + n[1] * lw)
                au, an = math.atan2(u[1], u[0]), math.atan2(n[1], n[0])
                a0, a1 = (au, an) if u[0] * n[1] - u[1] * n[0] > 0 else (an, au)
                cad.arc(H[0], H[1], lw, a0, a1)


def columns():
    lay("A-COLS")
    for x in (0, 8000):
        for y in (5000, 10000, 15000, 20000):
            cad.solid_hatch([[(x - 150, y - 150), (x + 150, y - 150), (x + 150, y + 150), (x - 150, y + 150)]])


def stair(label="LÊN"):
    lay("A-STAIR")
    for x0, x1 in ((150, 1350), (1450, 2700)):
        cad.rect(x0, 13000, x1, 16000)
        for k in range(1, 12):
            cad.line(x0, 13000 + 250 * k, x1, 13000 + 250 * k)
    cad.rect(1350, 13000, 1450, 16000)
    cad.arrow([(750, 13250), (750, 16550), (2075, 16550), (2075, 13400)], 180)
    lay("A-TEXT")
    cad.text(label, 750, 12750, 200)


def room(name, lx, ly, rects, level):
    area = unary_union([box(*r) for r in rects]).area / 1e6
    lay("A-TEXT")
    cad.text(name, lx, ly + 170, 250)
    cad.text(f"S = {area:.1f} m²   {level}", lx, ly - 170, 160)


def car(x0, y0):
    lay("A-FURN")
    cad.pline([(x0 + 150, y0), (x0 + 1700, y0), (x0 + 1850, y0 + 150), (x0 + 1850, y0 + 4550),
               (x0 + 1700, y0 + 4700), (x0 + 150, y0 + 4700), (x0, y0 + 4550), (x0, y0 + 150)], closed=True)
    cad.rect(x0 + 200, y0 + 1300, x0 + 1650, y0 + 3400)
    lay("A-TEXT")
    cad.text("Ô TÔ", x0 + 925, y0 + 2350, 200)


def wc_set(cx):
    lay("A-FURN")
    cad.rect(cx - 225, 19700, cx + 225, 19900)
    cad.ellipse(cx, 19450, 0, 260, 0.72)
    cad.rect(7400, 17900, 7850, 18450)


def bed(x0, y0, x1, y1):
    lay("A-FURN")
    cad.rect(x0, y0, x1, y1)
    cad.rect(x0 + 100, y1 - 450, (x0 + x1) / 2 - 50, y1 - 80)
    cad.rect((x0 + x1) / 2 + 50, y1 - 450, x1 - 100, y1 - 80)


def balcony():
    lay("A-WALL")
    cad.pline([(0, 4900), (0, 3800), (8000, 3800), (8000, 4900)])
    lay("A-RAILING")
    cad.pline([(60, 4900), (60, 3860), (7940, 3860), (7940, 4900)])


def site_yard():
    lay("A-SITE")
    cad.pline([(0, 4900), (0, 0), (8000, 0), (8000, 4900)])


def dims_axes(title, sub):
    lay("A-DIM")
    cad.dim(0, 0, 8000, 0, 4000, -900)
    ys = [0, 5000, 10000, 15000, 20000]
    for a, b in zip(ys, ys[1:]):
        cad.dim(0, a, 0, b, -900, (a + b) / 2)
    cad.dim(0, 0, 0, 20000, -1800, 10000)
    lay("A-AXIS")
    for x in (0, 8000):
        cad.line(x, -1500, x, 20400)
    for y in ys[1:]:
        cad.line(-2500, y, 8400, y)
    lay("A-GRID-BUBBLE")
    for x, n in ((0, "A"), (8000, "B")):
        cad.circle(x, -1900, 400)
        cad.text(n, x, -1900, 350)
    for y, n in zip(ys[1:], "1234"):
        cad.circle(-2900, y, 400)
        cad.text(n, -2900, y, 350)
    lay("A-TEXT")
    cad.text(title, 4000, -3300, 450)
    cad.text(sub, 4000, -3950, 250)


def ext(front_ops, rear_ops=()):
    return [W(0, 5000, 0, 20000, EXT), W(8000, 5000, 8000, 20000, EXT),
            W(0, 20000, 8000, 20000, EXT, rear_ops), W(0, 5000, 8000, 5000, EXT, front_ops)]


REAR_WC = [(6400, 900, "wind", 0)]
BACK = [W(2800, 13000, 2800, 17200, INT), W(5400, 17200, 5400, 20000, INT)]
BACK_WALL = W(0, 17200, 8000, 17200, INT, [(600, 1800, "wind", 0), (3200, 1600, "wind", 0), (6100, 800, "door", 1)])


def tang_ham():
    site_yard()
    lay("A-FLOR")
    cad.rect(4200, 0, 7900, 7500)
    for y in range(400, 7500, 400):
        cad.line(4200, y, 7900, y)
    lay("A-STAIR")
    cad.arrow([(6050, 600), (6050, 6900)], 220)
    lay("A-TEXT")
    cad.text("DỐC XUỐNG  i = 20%", 5200, 3700, 220, math.pi / 2)
    cad.text("±0.000", 6900, 400, 180)
    draw_walls(ext([(4200, 3700, "open", 0)]) + [
        W(4100, 0, 4100, 7500, EXT), W(8000, 0, 8000, 5000, EXT),
        W(0, 7500, 4100, 7500, INT, [(2900, 900, "door", -1)]), W(2800, 13000, 2800, 17200, INT),
        W(0, 17200, 8000, 17200, INT, [(3300, 900, "door", 1), (6100, 800, "door", 1)]),
        W(5000, 17200, 5000, 20000, INT)])
    columns(); stair(); car(500, 7900); car(5000, 8100); wc_set(6500)
    room("KHO", 2050, 6250, [(100, 5100, 4045, 7445)], "-1.500")
    room("HẦM ĐỂ XE", 5400, 15000, [(100, 7555, 7900, 13000), (2855, 13000, 7900, 17145), (4155, 5100, 7900, 7555)], "-1.500")
    room("P. KỸ THUẬT", 2500, 18600, [(100, 17255, 4945, 19900)], "-1.500")
    room("WC", 6200, 18400, [(5055, 17255, 7900, 19900)], "-1.500")
    dims_axes("MẶT BẰNG TẦNG HẦM", "CAO ĐỘ -1.500   TỶ LỆ 1/100")


def tang_1():
    site_yard()
    lay("A-FLOR")
    cad.rect(4200, 0, 7900, 4900)
    lay("A-STAIR")
    cad.rect(500, 3100, 2500, 4900)
    for k in range(1, 6):
        cad.line(500, 3100 + 300 * k, 2500, 3100 + 300 * k)
    lay("A-TEXT")
    cad.text("DỐC XUỐNG HẦM", 6050, 2500, 220, math.pi / 2)
    cad.text("SÂN TRƯỚC  ±0.000", 2000, 1600, 220)
    draw_walls(ext([(800, 1400, "door2", 1), (3200, 4000, "wind", 0)], REAR_WC) + BACK +
               [W(0, 17200, 8000, 17200, INT, [(600, 1800, "wind", 0), (6100, 800, "door", 1)])])
    columns(); stair(); wc_set(6700)
    lay("A-FURN")
    cad.rect(3700, 13600, 5500, 14600)
    cad.rect(7300, 11300, 7900, 16900)
    room("PHÒNG KHÁCH", 4600, 9600, [(100, 5100, 7900, 11000)], "+1.500")
    room("BẾP + ĂN", 4800, 12000, [(100, 11000, 7900, 13000), (2855, 13000, 7900, 17145)], "+1.500")
    room("GIẾNG TRỜI", 3500, 18600, [(100, 17255, 5345, 19900)], "+1.500")
    room("WC", 6400, 18450, [(5455, 17255, 7900, 19900)], "+1.500")
    dims_axes("MẶT BẰNG TẦNG 1", "CAO ĐỘ +1.500   TỶ LỆ 1/100")


def tang_2():
    site_yard(); balcony()
    draw_walls(ext([(600, 1800, "wind", 0), (3000, 1400, "door2", 1), (5400, 1800, "wind", 0)], REAR_WC) + BACK + [
        BACK_WALL, W(0, 10500, 8000, 10500, INT, [(1300, 900, "door", -1)]),
        W(5000, 10500, 5000, 13000, INT, [(11100, 800, "door", 1)]),
        W(2800, 13000, 8000, 13000, INT, [(3300, 900, "door", 1)])])
    columns(); stair(); wc_set(6700)
    bed(3100, 8400, 4900, 10400); bed(5700, 14800, 7500, 16800)
    room("BAN CÔNG", 4000, 4350, [(0, 3800, 8000, 4900)], "+5.100")
    room("PHÒNG NGỦ 1", 4000, 6800, [(100, 5100, 7900, 10445)], "+5.100")
    room("SẢNH", 3800, 11800, [(100, 10555, 4945, 12945)], "+5.100")
    room("WC", 6300, 12100, [(5055, 10555, 7900, 12945)], "+5.100")
    room("PHÒNG NGỦ 2", 4300, 13900, [(2855, 13055, 7900, 17145)], "+5.100")
    room("GIẾNG TRỜI", 3500, 18600, [(100, 17255, 5345, 19900)], "+5.100")
    room("WC", 6400, 18450, [(5455, 17255, 7900, 19900)], "+5.100")
    dims_axes("MẶT BẰNG TẦNG 2", "CAO ĐỘ +5.100   TỶ LỆ 1/100")


def tang_3():
    site_yard(); balcony()
    draw_walls(ext([(600, 2000, "wind", 0), (3300, 1400, "door2", 1), (5400, 2000, "wind", 0)], REAR_WC) + BACK + [
        BACK_WALL, W(0, 9500, 8000, 9500, INT, [(800, 900, "door", -1)]),
        W(2800, 13000, 8000, 13000, INT, [(3300, 900, "door", 1)])])
    columns(); stair("LÊN MÁI"); wc_set(6700)
    lay("A-FURN")
    cad.rect(2800, 8800, 5200, 9400)   # ban tho, quay ra mat tien
    bed(5700, 14800, 7500, 16800)
    room("BAN CÔNG", 4000, 4350, [(0, 3800, 8000, 4900)], "+8.400")
    room("PHÒNG THỜ", 4000, 6900, [(100, 5100, 7900, 9445)], "+8.400")
    room("SINH HOẠT CHUNG", 5000, 12450, [(100, 9555, 7900, 12945)], "+8.400")
    room("PHÒNG NGỦ 3", 4300, 13900, [(2855, 13055, 7900, 17145)], "+8.400")
    room("SÂN PHƠI", 3300, 18200, [(100, 17255, 5345, 19900)], "+8.400")
    room("WC", 6400, 18450, [(5455, 17255, 7900, 19900)], "+8.400")
    dims_axes("MẶT BẰNG TẦNG 3", "CAO ĐỘ +8.400   TỶ LỆ 1/100")


t0 = time.perf_counter()
cad.new_drawing()
cad.text_font("Arial")
for k, v in [("LTSCALE", 30), ("LWDISPLAY", 1), ("DIMSCALE", 100), ("DIMTXT", 2.5), ("DIMASZ", 1.5)]:
    cad.setvar(k, v)
cad.setvar("DIMBLK", "ARCHTICK")
cad.zoom(-4500, -5500, 3 * STEP + 9000, 24000)
lay("A-TEXT")
cad.text("NHÀ PHỐ 8 x 20 m  ·  3 TẦNG + 1 HẦM ĐỂ XE  ·  PHƯƠNG ÁN SƠ BỘ", 1.5 * STEP + 4000, 22800, 700)
for i, f in enumerate((tang_ham, tang_1, tang_2, tang_3)):
    cad.ox = i * STEP
    f()
cad.ox = 0
cad.zoom_all()
print(f"Xong: {cad.count} doi tuong trong {time.perf_counter() - t0:.1f} giay, ban ve {cad.doc.Name} (chua luu)")
