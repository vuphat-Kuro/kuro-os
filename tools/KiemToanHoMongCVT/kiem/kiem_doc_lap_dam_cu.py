# -*- coding: utf-8 -*-
"""Kiểm ĐỘC LẬP áp lực và dầm cừ của chương trình cho mọi giai đoạn, mọi sơ đồ áp lực (Điều 7.3.2.6 TCVN 11815:2017).

Đọc thư mục kết quả của chay_kiem_toan.py (so_lieu_thuc_dung.json, tong_hop.json), tự dựng lại biểu đồ áp lực theo khung phương pháp
(Phụ lục D kể cả mục 13, 7.3.2.4, 7.3.2.6, các quyết định Q1, B6, B7 và khung v1.5 duyệt 15/12/2026), giải dầm bằng PHƯƠNG PHÁP LỰC
(khác bộ giải phần tử hữu hạn của chương trình), gối tì một chiều theo khung v1.5, ghép (7-14) khi có đúng một tầng chống,
rồi so M_max, phản lực từng gối và danh sách gối bị loại với số chương trình. Lệch quá dung sai thì thoát 1.

Chạy:  python kiem_doc_lap_dam_cu.py <thư mục kết quả> [--them clay2d] [--hai-chieu] [--chi-tiet]
  --them clay2d   tính thêm Sơ đồ 2 với dung trọng đẩy nổi của lớp không thấm (cách tính trước 15/12/2026, quyết định D1 cũ), chỉ để đối chứng
  --hai-chieu     tính thêm trường hợp mọi gối chịu được cả kéo (cách tính trước 15/12/2026), chỉ để đối chứng
  --chi-tiet      in tung độ áp lực tại các cao độ chính
Giới hạn: chưa có phụ tải băng (surcharges), chưa có gối đàn hồi (xem kiem_doc_lap_goi_dan_hoi.py), chưa có nội lực ghi đè Midas."""
import json, math, os, sys
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
N_O = 40000          # số ô tích phân theo chiều dài dầm (quy tắc điểm giữa)
DS_M, DS_R = 0.005, 0.02   # dung sai: 0,5% cho M_max; phản lực 0,5% hoặc 0,02 T/m
KEO = 0.01                 # T/m: phản lực kéo nhỏ hơn mức này coi như 0 (cùng ngưỡng với chương trình)

def doc(thu_muc):
    c = json.load(open(os.path.join(thu_muc, 'so_lieu_thuc_dung.json'), encoding='utf-8'))
    t = json.load(open(os.path.join(thu_muc, 'tong_hop.json'), encoding='utf-8'))
    return c, t

class Dat:
    """Áp lực tính toán lên cừ tại một cao độ, theo từng sơ đồ: perm (đất thấm), clay1, clay2 (đất không thấm, γ tự nhiên theo Hình 7.11b), clay2d (đối chứng γ đẩy nổi)."""
    def __init__(s, c):
        s.soils = sorted(c['soils'], key=lambda L: -L['top']); s.thu_tu = c['soils']
        s.hyd, s.geom, s.lf = c['hydrology'], c['geometry'], c['load_factors']
        s.gw, s.mn = s.hyd['gamma_w'], s.hyd['mntc']; s.toe = s.geom['el_toe']
        s.mat_dat = max(L['top'] for L in s.soils)
        s.clay_top = next((L['top'] for L in s.soils if L['type_group'] == 'cohesive' and L['top'] <= s.mn and L['top'] > s.toe), None)
    def lop(s, el):
        for L in s.thu_tu:
            if el <= L['top'] + 1e-9 and el > L['bot'] - 1e-9: return L
        return s.thu_tu[-1]
    @staticmethod
    def ka(phi): return math.tan(math.pi / 4 - math.radians(phi) / 2) ** 2
    @staticmethod
    def kp(phi): return math.tan(math.pi / 4 + math.radians(phi) / 2) ** 2
    def ap_luc(s, el, gd, so_do):
        """Trả về (nước ngoài - nước trong, chủ động, bị động), đã nhân hệ số vượt tải; dương = đẩy cừ vào hố (bị động: dương = giữ)."""
        gw, mn, ct = s.gw, s.mn, s.clay_top
        dd, wi, seal, n_ch = gd['day_dao'], gd['nuoc_trong'], gd['bit_day'] and s.geom['seal_thick'] > 0, len(gd['chong'])
        seal_top = s.geom['el_seal_top']; L = s.lop(el)
        dat_set = so_do != 'perm' and ct is not None and el < ct            # đang ở trong vùng lớp không thấm
        s2 = so_do in ('clay2', 'clay2d'); dn = so_do == 'clay2d'
        day_tham = s.toe
        if so_do == 'clay1' and ct is not None:                              # chiều cao thấm h_B: (7-7), (7-8), 7.3.2.6 c
            hp = ct - s.toe
            hB = 0.7 * hp if n_ch == 0 else (max(0.0, hp - (dd - s.toe) / 2) if n_ch == 1 else max(0.0, ct - (dd - 0.5)))
            day_tham = ct - hB
        pw_ng = 0.0
        if el < mn and (not dat_set or (so_do == 'clay1' and el >= day_tham)): pw_ng = gw * (mn - el)
        dat_day = s.lop(dd - 0.01)['type_group'] == 'cohesive'
        day_nuoc_trong = (min(dd, day_tham) if so_do == 'clay1' else dd) if dat_day else s.toe
        duoi_day_trong_set = dat_set and el < dd and (so_do != 'clay1' or el < day_tham)
        pw_tr = gw * (wi - el) if (not duoi_day_trong_set and not (seal and el < seal_top) and el < wi and el >= day_nuoc_trong - 1e-9) else 0.0
        pa = 0.0
        if el <= s.mat_dat and not (so_do == 'clay1' and dat_set):
            sig = 0.0
            for K in s.soils:
                top, bot = K['top'], max(K['bot'], el)
                if top <= el: break
                if bot >= top: continue
                if s2 and ct is not None and top <= ct + 1e-9: sig += (K['gamma_dn'] if dn else K['gamma']) * (top - bot); continue
                tren = max(0.0, top - max(bot, mn)); sig += K['gamma'] * tren + K['gamma_dn'] * ((top - bot) - tren)
            if s2 and ct is not None and el < ct: sig += gw * max(0.0, mn - ct)     # cột nước phía trên lớp không thấm làm phụ tải
            k = s.ka(L['phi']); pa = max(0.0, sig * k - (2 * L['c'] * math.sqrt(k) if L['type_group'] == 'cohesive' else 0.0))
        pp = 0.0
        if el < dd and not (seal and el < seal_top):
            sig = 0.0
            if s2 and dat_set:
                sig = gw * max(0.0, wi - min(dd, ct))
                for K in s.soils:
                    t, b = min(K['top'], dd), max(K['bot'], el)
                    if t <= b: continue
                    if K['top'] <= ct + 1e-9: sig += (K['gamma_dn'] if dn else K['gamma']) * (t - b)
                    else: tren = max(0.0, t - max(b, wi)); sig += K['gamma'] * tren + K['gamma_dn'] * ((t - b) - tren)
            else:
                for K in s.soils:
                    t, b = min(K['top'], dd), max(K['bot'], el)
                    if t <= b: continue
                    tren = max(0.0, t - max(b, wi)); sig += K['gamma'] * tren + K['gamma_dn'] * ((t - b) - tren)
            giam = min(1.0, max(0.0, dd - el))          # Phụ lục D mục 13 (tr. 151): lực dính giảm bậc nhất trong 1 m lớp mặt phía bị động
            k = s.kp(L['phi']); pp = sig * k + (2 * L['c'] * giam * math.sqrt(k) if L['type_group'] == 'cohesive' else 0.0)
        return s.lf['nw'] * (pw_ng - pw_tr), s.lf['na'] * pa, s.lf['nb'] * pp

def giai_dam(x, h, q, goi, ngam_day):
    """Dầm thẳng, đầu trên tự do, x đo từ đỉnh cừ. goi: vị trí các gối khớp tăng dần (gối cuối ở mũi dầm). ngam_day: không có tầng chống, ngàm ở mũi dầm.
    Phương pháp lực: hệ cơ bản là dầm đơn giản trên gối đầu và gối cuối (có mút thừa phía trên), ẩn số là phản lực các gối giữa.
    Quy ước như chương trình: tải dương đẩy vào hố, phản lực âm khi cừ tì vào gối, M dương khi tải dương uốn giữa nhịp."""
    I1 = np.cumsum(q) * h - q * h / 2; I2 = np.cumsum(q * x) * h - q * x * h / 2    # tích phân đến giữa ô
    tai = x * I1 - I2                                                                 # mômen của tải phía trên mặt cắt
    Q, Mq = q.sum() * h, (q * x).sum() * h
    if ngam_day: return -tai, [(-Q)]
    a, b = goi[0], goi[-1]
    def co_ban(Pq, Pm):          # phản lực hệ cơ bản khi tổng tải Pq, mômen tải quanh x = 0 là Pm
        Rb = -(Pm - a * Pq) / (b - a); return -Pq - Rb, Rb
    Ra0, Rb0 = co_ban(Q, Mq)
    M0 = -(tai + Ra0 * np.clip(x - a, 0, None))
    giua = goi[1:-1]
    if not giua: return M0, [Ra0, Rb0]
    m, ru = [], []
    for xj in giua:              # lực đơn vị dương đặt tại gối giữa
        ra, rb = co_ban(1.0, xj); ru.append((ra, rb))
        m.append(-(np.clip(x - xj, 0, None) + ra * np.clip(x - a, 0, None)))
    trong = (x > a) & (x < b)
    A = np.array([[(mi * mk)[trong].sum() * h for mk in m] for mi in m]); B = np.array([(M0 * mi)[trong].sum() * h for mi in m])
    X = np.linalg.solve(A, -B)
    M = M0 + sum(Xk * mk for Xk, mk in zip(X, m))
    return M, [Ra0 + sum(Xk * r[0] for Xk, r in zip(X, ru))] + list(X) + [Rb0 + sum(Xk * r[1] for Xk, r in zip(X, ru))]

def tinh_giai_doan(dat, gd, so_do, goi_duoi, mot_chieu=True):
    geom = dat.geom; dinh = geom['el_top']; L = dinh - goi_duoi
    h = L / N_O; x = (np.arange(N_O) + 0.5) * h; el = dinh - x
    P = np.array([dat.ap_luc(e, gd, so_do) for e in el])
    qw, qs = P[:, 0], P[:, 1] - P[:, 2]
    ten = [c['ten'] for c in gd['chong']] + [g['ten'] for g in gd['goi_them']]
    vt = [dinh - c['cao_do'] for c in gd['chong']] + [dinh - g['cao_do'] for g in gd['goi_them']]
    cap = sorted((v, t) for v, t in zip(vt, ten) if 0 <= v < L - 1e-6)
    n_ch = len(gd['chong']); ngam = n_ch == 0 and not gd['bit_day'] and not cap
    goi = [v for v, _ in cap] + [L]; ten_goi = [t for _, t in cap] + ['(gối dưới)']
    # Khung v1.5: gối trung gian chỉ tì (không kéo). Tập gối làm việc: bỏ gối kéo lớn nhất rồi giải lại; gối đã bỏ mà đặt lại sẽ chịu nén thì cho làm việc lại
    # (đặt lại gối cứng tại j cho R_j = -v_j / f_jj, nên R_j nén tương đương cừ dịch vào phía hố tại j). Không bỏ gối dưới cùng; gối dưới là khớp thì giữ ít nhất một gối trung gian.
    bo, giu = [], None     # bo: [(vị trí, tên)] đã loại; giu: gối kéo nhưng không loại được
    for _ in range(4 * len(goi) + 4):
        Mt, R = giai_dam(x, h, qw + qs, goi, ngam)
        if not mot_chieu or ngam: break
        keo = [i for i, r in enumerate(R[:-1]) if r > KEO]
        if keo:
            i = max(keo, key=lambda k: R[k])
            if len(goi) <= 2: giu = ten_goi[i]; break
            bo.append((goi.pop(i), ten_goi.pop(i))); continue
        lai = None
        for v, t in bo:
            g2 = sorted(goi + [v]); R2 = giai_dam(x, h, qw + qs, g2, ngam)[1]
            if R2[g2.index(v)] < -1e-9 and (lai is None or R2[g2.index(v)] < lai[0]): lai = (R2[g2.index(v)], v, t)
        if lai is None: break
        bo.remove((lai[1], lai[2])); k = sorted(goi + [lai[1]]).index(lai[1]); goi.insert(k, lai[1]); ten_goi.insert(k, lai[2])
    bo = [t for _, t in bo]
    if n_ch == 1 and not ngam:   # (7-14): M = M_B + 0,75 M_m
        M = giai_dam(x, h, qw, goi, ngam)[0] + 0.75 * giai_dam(x, h, qs, goi, ngam)[0]
    else: M = Mt
    i = int(np.argmax(np.abs(M)))
    return {'M_max': float(abs(M[i])), 'M_dau': float(M[i]), 'cao_do_M': float(el[i]), 'R': dict(zip(ten_goi, map(float, R))), 'Q': float((qw + qs).sum() * h),
            'Qw': float(qw.sum() * h), 'Qs': float(qs.sum() * h), 'bo': bo, 'giu': giu}

def main():
    if len(sys.argv) < 2: print(__doc__); sys.exit(2)
    thu_muc = sys.argv[1]; them = sys.argv[sys.argv.index('--them') + 1].split(',') if '--them' in sys.argv else []
    c, t = doc(thu_muc); dat = Dat(c)
    if c.get('surcharges'): print('Có phụ tải băng (surcharges): script chưa hỗ trợ, kết quả so sẽ lệch ở các giai đoạn có phụ tải.')
    print(f"Dự án: {t['du_an']} | lớp không thấm đầu tiên dưới mực nước: {dat.clay_top} | N ô tích phân = {N_O}")
    lech, n_so = [], 0
    print('| GĐ | Sơ đồ | M_max chương trình | M_max tính lại | Lệch % | Phản lực chương trình (T/m) | Phản lực tính lại (T/m) | Hợp lực tải (T/m) | Kết quả |'); print('|---|---|---|---|---|---|---|---|---|')
    for gd in t['giai_doan']:
        if not gd.get('co_dam_cu'): continue
        if gd.get('goi_dan_hoi') or gd.get('goi_dan_hoi_bi_chan'): print(f"| {gd['so']} | | | | | | | | bỏ qua: gối đàn hồi |"); continue
        co_bit = gd['bit_day'] and c['geometry']['seal_thick'] > 0
        goi_duoi = (c['geometry']['el_seal_top'] - 0.5) if co_bit else gd['goi_duoi']
        if abs(goi_duoi - gd['goi_duoi']) > 1e-6: lech.append(f"GĐ {gd['so']}: gối dưới chương trình {gd['goi_duoi']}, tính lại {goi_duoi}")
        goi_cua = lambda e: goi_duoi if (co_bit or e.get('goi_duoi') is None) else e['goi_duoi']   # chưa bịt đáy: mỗi sơ đồ có gối t/2 theo t của chính nó (CT-B11)
        for e in gd['bao']:
            r = tinh_giai_doan(dat, gd, e['so_do'], goi_cua(e)); n_so += 1
            dm = abs(r['M_max'] - e['M_max']) / max(1e-9, abs(e['M_max']))
            ct = {p['gối']: p['R'] for p in e['R']}; tl = dict(r['R'])
            for k in r['bo']: tl[k] = 0.0                                   # gối đã loại: chương trình ghi R = 0
            if '(gối dưới)' in tl: tl[[k for k in ct if k not in tl][0] if [k for k in ct if k not in tl] else '(gối dưới)'] = tl.pop('(gối dưới)')
            dr = max((abs(ct[k] - tl.get(k, 1e9)) for k in ct), default=0.0)
            cung_goi = sorted(e.get('da_loai') or []) == sorted(r['bo']) and (e.get('keo_khong_loai') or None) == r['giu']
            ok = cung_goi and (dm <= DS_M or abs(r['M_max'] - e['M_max']) < 0.02) and all(abs(ct[k] - tl.get(k, 1e9)) <= max(DS_R, DS_M * abs(ct[k])) for k in ct)
            if not ok: lech.append(f"GĐ {gd['so']} {e['so_do']}: M {e['M_max']:.3f} / {r['M_max']:.3f}, phản lực lệch lớn nhất {dr:.3f}; gối loại chương trình {e.get('da_loai')}, tính lại {r['bo']}; gối kéo giữ lại {e.get('keo_khong_loai')} / {r['giu']}")
            print(f"| {gd['so']} | {e['so_do']}{(' (loại ' + ', '.join(r['bo']) + ')') if r['bo'] else ''}{(' (giữ ' + r['giu'] + ' dù kéo)') if r['giu'] else ''} | {e['M_max']:.3f} | {r['M_max']:.3f} | {dm * 100:.3f} | " + '; '.join(f'{k} {v:.3f}' for k, v in ct.items()) + ' | ' + '; '.join(f'{k} {v:.3f}' for k, v in tl.items())
                  + f" | {r['Q']:.2f}{' (RA PHÍA ĐẤT)' if r['Q'] < -0.01 else ''} | {'KHỚP' if ok else 'LỆCH'} |")
        for sd in them:
            r = tinh_giai_doan(dat, gd, sd, goi_duoi)
            print(f"| {gd['so']} | {sd} (đối chứng) | | {r['M_max']:.3f} | | | " + '; '.join(f'{k} {v:.3f}' for k, v in r['R'].items()) + f" | {r['Q']:.2f}{' (RA PHÍA ĐẤT)' if r['Q'] < -0.01 else ''} | |")
        if '--hai-chieu' in sys.argv:
            for e in gd['bao']:
                r = tinh_giai_doan(dat, gd, e['so_do'], goi_cua(e), mot_chieu=False)
                print(f"| {gd['so']} | {e['so_do']} gối chịu cả kéo (đối chứng cách cũ) | {e['M_max']:.3f} | {r['M_max']:.3f} | | | " + '; '.join(f'{k} {v:.3f}' for k, v in r['R'].items()) + f" | {r['Q']:.2f} | |")
        if '--chi-tiet' in sys.argv:
            for e in gd['bao']:
                moc = sorted({c['geometry']['el_top'], dat.mn, gd['nuoc_trong'], gd['day_dao'], goi_duoi} | {K['top'] for K in dat.soils} | {K['bot'] for K in dat.soils}, reverse=True)
                for z in moc:
                    for d in (1e-4, -1e-4):
                        el = z + d
                        if goi_duoi <= el <= c['geometry']['el_top']:
                            pw, pa, pp = dat.ap_luc(el, gd, e['so_do']); print(f"    GĐ {gd['so']} {e['so_do']} cao độ {el:8.3f}: nước {pw:8.3f}; chủ động {pa:8.3f}; bị động {pp:8.3f}; tổng {pw + pa - pp:8.3f} T/m²")
    print(f"\nĐã so {n_so} trường hợp (giai đoạn x sơ đồ). " + ('TẤT CẢ KHỚP trong dung sai 0,5%.' if not lech else f'CÓ {len(lech)} CHỖ LỆCH:'))
    for l in lech: print('  ' + l)
    sys.exit(1 if lech else 0)

if __name__ == '__main__':
    main()
