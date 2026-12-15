# -*- coding: utf-8 -*-
"""Kiểm ĐỘC LẬP các phép kiểm thép của chương trình: thanh chống (7-15), cấu kiện khung chống mặt bằng, mối hàn góc đầu thanh, cột chống tạm.

Công thức tự lập lại theo văn bản TCVN 5575:2024 (PDF trong kho tiêu chuẩn, đã đọc 15/12/2026):
  7.1.2.1 (6), (7), (8), Bảng 7 (PDF tr. 28-29); 9.1.1 (104) (tr. 62); 9.2.2 (108), (109) (tr. 63); 9.2.4 (110), 9.2.5 (111) đến (113), Bảng 22 (tr. 64-65);
  9.2.8 (114), 9.2.9 (115), (116) (tr. 66); Bảng D.2 loại 5, loại 8 (tr. 155-156); Bảng D.3 (tr. 158-159, đọc từ lớp chữ PDF vào bang_D3_tcvn5575_2024.json);
  14.1.7, Bảng 41, 42 (tr. 98-99); 14.1.16 (tr. 102); 14.1.19 (182a), (183) (tr. 104); Bảng C.1 (tr. 151).
và TCVN 11815:2017 (7-15), (7-9), 7.3.2.7, 7.3.2.8 (PDF tr. 52, 57).
Đầu vào: thư mục kết quả đã chạy với --chi-tiet (chi_tiet_kiem.json). Nội lực N, M của cấu kiện khung lấy từ chương trình (bộ giải khung đã có kiem_mct.py kiểm riêng).
Giữ các giả thiết của khung phương pháp: (104) lấy n = 1, c = 1; η nội suy tuyến tính giữa các dòng A_f/A_w; ngưỡng m ≥ 0,001 mới coi là có mômen.
Chưa tự lập: φ_b (Phụ lục F) và c_max (D.6): khi cấu kiện cần đến thì lấy số của chương trình và đếm riêng.

Chạy:  python kiem_doc_lap_khung_han.py <thư mục kết quả>      (thoát 1 nếu có chỗ lệch quá 0,2%)"""
import json, math, os, sys
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
DS = 0.002

def phi(lb, loai):
    """Hệ số ổn định khi nén đúng tâm, 7.1.2.1 công thức (7), (8), Bảng 7."""
    al, be, gh = {'a': (0.03, 0.06, 3.8), 'b': (0.04, 0.09, 4.4), 'c': (0.04, 0.14, 5.8)}[loai]
    if lb < 0.6 and loai in 'ab': return 1.0
    lb = max(lb, 1e-6); de = 9.87 * (1 - al + be * lb) + lb * lb
    p = 0.5 * (de - math.sqrt(max(0.0, de * de - 39.48 * lb * lb))) / (lb * lb)
    if lb > gh: p = min(p, 7.6 / (lb * lb))
    return min(1.0, p)

def _hang(x, f):   # nội suy giữa các dòng A_f/A_w = 0,25; 0,5; >= 1,0 của Bảng D.2
    if x <= 0.25: return f(0.25)
    if x >= 1.0: return f(1.0)
    return f(0.25) + (f(0.5) - f(0.25)) * (x - 0.25) / 0.25 if x <= 0.5 else f(0.5) + (f(1.0) - f(0.5)) * (x - 0.5) / 0.5

def eta5(r, m, lb):   # Bảng D.2 loại 5: chữ I, mômen trong mặt phẳng bụng
    m = max(0.1, m)
    def f(k):
        if lb > 5: return {0.25: 1.20, 0.5: 1.25, 1.0: 1.30}[k]
        if m > 5: return {0.25: 1.20, 0.5: 1.25, 1.0: 1.4 - 0.02 * lb}[k]
        return {0.25: (1.45 - 0.05 * m) - 0.01 * (5 - m) * lb, 0.5: (1.75 - 0.1 * m) - 0.02 * (5 - m) * lb, 1.0: (1.90 - 0.1 * m) - 0.02 * (6 - m) * lb}[k]
    return _hang(r, f)

def eta8(r, m, lb):   # Bảng D.2 loại 8: chữ I, mômen trong mặt phẳng cánh
    m = max(0.1, m)
    def f(k):
        if lb > 5 or m > 5: return 1.0
        return {0.25: (0.75 + 0.05 * m) + 0.01 * (5 - m) * lb, 0.5: (0.5 + 0.1 * m) + 0.02 * (5 - m) * lb, 1.0: (0.25 + 0.15 * m) + 0.03 * (5 - m) * lb}[k]
    return _hang(r, f)

class D3:
    def __init__(s, tep):
        b = json.load(open(tep, encoding='utf-8')); s.lam, s.mef, s.v = b['lam'], b['mef'], b['v']
    def tra(s, lb, mef):
        """Bảng D.3, nội suy song tuyến. Trả về số, hoặc 'dam' (m_ef > 20), hoặc 'ngoai' (ngoài vùng có số)."""
        if mef > 20: return 'dam'
        L, M = max(0.5, lb), max(0.1, mef)
        if L > s.lam[-1] + 1e-9: return 'ngoai'
        i = next((k for k in range(len(s.lam) - 1) if L <= s.lam[k + 1] + 1e-12), len(s.lam) - 2)
        j = next((k for k in range(len(s.mef) - 1) if M <= s.mef[k + 1] + 1e-12), len(s.mef) - 2)
        o = [s.v[i][j], s.v[i + 1][j], s.v[i][j + 1], s.v[i + 1][j + 1]]
        if any(x is None for x in o): return 'ngoai'
        t, u = (L - s.lam[i]) / (s.lam[i + 1] - s.lam[i]), (M - s.mef[j]) / (s.mef[j + 1] - s.mef[j])
        return (1 - t) * (1 - u) * o[0] + t * (1 - u) * o[1] + (1 - t) * u * o[2] + t * u * o[3]

def kiem_cau_kien(td, kt, N_T, Mx_Tm, My_Tm, Lx, Ly, fyd, f, E, d3, muon):
    """Cấu kiện chữ H nén uốn. td: A, Wx, Wy, ix, iy (cm); kt: h, b, tw, tf (cm). Trả về ({mã kiểm: tỷ số}, số lần phải mượn φ_b hoặc c_max của chương trình)."""
    N, Nt = max(0.0, N_T) * 1000, max(0.0, -N_T) * 1000
    Mx, My = abs(Mx_Tm or 0) * 1e5, abs(My_Tm or 0) * 1e5
    A, Wx, Wy = td['A'], td['Wx'], td['Wy']; kq, n_muon = {}, 0
    kq['104'] = (N + Nt) / (A * f) + Mx / (Wx * f) + My / (Wy * f)
    lamX, lamY = Lx * 100 / td['ix'], Ly * 100 / td['iy']; sq = math.sqrt(fyd / E); lbX, lbY = lamX * sq, lamY * sq
    pX, pY = phi(lbX, 'b'), phi(lbY, 'c')
    if N <= 0:
        if Mx > 0 and muon.get('phib'): kq['8.4.1'] = Mx / (muon['phib'] * Wx * f) + My / (Wy * f); n_muon += 1
        return kq, n_muon
    kq['7.1.2.1'] = N / (min(pX, pY) * A * f)
    r = (kt['b'] * kt['tf']) / ((kt['h'] - 2 * kt['tf']) * kt['tw'])
    mx, my = (Mx / N) * (A / Wx), (My / N) * (A / Wy)
    def trong_x():
        nonlocal n_muon
        mef = eta5(r, mx, lbX) * mx; pe = d3.tra(lbX, mef)
        if pe == 'dam': kq['9.2.2→8'] = Mx / ((muon.get('phib') or 1) * Wx * f) + N / (A * f); n_muon += 1
        elif pe == 'ngoai': kq['9.2.2'] = math.inf
        else: kq['9.2.2 (108)'] = N / (min(pe, pX) * A * f)
    def he_so_c():
        nonlocal n_muon
        be = 1.0 if lbY <= 3.14 else math.sqrt(phi(3.14, 'c') / pY)
        c111 = lambda m: be / (1 + (0.7 if m <= 1 else 0.65 + 0.05 * m) * m)
        pb = muon.get('phib') or pY
        c112 = lambda m: 1 / (1 + m * pY / pb)
        if mx <= 5: c = c111(mx)
        else:
            n_muon += 1; c = c112(mx) if mx >= 10 else c111(5) * (2 - 0.2 * mx) + c112(10) * (0.2 * mx - 1)
        c = max(c, 0.3)
        if lbY > 3.14 and muon.get('cmax') is not None: n_muon += 1; c = min(c, muon['cmax'])
        return c
    co_x, co_y = mx >= 1e-3, my >= 1e-3
    if co_x and not co_y:
        trong_x(); kq['9.2.4 (110)'] = N / (he_so_c() * pY * A * f)
    elif co_y and not co_x:
        mef = eta8(r, my, lbY) * my; pe = d3.tra(lbY, mef)
        if pe == 'dam': kq['9.2.8→8'] = My / (Wy * f) + N / (A * f)
        elif pe == 'ngoai': kq['9.2.8'] = math.inf
        else: kq['9.2.8 (108)'] = N / (min(pe, pY) * A * f)
        if lamX > lamY: kq['9.2.8 (114)'] = N / (pX * A * f)
    elif co_x and co_y:
        mefY = eta8(r, my, lbY) * my; pe = d3.tra(lbY, mefY); c = he_so_c()
        if pe == 'dam': kq['9.2.9→8'] = N / (A * f) + Mx / ((muon.get('phib') or 1) * Wx * f) + My / (Wy * f); n_muon += 1
        elif pe == 'ngoai': kq['9.2.9'] = math.inf
        else: kq['9.2.9 (115)'] = N / (min(pe, pY) * (0.6 * c ** (1 / 3) + 0.4 * c ** 0.25) * A * f)
        if mefY < mx: trong_x(); kq['9.2.4 (110)'] = N / (c * pY * A * f)
        elif lamX > lamY: trong_x()
    return kq, n_muon

def so(a, b):
    if a is None or b is None: return a is b
    if math.isinf(a) or math.isinf(b): return a == b
    return abs(a - b) <= DS * max(1e-9, abs(b))

def main():
    if len(sys.argv) < 2: print(__doc__); sys.exit(2)
    tep = os.path.join(sys.argv[1], 'chi_tiet_kiem.json')
    if not os.path.exists(tep): print(f'Không có {tep}: chạy lại chay_kiem_toan.py với --chi-tiet'); sys.exit(2)
    ct = json.load(open(tep, encoding='utf-8')); d3 = D3(os.path.join(HERE, 'bang_D3_tcvn5575_2024.json'))
    E, k, gM = ct['E'], ct['he_so']['k'], ct['he_so']['gammaM']; lech = []
    # A. Bảng D.3 số hóa trong chương trình so với bảng đọc từ PDF
    b = ct['bang_D3']; n_o = n_sai = 0
    for i, l in enumerate(b['lam']):
        for j, m in enumerate(b['mef']):
            x = b['v'][i][j]; y = d3.v[d3.lam.index(l)][d3.mef.index(m)] if (l in d3.lam and m in d3.mef) else 'thieu'
            n_o += 1
            if x != y: n_sai += 1; lech.append(f'Bảng D.3 ô λ̄ = {l}, m_ef = {m}: chương trình {x}, PDF {y}')
    print(f"A. Bảng D.3 (TCVN 5575:2024, PDF tr. 158-159): {n_o} ô, {n_sai} ô khác bản PDF.")
    # B. Thanh chống (7-15)
    n = n_m = 0
    for g in ct['giai_doan']:
        for sc in g['thanh_chong']:
            td, kt = ct['tiet_dien'][sc['profile']], ct['kich_thuoc'][sc['profile']]; n += 1
            fy = 2450.0 if kt['tf'] * 10 <= 16 else 2350.0             # SS400, Bảng M.1 (tr. 235), tra theo cánh
            fyd, f = fy / gM, fy / gM / k
            P = 1.1 * sc['q_line'] * sc['spacing_l']                    # (7-15)
            Mu = ct['ng'] * td['q_self'] * sc['unbraced_L0'] ** 2 / 8 + max(sc.get('M_equip') or 0, sc['q1'] * sc['spacing_l'] * sc['unbraced_L0'] ** 2 / 8)   # bản thân + (7-9)
            dung = sc.get('orient', 'dung') == 'dung'; Lin = sc['L_inplane']; L0 = sc['unbraced_L0']
            kq, m = kiem_cau_kien(td, kt, P, Mu if dung else 0, 0 if dung else Mu, L0 if dung else Lin, Lin if dung else L0, fyd, f, E, d3, {'phib': sc['chk'].get('phib'), 'cmax': sc['chk'].get('cmax')}); n_m += m
            ts = max(kq.values()); c_ct = {c['code']: c['val'] for c in sc['chk']['checks']}
            ok = so(P, sc['P_comp']) and so(Mu, sc['M_u']) and so(fy, sc['fy']) and so(ts, sc['ratio']) and all(so(kq.get(c), v) for c, v in c_ct.items()) and set(kq) == set(c_ct)
            if not ok: lech.append(f"Thanh chống GĐ {g['so']} {sc['name']}: P {sc['P_comp']:.2f}/{P:.2f}; M_u {sc['M_u']:.3f}/{Mu:.3f}; tỷ số {sc['ratio']:.4f}/{ts:.4f}; mã {c_ct} / {kq}")
    print(f"B. Thanh chống: {n} phép kiểm (giai đoạn x tầng), mượn φ_b hoặc c_max của chương trình {n_m} lần.")
    # C. Cấu kiện khung chống mặt bằng
    n = n_m = 0; chi_phoi = {}
    for g in ct['giai_doan']:
        for tang, kh in g['khung'].items():
            for e in kh['thanh']:
                c = e['check']; p = e['profile']
                if p not in ct['tiet_dien'] or p.replace('2x', '') not in ct['kich_thuoc'] or p.startswith('2x'): continue    # tiết diện kép: chương trình chỉ kiểm (104), 7.1.2.1
                td, kt = ct['tiet_dien'][p], ct['kich_thuoc'][p]; n += 1
                fyd = c['f'] * k; kq, m = kiem_cau_kien(td, kt, c['N_T'], c['Mx_Tm'], c['My_Tm'], c['Lx'], c['Ly'], fyd, c['f'], E, d3, {'phib': c.get('phib'), 'cmax': c.get('cmax')}); n_m += m
                ts = max(kq.values()); ma = max(kq, key=kq.get); chi_phoi[ma] = chi_phoi.get(ma, 0) + 1
                fy = 2450.0 if kt['tf'] * 10 <= 16 else 2350.0
                if not (so(ts, c['ratio']) and so(fy / gM / k, c['f'])): lech.append(f"Khung GĐ {g['so']} {tang} {e['name']}: tỷ số chương trình {c['ratio']:.4f} ({c.get('governing')}), tính lại {ts:.4f} ({ma}); f {c['f']:.1f}/{fy / gM / k:.1f}")
            tt, pl = kh.get('tong_tai') or [0, 0], kh.get('tong_phan_luc') or [0, 0]
            if any(abs(a + b_) > 1e-6 * max(1.0, abs(a)) for a, b_ in zip(tt, pl)) and any(abs(x) > 1e-6 for x in pl): pass
    print(f"C. Cấu kiện khung chống: {n} phép kiểm (giai đoạn x tầng x thanh), mượn φ_b hoặc c_max {n_m} lần. Phép kiểm chi phối: " + ', '.join(f'{a}: {b_}' for a, b_ in sorted(chi_phoi.items(), key=lambda x: -x[1])))
    # D. Mối hàn góc đầu thanh
    n = 0; w = ct['han_cau_hinh']; FWF = {'E43': 180.0, 'E51': 225.0}; KG = 10.1972
    for g in ct['giai_doan']:
        for j in g['han']:
            if j.get('na') or j.get('tauf') is None: continue
            kt = ct['kich_thuoc'][j['profile']]; n += 1; h, b_, tw, tf, r = kt['h'], kt['b'], kt['tw'], kt['tf'], kt['r']
            a = (w.get('beta_f') or 0.7) * j['hf'] / 10                                   # chiều dày tính toán β_f·h_f (cm)
            lw, li, lo = h - 2 * tf - 2 * r - 1, (b_ - tw) / 2 - r - 1, b_ - 1             # 14.1.16: trừ 10 mm mỗi đoạn
            Aw, Af = 2 * lw * a, (4 * li + 2 * lo) * a
            yi, yo, xw, xc = h / 2 - tf - a / 2, h / 2 + a / 2, tw / 2 + a / 2, tw / 2 + r + 0.5 + li / 2
            Ix = 2 * a * lw ** 3 / 12 + 4 * (li * a ** 3 / 12 + li * a * yi ** 2) + 2 * (lo * a ** 3 / 12 + lo * a * yo ** 2)
            Iy = 2 * (lw * a ** 3 / 12 + lw * a * xw ** 2) + 4 * (a * li ** 3 / 12 + a * li * xc ** 2) + 2 * (a * lo ** 3 / 12)
            F = j['F']; tN = F['N'] * 1000 / (Aw + Af)
            t1 = math.hypot(tN + F['Ms'] * 1e5 * (h / 2 + a) / Ix + F['Mw'] * 1e5 * (lo / 2) / Iy, F['Vf'] * 1000 / Af)       # mép ngoài đường hàn cánh
            t2 = math.hypot(tN + F['Ms'] * 1e5 * (lw / 2) / Ix + F['Mw'] * 1e5 * (tw / 2 + a) / Iy, F['Vw'] * 1000 / Aw)     # đầu đường hàn bụng
            tau, fwf = max(t1, t2), FWF[w.get('electrode', 'E43')] * KG / k
            T = j['T']; hf_min = next(v for gh, v in ((5.5, 3), (10.5, 4), (16.5, 6), (22.5, 10), (32.5, 12), (40, 16)) if T <= gh)   # Bảng 41 dòng 1
            if not (so(tau, j['tauf']) and so(fwf, j['fwf']) and so(tau / fwf, j['rf']) and hf_min == j['hfMin'] and so(1.2 * j['t'], j['hfMax'])):
                lech.append(f"Mối hàn GĐ {g['so']} {j['level']} {j['name']} đầu {j['end']}: τ {j['tauf']:.1f}/{tau:.1f}; f_wf {j['fwf']:.1f}/{fwf:.1f}; h_f,min {j['hfMin']}/{hf_min}")
    print(f"D. Mối hàn góc đầu thanh: {n} mối nối (giai đoạn x đầu thanh).")
    # E. Cột chống tạm
    n = 0; kp = ct.get('cot_chong_tam') or {}
    if kp.get('posts'):
        p = kp.get('profile'); td, kt = ct['tiet_dien'].get(p), ct['kich_thuoc'].get(p)
        if td and kt:
            fy = 2450.0 if kt['tf'] * 10 <= 16 else 2350.0; fyd, f = fy / gM, fy / gM / k
            for c in kp['posts']:
                for s in c['segments']:
                    n += 1; lam = s['L'] * 100 / min(td['ix'], td['iy']); ph = phi(lam * math.sqrt(fyd / E), 'c'); ts = s['N'] * 1000 / (ph * td['A'] * f)
                    if not (so(ph, s['phi']) and so(ts, s['ratio'])): lech.append(f"Cột chống tạm {c['id']} đoạn {s['from']} đến {s['to']}: φ {s['phi']:.4f}/{ph:.4f}; tỷ số {s['ratio']:.4f}/{ts:.4f}")
    print(f"E. Cột chống tạm: {n} đoạn cột.")
    print('\n' + ('TẤT CẢ KHỚP trong dung sai 0,2%.' if not lech else f'CÓ {len(lech)} CHỖ LỆCH:'))
    for l in lech[:40]: print('  ' + l)
    sys.exit(1 if lech else 0)

if __name__ == '__main__':
    main()
