"""Giao tiếp AutoCAD dòng lệnh (accoreconsole): DWG -> DXF, chèn kết quả vào bản sao DWG, đọc ngược kiểm chứng.

Bẫy đã gặp (giữ nguyên cách xử lý):
  - Đường dẫn truyền cho accoreconsole phải tuyệt đối, dạng gạch chéo xuôi.
  - Bản vẽ có xref thiếu làm accoreconsole dừng ở "Press ENTER": tệp lệnh mở đầu bằng 2 dòng trống.
  - Luôn vẽ vào Model (nap_ket_qua.lsp đặt TILEMODE 1, CTAB Model).
  - Bản vẽ gốc chỉ mở để đọc; kết quả luôn SAVEAS thành tệp mới trong thư mục kết quả.
"""
import os, glob, subprocess, collections, tempfile
from pathlib import Path, PureWindowsPath

LSP = Path(__file__).with_name('nap_ket_qua.lsp')


def tim_accoreconsole():
    """Biến môi trường PLDD_ACCORECONSOLE, nếu không có thì bản AutoCAD mới nhất trong Program Files."""
    p = os.environ.get('PLDD_ACCORECONSOLE')
    if p and os.path.isfile(p):
        return p
    ds = sorted(glob.glob(os.path.join(os.environ.get('ProgramFiles', 'C:\\Program Files'), 'Autodesk', 'AutoCAD 20*', 'accoreconsole.exe')))
    return ds[-1] if ds else None


def cad(p):
    return PureWindowsPath(os.path.abspath(p)).as_posix()


def chay_acc(thu_muc, dwg, lenh, ten_scr, timeout=1800):
    acc = tim_accoreconsole()
    if not acc:
        raise RuntimeError('Không tìm thấy accoreconsole.exe (cần AutoCAD bản đầy đủ). Đặt biến PLDD_ACCORECONSOLE trỏ tới tệp này.')
    scr = os.path.join(thu_muc, ten_scr)
    with open(scr, 'w', encoding='ascii') as f:
        f.write('\n\nFILEDIA 0\n' + '\n'.join(lenh) + '\nFILEDIA 1\n')
    p = subprocess.run([acc, '/i', os.path.abspath(dwg), '/s', os.path.abspath(scr), '/l', 'en-US'],
                       capture_output=True, timeout=timeout)
    return bytes(b for b in p.stdout if b).decode('utf-8', 'replace')


def dxfout(thu_muc, dwg, dxf):
    log = chay_acc(thu_muc, dwg, ['_.DXFOUT', '"%s"' % cad(dxf), '_V', '2013', '16'], 'dxfout_' + Path(dxf).stem + '.scr')
    if not os.path.exists(dxf):
        raise RuntimeError('DXFOUT không tạo được tệp. Nhật ký AutoCAD:\n' + log[-2000:])


def dwg_sang_dxf(dwg, thu_muc_dem):
    """Chuyển DWG sang DXF vào thư mục đệm; DXF mới hơn DWG thì dùng lại (tệp 150-260 MB mất vài phút)."""
    os.makedirs(thu_muc_dem, exist_ok=True)
    dxf = os.path.join(thu_muc_dem, Path(dwg).stem + '.dxf')
    if os.path.exists(dxf) and os.path.getmtime(dxf) >= os.path.getmtime(dwg):
        return dxf
    dxfout(thu_muc_dem, dwg, dxf)
    return dxf


def _so(v, nd):
    return format(v, f'.{nd}f')


class TepVe:
    """Tệp lệnh vẽ cho nap_ket_qua.lsp. Dòng: L|layer|màu ACI|nét 1/100 mm|in ; P|layer|kín|x,y;... ; T|layer|cao|x,y|chữ.
    Đếm sẵn số đối tượng theo layer để so khi đọc ngược."""

    def __init__(self, duong_dan, layers):
        self.duong_dan, self.dem = duong_dan, collections.Counter()
        self.f = open(duong_dan, 'w', encoding='ascii')
        for ly in layers:
            self.f.write('L|%s|%d|%d|%d\n' % tuple(ly))

    def pline(self, layer, pts, kin, nd=5, khoa=None):
        """khoa: mã trắc ngang (cọc@lý trình), ghi thêm cột cuối để plugin gắn XDATA; LISP bỏ qua cột này."""
        self.f.write('P|%s|%d|' % (layer, 1 if kin else 0) + ';'.join(_so(a, nd) + ',' + _so(b, nd) for a, b in pts)
                     + ('|' + khoa if khoa else '') + '\n')
        self.dem[layer] += 1

    def chu(self, layer, cao, x, y, noi_dung, nd=5, khoa=None):
        noi_dung = str(noi_dung)
        assert noi_dung.isascii() and '|' not in noi_dung, 'Chữ trên bản vẽ chỉ là số lớp (ASCII)'
        self.f.write('T|%s|%s|%s,%s|%s%s\n' % (layer, cao, _so(x, nd), _so(y, nd), noi_dung, ('|' + khoa) if khoa else ''))
        self.dem[layer] += 1

    def dong(self):
        self.f.close()
        return dict(self.dem)


def chen_ket_qua(thu_muc, dwg_goc, tep_ve, dwg_ra):
    """Mở bản vẽ gốc để đọc, nạp tệp vẽ, SAVEAS thành dwg_ra (tệp mới)."""
    assert os.path.abspath(dwg_goc).lower() != os.path.abspath(dwg_ra).lower(), 'Tệp kết quả phải khác bản vẽ gốc'
    assert not os.path.exists(dwg_ra), 'Tệp kết quả đã có, chọn tên khác: ' + dwg_ra
    log = chay_acc(thu_muc, dwg_goc, [
        '(load "%s")' % cad(LSP),
        '(pl:nap "%s")' % cad(tep_ve),
        '_.SAVEAS', '2013', '"%s"' % cad(dwg_ra),
    ], 'chen_' + Path(dwg_ra).stem + '.scr')
    with open(os.path.join(thu_muc, 'chen_' + Path(dwg_ra).stem + '.log'), 'w', encoding='utf-8') as f:
        f.write(log)
    if not os.path.exists(dwg_ra):
        raise RuntimeError('AutoCAD không lưu được bản vẽ kết quả. Xem nhật ký chen_*.log trong ' + thu_muc)
    return next((l.strip() for l in log.splitlines() if 'PLDD_NAP' in l), '')


def doc_lai(dwg_ra, dem_ke_hoach):
    """Đọc ngược DWG kết quả: đếm đối tượng trên các layer đã vẽ, kiểm TextStyle Arial và chữ chỉ là số.
    DXF kiểm (có thể hàng trăm MB) nằm trong thư mục tạm của hệ thống, tự dọn khi xong."""
    import ezdxf
    layers = set(dem_ke_hoach)
    dem, styles, chu_la = collections.Counter(), set(), []
    with tempfile.TemporaryDirectory(prefix='pldd_') as td:
        dxf_k = os.path.join(td, 'kiem.dxf')
        dxfout(td, dwg_ra, dxf_k)
        for e in ezdxf.readfile(dxf_k).modelspace():
            if e.dxf.layer not in layers:
                continue
            if e.dxftype() == 'LWPOLYLINE':
                dem[e.dxf.layer] += 1
            elif e.dxftype() == 'TEXT':
                dem[e.dxf.layer] += 1
                styles.add(e.dxf.style.upper())
                if not e.dxf.text.strip().isdigit():
                    chu_la.append(e.dxf.text)
    dat = dict(dem) == dict(dem_ke_hoach) and styles <= {'ARIAL'} and not chu_la
    return {'dat': dat, 'thuc': dict(dem), 'ke_hoach': dict(dem_ke_hoach), 'styles': sorted(styles), 'chu_la': chu_la[:10]}
