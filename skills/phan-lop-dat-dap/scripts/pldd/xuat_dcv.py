"""Xuất kết quả kiểu 'vung_ve_san': Excel khối lượng (theo nhánh, vật liệu, lớp; tọa độ mặt lớp; bất thường) và tệp vẽ DWG.
Bố cục Excel giữ đúng bản người dùng đã duyệt (đường công vụ, 15/12/2026)."""
import datetime, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from . import dcv as D
from .hinh import kl_trung_binh, polys

DAM = Font(bold=True)
NEN_HD = PatternFill('solid', fgColor='DDEBF7')
NEN_SUB = PatternFill('solid', fgColor='F2F2F2')
GIUA = Alignment(horizontal='center', vertical='center', wrap_text=True)


def _kc(m, x, s):
    return round(float(x - (m['x_tim'] if m else s['x0'])), 3) + 0.0


def _cd(m, y):
    return None if m is None else round(float(m['cd_tn'] + (y - m['y_tn'])), 3) + 0.0


def _cd_tai_tim(seg, m):
    if m is None:
        return None
    xt = m['x_tim']
    for (x1, y1), (x2, y2) in zip(seg[:-1], seg[1:]):
        if min(x1, x2) - 1e-6 <= xt <= max(x1, x2) + 1e-6:
            return _cd(m, y1) if abs(x2 - x1) < 1e-9 else _cd(m, y1 + (y2 - y1) * (xt - x1) / (x2 - x1))
    return None


def _chuoi_dinh(seg, m, s):
    if m is None:
        return ' -> '.join('(%.3f; -)' % _kc(m, x, s) for x, _ in seg)
    return ' -> '.join('(%.3f; %.3f)' % (_kc(m, x, s), _cd(m, y)) for x, y in seg)


def _vai_tro_dinh(idx, n, x, x_tim):
    if idx == 0:
        return 'Biên trái'
    if idx == n - 1:
        return 'Biên phải'
    if x_tim is not None and abs(x - x_tim) <= 1e-3:
        return 'Tim (đổi dốc)'
    return 'Điểm đổi dốc'


def _nhan(s, hs, ma):
    return next((s['nhan'][k] for k in hs['vat_lieu'][ma]['nhan'] if k in s['nhan']), None)


def _dt_lop(r, ma, stt):
    return 0.0 if r is None else sum(l['area'] for l in r['lop'][ma] if l['stt'] == stt)


def tinh_nhanh(ds, hs, qt):
    out = []
    for s in ds:
        m = D.tim_va_cao_do(s, hs)
        r = D.phan_lop(s, hs, qt, x_tim=m['x_tim'] if m else None)
        if r is not None:
            assert r['kiem']['K2'] and r['kiem']['K9_dat'], ('Kiểm K2/K9 không đạt', s['coc'], s['km'], r['kiem'])
        out.append({'s': s, 'r': r, 'cd': m, 'km': s['km']})
    return out


def ghi_excel(xlsx, tat, hs, cfg):
    """tat = OrderedDict nhánh -> {'pv': phạm vi, 'kq': [TN đã tính]}. Trả (đếm bất thường, tổng KL theo vật liệu, K9 max)."""
    qt, cb = cfg['quy_tac'], cfg.get('canh_bao', {})
    vls = list(qt['vat_lieu'])
    ten = {ma: qt['vat_lieu'][ma]['ten'] for ma in vls}
    pt_mat, pt_le = round(qt['doc_mat'] * 100, 1), round(qt['doc_le'] * 100, 1)
    nh_nen, nh_le = 'NỀN %g%%' % pt_mat, 'LỀ %g%%' % pt_le
    ds_sai_nhan, ds_sai_cd = cb.get('dung_sai_nhan', 0.03), cb.get('dung_sai_cd', 0.03)
    wb = Workbook()
    ts = wb.active; ts.title = 'THAM SO'
    k9_all = max((it['r']['kiem']['K9_max_mm'] for d in tat.values() for it in d['kq'] if it['r']), default=0.0)
    so_tn = sum(len(d['kq']) for d in tat.values())
    for row in [
        ('Dự án / hạng mục', cfg.get('ten_hang_muc', '')),
        ('Vật liệu phân lớp', ', '.join(ten.values()) + ' (đánh số riêng từng vật liệu, từ trên xuống)'),
        ('Chiều dày lớp do người dùng chọn (m)', str(qt['day'])),
        ('Cách đo chiều dày', 'theo phương đứng (hiệu cao độ mặt lớp trên và dưới)'),
        ('Quy tắc phân lớp', 'Mặt chuẩn = đáy khuôn đường, dốc %g%% từ tim. Vật liệu có lề: lề %g%% trên mặt chuẩn (lớp lề cuối chưa đầy gộp lên), '
         'nền %g%% dưới mặt chuẩn. Vật liệu không có lề: lớp 1 đỉnh là đường gấp khúc theo mặt thực.' % (pt_mat, pt_le, pt_mat)),
        ('Điểm gốc tham chiếu tọa độ', 'Tại tim trên đường tự nhiên của từng trắc ngang (KC = 0.000 m, CĐ gốc = CĐ tự nhiên tại tim)'),
        ('Lớp đáy mỏng hơn (m) thì gộp vào lớp trên', qt['t_min']),
        ('Kiểm K9 (điểm mặt lớp nằm trên biên đa giác <= 1 mm)', 'ĐẠT (lệch lớn nhất toàn bộ %d TN: %s mm)' % (so_tn, k9_all)),
        ('Cao độ thực tế', 'ĐỂ TRỐNG, nhập từ số đo hiện trường'),
        ('Chạy lúc', datetime.datetime.now().strftime('%d/%m/%Y %H:%M')),
    ] + [tuple(x) for x in cfg.get('ghi_chu_tham_so', [])]:
        ts.append(list(row))

    th = wb.create_sheet('TONG HOP')
    hdr = ['Nhánh', 'Cọc', 'Lý trình (m)', 'Khoảng cách lẻ (m)', 'CĐ tự nhiên tim (m)', 'CĐ thiết kế tim tính (m)', 'CĐ thiết kế tim nhãn (m)']
    for ma in vls:
        hdr += ['S %s hình học (m2)' % ten[ma], 'S %s nhãn (m2)' % ten[ma]]
    hdr += ['Số lớp %s' % ten[ma] for ma in vls] + ['Kiểm K9 max (mm)']
    th.append(hdr)
    kl = wb.create_sheet('KHOI LUONG')
    kl.append(['Nhánh', 'Vật liệu', 'Lớp', 'Nhóm', 'Khối lượng V (m3)'])
    tong = collections.Counter()
    dem = collections.Counter()
    for nh, d in tat.items():
        kq = d['kq']
        for i, it in enumerate(kq):
            s, r, m = it['s'], it['r'], it['cd']
            gap = round(kq[i + 1]['s']['km'] - s['km'], 3) if i + 1 < len(kq) else None
            row = [nh, s['coc'], s['km'], gap, round(m['cd_tn'], 3) if m else None,
                   round(m['cd_tk_tinh'], 3) if (m and m['cd_tk_tinh'] is not None) else None, m['cd_tk_nhan'] if m else None]
            for ma in vls:
                row += [round(r['s'][ma], 3) if r else 0, _nhan(s, hs, ma)]
            row += [len(r['lop'][ma]) if r else 0 for ma in vls] + [r['kiem']['K9_max_mm'] if r else 0]
            th.append(row)
        d['v'], d['n'] = {}, {}
        for ma in vls:
            n = max((len(it['r']['lop'][ma]) for it in kq if it['r']), default=0)
            co_le = qt['vat_lieu'][ma].get('co_le')
            v_sum = 0.0
            for k in range(1, n + 1):
                v = kl_trung_binh(kq, lambda it, _k=k, _m=ma: _dt_lop(it['r'], _m, _k))
                v_sum += v
                nhom = (nh_le if co_le else nh_nen + ' (đỉnh gấp khúc)') if k == 1 else nh_nen
                kl.append([nh, ten[ma], k, nhom, round(v, 3)])
            kl.append([nh, 'CỘNG ' + ten[ma].upper(), '%d lớp' % n, '', round(v_sum, 3)])
            for c in kl[kl.max_row]:
                c.font = DAM; c.fill = NEN_SUB
            v_hh = kl_trung_binh(kq, lambda it, _m=ma: it['r']['s'][_m] if it['r'] else 0.0)
            assert abs(v_sum - v_hh) < 1e-3, ('Tổng KL các lớp khác KL vùng', nh, ma, v_sum, v_hh)
            d['v'][ma], d['n'][ma] = v_hh, n
            tong[ma] += v_hh
    ten_tong = cfg.get('ten_tong', 'TỔNG')
    for ma in vls:
        kl.append(['%s - %s' % (ten_tong, ten[ma].upper()), '', '', '', round(tong[ma], 3)])
        for c in kl[kl.max_row]:
            c.font = DAM; c.fill = NEN_HD
    kl.append(['%s (%s)' % (ten_tong, ' + '.join(ten[ma].upper() for ma in vls)), '', '', '', round(sum(tong.values()), 3)])
    for c in kl[kl.max_row]:
        c.font = DAM; c.fill = NEN_HD

    kt = wb.create_sheet('KIEM TRA KHOI LUONG')
    hdr = ['Nhánh', 'Số TN'] + ['Số lớp %s' % ten[ma] for ma in vls]
    for ma in vls:
        hdr += ['%s: hình học (m3)' % ten[ma], '%s: hồ sơ (m3)' % ten[ma], 'Chênh (m3)', 'Chênh %']
    kt.append(hdr + ['Nhận xét'])
    tong_hs = collections.Counter()
    for nh, d in tat.items():
        hsv = d['pv'].get('kl_ho_so', {})
        row, khop = [nh, len(d['kq'])] + [d['n'][ma] for ma in vls], True
        for ma in vls:
            p = hsv.get(ma)
            if p:
                tong_hs[ma] += p
                row += [round(d['v'][ma], 2), p, round(d['v'][ma] - p, 2), round((d['v'][ma] - p) / p * 100, 2)]
                khop = khop and abs(d['v'][ma] - p) <= 0.02 * p + 0.5
            else:
                row += [round(d['v'][ma], 2), None, None, None]
        kt.append(row + ['Khớp (<= 2%)' if khop else 'LỆCH, xem sheet BAT THUONG'])
    row = ['TỔNG', so_tn] + [''] * len(vls)
    for ma in vls:
        p = tong_hs.get(ma)
        row += [round(tong[ma], 2), round(p, 2) if p else None, round(tong[ma] - p, 2) if p else None,
                round((tong[ma] - p) / p * 100, 2) if p else None]
    kt.append(row + [''])

    bt = wb.create_sheet('BAT THUONG')
    bt.append(['Nhánh', 'Cọc', 'Lý trình (m)', 'Loại', 'Hình học', 'Nhãn / hồ sơ', 'Chênh', 'Ghi chú'])
    lop1_min, gk_max = cb.get('lop1_min', 0.10), cb.get('lop_dinh_gap_khuc_max', 0.30)
    for nh, d in tat.items():
        for it in d['kq']:
            s, r, m = it['s'], it['r'], it['cd']
            for ma in vls:
                nv = _nhan(s, hs, ma)
                sv = r['s'][ma] if r else 0.0
                if nv is not None and abs(sv - nv) > ds_sai_nhan:
                    bt.append([nh, s['coc'], s['km'], 'S %s lệch nhãn' % ten[ma], round(sv, 3), nv, round(sv - nv, 3),
                               'Nhãn trên bản vẽ khác diện tích đa giác layer %s' % hs['vat_lieu'][ma]['layer']]); dem['lech_nhan_' + ma] += 1
            if m is None:
                bt.append([nh, s['coc'], s['km'], 'Không đọc được cao độ', None, None, None, 'Thiếu bảng cao độ hoặc đường tự nhiên']); dem['cd'] += 1
            elif m['cd_tk_nhan'] is not None and m['cd_tk_tinh'] is not None and abs(m['cd_tk_tinh'] - m['cd_tk_nhan']) > ds_sai_cd:
                bt.append([nh, s['coc'], s['km'], 'CĐ thiết kế tim lệch', round(m['cd_tk_tinh'], 3), m['cd_tk_nhan'],
                           round(m['cd_tk_tinh'] - m['cd_tk_nhan'], 3), 'Ánh xạ cao độ từ gốc tự nhiên lệch nhãn thiết kế']); dem['cd_lech'] += 1
            if r is None:
                continue
            if r['co_khuon']:
                mt = r['mat']
                for tb, v in (('trái', mt['dl']), ('phải', mt['dr'])):
                    if abs(v - qt['doc_mat']) > cb.get('dung_sai_doc_mat', 0.004):
                        bt.append([nh, s['coc'], s['km'], 'Độ dốc mặt đường khác %g%%' % pt_mat, round(v * 100, 2), pt_mat, None, 'Nửa ' + tb]); dem['doc_mat'] += 1
                for ben, yv, y6 in D.kiem_le(r, qt['doc_le']):
                    if abs(yv - y6) > cb.get('dung_sai_doc_le', 0.02):
                        bt.append([nh, s['coc'], s['km'], 'Mặt lề không đúng dốc %g%%' % pt_le, round(yv - y6, 3), 0, None, 'Lề ' + ben]); dem['doc_le'] += 1
            for ma in vls:
                ls = r['lop'][ma]
                if ls and ls[0]['chord'] < lop1_min:
                    bt.append([nh, s['coc'], s['km'], 'Lớp 1 %s < %g cm' % (ten[ma], lop1_min * 100), round(ls[0]['chord'], 3), lop1_min, None,
                               'TCVN 9436:2012 Điều 7.3.1']); dem['mong_' + ma] += 1
                if ls and ls[0].get('dinh_gap_khuc') and round(ls[0]['chord'], 3) > gk_max + 0.005:
                    d1 = round(ls[0]['chord'], 3)
                    bt.append([nh, s['coc'], s['km'], 'Lớp 1 %s (lấn lề) dày > %g cm' % (ten[ma], gk_max * 100), d1, gk_max, round(d1 - gk_max, 3),
                               'Cần kiểm tra biện pháp đầm lớp 1']); dem['day_' + ma] += 1
            if any(l['gop'] for ma in vls for l in r['lop'][ma]):
                dem['gop'] += 1

    sh_l1 = {}
    for ma in vls:
        if not qt['vat_lieu'][ma].get('co_le'):
            w = wb.create_sheet(('TOA DO LOP 1 ' + ma)[:31])
            w.append(['Nhánh', 'Cọc', 'Lý trình (m)', 'Vị trí', 'Đoạn', 'Điểm', 'Vai trò', 'KC từ tim (m)', 'CĐ (m)', 'Dày max lớp 1 (m)', 'Kiểm K9 (mm)'])
            sh_l1[ma] = w
    for nh, d in tat.items():
        ws = wb.create_sheet(('N' + nh)[:31])
        ws.append(['Cọc', 'Lý trình (m)', 'Vật liệu', 'Lớp', 'Nhóm', 'Vị trí', 'Độ dốc mặt lớp (%)', 'Dày danh định (m)', 'Dày đứng lớn nhất (m)',
                   'KC biên trái (m)', 'CĐ biên trái (m)', 'CĐ tại tim (m)', 'KC biên phải (m)', 'CĐ biên phải (m)',
                   'Đường gấp khúc mặt lớp (KC; CĐ)', 'Diện tích S (m2)', 'CĐ thực tế tại tim', 'Sai số', 'Ghi chú'])
        for it in d['kq']:
            s, r, m = it['s'], it['r'], it['cd']
            if r is None:
                ws.append([s['coc'], s['km'], 'không có vùng đắp']); continue
            for ma in vls:
                for l in r['lop'][ma]:
                    for p in l['pieces']:
                        segs = p['top_segs']
                        for si, seg in enumerate(segs, 1):
                            gc = []
                            if l['gop']:
                                gc.append('lớp lề cuối gộp vào lớp trên' if l['nhom'] == 'LE' else 'đã gộp lớp đáy mỏng')
                            if p['nguon_mat'] == 'upper_envelope':
                                gc.append('mặt trên theo biên đỉnh thực (đổi độ dốc)')
                            if len(segs) > 1:
                                gc.append('đoạn %d/%d' % (si, len(segs)))
                            ws.append([s['coc'], s['km'], ten[ma], l['stt'], nh_le if l['nhom'] == 'LE' else nh_nen, p['ben'],
                                       round(p['doc'] * 100, 1), l['day'], round(p['day_max'], 3),
                                       _kc(m, seg[0][0], s), _cd(m, seg[0][1]), _cd_tai_tim(seg, m), _kc(m, seg[-1][0], s), _cd(m, seg[-1][1]),
                                       _chuoi_dinh(seg, m, s), round(p['area'] if si == 1 else 0.0, 4), None, None, '; '.join(gc)])
                            if ma in sh_l1 and l['stt'] == 1:
                                for pi, (x, y) in enumerate(seg):
                                    sh_l1[ma].append([nh, s['coc'], s['km'], p['ben'], si, pi + 1,
                                                      _vai_tro_dinh(pi, len(seg), x, m['x_tim'] if m else None),
                                                      _kc(m, x, s), _cd(m, y), round(p['day_max'], 3), round(p['k9_m'] * 1000, 4)])
    for w in wb.worksheets:
        if w.title != 'THAM SO':
            w.freeze_panes = 'A2'
        for c in w[1]:
            c.font = DAM; c.fill = NEN_HD; c.alignment = GIUA
        for col in w.columns:
            let = col[0].column_letter
            w.column_dimensions[let].width = 44 if (w.title.startswith('N') and let == 'O') else (42 if w.title == 'THAM SO' else 15)
    wb.save(xlsx)
    return dem, dict(tong), k9_all


def khoa_tn(s):
    return '%s@%.3f' % (s['coc'], s['km'] if s['km'] is not None else -1)


def trong_khung(s, khung, xk='x0', yk='y0'):
    return khung is None or (khung[0] <= s[xk] <= khung[2] and khung[1] <= s[yk] <= khung[3])


def ghi_tep_ve(tv, ds_kq, qt, cao_chu, khung=None):
    """Ghi đối tượng vẽ cho các TN của một bản vẽ vào TepVe tv: viền vùng, đường chia lớp, số lớp (chỉ số, không tiền tố).
    khung (x0, y0, x1, y1): chỉ ghi TN có nhãn cọc nằm trong khung (plugin vẽ lại một phần)."""
    vls = list(qt['vat_lieu'])
    for it in ds_kq:
        r, m = it['r'], it['cd']
        if r is None or not trong_khung(it['s'], khung):
            continue
        k = khoa_tn(it['s'])
        x_tim = m['x_tim'] if m else r['x_tim']
        for ma in vls:
            ly = qt['vat_lieu'][ma]['layer_cad'][0][0]
            for p in polys(r['geo'][ma], 1e-4):
                tv.pline(ly, list(p.exterior.coords)[:-1], True, khoa=k)
        pc = D.duong_chia_lop(r)
        for ma in vls:
            ly = qt['vat_lieu'][ma]['layer_cad'][1][0]
            for q in pc[ma]:
                tv.pline(ly, list(q.coords), False, khoa=k)
        for ma in vls:
            ly = qt['vat_lieu'][ma]['layer_cad'][2][0]
            co_le = qt['vat_lieu'][ma].get('co_le')
            for l in r['lop'][ma]:
                for p in l['pieces']:
                    g = p['geo']
                    if g.area <= 1e-3:
                        continue
                    c = g.representative_point()
                    # số lớp của vật liệu không có lề đặt sát tim khi mảnh trải qua tim (tránh đè số của vật liệu kia)
                    tx = (x_tim + 0.15) if (not co_le and g.bounds[0] < x_tim - 0.3 and g.bounds[2] > x_tim + 0.4) else (c.x - 0.05)
                    tv.chu(ly, cao_chu, tx, c.y - cao_chu / 2, l['stt'], khoa=k)
