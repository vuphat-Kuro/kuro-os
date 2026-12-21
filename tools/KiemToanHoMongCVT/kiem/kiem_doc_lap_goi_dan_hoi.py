# -*- coding: utf-8 -*-
"""Kiểm ĐỘC LẬP phương án gối đàn hồi của chương trình (khung v1.4, TCVN 10304:2014 Phụ lục A): cừ là dầm trên các lò xo chỉ chịu nén.

Tự dựng lò xo K = b·∫C_z dz với C_z = k·z/γc (A.1), tải p_a + p_w (bỏ p_p dưới đáy hố), giải bằng phần tử hữu hạn riêng (lưới 0,02 m, khác lưới 100 phần tử
của chương trình), lặp loại lò xo bị kéo; mômen tính lại bằng tĩnh học từ phản lực. So M_max, chuyển vị lớn nhất, tổng lực lò xo, phản lực tầng chống,
kiểm L/400 của đoạn dưới và (A.7) với số chương trình.
Chạy:  python kiem_doc_lap_goi_dan_hoi.py <thư mục kết quả>     (thoát 1 nếu lệch quá dung sai)
       python kiem_doc_lap_goi_dan_hoi.py --tu-kiem             (so bộ giải với nghiệm giải tích dầm dài trên nền Winkler hai chiều, tải tập trung)"""
import json, math, os, sys
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiem_doc_lap_dam_cu import Dat, doc, KEO
KN_T = 9.80665
DS = 0.01   # dung sai 1% (hai lưới khác nhau, lò xo rời rạc)

def giai(L, EI, goi, lo_xo, q, le=0.02, diem_them=(), mot_chieu=True):
    """Dầm Euler trên gối khớp (goi: [x]) và lò xo chỉ chịu nén (lo_xo: [(x, K)]), tải phân bố q(x). Trả về x nút, v, góc xoay, phản lực gối, lực lò xo, cờ ổn định.
    Quy ước: v dương về phía hố; lò xo phía hố làm việc khi v > 0; phản lực gối âm khi cừ tì vào gối."""
    xs = sorted(set([round(i * L / max(1, round(L / le)), 9) for i in range(max(1, round(L / le)) + 1)] + [round(x, 9) for x in list(goi) + [p for p, _ in lo_xo] + list(diem_them) if 0 <= x <= L]))
    X = np.array(xs); n = len(X); K0 = np.zeros((2 * n, 2 * n)); F = np.zeros(2 * n)
    g3 = [(-math.sqrt(0.6), 5 / 9), (0.0, 8 / 9), (math.sqrt(0.6), 5 / 9)]
    for e in range(n - 1):
        h = X[e + 1] - X[e]; k = EI / h ** 3 * np.array([[12, 6 * h, -12, 6 * h], [6 * h, 4 * h * h, -6 * h, 2 * h * h], [-12, -6 * h, 12, -6 * h], [6 * h, 2 * h * h, -6 * h, 4 * h * h]])
        ix = [2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3]; K0[np.ix_(ix, ix)] += k
        for t, w in g3:
            s = (t + 1) / 2; N = np.array([1 - 3 * s * s + 2 * s ** 3, h * (s - 2 * s * s + s ** 3), 3 * s * s - 2 * s ** 3, h * (-s * s + s ** 3)])
            F[ix] += N * q(X[e] + s * h) * w * h / 2
    nut = lambda x: int(np.argmin(np.abs(X - x)))
    ig = [2 * nut(x) for x in goi]; il = [2 * nut(p) for p, _ in lo_xo]; kv = np.array([k for _, k in lo_xo])
    lam = np.ones(len(lo_xo), bool); on_dinh = False
    for _ in range(60):
        K = K0.copy()
        for i, d in enumerate(il):
            if lam[i]: K[d, d] += kv[i]
        tu_do = [d for d in range(2 * n) if d not in ig]
        u = np.zeros(2 * n); u[tu_do] = np.linalg.solve(K[np.ix_(tu_do, tu_do)], F[tu_do])
        moi = (u[il] > 0) if (len(il) and mot_chieu) else lam
        if np.array_equal(moi, lam): on_dinh = True; break
        lam = moi
    R = [float(K0[d] @ u - F[d]) for d in ig]                         # phản lực gối khớp (lò xo không nằm tại nút gối)
    Fl = np.where(lam, kv * u[il], 0.0) if len(il) else np.array([])
    return X, u[0::2], u[1::2], R, Fl, lam, on_dinh

def momen(L, q, goi, R, lo_xo, Fl, n=40000):
    """Mômen bằng tĩnh học: tải, phản lực gối và lực lò xo (lò xo đẩy ngược chiều chuyển vị)."""
    h = L / n; x = (np.arange(n) + 0.5) * h; qv = np.array([q(t) for t in x])
    I1 = np.cumsum(qv) * h - qv * h / 2; I2 = np.cumsum(qv * x) * h - qv * x * h / 2
    M = x * I1 - I2
    for xg, r in zip(goi, R): M += r * np.clip(x - xg, 0, None)
    for (xl, _), f in zip(lo_xo, Fl): M -= f * np.clip(x - xl, 0, None)
    return x, -M

def lo_xo_cua(dat, c, gd, s, gc, b, toe_el=None):
    dinh, toe, dd = dat.geom['el_top'], (dat.toe if toe_el is None else toe_el), gd['day_dao']; Le = dd - toe
    lop = []
    ds = sorted(c['soils'], key=lambda K: -K['top'])
    for i, K in enumerate(ds):
        zA, zB = max(0.0, dd - K['top']), min(Le, dd - K['bot'])
        if i == len(ds) - 1: zB = Le
        if zB > zA + 1e-9: lop.append((zA, zB, K.get('k_val') or 0.0, K))
    zs = [j * s for j in range(1, 10 ** 6) if j * s < Le - 1e-3] + [Le]
    bien = [0.0] + [(zs[i] + zs[i + 1]) / 2 for i in range(len(zs) - 1)] + [Le]
    tich = lambda z0, z1: sum(k / gc * (min(z1, zB) ** 2 - max(z0, zA) ** 2) / 2 for zA, zB, k, _ in lop if min(z1, zB) > max(z0, zA))   # ∫ k·z/γc dz, kN/m²
    return [(dinh - (dd - z), b * tich(bien[i], bien[i + 1]) / KN_T) for i, z in enumerate(zs)], lop, Le

def tu_kiem():
    """Dầm dài trên nền Winkler HAI CHIỀU, tải tập trung ở giữa: v = Pλ/(2k), M = P/(4λ), λ = (k/4EI)^(1/4) (nghiệm Hetenyi)."""
    EI, k, P, L, d, w = 8106.0, 2000.0, 10.0, 60.0, 0.05, 0.03    # T.m², T/m², T, m; lò xo cách 0,05 m; tải rải trên 3 cm
    la = (k / (4 * EI)) ** 0.25
    lx = [(i * d, k * d) for i in range(int(L / d) + 1)]
    q = lambda x: P / w if abs(x - L / 2) < w / 2 else 0.0
    X, v, th, R, Fl, lam, od = giai(L, EI, [], lx, q, le=0.05, diem_them=(L / 2 - w / 2, L / 2 + w / 2), mot_chieu=False)
    x, M = momen(L, q, [], [], lx, Fl)
    v_gt, M_gt = P * la / (2 * k), P / (4 * la); vm = float(v.max()); Mm = float(M[np.argmin(np.abs(x - L / 2))])
    print(f"Tự kiểm bộ giải (dầm dài trên nền Winkler hai chiều, tải tập trung, nghiệm Hetenyi): v_max {vm:.6f} m, giải tích {v_gt:.6f} m, lệch {abs(vm / v_gt - 1) * 100:.2f}%; M giữa dầm {Mm:.4f} T.m, giải tích {M_gt:.4f} T.m, lệch {abs(Mm / M_gt - 1) * 100:.2f}%")
    return abs(vm / v_gt - 1) < 0.01 and abs(Mm / M_gt - 1) < 0.02

def main():
    if '--tu-kiem' in sys.argv: sys.exit(0 if tu_kiem() else 1)
    if len(sys.argv) < 2: print(__doc__); sys.exit(2)
    c, t = doc(sys.argv[1]); dat = Dat(c); g0 = (c.get('sheet_pile') or {}).get('gdh') or {}
    if not g0.get('on'): print('Bộ số này không bật gối đàn hồi: không có gì để kiểm.'); sys.exit(0)
    s, gc, b = (g0.get('s') or 0.4), (g0.get('gc') or 3.0), (g0.get('b') or 1.0)
    EI = 0.21 * c['sheet_pile']['Ix']; dinh, toe = dat.geom['el_top'], dat.toe; L = dinh - toe
    if not tu_kiem(): print('Bộ giải tự kiểm KHÔNG đạt, dừng.'); sys.exit(1)
    lech, n = [], 0
    print('| GĐ | Sơ đồ | M_max CT / tính lại (T.m) | u_max CT / tính lại (mm) | Tổng lực lò xo CT / tính lại (T/m) | Lò xo làm việc CT / tính lại | Phản lực gối khớp CT / tính lại | L/400 đoạn dưới: u / giới hạn (mm) | (A.7) σ_z / cho phép (T/m²) | Kết quả |'); print('|---|---|---|---|---|---|---|---|---|---|')
    for gd in t['giai_doan']:
        for d in gd.get('goi_dan_hoi') or []:
            n += 1; sd = d['so_do']; e = next(x for x in gd['bao'] if x['so_do'] == sd)
            bot_el = e.get('goi_duoi') if e.get('goi_duoi') is not None else toe
            L = dinh - bot_el
            q = lambda x, _L=L: sum(dat.ap_luc(dinh - x, gd, sd)[:2]) if x <= _L else 0.0             # p_w + p_a, bỏ p_p
            goi = sorted(dinh - k['cao_do'] for k in gd['chong'] + gd['goi_them']); lx, lop, Le = lo_xo_cua(dat, c, gd, s, gc, b, bot_el)
            moc = [dinh - z for z in [dat.mn, gd['nuoc_trong'], gd['day_dao']] + [K['top'] for K in dat.soils] + [K['bot'] for K in dat.soils] if 0 < dinh - z < L]
            # Khung v1.5: tầng chống, gối chèn bệ chỉ tì. Bỏ gối kéo lớn nhất rồi giải lại; gối đã bỏ mà cừ lại dịch vào phía hố tại đó thì cho làm việc lại
            bo = []
            for _ in range(4 * len(goi) + 4):
                X, v, th, R, Fl, lam, od = giai(L, EI, goi, lx, q, diem_them=moc + bo)
                keo = [i for i, r in enumerate(R) if r > KEO]
                if keo: bo.append(goi.pop(max(keo, key=lambda k: R[k]))); continue
                lai = [p for p in bo if float(np.interp(p, X, v)) > 1e-9]
                if not lai: break
                p = max(lai, key=lambda p_: float(np.interp(p_, X, v))); bo.remove(p); goi = sorted(goi + [p])
            R = R + [0.0] * len(bo)                                                # gối đã loại: chương trình ghi R = 0
            x, M = momen(L, q, goi, R[:len(goi)], lx, Fl); Mm = float(np.abs(M).max()); um = float(np.abs(v).max()) * 1000
            # L/400 đoạn từ tầng chống thấp nhất đến mũi cừ, L tính đến đáy hố
            xd = dinh - gd['day_dao']; a = max(goi) if goi else 0.0; Lseg = xd - a if goi else xd
            u_seg = float(np.abs(v[X >= a - 1e-9]).max()) * 1000; gh = Lseg * 1000 / 400
            # (A.7): α_ε theo (A.4), η2 = 1/n̄ khi không có phụ tải mặt, kiểm tại l/3 và l (α_ε·l <= 2,5) hoặc 0,85/α_ε
            kbar = sum(k * (zB - zA) for zA, zB, k, _ in lop) / Le; al = (kbar * b / (gc * EI * KN_T)) ** 0.2; eta2 = 1 / 2.5
            zk = [Le / 3, Le] if al * Le <= 2.5 else [min(Le, 0.85 / al)]; a7 = []
            for z in zk:
                el = gd['day_dao'] - z; K = dat.lop(el - 1e-6); kz = next((k for zA, zB, k, _ in lop if zA - 1e-9 <= z <= zB + 1e-9), lop[-1][2])
                vz = max(0.0, float(np.interp(L - Le + z, X, v))); ph = math.radians(K['phi']); gam = K['gamma_dn'] if el < gd['nuoc_trong'] else K['gamma']
                a7.append((kz * z / gc / KN_T * vz, 0.7 * eta2 * (4 / math.cos(ph)) * (gam * z * math.tan(ph) + 0.6 * K['c'])))
            ct_a7 = [(o['sig'], o['cho_phep']) for o in (d.get('a7_chi_tiet') or {}).get('do_sau', [])]
            ct_seg = next((o for o in d.get('doan_chuyen_vi', []) if 'mũi cừ' in o['ten'] or 'Công xôn' in o['ten']), None)
            Rct = [p['R'] for p in e['R']]
            ok = (abs(Mm - e['M_max']) <= DS * max(1.0, e['M_max']) and abs(um - d['u_max_mm']) <= DS * max(1.0, d['u_max_mm']) and abs(Fl.sum() - d['tong_luc_lo_xo']) <= DS * max(1.0, d['tong_luc_lo_xo'])
                  and (int(lam.sum()) == d['so_lo_xo_lam_viec'] or abs(d['tong_luc_lo_xo']) < 1e-6) and len(lx) == d['so_lo_xo'] and len(bo) == len(e.get('da_loai') or []) and all(abs(a_ - b_) <= max(0.05, DS * abs(b_)) for a_, b_ in zip(sorted(R), sorted(Rct)))
                  and (ct_seg is None or (abs(u_seg - ct_seg['u_mm']) <= DS * max(1.0, ct_seg['u_mm']) and abs(gh - ct_seg['gioi_han_mm']) < 1e-6))
                  and len(a7) == len(ct_a7) and all(abs(x1 - y1) <= max(0.05, 0.02 * abs(y1)) and abs(x2 - y2) <= 0.005 * abs(y2) for (x1, x2), (y1, y2) in zip(a7, ct_a7)) and od == d['on_dinh'])
            if not ok: lech.append(f"GĐ {gd['so']} {sd}")
            print(f"| {gd['so']} | {sd}{' (loại ' + str(len(bo)) + ' gối kéo)' if bo else ''} | {e['M_max']:.3f} / {Mm:.3f} | {d['u_max_mm']:.2f} / {um:.2f} | {d['tong_luc_lo_xo']:.3f} / {Fl.sum():.3f} | {d['so_lo_xo_lam_viec']}/{d['so_lo_xo']} / {int(lam.sum())}/{len(lx)} | "
                  + '; '.join(f'{v_:.3f}' for v_ in Rct) + ' / ' + '; '.join(f'{v_:.3f}' for v_ in R) + f" | {u_seg:.2f} / {gh:.2f}" + (f" (CT {ct_seg['u_mm']:.2f} / {ct_seg['gioi_han_mm']:.2f})" if ct_seg else '')
                  + ' | ' + '; '.join(f'{x1:.2f} / {x2:.2f}' for x1, x2 in a7) + ' (CT ' + '; '.join(f'{y1:.2f} / {y2:.2f}' for y1, y2 in ct_a7) + f") | {'KHỚP' if ok else 'LỆCH'} |")
    print(f"\nĐã so {n} trường hợp gối đàn hồi. " + ('TẤT CẢ KHỚP trong dung sai 1%.' if not lech else 'LỆCH: ' + ', '.join(lech)))
    sys.exit(1 if lech else 0)

if __name__ == '__main__':
    main()
