"""Kiểu bản vẽ 'vung_ve_san': vùng vật liệu đắp vẽ sẵn thành vòng kín trên layer riêng (ví dụ cát K90 + sét bao K90
đường công vụ), có khuôn đường, mặt đường, bảng cao độ tự nhiên dưới mỗi trắc ngang. Tọa độ bản vẽ 1 đơn vị = 1 m.

Quy tắc phân lớp theo độ dốc mặt (đã được người dùng duyệt trên dự án thật):
  - Mặt chuẩn T = đáy khuôn đường, kéo dài hai đầu theo độ dốc đoạn biên, ra hết vùng đắp.
  - Vật liệu 'co_le' (ví dụ sét bao): phần LỀ trên T ngoài mép mặt đường chia song song mặt lề (doc_le) từ mặt lề
    xuống T; lớp lề cuối chưa đầy chiều dày gộp lên lớp lề trên (lề mỏng thành 1 lớp); phần NỀN dưới T chia song song T.
  - Vật liệu không 'co_le' (ví dụ cát): chia song song T; lớp 1 lấy cả phần nhô lên trên T (đỉnh gấp khúc).
  - Đánh số riêng từng vật liệu từ trên xuống; lớp đáy mỏng hơn t_min gộp vào lớp trên.
  - Chiều dày đo theo phương đứng. Gốc tọa độ tại tim trên đường tự nhiên.
"""
import re, os, pickle, collections
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import unary_union, polygonize
from .hinh import polys, day_toi_da, doc_day

PHIEN_BAN_DEM = 'dcv1'


# ----------------------------------------------------------------------------------------------- đọc bản vẽ
def doc_trac_ngang(msp, hs):
    """Danh sách TN: tên cọc, lý trình (m), tọa độ nhãn, đường nét theo vai trò, nhãn diện tích, chữ bảng cao độ."""
    L, M, W, T = hs['layer'], hs['mau_chu'], hs['cua_so'], hs['tim']
    nhan = [e for e in msp.query('TEXT') if e.dxf.layer == L['nhan_tn']]
    cocs = [e for e in nhan if re.match(M['coc'], e.dxf.text)]
    kms = [e for e in nhan if re.match(M['ly_trinh'], e.dxf.text)]
    cd_hdrs = [e for e in nhan if re.match(M['cao_do_dau_de'], e.dxf.text)]
    dt = [e for e in msp.query('TEXT') if e.dxf.layer == L['dien_tich']]
    dy0 = W['lech_y_nhan']
    ds = []
    for c in cocs:
        x0, y0 = c.dxf.insert.x, c.dxf.insert.y
        k = [e for e in kms if abs(e.dxf.insert.y - (y0 - dy0)) < W['dung_sai_y_ly_trinh'] and abs(e.dxf.insert.x - x0) < W['dung_sai_x_nhan']]
        m = re.match(M['ly_trinh'], k[0].dxf.text) if k else None
        h = [e for e in cd_hdrs if abs(e.dxf.insert.y - (y0 - dy0)) < W['dung_sai_y_cao_do'] and abs(e.dxf.insert.x - x0) < W['dung_sai_x_nhan']]
        mh = re.search(r':\s*(-?[\d.]+)', h[0].dxf.text) if h else None
        ds.append({'coc': re.sub(M['coc'], '', c.dxf.text.strip()).strip(), 'x0': x0, 'y0': y0,
                   'km': float(m.group(1)) * 1000 + float(m.group(2)) if m else None,
                   'cd_tn_hdr': float(mh.group(1)) if mh else None,
                   'tim_lines': [], 'duong': collections.defaultdict(list), 'nhan': {}})
    o = W['o_luoi']
    luoi = collections.defaultdict(list)
    for s in ds:
        luoi[round(s['y0'] / o)].append(s)

    def chu_so_huu(cx, cy):
        """Nhãn cọc sở hữu đối tượng tại (cx, cy): nhãn nằm ngay phía trên nó; cùng hàng thì lấy nhãn gần theo x."""
        cand = []
        for r in range(round(cy / o) - 1, round(cy / o) + W['so_o_tren']):
            for s in luoi.get(r, ()):
                d = s['y0'] - cy
                if abs(cx - s['x0']) < W['rong_x'] and -W['tren'] <= d <= W['duoi'] + W['du_duoi']:
                    cand.append((d, abs(cx - s['x0']), s))
        if not cand:
            return None
        mn = min(c[0] for c in cand)
        return min((c for c in cand if c[0] < mn + W['gop_hang']), key=lambda c: c[1])[2]

    vai_tro = {}
    for k, ly in hs['duong'].items():
        vai_tro[ly] = k
    for k, v in hs['vat_lieu'].items():
        vai_tro[v['layer']] = k
    for e in msp.query('LWPOLYLINE'):
        k = vai_tro.get(e.dxf.layer)
        if not k:
            continue
        p = [(q[0], q[1]) for q in e.get_points('xy')]
        if len(p) < 2:
            continue
        s = chu_so_huu(sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p))
        if s is not None:
            s['duong'][k].append((p, bool(e.closed), e.dxf.color))
    for e in msp.query('LINE'):   # đường trục tim đứng trong bảng TN tự nhiên
        if e.dxf.layer == L['bang_tn']:
            x1, y1, x2, y2 = e.dxf.start.x, e.dxf.start.y, e.dxf.end.x, e.dxf.end.y
            if abs(x1 - x2) < 1e-3 and abs(y1 - y2) > T['do_dai_truc_toi_thieu']:
                s = chu_so_huu(x1, (y1 + y2) / 2)
                if s is not None:
                    s['tim_lines'].append((x1, min(y1, y2), max(y1, y2)))
    for e in msp.query('TEXT'):   # bảng cao độ: giá trị và tiêu đề hàng
        if e.dxf.layer in (L['gia_tri_bang'], L['bang_tn']):
            s = chu_so_huu(e.dxf.insert.x, e.dxf.insert.y)
            if s is not None:
                s.setdefault('txt', []).append((e.dxf.layer, e.dxf.insert.x, e.dxf.insert.y, e.dxf.text))
    hang = collections.defaultdict(lambda: collections.defaultdict(list))
    for e in dt:
        s = chu_so_huu(e.dxf.insert.x, e.dxf.insert.y)
        if s is not None:
            hang[id(s)][round(e.dxf.insert.y, 1)].append((e.dxf.insert.x, e.dxf.text))
    for s in ds:
        for _, v in hang.get(id(s), {}).items():
            t = [x for _, x in sorted(v)]
            if len(t) >= 3 and re.fullmatch(r'-?[\d.]+', t[2].strip()):
                s['nhan'][t[0].strip()] = float(t[2])
    for s in ds:
        s['duong'] = dict(s['duong'])
    return ds


def tai_trac_ngang(dxf, hs):
    """Đọc DXF một lần rồi lưu đệm cạnh DXF; lần sau đọc đệm (DXF lớn đọc mất vài phút)."""
    import ezdxf
    pk = f"{dxf}.pldd_{hs['ma']}_{PHIEN_BAN_DEM}.pkl"
    if os.path.exists(pk) and os.path.getmtime(pk) >= os.path.getmtime(dxf):
        with open(pk, 'rb') as f:
            return pickle.load(f)
    ds = doc_trac_ngang(ezdxf.readfile(dxf).modelspace(), hs)
    with open(pk, 'wb') as f:
        pickle.dump(ds, f)
    return ds


def nhom_theo_hang(ds, buoc):
    """Gom TN thành các nhánh theo hàng y (mỗi nhánh 1 hoặc 2 hàng liền kề cách nhau 'buoc'), sắp theo lý trình.
    Trả [(y_dau_hang, [TN...])]."""
    ys = sorted({round(s['y0'] / buoc) * buoc for s in ds}, reverse=True)
    used, out = set(), []
    for y in ys:
        if y in used:
            continue
        band = [y]; used.add(y)
        if y - buoc in ys and (y - buoc) not in used:
            band.append(y - buoc); used.add(y - buoc)
        v = sorted([s for s in ds if round(s['y0'] / buoc) * buoc in band and s['km'] is not None], key=lambda s: s['km'])
        out.append((band[0], v))
    return out


def chon_tn(pv, ds_tep, buoc):
    v = next((vv for y, vv in nhom_theo_hang(ds_tep, buoc) if y == pv['hang_y']), None)
    if v is None:
        raise ValueError(f"Không có hàng trắc ngang y = {pv['hang_y']} (nhánh {pv['nhanh']}). Chạy khao-sat để xem các hàng.")
    v = [s for s in v if s['km'] is not None]
    if 'tu_km' in pv:
        v = [s for s in v if s['km'] >= pv['tu_km'] - 1e-6]
    if 'den_km' in pv:
        v = [s for s in v if s['km'] <= pv['den_km'] + 1e-6]
    if 'den_coc' in pv:
        km_h = next(s['km'] for s in v if s['coc'] == pv['den_coc'])
        v = [s for s in v if s['km'] <= km_h + 1e-6]
    return v


def vung_vat_lieu(s, hs):
    """Đa giác từng vật liệu: polygonize đường nét của layer (chịu được vòng vẽ không đóng hoặc đi lại đoạn đầu)."""
    out = {}
    for k, v in hs['vat_lieu'].items():
        ls = unary_union([LineString(p + ([p[0]] if p[0] != p[-1] else [])) for p, _, _ in s['duong'].get(k, []) if len(p) >= 2])
        if ls.is_empty:
            out[k] = Polygon(); continue
        gs = [g for g in polygonize(ls) if g.area > v['dien_tich_min']]
        out[k] = unary_union(gs) if gs else Polygon()
    return out


def day_khuon(s):
    """Đáy khuôn đường: đáy thấp nhất của các đường khuôn theo x; trả [(x,y)] hoặc None."""
    gs = [LineString(p) for p, _, _ in s['duong'].get('khuon', [])]
    if not gs:
        return None
    xs = sorted({round(c[0], 6) for g in gs for c in g.coords})
    pts = []
    for x in xs:
        ys = []
        for g in gs:
            c = list(g.coords)
            for (x1, y1), (x2, y2) in zip(c[:-1], c[1:]):
                if x2 != x1 and min(x1, x2) - 1e-5 <= x <= max(x1, x2) + 1e-5:   # xs làm tròn 1e-6 nên dung sai 1e-5 (giữ điểm biên)
                    ys.append(y1 + (y2 - y1) * (x - x1) / (x2 - x1))
        if ys:
            pts.append((x, min(ys)))
    return pts if len(pts) >= 2 else None


def tim_va_cao_do(s, hs):
    """Gốc tọa độ tại tim trên đường tự nhiên: KC = x - x_tim, CĐ = cd_tn + (y - y_tn).
    x_tim: đường trục tim đứng trong bảng TN (dự phòng đỉnh mặt đường). cd_tn: bảng 'Cao độ tự nhiên' tại x_tim + lệch chữ
    (dự phòng nhãn đầu đề, vì nhãn đầu đề của TVTK có thể chưa cập nhật)."""
    T = hs['tim']
    ks = [p for p, _, _ in s['duong'].get('khuon', [])]
    mp = [q for p, _, _ in s['duong'].get('mat', []) for q in p] or [q for p in ks for q in p]
    x_tim = None
    x_doan = s['x0'] + T['lech_x_tu_nhan']
    tl = [t for t in s.get('tim_lines', []) if abs(t[0] - x_doan) < T['pham_vi_tim']]
    if tl:
        x_tim = min(tl, key=lambda t: abs(t[0] - x_doan))[0]
    if x_tim is None:
        if not mp:
            return None
        x_tim = max(mp, key=lambda q: q[1])[0]
    y_tn = None
    for p, _, _ in s['duong'].get('tu_nhien', []):
        for (x1, y1), (x2, y2) in zip(p[:-1], p[1:]):
            if x2 != x1 and min(x1, x2) - 1e-6 <= x_tim <= max(x1, x2) + 1e-6:
                y_tn = y1 + (y2 - y1) * (x_tim - x1) / (x2 - x1); break
        if y_tn is not None:
            break
    if y_tn is None:
        return None
    L = hs['layer']
    hang = {}
    for ly, x, y, t in s.get('txt', []):
        if ly == L['bang_tn'] and t.strip().startswith(T['tien_to_hang']):
            hang[t.strip()] = y

    def gia_tri(ten):
        yh = next((y for k, y in hang.items() if k.startswith(ten)), None)
        if yh is None:
            return None
        c = [(abs(x - (x_tim + T['lech_chu_bang'])), float(t)) for ly, x, y, t in s.get('txt', [])
             if ly == L['gia_tri_bang'] and abs(y - yh) < 0.6 and re.fullmatch(r'-?\d+(\.\d+)?', t.strip())]
        return min(c)[1] if c else None
    cd_tn_bang = gia_tri(T['hang_cd_tu_nhien'])
    cd_tn = cd_tn_bang if cd_tn_bang is not None else s.get('cd_tn_hdr')
    cd_tk = gia_tri(T['hang_cd_thiet_ke'])
    if cd_tn is None:
        return None
    y_dinh = max((q[1] for p in ks for q in p if abs(q[0] - x_tim) < 1e-3), default=None)
    return {'x_tim': x_tim, 'y_tn': y_tn, 'cd_tn': cd_tn, 'cd_tk_nhan': cd_tk,
            'cd_tk_tinh': None if y_dinh is None else cd_tn + (y_dinh - y_tn)}


# ----------------------------------------------------------------------------------------------- phân lớp
def _y_tai(pts, x):
    for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
        if x2 != x1 and min(x1, x2) - 1e-9 <= x <= max(x1, x2) + 1e-9:
            return y1 + (y2 - y1) * (x - x1) / (x2 - x1)
    return pts[0][1] if x < pts[0][0] else pts[-1][1]


def thong_so_mat(s):
    """Từ khuôn đường: đường T (đáy khuôn), mép mặt đường trái/phải, cao độ mép, độ dốc đo được. None nếu không có khuôn."""
    ref = day_khuon(s)
    if ref is None:
        return None
    ks = [q for p, _, _ in s['duong'].get('khuon', []) for q in p]
    xl, xr = ref[0][0], ref[-1][0]
    yl = max(y for x, y in ks if abs(x - xl) < 1e-3)
    yr = max(y for x, y in ks if abs(x - xr) < 1e-3)
    sl = (ref[1][1] - ref[0][1]) / (ref[1][0] - ref[0][0])
    sr = (ref[-1][1] - ref[-2][1]) / (ref[-1][0] - ref[-2][0])
    return {'T': ref, 'xl': xl, 'xr': xr, 'yl': yl, 'yr': yr, 'dl': sl, 'dr': -sr}


def kiem_le(r, doc_le, dx=0.3):
    """Độ dốc lề: tại dx ngoài mép mặt đường, cao độ mặt vùng đắp so với đường dốc doc_le. [(bên, y_vùng, y_lý_thuyết)]."""
    m, out = r['mat'], []
    if not m:
        return out
    for ben, x, y in (('trái', m['xl'] - dx, m['yl'] - doc_le * dx), ('phải', m['xr'] + dx, m['yr'] - doc_le * dx)):
        g = LineString([(x, y - 3), (x, y + 3)]).intersection(r['dap'])
        if not g.is_empty:
            out.append((ben, g.bounds[3], y))
    return out


def _rut_gon_gap_khuc(pts, eps=1e-4):
    """Sắp X tăng dần, bỏ đỉnh trùng và đỉnh thẳng hàng (giữ 2 điểm biên và mọi điểm đổi độ dốc)."""
    if len(pts) < 2:
        return list(pts)
    if pts[0][0] > pts[-1][0]:
        pts = list(reversed(pts))
    clean = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - clean[-1][0]) > 1e-6 or abs(p[1] - clean[-1][1]) > 1e-6:
            clean.append(p)
    if len(clean) <= 2:
        return clean
    out = [clean[0]]
    for i in range(1, len(clean) - 1):
        x0, y0 = out[-1]; x1, y1 = clean[i]; x2, y2 = clean[i + 1]
        L1 = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5; L2 = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
        if L1 < 1e-6 or L2 < 1e-6:
            continue
        L12 = ((x2 - x0) ** 2 + (y2 - y0) ** 2) ** 0.5
        dist = abs((x2 - x0) * (y1 - y0) - (y2 - y0) * (x1 - x0)) / L12 if L12 > 1e-9 else 0.0
        if dist > eps:
            out.append(clean[i])
    out.append(clean[-1])
    return out


def _gop_doan_lien_tiep(segs, tol=1e-4):
    """Nối các đoạn gấp khúc nối đuôi nhau trong dung sai tol (linemerge đòi khớp từng bit)."""
    if not segs:
        return []
    segs = sorted([_rut_gon_gap_khuc(s) for s in segs if len(s) >= 2], key=lambda s: s[0][0])
    out = [list(segs[0])]
    for s in segs[1:]:
        if abs(out[-1][-1][0] - s[0][0]) <= tol and abs(out[-1][-1][1] - s[0][1]) <= tol:
            out[-1].extend(s[1:])
        else:
            out.append(list(s))
    return [_rut_gon_gap_khuc(s) for s in out]


def _upper_envelope(poly, eps_in=1e-4):
    """Các đoạn biên trên thực của đa giác (phía dưới trong poly, phía trên ngoài poly)."""
    coords = list(poly.exterior.coords)
    segs = []
    for p1, p2 in zip(coords[:-1], coords[1:]):
        if abs(p2[0] - p1[0]) < 1e-5:
            continue
        mx, my = (p1[0] + p2[0]) / 2.0, (p1[1] + p2[1]) / 2.0
        if poly.contains(Point(mx, my - eps_in)) and not poly.contains(Point(mx, my + eps_in)):
            segs.append([p1, p2] if p1[0] < p2[0] else [p2, p1])
    return _gop_doan_lien_tiep(segs)


def mat_tren_thuc(poly, top_pts=None, force_upper=False):
    """Đoạn mặt trên thực của mảnh lớp; loại đoạn râu 0 diện tích; kiểm K9: đỉnh xuất ra nằm trên biên đa giác <= 1 mm."""
    segs_out, nguon = [], 'top'
    if top_pts and not force_upper:
        top_ls = LineString(top_pts)
        inter = poly.buffer(1e-5).intersection(top_ls)
        raw_lines = [g for g in getattr(inter, 'geoms', [inter]) if g.geom_type == 'LineString' and g.length > 1e-4]
        xs_cut = sorted({p[0] for p in poly.exterior.coords} | {p[0] for p in top_pts})
        valid = []
        for ln in raw_lines:
            c = list(ln.coords)
            x_lo, x_hi = min(p[0] for p in c), max(p[0] for p in c)
            xs = sorted({x_lo, x_hi} | {x for x in xs_cut if x_lo + 1e-6 < x < x_hi - 1e-6})
            for xa_s, xb_s in zip(xs[:-1], xs[1:]):
                if xb_s - xa_s < 1e-5:
                    continue
                mx = (xa_s + xb_s) / 2.0
                if poly.contains(Point(mx, _y_tai(top_pts, mx) - 1e-4)):
                    valid.append([(xa_s, _y_tai(top_pts, xa_s)), (xb_s, _y_tai(top_pts, xb_s))])
        if valid:
            segs_out = _gop_doan_lien_tiep(valid)
    if not segs_out:
        segs_out, nguon = _upper_envelope(poly), 'upper_envelope'
    max_d = 0.0
    for seg in segs_out:
        for x, y in seg:
            d = Point(x, y).distance(poly.boundary)
            max_d = max(max_d, d)
            assert d <= 1e-3, f'Lỗi K9: đỉnh ({x:.4f},{y:.4f}) cách biên đa giác {d:.5f} m > 1 mm'
    return segs_out, nguon, max_d


def _gan_vi_tri(poly, x_tim, nhom):
    x0, _, x1, _ = poly.bounds
    if nhom == 'LE':
        return 'Lề trái' if (x0 + x1) / 2 < x_tim else 'Lề phải'
    if x0 < x_tim - 1e-3 and x1 > x_tim + 1e-3:
        return 'Toàn bề rộng'
    return 'Bên trái' if (x0 + x1) / 2 < x_tim else 'Bên phải'


def phan_lop(s, hs, qt, x_tim=None, toi_da=100):
    """Phân lớp tách riêng từng vật liệu theo quy tắc qt = {day, t_min, doc_mat, doc_le, vat_lieu: {ma: {co_le}}}.
    Trả None nếu không có vùng đắp; ngược lại dict: lop[ma] = [lớp...], s[ma], geo[ma], dap, mat, T, x_tim, kiem."""
    vung = vung_vat_lieu(s, hs)
    ma_vl = list(qt['vat_lieu'])
    F = unary_union([vung[k] for k in ma_vl])
    if F.is_empty or F.area < 1e-6:
        return None
    doc_mat, doc_le, t_min = qt['doc_mat'], qt['doc_le'], qt['t_min']
    mat = thong_so_mat(s)
    co_khuon = mat is not None
    if x_tim is None:
        m0 = tim_va_cao_do(s, hs)
        x_tim = m0['x_tim'] if m0 else (mat['T'][len(mat['T']) // 2][0] if co_khuon else (F.bounds[0] + F.bounds[2]) / 2)
    xa, xb = F.bounds[0] - 1.0, F.bounds[2] + 1.0
    ymin, ymax = F.bounds[1] - 0.5, F.bounds[3] + 2.0
    if co_khuon:
        T = list(mat['T'])
        sl = (T[1][1] - T[0][1]) / (T[1][0] - T[0][0]); sr = (T[-1][1] - T[-2][1]) / (T[-1][0] - T[-2][0])
        T = [(xa, T[0][1] + sl * (xa - T[0][0]))] + T + [(xb, T[-1][1] + sr * (xb - T[-1][0]))]
        xl, xr = mat['xl'], mat['xr']
    else:
        T = [(xa, F.bounds[3]), (xb, F.bounds[3])]; xl, xr = xa, xb
    it = doc_day(qt['day'])
    ds = [next(it) for _ in range(toi_da)]
    TREN_T = Polygon(T + [(xb, ymax + 5), (xa, ymax + 5)]).buffer(0)
    DUOI_T = Polygon(T + [(xb, ymin - 5), (xa, ymin - 5)]).buffer(0)

    def nua_duoi(ln):
        return Polygon(list(ln) + [(ln[-1][0], ymin - 5), (ln[0][0], ymin - 5)]).buffer(0)

    k9_max = 0.0

    def dong_goi_manh(geo, nhom, top_pts, doc, force_upper=False):
        nonlocal k9_max
        out = []
        for poly in sorted(polys(geo, 1e-6), key=lambda p: p.bounds[0]):
            segs, nguon, dmax = mat_tren_thuc(poly, top_pts, force_upper=force_upper)
            k9_max = max(k9_max, dmax)
            out.append({'geo': poly, 'area': poly.area, 'day_max': day_toi_da(poly), 'top': top_pts, 'doc': doc,
                        'ben': _gan_vi_tri(poly, x_tim, nhom), 'top_segs': segs, 'nguon_mat': nguon, 'k9_m': dmax})
        return out

    def chia_nen(vl, truoc0, force_dau):
        truoc, d_cong, j, nen = truoc0, 0.0, 1, []
        while j <= toi_da:
            d_cong += ds[j - 1]
            ln = [(x, y - d_cong) for x, y in T]
            nho = nua_duoi(ln)
            v = truoc.difference(nho).intersection(vl)
            if not v.is_empty and v.area > 1e-6:
                nen.append({'geo': v, 'day': ds[j - 1], 'top': [(x, y + ds[j - 1]) for x, y in ln], 'gop': False,
                            'force_upper': force_dau and j == 1})
            truoc = nho; j += 1
            if max(y for _, y in ln) < vl.bounds[1] - 0.01:   # đường cao nhất đã xuống dưới đáy vùng (không dùng điểm thấp nhất: thiếu dải đáy)
                break
        if len(nen) > 1 and day_toi_da(nen[-1]['geo']) < t_min:
            a = nen.pop(); nen[-1]['geo'] = unary_union([nen[-1]['geo'], a['geo']]); nen[-1]['gop'] = True
        return nen

    kq = {}
    for ma in ma_vl:
        vl = vung[ma]
        ds_lop = []
        if vl.is_empty or vl.area <= 1e-6:
            kq[ma] = ds_lop; continue
        if qt['vat_lieu'][ma].get('co_le'):
            cac_ben = []
            if co_khuon:
                cac_ben = [('LE TRAI', [(xa, mat['yl'] - doc_le * (xl - xa)), (xl, mat['yl'])], box(xa - 1, ymin - 5, xl, ymax + 5)),
                           ('LE PHAI', [(xr, mat['yr']), (xb, mat['yr'] - doc_le * (xb - xr))], box(xr, ymin - 5, xb + 1, ymax + 5))]
            theo_ben, gop_le = {}, set()
            for ten, ln0, zone in cac_ben:
                k, truoc, ds_l, d_cong = 1, zone, [], 0.0
                while k <= toi_da:
                    d_cong += ds[k - 1]
                    ln = [(x, y - d_cong) for x, y in ln0]
                    nho = nua_duoi(ln).intersection(zone)
                    v = truoc.difference(nho).intersection(TREN_T).intersection(vl)
                    if v.is_empty or v.area < 1e-6:
                        break
                    ds_l.append((k, v, [(x, y + ds[k - 1]) for x, y in ln], ds[k - 1]))
                    truoc = nho; k += 1
                while len(ds_l) > 1 and day_toi_da(ds_l[-1][1]) < ds_l[-1][3] - 1e-3:   # lớp lề cuối chưa đầy: gộp lên
                    a = ds_l.pop(); kk, v0, top0, dd0 = ds_l[-1]
                    ds_l[-1] = (kk, unary_union([v0, a[1]]), top0, dd0); gop_le.add(kk)
                theo_ben[ten] = ds_l
            n_le = max([len(v) for v in theo_ben.values()] + [0])
            for k in range(1, n_le + 1):
                pieces, dd_k = [], ds[k - 1]
                for ten, ds_l in theo_ben.items():
                    for kk, v, top, dd in ds_l:
                        if kk == k:
                            dd_k = dd
                            pieces += dong_goi_manh(v, 'LE', top, doc_le)
                if pieces:
                    ds_lop.append({'nhom': 'LE', 'day': dd_k, 'pieces': pieces, 'gop': k in gop_le})
            for item in chia_nen(vl, DUOI_T, False):
                pieces = dong_goi_manh(item['geo'], 'NEN', item['top'], doc_mat)
                if pieces:
                    ds_lop.append({'nhom': 'NEN', 'day': item['day'], 'pieces': pieces, 'gop': item['gop']})
        else:
            tren = vl.intersection(TREN_T)
            co_tren_T = (not tren.is_empty) and tren.area > 1e-6
            truoc0 = Polygon([(xa, ymax + 5), (xb, ymax + 5), (xb, ymin - 5), (xa, ymin - 5)]) if co_tren_T else DUOI_T
            for item in chia_nen(vl, truoc0, co_tren_T):
                pieces = dong_goi_manh(item['geo'], 'NEN', item['top'], doc_mat, force_upper=item['force_upper'])
                if pieces:
                    ds_lop.append({'nhom': 'NEN', 'day': item['day'], 'pieces': pieces, 'gop': item['gop'],
                                   'dinh_gap_khuc': item['force_upper']})
        for i, l in enumerate(ds_lop, 1):
            l['stt'] = i
            l['area'] = sum(p['area'] for p in l['pieces'])
            l['chord'] = max(p['day_max'] for p in l['pieces'])
        kq[ma] = ds_lop
    sai = {ma: sum(l['area'] for l in kq[ma]) - vung[ma].area for ma in ma_vl}
    return {'lop': kq, 's': {ma: vung[ma].area for ma in ma_vl}, 'geo': {ma: vung[ma] for ma in ma_vl},
            'dap': F, 'co_khuon': co_khuon, 'mat': mat, 'T': T, 'x_tim': x_tim,
            'kiem': {'K2': all(abs(v) < 1e-5 for v in sai.values()), 'sai': sai,
                     'K9_max_mm': round(k9_max * 1000, 4), 'K9_dat': k9_max <= 1e-3}}


def duong_chia_lop(r):
    """Đường chia lớp theo từng vật liệu: biên mỗi mảnh lớp trừ biên ngoài của chính vật liệu đó."""
    out = {}
    for ma, ds_lop in r['lop'].items():
        out[ma] = []
        g0 = r['geo'][ma]
        if g0.is_empty or not ds_lop:
            continue
        bien = g0.boundary.buffer(1e-4)
        for l in ds_lop:
            for p in l['pieces']:
                g = p['geo'].boundary.difference(bien)
                for q in getattr(g, 'geoms', [g]):
                    if q.geom_type == 'LineString' and q.length > 1e-3:
                        out[ma].append(q)
    return out
