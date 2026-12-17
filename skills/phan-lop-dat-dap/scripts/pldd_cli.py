"""Điểm vào duy nhất của skill phan-lop-dat-dap. AI và người dùng chỉ gọi các lệnh này, không tự viết mã tính.

  python pldd_cli.py moi-truong
  python pldd_cli.py khao-sat  <ban_ve.dwg|.dxf> --ra <thư mục> [--ho-so <mã>]
  python pldd_cli.py chay      --cau-hinh <du_an.json> [--mau <tên cọc>] [--nhanh 1B,6] [--hang-muc K98,CPDD]
                               [--khong-dwg] [--khong-doc-lai]

Mỗi lần chạy ghi vào thư mục mới <thu_muc_ra>/<ngày_giờ>_<mã dự án>[_MAU_<cọc>]/, tên tệp mang mã dự án, hạng mục,
lý trình và thời điểm (không trùng lần trước). Bản vẽ gốc chỉ được đọc; DWG kết quả là bản sao có thêm lớp phân lớp."""
import os, sys, json, argparse, datetime, collections, importlib, platform

GOC_SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
THU_VIEN = ['ezdxf', 'shapely', 'numpy', 'openpyxl', 'reportlab']


def _in(*a):
    print(*a, flush=True)


def _python_kuro():
    """Python trong .venv của Kuro (đi ngược từ thư mục skill), nếu có."""
    p = GOC_SKILL
    for _ in range(7):
        q = os.path.join(p, '.venv', 'Scripts', 'python.exe')
        if os.path.isfile(q):
            return q
        p = os.path.dirname(p)
    return None


def lenh_moi_truong(_a):
    from pldd import PHIEN_BAN
    _in('Lõi pldd phiên bản', PHIEN_BAN)
    _in('Python:', sys.executable, platform.python_version())
    thieu = []
    for m in THU_VIEN:
        try:
            x = importlib.import_module(m)
            _in('  %-10s %s' % (m, getattr(x, '__version__', getattr(x, 'Version', '?'))))
        except ImportError:
            thieu.append(m); _in('  %-10s THIẾU' % m)
    from pldd.cad import tim_accoreconsole
    acc = tim_accoreconsole()
    _in('AutoCAD dòng lệnh:', acc or 'KHÔNG CÓ (chỉ chạy được với DXF có sẵn và --khong-dwg)')
    fonts = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts')
    _in('Phông Times New Roman:', 'có' if os.path.exists(os.path.join(fonts, 'times.ttf')) else 'không (dùng Arial)')
    pk = _python_kuro()
    if thieu:
        _in('\nTHIẾU THƯ VIỆN: %s.' % ', '.join(thieu))
        _in('Cài: "%s" -m pip install -r "%s"' % (pk or sys.executable, os.path.join(GOC_SKILL, 'requirements.txt')))
        if pk and os.path.normcase(pk) != os.path.normcase(sys.executable):
            _in('Hoặc chạy skill bằng Python của Kuro: "%s"' % pk)
        return 2
    _in('\nMÔI TRƯỜNG: ĐẠT')
    return 0


def tai_ho_so(ma_hoac_duong_dan):
    p = ma_hoac_duong_dan
    if not os.path.isfile(p):
        p = os.path.join(GOC_SKILL, 'cau_hinh', 'ho_so_nhan_dang', ma_hoac_duong_dan + '.json')
    with open(p, encoding='utf-8') as f:
        hs = json.load(f)
    hs.setdefault('ma', os.path.splitext(os.path.basename(p))[0])
    return hs


def cac_ho_so():
    d = os.path.join(GOC_SKILL, 'cau_hinh', 'ho_so_nhan_dang')
    return [tai_ho_so(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith('.json')]


def _lay_dxf(nguon, thu_muc_dem):
    from pldd.cad import dwg_sang_dxf
    if nguon.get('dxf') and os.path.isfile(nguon['dxf']):
        return nguon['dxf']
    if not nguon.get('dwg') or not os.path.isfile(nguon['dwg']):
        raise FileNotFoundError('Không thấy bản vẽ nguồn: %s' % (nguon.get('dwg') or nguon.get('dxf')))
    _in('Chuyển DWG sang DXF (có thể vài phút):', nguon['dwg'])
    return dwg_sang_dxf(nguon['dwg'], thu_muc_dem)


def _doc(hs, dxf):
    if hs['kieu'] == 'vung_ve_san':
        from pldd import dcv
        return dcv.tai_trac_ngang(dxf, hs)
    if hs['kieu'] == 'ket_cau_nen':
        from pldd import tdtn
        return tdtn.tai_trac_ngang(dxf, hs)
    raise ValueError('Kiểu hồ sơ nhận dạng không hỗ trợ: %s' % hs['kieu'])


# --------------------------------------------------------------------------------------------- khảo sát
def lenh_khao_sat(a):
    import ezdxf
    from pldd.hinh import fmt_km
    os.makedirs(a.ra, exist_ok=True)
    dxf = a.ban_ve
    if dxf.lower().endswith('.dwg'):
        dxf = _lay_dxf({'dwg': a.ban_ve}, os.path.join(a.ra, '_dem'))
    _in('Đọc DXF:', dxf)
    doc = ezdxf.readfile(dxf)
    msp = doc.modelspace()
    dem = collections.Counter((e.dxf.layer, e.dxftype()) for e in msp)
    co_layer = {ly for ly, _ in dem}
    kq = {'ban_ve': a.ban_ve, 'dxf': dxf, 'so_doi_tuong': sum(dem.values()),
          'layer': sorted([[ly, t, n] for (ly, t), n in dem.items()], key=lambda x: -x[2])[:80], 'ho_so': []}
    ds_hs = [tai_ho_so(a.ho_so)] if a.ho_so else cac_ho_so()
    for hs in ds_hs:
        thieu = [ly for ly in hs['dau_hieu_layer'] if ly not in co_layer]
        muc = {'ma': hs['ma'], 'kieu': hs['kieu'], 'thieu_layer': thieu, 'khop': not thieu}
        if not thieu:
            try:
                ds = _doc(hs, dxf)
                muc['so_tn'] = len(ds)
                if hs['kieu'] == 'vung_ve_san':
                    from pldd import dcv
                    muc['hang'] = [{'hang_y': y, 'so_tn': len(v), 'tu': fmt_km(v[0]['km']) if v else None,
                                    'den': fmt_km(v[-1]['km']) if v else None, 'coc_dau': v[0]['coc'] if v else None,
                                    'coc_cuoi': v[-1]['coc'] if v else None} for y, v in dcv.nhom_theo_hang(ds, hs['nhom_hang_y'])]
                    muc['nhan_dien_tich'] = sorted({k for s in ds for k in s['nhan']})
                    muc['tn_khong_ly_trinh'] = [s['coc'] for s in ds if s['km'] is None][:20]
                else:
                    from pldd import tdtn
                    muc['tu'], muc['den'] = fmt_km(ds[0]['km']), fmt_km(ds[-1]['km'])
                    muc['coc'] = [s['coc'] for s in ds]
                    muc['nhan_khoi_luong'] = sorted({k for s in ds for k in s['nhan']})
                    dem_vl = collections.Counter()
                    for s in ds:
                        v = tdtn.tach_vung_vat_lieu(s, hs)
                        for ma in v:
                            if ma != 'KC' and any(not g.is_empty for g in v[ma].values()):
                                dem_vl[ma] += 1
                    muc['so_tn_co_vat_lieu'] = dict(dem_vl)
                    muc['cd_tim_lech_nhan_qua_3cm'] = [s['coc'] for s in ds if s['cd_tk_lbl'] is not None and abs(s['cd_tk_tim'] - s['cd_tk_lbl']) > 0.03]
            except Exception as e:   # báo thật, không đoán
                muc['khop'] = False
                muc['loi_doc'] = '%s: %s' % (type(e).__name__, e)
        kq['ho_so'].append(muc)
    p = os.path.join(a.ra, 'khao_sat_%s.json' % datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(kq, f, ensure_ascii=False, indent=1)
    for m in kq['ho_so']:
        if m['khop']:
            _in('HỒ SƠ KHỚP: %s (%s), %s TN' % (m['ma'], m['kieu'], m.get('so_tn')))
        else:
            _in('Không khớp %s: %s' % (m['ma'], m.get('loi_doc') or ('thiếu layer ' + ', '.join(m['thieu_layer'][:6]))))
    if not any(m['khop'] for m in kq['ho_so']):
        _in('KHÔNG NHẬN ĐƯỢC bằng hồ sơ có sẵn. Cần hồ sơ nhận dạng mới (xem references/ho-so-nhan-dang.md). Không đoán.')
    _in('Chi tiết:', p)
    return 0 if any(m['khop'] for m in kq['ho_so']) else 3


# --------------------------------------------------------------------------------------------- chạy
def _ghi_bao_cao(thu_muc, bc):
    with open(os.path.join(thu_muc, 'bao_cao.json'), 'w', encoding='utf-8') as f:
        json.dump(bc, f, ensure_ascii=False, indent=1, default=float)


def _chay_vung_ve_san(a, cfg, hs, ra, stamp, tag_mau):
    from pldd import dcv, xuat_dcv, cad
    qt = cfg['quy_tac']
    for ma in qt['vat_lieu']:
        assert ma in hs['vat_lieu'], 'Vật liệu %s không có trong hồ sơ nhận dạng %s' % (ma, hs['ma'])
    nguon = {n['ma']: n for n in cfg['nguon']}
    chon = set(a.nhanh.split(',')) if a.nhanh else None
    dem_dir = os.path.join(cfg['thu_muc_ra'], '_dem')
    cache, tat = {}, collections.OrderedDict()
    for pv in cfg['pham_vi']:
        if chon and pv['nhanh'] not in chon:
            continue
        if pv['nguon'] not in cache:
            cache[pv['nguon']] = _doc(hs, _lay_dxf(nguon[pv['nguon']], dem_dir))
        ds = dcv.chon_tn(pv, cache[pv['nguon']], hs['nhom_hang_y'])
        if a.mau:
            ds = [s for s in ds if s['coc'] == a.mau]
            if not ds:
                continue
        tat[pv['nhanh']] = {'pv': pv, 'kq': xuat_dcv.tinh_nhanh(ds, hs, qt)}
        _in('Nhánh %s: %d TN' % (pv['nhanh'], len(tat[pv['nhanh']]['kq'])))
    if not tat:
        raise ValueError('Không có trắc ngang nào trong phạm vi chọn' + (' có cọc %s' % a.mau if a.mau else ''))
    ma_da = cfg['ma_du_an']
    xlsx = os.path.join(ra, '%s_Khoi_luong_phan_lop%s_%s.xlsx' % (ma_da, tag_mau, stamp))
    dem, tong, k9 = xuat_dcv.ghi_excel(xlsx, tat, hs, cfg)
    bc = {'kieu': 'vung_ve_san', 'excel': xlsx, 'tong_m3': {k: round(v, 3) for k, v in tong.items()}, 'k9_max_mm': k9,
          'bat_thuong': dict(dem), 'so_tn': sum(len(d['kq']) for d in tat.values()),
          'nhanh': {nh: {'so_tn': len(d['kq']), 'v_m3': {k: round(v, 3) for k, v in d['v'].items()}, 'so_lop': d['n'],
                         'kl_ho_so': d['pv'].get('kl_ho_so')} for nh, d in tat.items()}, 'dwg': {}}
    _in('Excel:', xlsx)
    if a.mau:
        for nh, d in tat.items():
            for it in d['kq']:
                r = it['r']
                _in('MẪU nhánh %s cọc %s: ' % (nh, it['s']['coc']) + ('không có vùng đắp' if r is None else ' | '.join(
                    '%s %d lớp S = %.3f m2' % (qt['vat_lieu'][k]['ten'], len(r['lop'][k]), r['s'][k]) for k in qt['vat_lieu'])))
    _in('Tổng: ' +', '.join('%s %.2f m3' % (qt['vat_lieu'][k]['ten'], v) for k, v in tong.items()) + ' | K9 max %s mm' % k9)
    if not a.khong_dwg:
        theo_nguon = collections.defaultdict(list)
        for d in tat.values():
            theo_nguon[d['pv']['nguon']] += d['kq']
        layers = [ly for ma in qt['vat_lieu'] for ly in qt['vat_lieu'][ma]['layer_cad']]
        for ng, ds in theo_nguon.items():
            tv = cad.TepVe(os.path.join(ra, 've_%s.txt' % ng), layers)
            xuat_dcv.ghi_tep_ve(tv, ds, qt, cfg.get('cao_chu_m', 0.12))
            dem_kh = tv.dong()
            dwg_ra = os.path.join(ra, '%s_Trac_ngang_phan_lop_%s%s_%s.dwg' % (ma_da, ng, tag_mau, stamp))
            nk = cad.chen_ket_qua(ra, nguon[ng]['dwg'], tv.duong_dan, dwg_ra)
            muc = {'tep': dwg_ra, 'ke_hoach': dem_kh, 'nhat_ky': nk}
            if not a.khong_doc_lai:
                muc['doc_lai'] = cad.doc_lai(dwg_ra, dem_kh)
                assert muc['doc_lai']['dat'], 'Đọc lại DWG %s KHÔNG ĐẠT: %s' % (ng, muc['doc_lai'])
            bc['dwg'][ng] = muc
            _in('DWG %s: %s (%d đối tượng%s)' % (ng, dwg_ra, sum(dem_kh.values()), ', đọc lại ĐẠT' if 'doc_lai' in muc else ''))
    return bc


def _chay_ket_cau_nen(a, cfg, hs, ra, stamp, tag_mau):
    from pldd import tdtn, xuat_tdtn, cad
    from pldd.hinh import fmt_km
    assert len(cfg['nguon']) == 1, 'Kiểu ket_cau_nen: mỗi cấu hình một bản vẽ nguồn'
    ng = cfg['nguon'][0]
    ds = _doc(hs, _lay_dxf(ng, os.path.join(cfg['thu_muc_ra'], '_dem')))
    pv = cfg.get('pham_vi') or {}
    if pv.get('tu_km') is not None:
        ds = [s for s in ds if s['km'] >= pv['tu_km'] - 1e-6]
    if pv.get('den_km') is not None:
        ds = [s for s in ds if s['km'] <= pv['den_km'] + 1e-6]
    if a.mau:
        ds = [s for s in ds if s['coc'] == a.mau]
        if not ds:
            raise ValueError('Không có cọc %s trong phạm vi' % a.mau)
    hm = cfg['hang_muc']
    chon = a.hang_muc.split(',') if a.hang_muc else list(hm)
    for ma in chon:
        if ma not in hm:
            raise ValueError('Hạng mục %s không có trong cấu hình' % ma)
        vl = hm[ma]['vat_lieu']
        assert vl in hs['phan_loai_o_ket_cau'] or vl == hs.get('vat_lieu_ghep'), 'Vật liệu %s không có trong hồ sơ nhận dạng' % vl
    data_all = tdtn.tinh(ds, hs, {ma: hm[ma] for ma in chon})
    ma_da, bc = cfg['ma_du_an'], {'kieu': 'ket_cau_nen', 'so_tn': len(ds), 'hang_muc': {}}
    for ma in chon:
        H = xuat_tdtn.HoSo(cfg, hs, ma)
        data = [d for d in data_all if d[ma]['TRAI'] or d[ma]['PHAI']] if (hm[ma].get('chi_lay_tn_co_khoi_luong') and not a.mau) else data_all
        if not data:
            _in('[%s] không có khối lượng trong phạm vi, bỏ qua' % ma); continue
        tu, den = fmt_km(data[0]['s']['km']), fmt_km(data[-1]['s']['km'])
        if a.mau:
            pd = 'CỌC %s (%s) - MẪU DUYỆT' % (data[0]['s']['coc'], tu)
        else:
            pd = hm[ma].get('phan_doan') or ('%s - %s' % (tu, den)).upper().replace('.', ',')
        tag = '%s%s_%s' % (H.M['code'], tag_mau, stamp) if a.mau else '%s_%s_%s_%s' % (H.M['code'], tu, den, stamp)
        out_dir = os.path.join(ra, H.M.get('thu_muc', ma))
        os.makedirs(out_dir, exist_ok=True)
        xlsx = os.path.join(out_dir, '%s_Khoi_luong_phan_lop_%s.xlsx' % (ma_da, tag))
        pdf = os.path.join(out_dir, '%s_Ho_so_phan_lop_%s.pdf' % (ma_da, tag))
        xuat_tdtn.xuat_excel(xlsx, data, H, pd, ng.get('dwg') or ng.get('dxf'))
        so_trang = xuat_tdtn.xuat_pdf(pdf, data, H, pd)
        vl_, vr_ = xuat_tdtn.tong_kl_ben(data, ma, 'TRAI'), xuat_tdtn.tong_kl_ben(data, ma, 'PHAI')
        muc = {'so_tn': len(data), 'phan_doan': pd, 'trai_m3': round(vl_, 3), 'phai_m3': round(vr_, 3), 'tong_m3': round(vl_ + vr_, 3),
               'so_lop_max': {sd: max((len(d[ma][sd]) for d in data), default=0) for sd in ('TRAI', 'PHAI')},
               'k9_max_mm': max(d['k9_max_mm'] for d in data), 'excel': xlsx, 'pdf': pdf, 'so_trang_pdf': so_trang}
        dc = hm[ma].get('doi_chieu')
        if dc and len(data) > 1:
            f = lambda d: xuat_tdtn.nhan_doi_chieu(d['s'], dc)[0] or 0.0
            v_tk = sum((f(a_) + f(b_)) / 2 * (b_['s']['km'] - a_['s']['km']) for a_, b_ in zip(data[:-1], data[1:]))
            muc['thiet_ke_m3'] = round(v_tk, 3)
            muc['lech_pct'] = round((vl_ + vr_ - v_tk) / v_tk * 100, 2) if v_tk else None
        if not a.khong_dwg:
            tv = cad.TepVe(os.path.join(out_dir, 've_%s.txt' % ma), hm[ma]['layer_cad'])
            xuat_tdtn.ghi_tep_ve(tv, data, H)
            dem_kh = tv.dong()
            dwg_ra = os.path.join(out_dir, '%s_Trac_ngang_phan_lop_%s.dwg' % (ma_da, tag))
            cad.chen_ket_qua(out_dir, ng['dwg'], tv.duong_dan, dwg_ra)
            muc['dwg'] = {'tep': dwg_ra, 'ke_hoach': dem_kh}
            if not a.khong_doc_lai:
                muc['dwg']['doc_lai'] = cad.doc_lai(dwg_ra, dem_kh)
                assert muc['dwg']['doc_lai']['dat'], 'Đọc lại DWG %s KHÔNG ĐẠT: %s' % (ma, muc['dwg']['doc_lai'])
        bc['hang_muc'][ma] = muc
        if a.mau:
            d0 = data[0]
            _in('[%s] MẪU cọc %s: Trái %d lớp S = %.3f m2 | Phải %d lớp S = %.3f m2 | PDF %d trang' % (
                ma, d0['s']['coc'], len(d0[ma]['TRAI']), sum(l['area'] for l in d0[ma]['TRAI']),
                len(d0[ma]['PHAI']), sum(l['area'] for l in d0[ma]['PHAI']), so_trang))
            continue
        _in('[%s] %d TN: Trái %.2f + Phải %.2f = %.2f m3%s | PDF %d trang' % (
            ma, len(data), vl_, vr_, vl_ + vr_, (' | theo nhãn trên TN %.2f (%+.2f%%)' %(muc['thiet_ke_m3'], muc['lech_pct'])) if muc.get('lech_pct') is not None else '', so_trang))
    return bc


def lenh_chay(a):
    from pldd import PHIEN_BAN
    with open(a.cau_hinh, encoding='utf-8') as f:
        cfg = json.load(f)
    hs = tai_ho_so(cfg['ho_so_nhan_dang'])
    assert hs['kieu'] == cfg['kieu_ban_ve'], 'kieu_ban_ve của cấu hình (%s) khác kiểu hồ sơ nhận dạng (%s)' % (cfg['kieu_ban_ve'], hs['kieu'])
    for n in cfg['nguon']:
        for k in ('dwg', 'dxf'):
            if n.get(k) and os.path.abspath(n[k]).lower().startswith(os.path.abspath(cfg['thu_muc_ra']).lower() + os.sep) and k == 'dwg':
                raise ValueError('Bản vẽ nguồn không được nằm trong thư mục kết quả')
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    tag_mau = ('_MAU_' + ''.join(ch if ch.isalnum() else '_' for ch in a.mau)) if a.mau else ''
    ra = os.path.join(cfg['thu_muc_ra'], '%s_%s%s' % (stamp, cfg['ma_du_an'], tag_mau))
    os.makedirs(ra, exist_ok=True)
    _in('Thư mục lần chạy:', ra)
    if cfg['kieu_ban_ve'] == 'vung_ve_san':
        bc = _chay_vung_ve_san(a, cfg, hs, ra, stamp, tag_mau)
    else:
        bc = _chay_ket_cau_nen(a, cfg, hs, ra, stamp, tag_mau)
    bc.update({'phien_ban_loi': PHIEN_BAN, 'cau_hinh': os.path.abspath(a.cau_hinh), 'ho_so_nhan_dang': hs['ma'],
               'mau': a.mau, 'thu_muc': ra, 'luc': stamp})
    _ghi_bao_cao(ra, bc)
    _in('HOÀN TẤT. Báo cáo:', os.path.join(ra, 'bao_cao.json'))
    return 0


def main(argv=None):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(prog='pldd_cli', description='Phân lớp đắp nền đường trên trắc ngang thiết kế')
    sub = ap.add_subparsers(dest='lenh', required=True)
    sub.add_parser('moi-truong', help='Kiểm Python, thư viện, AutoCAD, phông chữ')
    p = sub.add_parser('khao-sat', help='Chỉ đọc: nhận dạng bản vẽ, đếm TN, liệt kê hàng/nhánh, nhãn diện tích')
    p.add_argument('ban_ve'); p.add_argument('--ra', required=True); p.add_argument('--ho-so')
    p = sub.add_parser('chay', help='Phân lớp, xuất Excel/PDF/DWG theo cấu hình dự án')
    p.add_argument('--cau-hinh', required=True); p.add_argument('--mau'); p.add_argument('--nhanh'); p.add_argument('--hang-muc')
    p.add_argument('--khong-dwg', action='store_true'); p.add_argument('--khong-doc-lai', action='store_true')
    a = ap.parse_args(argv)
    return {'moi-truong': lenh_moi_truong, 'khao-sat': lenh_khao_sat, 'chay': lenh_chay}[a.lenh](a)


if __name__ == '__main__':
    sys.exit(main())
