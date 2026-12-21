"""Kiểm plugin PKTTC.NenDuong không cần mở AutoCAD giao diện: accoreconsole nạp DLL, chạy PKPL_THIETLAP, PKPL_TINH 2 lần
(lần 2 phải thay đối tượng cũ, không chồng), lưu bản A; rồi PKPL_XOA TatCa, lưu bản B. Đọc ngược A, B bằng DXF:
A: số đối tượng trên từng layer kết quả = số trong tệp vẽ lõi ghi; mọi đối tượng có XDATA PKTTC_PLDD; chữ Arial.
B: 0 đối tượng có XDATA PKTTC_PLDD.
Dùng: python thu_accoreconsole.py <ban_ve.dwg> <cau_hinh.json> <thu_muc_ra> [ma_nguon]"""
import os, sys, glob, collections, datetime, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'scripts'))
import ezdxf
from pldd import cad

DLL = os.path.join(os.environ['APPDATA'], 'Autodesk', 'ApplicationPlugins', 'PKTTC.NenDuong.bundle', 'Contents', 'Win_net48', 'Pkttc.NenDuong.dll')


def dem_dwg(dwg):
    with tempfile.TemporaryDirectory(prefix='pldd_') as td:
        dxf = os.path.join(td, 'k.dxf')
        cad.dxfout(td, dwg, dxf)
        dem, xd, styles = collections.Counter(), 0, set()
        for e in ezdxf.readfile(dxf).modelspace():
            if e.has_xdata('PKTTC_PLDD'):
                xd += 1
                dem[e.dxf.layer] += 1
                if e.dxftype() == 'TEXT':
                    styles.add(e.dxf.style.upper())
    return dem, xd, styles


def main(dwg, cau_hinh, ra, nguon=''):
    os.makedirs(ra, exist_ok=True)
    st = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    a_dwg, b_dwg = os.path.join(ra, 'thu_plugin_A_%s.dwg' % st), os.path.join(ra, 'thu_plugin_B_%s.dwg' % st)
    lenh = ['_.NETLOAD', '"%s"' % cad.cad(DLL),
            'PKPL_THIETLAP', '"%s"' % cad.cad(cau_hinh), nguon,
            'PKPL_TINH', 'Khong', 'TatCa', '',
            'PKPL_TINH', 'Khong', 'TatCa', '',
            '_.SAVEAS', '2013', '"%s"' % cad.cad(a_dwg),
            'PKPL_XOA', 'TatCa',
            '_.SAVEAS', '2013', '"%s"' % cad.cad(b_dwg)]
    log = cad.chay_acc(ra, dwg, lenh, 'thu_plugin_%s.scr' % st)
    with open(os.path.join(ra, 'thu_plugin_%s.log' % st), 'w', encoding='utf-8') as f:
        f.write(log)
    for dong in log.splitlines():
        if '[PKPL]' in dong or 'KHONG' in dong:
            print('  ACAD:', dong.strip())
    assert os.path.exists(a_dwg) and os.path.exists(b_dwg), 'AutoCAD không lưu được bản thử, xem log'
    # tệp vẽ lõi ghi ở lần PKPL_TINH thứ 2 (lần chạy mới nhất trong thu_muc_ra của cấu hình)
    import json
    goc = json.load(open(cau_hinh, encoding='utf-8'))['thu_muc_ra']
    lan = sorted(d for d in glob.glob(os.path.join(goc, '*')) if os.path.isdir(d) and os.path.basename(d)[:8].isdigit())[-1]
    ke_hoach = collections.Counter()
    for tep in glob.glob(os.path.join(lan, '**', 've_*.txt'), recursive=True):
        for d in open(tep, encoding='ascii'):
            if d[:2] in ('P|', 'T|'):
                ke_hoach[d.split('|')[1]] += 1
    dA, xA, sA = dem_dwg(a_dwg)
    dB, xB, _ = dem_dwg(b_dwg)
    print('Kế hoạch (tệp vẽ lõi):', sum(ke_hoach.values()), 'đối tượng')
    print('Bản A: %d đối tượng có XDATA, khớp kế hoạch: %s, style chữ %s' % (xA, dict(dA) == dict(ke_hoach), sorted(sA)))
    print('Bản B (sau PKPL_XOA): %d đối tượng có XDATA' % xB)
    dat = dict(dA) == dict(ke_hoach) and sA <= {'ARIAL'} and xB == 0 and xA > 0
    print('THU PLUGIN:', 'DAT' if dat else 'KHONG DAT')
    return 0 if dat else 1


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:5]))
