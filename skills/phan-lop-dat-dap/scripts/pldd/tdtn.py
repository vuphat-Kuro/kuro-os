"""Kiểu bản vẽ 'ket_cau_nen': trắc ngang thiết kế có các ô kết cấu nền vẽ bằng đường nét (CPDD, K98, K95...), vùng đắp
lề, hố đắp; tim tuyến là CIRCLE; cao độ quy chiếu theo đường mức so sánh (MSS) của bảng trắc ngang; tỉ lệ đứng = ngang.

Vật liệu nhận theo hồ sơ nhận dạng:
  - Ô kết cấu (polygonize các layer kết cấu) phân loại theo BỀ DÀY TRUNG BÌNH ô (khoảng [min, max] m cho mỗi mã).
  - Vật liệu 'ghep' = hợp của vùng lề (layer) và hố đắp (layer hố, hoặc dải cọc ván kéo lên tới mặt) dưới mặt thiết kế.
Phân lớp (quy tắc trong cấu hình dự án):
  - 'song_song': song song mặt trên của vật liệu, danh sách chiều dày cố định từ trên xuống.
  - 'le_nen'   : LỀ trên đáy vật liệu tham chiếu chia song song dốc lề từ đỉnh lề; NỀN dưới đáy tham chiếu chia song song đáy đó.
Tách Trái (KC < 0) và Phải (KC > 0), đánh số riêng từng bên; điểm xuất bảng W-L kiểm K9 nằm trên biên đa giác.
"""
import os, re, pickle, collections
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union, polygonize
from .hinh import polys, day_toi_da

PHIEN_BAN_DEM = 'tdtn1'


def _y_tai(pts, x):
    for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
        if abs(x2 - x1) > 1e-9 and min(x1, x2) - 1e-6 <= x <= max(x1, x2) + 1e-6:
            return y1 + (y2 - y1) * (x - x1) / (x2 - x1)
    return pts[0][1] if x < pts[0][0] else pts[-1][1]


def _above_mask(lines_pts, y_hi):
    masks = []
    for pts in lines_pts:
        for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
            if abs(x2 - x1) > 1e-5:
                masks.append(Polygon([(x1, y1), (x2, y2), (x2, y_hi), (x1, y_hi)]).buffer(0))
    return unary_union(masks) if masks else Polygon()


def _nua_duoi(ln, y_lo):
    return Polygon(list(ln) + [(ln[-1][0], y_lo), (ln[0][0], y_lo)]).buffer(0)


def _polys_from_list(items, min_pts=3, min_area=0.002):
    out = []
    for pts, _ in items:
        if len(pts) < min_pts:
            continue
        ls = unary_union(LineString(pts + ([pts[0]] if pts[0] != pts[-1] else [])))
        out += [g for g in polygonize(ls) if g.area > min_area]
    return out


# ----------------------------------------------------------------------------------------------- đọc bản vẽ
def _cac_layer_doc(hs):
    L = hs['layer']
    out = set(L['ket_cau']) | set(L['mat']) | set(L.get('khac', []))
    for k in ('tu_nhien', 'vung_le', 'vung_ho', 'vung_coc_van'):
        if L.get(k):
            out.add(L[k])
    return out


def _doc_nhan(kl_txt):
    """Nhãn khối lượng TVTK ghi dưới mỗi TN: các hàng 'Tên : số' hoặc 'Tên số'."""
    rows = collections.defaultdict(list)
    for x, y, t in kl_txt:
        rows[round(y, 1)].append((x, t))
    nhan = {}
    for _, items in rows.items():
        items.sort(); texts = [t for _, t in items]; i = 0
        while i < len(texts):
            if i + 2 < len(texts) and texts[i + 1] == ':' and re.fullmatch(r'-?[\d.]+', texts[i + 2]):
                nhan[texts[i].strip()] = float(texts[i + 2]); i += 3
            elif i + 1 < len(texts) and re.fullmatch(r'-?[\d.]+', texts[i + 1]):
                nhan[texts[i].strip()] = float(texts[i + 1]); i += 2
            else:
                i += 1
    return nhan


def doc_trac_ngang(msp, hs):
    """Đọc mọi trắc ngang, quy đổi hình học sang mét thực: KC từ tim, CĐ theo MSS."""
    L, W = hs['layer'], hs['cua_so']
    scale, mss = hs['don_vi_ve_tren_m'], hs['mss']
    kms = []
    for e in msp.query('TEXT'):
        if e.dxf.layer == L['ly_trinh']:
            m = re.match(hs['mau_chu']['ly_trinh'], e.dxf.text.strip())
            kms.append({'x_lbl': e.dxf.insert.x, 'y_lbl': e.dxf.insert.y, 'km_txt': e.dxf.text.strip(),
                        'km': float(m.group(1)) * 1000.0 + float(m.group(2)) if m else 0.0,
                        'ents_cad': collections.defaultdict(list), 'kl_txt': []})
    if not kms:
        raise ValueError("Không thấy chữ lý trình trên layer '%s'. Kiểm hồ sơ nhận dạng." % L['ly_trinh'])
    tien_to = hs['mau_chu']['coc']
    cocs = [(e.dxf.insert.x, e.dxf.insert.y, e.dxf.text.strip()) for e in msp.query('TEXT')
            if e.dxf.layer == L['chu_tn'] and e.dxf.text.strip().startswith(tien_to)]
    circles = [(e.dxf.center.x, e.dxf.center.y) for e in msp.query('CIRCLE') if e.dxf.layer == L['tim']]
    hlines = [(e.dxf.start.x, e.dxf.start.y, e.dxf.end.x, e.dxf.end.y) for e in msp.query('LINE')
              if e.dxf.layer == L['bang'] and abs(e.dxf.start.y - e.dxf.end.y) < 1e-3]
    cd_tim_txts = [(e.dxf.insert.x, e.dxf.insert.y, e.text.strip()) for e in msp.query('MTEXT') if e.dxf.layer == L['cao_do_tim']]
    assert cocs and circles and hlines, 'Thiếu chữ tên cọc, tim tuyến hoặc đường bảng trắc ngang theo hồ sơ nhận dạng'
    for s in kms:
        c = min(cocs, key=lambda q: abs(q[0] - s['x_lbl']) + abs(q[1] - s['y_lbl']))
        s['coc'] = c[2].replace(tien_to, '', 1).strip()
        cir = min(circles, key=lambda q: abs(q[0] - s['x_lbl']) + abs(q[1] - s['y_lbl']))
        s['x_tim'], s['y_tim_cad'] = cir
        hl = [y1 for x1, y1, x2, y2 in hlines if abs((x1 + x2) / 2 - cir[0]) < W['mss_dx'] and W['mss_dy'][0] < (cir[1] - y1) < W['mss_dy'][1]]
        if not hl:
            raise ValueError('Cọc %s: không tìm thấy đường MSS dưới tim (cửa sổ mss_dx, mss_dy).' % s['coc'])
        s['y_mss'] = max(hl)
        s['cd_tk_tim'] = mss + (cir[1] - s['y_mss']) / scale
        cdt = [t for x, y, t in cd_tim_txts if abs(x - cir[0]) < W['cd_tim_dx'] and abs(y - cir[1]) < W['cd_tim_dy']]
        m_cd = re.search(r'(-?[\d.]+)', cdt[0]) if cdt else None
        s['cd_tk_lbl'] = float(m_cd.group(1)) if m_cd else None
    sau = hs.get('thu_tu_sau_cung_ly_trinh', [])
    kms.sort(key=lambda z: (z['km'], 1 if any(t in z['coc'] for t in sau) else 0))

    def owner(cx, cy):
        cand = []
        for s in kms:
            dx = abs(cx - s['x_lbl']); dy = s['y_lbl'] - cy
            if dx < W['so_huu_dx'] and W['so_huu_dy'][0] <= dy <= W['so_huu_dy'][1]:
                cand.append((dx * dx + dy * dy, s))
        return min(cand, key=lambda q: q[0])[1] if cand else None

    keep = _cac_layer_doc(hs)
    for e in msp.query('LWPOLYLINE'):
        if e.dxf.layer not in keep:
            continue
        pts = [(p[0], p[1]) for p in e.get_points('xy')]
        if len(pts) < 2:
            continue
        s = owner(sum(a for a, _ in pts) / len(pts), sum(b for _, b in pts) / len(pts))
        if s is not None:
            s['ents_cad'][e.dxf.layer].append((pts, bool(e.closed)))
    for e in msp.query('TEXT'):
        if e.dxf.layer == L['khoi_luong']:
            s = owner(e.dxf.insert.x, e.dxf.insert.y)
            if s is not None:
                s['kl_txt'].append((e.dxf.insert.x, e.dxf.insert.y, e.dxf.text.strip()))
    for s in kms:
        xt, ym = s['x_tim'], s['y_mss']
        ents_cad = s.pop('ents_cad')
        s['ents'] = {ly: [([((a - xt) / scale, mss + (b - ym) / scale) for a, b in pts], cl) for pts, cl in items]
                     for ly, items in ents_cad.items()}
        s['nhan'] = _doc_nhan(s.pop('kl_txt'))
    return kms


def tai_trac_ngang(dxf, hs):
    import ezdxf
    pk = '%s.pldd_%s_%s.pkl' % (dxf, hs['ma'], PHIEN_BAN_DEM)
    if os.path.exists(pk) and os.path.getmtime(pk) >= os.path.getmtime(dxf):
        with open(pk, 'rb') as f:
            return pickle.load(f)
    ds = doc_trac_ngang(ezdxf.readfile(dxf).modelspace(), hs)
    with open(pk, 'wb') as f:
        pickle.dump(ds, f)
    return ds


def to_cad(s, hs, x_m, cd_m):
    return s['x_tim'] + x_m * hs['don_vi_ve_tren_m'], s['y_mss'] + (cd_m - hs['mss']) * hs['don_vi_ve_tren_m']


# ----------------------------------------------------------------------------------------------- vùng vật liệu
def tach_vung_vat_lieu(s, hs):
    """Hình học từng vật liệu (mét thực), tách Trái (KC<0) và Phải (KC>0). Trả {ma: {'TRAI','PHAI'}} + 'KC' (hợp ô kết cấu)."""
    L = hs['layer']
    o_theo_ma = collections.defaultdict(list)
    kc_all = []
    for ly in L['ket_cau']:
        items = s['ents'].get(ly, [])
        if not items:
            continue
        ls = unary_union([LineString(pts) for pts, _ in items])
        for g in polygonize(ls):
            if g.area <= 0.005:
                continue
            w = g.bounds[2] - g.bounds[0]
            h_avg = g.area / w if w > 0.05 else 0.0
            kc_all.append(g)
            for ma, (lo, hi) in hs['phan_loai_o_ket_cau'].items():
                if lo <= h_avg <= hi:
                    o_theo_ma[ma].append(g); break
    kc = unary_union(kc_all) if kc_all else Polygon()
    vung = {ma: unary_union(o_theo_ma[ma]) if o_theo_ma[ma] else Polygon() for ma in hs['phan_loai_o_ket_cau']}
    G = hs.get('vat_lieu_ghep')
    le = Polygon()
    if G:
        le = unary_union(_polys_from_list(s['ents'].get(L['vung_le'], []), 3, 0.002)) if L.get('vung_le') else Polygon()
        ho = unary_union(_polys_from_list(s['ents'].get(L['vung_ho'], []), 4, 0.04)) if L.get('vung_ho') else Polygon()
        cv = unary_union(_polys_from_list(s['ents'].get(L['vung_coc_van'], []), 4, 0.04)) if L.get('vung_coc_van') else Polygon()
        y_hi = s['cd_tk_tim'] + 5.0
        surf = [pts for ly in L['mat'] for pts, _ in s['ents'].get(ly, [])] + [list(g.exterior.coords) for g in polys(kc, 1e-5)]
        mask_air = _above_mask(surf, y_hi)
        if not ho.is_empty:
            pit = ho.difference(mask_air)
        elif not cv.is_empty:
            pit = unary_union([box(g.bounds[0], g.bounds[1], g.bounds[2], y_hi) for g in polys(cv, 1e-5)]).difference(mask_air)
        else:
            pit = Polygon()
        vung[G] = unary_union([le, pit])

    def split_lr(geo):
        if geo is None or geo.is_empty:
            return {'TRAI': Polygon(), 'PHAI': Polygon()}
        return {'TRAI': geo.intersection(box(-200, -100, 0.0, 200)), 'PHAI': geo.intersection(box(0.0, -100, 200, 200))}
    out = {ma: split_lr(g) for ma, g in vung.items()}
    out['KC'] = kc
    return out


# ----------------------------------------------------------------------------------------------- phân lớp
def _envelope_line(geo, which='top'):
    """Đường bao trên/dưới của vùng theo x tăng dần, chỉ giữ điểm đầu, điểm đổi dốc và điểm cuối."""
    if geo is None or geo.is_empty:
        return None
    ps = polys(geo, 1e-4)
    if not ps:
        return None
    segs = []
    for p in ps:
        coords = list(p.exterior.coords)
        for p1, p2 in zip(coords[:-1], coords[1:]):
            if abs(p2[0] - p1[0]) < 0.02:
                continue
            mx, my = (p1[0] + p2[0]) / 2.0, (p1[1] + p2[1]) / 2.0
            if which == 'top':
                if p.contains(Point(mx, my - 5e-3)) and not geo.contains(Point(mx, my + 5e-3)):
                    segs.append(sorted([p1, p2], key=lambda q: q[0]))
            elif p.contains(Point(mx, my + 5e-3)) and not geo.contains(Point(mx, my - 5e-3)):
                segs.append(sorted([p1, p2], key=lambda q: q[0]))
    if not segs:
        return None
    segs.sort(key=lambda s: s[0][0])
    pts = [segs[0][0], segs[0][1]]
    for a, b in segs[1:]:
        if abs(a[0] - pts[-1][0]) < 0.05 and abs(a[1] - pts[-1][1]) < 0.02:
            pts.append(b)
        else:
            pts.extend([a, b])
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        x0, y0 = out[-1]; x1, y1 = pts[i]; x2, y2 = pts[i + 1]
        Ln = ((x2 - x0) ** 2 + (y2 - y0) ** 2) ** 0.5
        if Ln < 1e-6:
            continue
        if abs((x2 - x0) * (y1 - y0) - (y2 - y0) * (x1 - x0)) / Ln > 2e-3:
            out.append(pts[i])
    out.append(pts[-1])
    return out


def _extend_line(pts, xa, xb):
    sl = (pts[1][1] - pts[0][1]) / (pts[1][0] - pts[0][0])
    sr = (pts[-1][1] - pts[-2][1]) / (pts[-1][0] - pts[-2][0])
    res = list(pts)
    if xa < res[0][0] - 1e-6:
        res = [(xa, res[0][1] + sl * (xa - res[0][0]))] + res
    if xb > res[-1][0] + 1e-6:
        res = res + [(xb, res[-1][1] + sr * (xb - res[-1][0]))]
    return res


def _trach_diem_mat_lop(geo, top_line, side, x_break=None):
    """2 hoặc 3 điểm đặc trưng trên biên trên thực của lớp: điểm 1 = mép ngoài, điểm 2 = điểm đổi dốc (nếu có),
    điểm cuối = mép trong gần tim. Kiểm K9: điểm nằm trên biên đa giác (<= 1,5 mm)."""
    ps = polys(geo, 1e-5)
    if not ps:
        return [], 0.0
    geo = unary_union(ps)
    top_ls = LineString(top_line)
    valid_segs = []
    for poly in ps:
        inter = poly.buffer(1e-4).intersection(top_ls)
        raw = [g for g in getattr(inter, 'geoms', [inter]) if g.geom_type == 'LineString' and g.length > 1e-3]
        xs_cut = sorted({p[0] for p in poly.exterior.coords} | {p[0] for p in top_line})
        for ln in raw:
            c = list(ln.coords)
            x_lo, x_hi = min(p[0] for p in c), max(p[0] for p in c)
            xs = sorted({x_lo, x_hi} | {x for x in xs_cut if x_lo + 1e-5 < x < x_hi - 1e-5})
            for a, b in zip(xs[:-1], xs[1:]):
                if b - a < 1e-4:
                    continue
                mx = (a + b) / 2.0
                if poly.contains(Point(mx, _y_tai(top_line, mx) - 5e-4)):
                    valid_segs.append((a, _y_tai(top_line, a), b, _y_tai(top_line, b)))
    if not valid_segs:
        env = _envelope_line(max(ps, key=lambda p: p.area), 'top')
        if env:
            valid_segs = [(p1[0], p1[1], p2[0], p2[1]) for p1, p2 in zip(env[:-1], env[1:])]
    if not valid_segs:
        return [], 0.0
    x_min, x_max = min(s[0] for s in valid_segs), max(s[2] for s in valid_segs)
    x_out, x_in = (x_min, x_max) if side == 'TRAI' else (x_max, x_min)

    def y_on_segs(xq):
        best = None
        for a, ya, b, yb in valid_segs:
            if a - 1e-4 <= xq <= b + 1e-4:
                return ya + (yb - ya) * (xq - a) / (b - a) if abs(b - a) > 1e-9 else ya
            d = min(abs(xq - a), abs(xq - b))
            if best is None or d < best[0]:
                best = (d, ya if abs(xq - a) < abs(xq - b) else yb)
        return best[1]
    pts = [(x_out, y_on_segs(x_out))]
    if x_break is not None and x_min + 0.05 < x_break < x_max - 0.05:
        pts.append((x_break, y_on_segs(x_break)))
    pts.append((x_in, y_on_segs(x_in)))
    max_d = 0.0
    for px_, py_ in pts:
        d = Point(px_, py_).distance(geo.boundary)
        max_d = max(max_d, d)
        assert d <= 1.5e-3, 'Lỗi K9 (%s): điểm (%.4f, %.4f) cách biên %.5f m' % (side, px_, py_, d)
    return pts, max_d


def _pick_x_break(pts):
    """Điểm đổi độ dốc nội bộ thật (cách hai đầu > 0,5 m, bỏ gờ giật cấp ở mép ngoài)."""
    if not pts or len(pts) < 3:
        return None
    x0, x1 = pts[0][0], pts[-1][0]
    cands = [p[0] for p in pts[1:-1] if min(abs(p[0] - x0), abs(p[0] - x1)) > 0.5]
    return max(cands, key=lambda x: min(abs(x - x0), abs(x - x1))) if cands else None


def phan_lop_song_song(geo, side, ds_day, t_min=0.05):
    """Phân lớp song song mặt trên của vùng, chiều dày cố định từ trên xuống (ví dụ CPDD 5 x 0,16; K98 2 x 0,15)."""
    if geo is None or geo.is_empty or geo.area < 1e-4:
        return [], 0.0
    top0 = _envelope_line(geo, 'top')
    if top0 is None:
        return [], 0.0
    x_break = _pick_x_break(top0)
    xa, xb = geo.bounds[0] - 2.0, geo.bounds[2] + 2.0
    y_lo = geo.bounds[1] - 5.0
    T = _extend_line(top0, xa, xb)
    truoc = _nua_duoi(T, y_lo)
    d_cong, raw = 0.0, []
    for dd in ds_day:
        d_cong += dd
        ln_bot = [(x, y - d_cong) for x, y in T]
        nho = _nua_duoi(ln_bot, y_lo)
        v = truoc.difference(nho).intersection(geo)
        if not v.is_empty and v.area > 1e-4:
            raw.append({'day': dd, 'geo': v, 'top': [(x, y + dd) for x, y in ln_bot], 'gop': False})
        truoc = nho
    du = truoc.intersection(geo)   # phần dư dưới cùng do làm tròn 1-2 mm: gộp vào lớp cuối
    if not du.is_empty and du.area > 1e-5 and raw:
        raw[-1]['geo'] = unary_union([raw[-1]['geo'], du])
    if len(raw) > 1 and day_toi_da(raw[-1]['geo']) < t_min:
        a = raw.pop(); raw[-1]['geo'] = unary_union([raw[-1]['geo'], a['geo']]); raw[-1]['gop'] = True
    k9_max, out = 0.0, []
    for i, item in enumerate(raw, 1):
        g = unary_union(polys(item['geo'], 1e-5))
        pts, d9 = _trach_diem_mat_lop(g, item['top'], side, x_break=x_break)
        k9_max = max(k9_max, d9)
        out.append({'stt': i, 'nhom': 'KET_CAU', 'day': item['day'], 'day_max': round(day_toi_da(g), 3),
                    'geo': g, 'area': g.area, 'pts': pts, 'gop': item['gop'], 'k9_m': d9})
    assert abs(sum(l['area'] for l in out) - geo.area) < 1e-3, 'Lỗi K2: tổng lớp khác diện tích vùng'
    return out, k9_max


def phan_lop_le_nen(geo, geo_tham_chieu, side, d_le, d_nen, doc_le, t_min=0.05):
    """LỀ (trên đáy vùng tham chiếu T): lớp d_le song song dốc lề từ đỉnh lề chính sát mặt đường xuống T.
    NỀN (dưới T): lớp d_nen song song T. Đánh số từ lớp lề trên cùng xuống đáy; gộp lớp đáy mỏng < t_min;
    bỏ vệt khe hở < 3 cm dọc vách khuôn (không phải lớp đắp, tránh dòng 0,00 m2)."""
    if geo is None or geo.is_empty or geo.area < 1e-4:
        return [], 0.0
    xa, xb = geo.bounds[0] - 2.0, geo.bounds[2] + 2.0
    y_lo, y_hi = geo.bounds[1] - 5.0, geo.bounds[3] + 5.0
    bot = _envelope_line(geo_tham_chieu, 'bottom') if (geo_tham_chieu is not None and not geo_tham_chieu.is_empty) else None
    if bot is not None:
        x_break = _pick_x_break(bot)
        T = _extend_line(bot, xa, xb)
        TREN_T = Polygon(T + [(xb, y_hi), (xa, y_hi)]).buffer(0)
        DUOI_T = Polygon(T + [(xb, y_lo), (xa, y_lo)]).buffer(0)
    else:   # bên này không có vùng tham chiếu: toàn bộ chia theo lề
        x_break, T = None, [(xa, y_lo + 1.0), (xb, y_lo + 1.0)]
        TREN_T, DUOI_T = box(xa, y_lo, xb, y_hi), Polygon()
    bo_nhieu = 0.0

    def chia(vung, ln0, dd, nhom):
        nonlocal bo_nhieu
        truoc, d_cong, raw = (box(xa, y_lo, xb, y_hi) if nhom == 'LE' else DUOI_T), 0.0, []
        for _ in range(60):
            d_cong += dd
            ln = [(x, y - d_cong) for x, y in ln0]
            nho = _nua_duoi(ln, y_lo)
            v = truoc.difference(nho).intersection(vung)
            if not v.is_empty and v.area > 1e-4:
                if v.area < 0.005 and (v.bounds[2] - v.bounds[0]) < 0.03:
                    bo_nhieu += v.area
                else:
                    raw.append({'nhom': nhom, 'day': dd, 'geo': v, 'top': [(x, y + dd) for x, y in ln], 'gop': False})
            truoc = nho
            if max(y for _, y in ln) < vung.bounds[1] - 0.05:
                break
        if len(raw) > 1 and day_toi_da(raw[-1]['geo']) < t_min:
            a = raw.pop(); raw[-1]['geo'] = unary_union([raw[-1]['geo'], a['geo']]); raw[-1]['gop'] = True
        return raw

    raw_le, raw_nen = [], []
    vung_le = geo.intersection(TREN_T)
    if not vung_le.is_empty and vung_le.area > 1e-4:
        main_le = min(polys(vung_le, 1e-4), key=lambda p: abs(p.bounds[2]) if side == 'TRAI' else abs(p.bounds[0]))
        x_p, y_p = max(main_le.exterior.coords, key=lambda q: q[1])
        if side == 'TRAI':
            ln0 = [(xa, y_p - doc_le * (x_p - xa)), (xb, y_p + doc_le * (xb - x_p))]
        else:
            ln0 = [(xa, y_p + doc_le * (x_p - xa)), (xb, y_p - doc_le * (xb - x_p))]
        raw_le = chia(vung_le, ln0, d_le, 'LE')
    vung_nen = geo.intersection(DUOI_T) if not DUOI_T.is_empty else Polygon()
    if not vung_nen.is_empty and vung_nen.area > 1e-4:
        raw_nen = chia(vung_nen, T, d_nen, 'NEN')
    k9_max, out = 0.0, []
    for i, item in enumerate(raw_le + raw_nen, 1):
        g = unary_union(polys(item['geo'], 1e-5))
        pts, d9 = _trach_diem_mat_lop(g, item['top'], side, x_break=x_break if item['nhom'] == 'NEN' else None)
        k9_max = max(k9_max, d9)
        out.append({'stt': i, 'nhom': item['nhom'], 'day': item['day'], 'day_max': round(day_toi_da(g), 3),
                    'geo': g, 'area': g.area, 'pts': pts, 'gop': item['gop'], 'k9_m': d9})
    tong = sum(l['area'] for l in out)
    assert abs(tong + bo_nhieu - geo.area) < 1e-3, 'Lỗi K2 %s: %.4f + bỏ %.4f khác %.4f' % (side, tong, bo_nhieu, geo.area)
    return out, k9_max


def tinh(ds, hs, hang_muc):
    """Chạy các hạng mục độc lập trên danh sách TN.
    hang_muc = {ma: {vat_lieu, kieu: song_song|le_nen, day | d_le, d_nen, doc_le, tham_chieu, t_min}}."""
    out = []
    for s in ds:
        v = tach_vung_vat_lieu(s, hs)
        res = {'s': s, 'vung': v, 'k9_max_mm': 0.0}
        for ma, q in hang_muc.items():
            res[ma] = {}
            for side in ('TRAI', 'PHAI'):
                g = v[q['vat_lieu']][side]
                if q['kieu'] == 'le_nen':
                    ls, d9 = phan_lop_le_nen(g, v[q['tham_chieu']][side], side, q['d_le'], q['d_nen'], q['doc_le'], q.get('t_min', 0.05))
                elif q['kieu'] == 'song_song':
                    ls, d9 = phan_lop_song_song(g, side, q['day'], q.get('t_min', 0.05))
                    for l in ls:
                        if q.get('nhom'):
                            l['nhom'] = q['nhom']
                        if q.get('ghi_day_thuc_lop_mong') and l['day_max'] < l['day'] - 0.01:
                            l['day'] = round(l['day_max'], 2)
                else:
                    raise ValueError('Kiểu phân lớp không hỗ trợ: %s (chỉ có le_nen, song_song)' % q['kieu'])
                res[ma][side] = ls
                res['k9_max_mm'] = max(res['k9_max_mm'], round(d9 * 1000, 3))
        out.append(res)
    return out
