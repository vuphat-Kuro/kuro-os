# Lập hồ sơ đề nghị thanh toán chi phí (công tác phí, mua dịch vụ/phần mềm, chi hộ...) theo biểu mẫu chung Phương Thành.
# Chạy: python lap_ho_so.py <cau_hinh.json>
#   Trong Kuro: tool tinh_python ->  import runpy,sys; sys.argv=['x', r'<cau_hinh.json>']; runpy.run_path(r'<skill>/scripts/lap_ho_so.py', run_name='__main__')
# Cần: Windows + MS Word + MS Excel, python-docx, pywin32, Pillow, pypdfium2 (đều có trong môi trường tinh_python của Kuro).
import sys, os, json, copy, shutil, pathlib, tempfile
import win32com.client as w32, pythoncom
from contextlib import nullcontext
from docx import Document
from docx.text.paragraph import Paragraph
from docx.enum.text import WD_TAB_ALIGNMENT
from PIL import Image
import pypdfium2 as pdfium

MAU = pathlib.Path(__file__).resolve().parent.parent / 'mau'
LA_MA = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII']
CHU_SO = 'không một hai ba bốn năm sáu bảy tám chín'.split()


# ---------------- số tiền ----------------
def _doc3(n, day_du):
    tr, ch, dv = n // 100, n // 10 % 10, n % 10
    s = [CHU_SO[tr], 'trăm'] if (day_du or tr) else []
    if ch == 0:
        if dv and (day_du or tr): s.append('linh')
    elif ch == 1: s.append('mười')
    else: s += [CHU_SO[ch], 'mươi']
    if dv:
        if dv == 1 and ch > 1: s.append('mốt')
        elif dv == 5 and ch > 0: s.append('lăm')
        elif dv == 4 and ch > 1: s.append('tư')
        else: s.append(CHU_SO[dv])
    return s


def bang_chu(n):
    nhom, s = [], []
    while n:
        nhom.append(n % 1000); n //= 1000
    dv = ['', 'nghìn', 'triệu', 'tỷ', 'nghìn tỷ']
    for i in range(len(nhom) - 1, -1, -1):
        if nhom[i]:
            s += _doc3(nhom[i], i != len(nhom) - 1) + ([dv[i]] if dv[i] else [])
    t = ' '.join(s) + ' đồng chẵn.'
    return t[0].upper() + t[1:]


def vnd(n):
    return f'{n:,}'.replace(',', '.')


assert bang_chu(4034000) == 'Bốn triệu không trăm ba mươi tư nghìn đồng chẵn.'
assert bang_chu(6015977) == 'Sáu triệu không trăm mười lăm nghìn chín trăm bảy mươi bảy đồng chẵn.'
assert bang_chu(21105000) == 'Hai mươi mốt triệu một trăm linh năm nghìn đồng chẵn.'


# ---------------- cấu hình ----------------
def doc_cau_hinh(f):
    c = json.loads(pathlib.Path(f).read_text(encoding='utf-8'))
    for k in ('ten_ho_so', 'thu_muc_ra', 'ngay_lap', 'nguoi_de_nghi', 'noi_dung', 'nhom'):
        if not c.get(k): raise ValueError(f'Thiếu "{k}" trong cấu hình')
    nd = c['nguoi_de_nghi']
    for k in ('ho_ten', 'chuc_vu', 'bo_phan'):
        if not nd.get(k): raise ValueError(f'Thiếu nguoi_de_nghi.{k}')
    for g in c['nhom']:
        g['tong'] = 0
        for k in g['khoan']:
            if not isinstance(k.get('so_tien'), int) or k['so_tien'] <= 0:
                raise ValueError(f'so_tien phải là số nguyên VNĐ > 0: {k}')
            g['tong'] += k['so_tien']
    c['tong'] = sum(g['tong'] for g in c['nhom'])
    if not c.get('nhan_tien'):
        if not (nd.get('stk') and nd.get('ngan_hang')):
            raise ValueError('Thiếu tài khoản nhận tiền (nhan_tien hoặc nguoi_de_nghi.stk/ngan_hang)')
        c['nhan_tien'] = [{'ten': nd['ho_ten'], 'stk': nd['stk'], 'ngan_hang': nd['ngan_hang'], 'so_tien': c['tong']}]
    if sum(x['so_tien'] for x in c['nhan_tien']) != c['tong']:
        raise ValueError('Tổng tiền các tài khoản nhận khác tổng bảng kê')
    c.setdefault('dong_de_nghi', [{'text': g.get('dien_giai') or g['ten'], 'so_tien': g['tong']} for g in c['nhom']])
    if sum(x['so_tien'] for x in c['dong_de_nghi']) != c['tong']:
        raise ValueError('Tổng các dòng diễn giải trên giấy đề nghị khác tổng bảng kê')
    for ct in c.get('chung_tu', []):
        if not pathlib.Path(ct['tep']).exists(): raise FileNotFoundError(ct['tep'])
    return c


# ---------------- Word helpers ----------------
def dat(par, *segs):
    """Thay chữ đoạn văn, giữ định dạng run đầu; segs = (chữ, đậm hoặc None)."""
    if not par.runs: par.add_run('')
    r0 = par.runs[0]
    for e in list(par._p):  # xóa mọi thứ còn lại (kể cả chữ nằm trong smartTag/proofErr mà par.runs không thấy)
        if e is not r0._element and not e.tag.endswith('}pPr'): par._p.remove(e)
    r0.text, r0.bold = segs[0]
    for t, b in segs[1:]:
        par._p.append(copy.deepcopy(r0._element))
        par.runs[-1].text, par.runs[-1].bold = t, b


def nhan_ban_sau(par):
    e = copy.deepcopy(par._element); par._element.addnext(e)
    return Paragraph(e, par._parent)


def tim(ps, dau):
    for p in ps:
        if p.text.strip().startswith(dau): return p
    raise ValueError(f'Mẫu không còn đoạn bắt đầu "{dau}"')


# ---------------- 1. Giấy đề nghị ----------------
def lap_de_nghi(c, f):
    d = Document(MAU / '01_Giay_de_nghi_thanh_toan.docx'); ps = d.paragraphs
    nd = c['nguoi_de_nghi']
    p_ten = tim(ps, 'Tên tôi là'); s = d.sections[0]
    p_ten.paragraph_format.tab_stops.add_tab_stop(s.page_width - s.left_margin - s.right_margin, WD_TAB_ALIGNMENT.RIGHT)
    dat(p_ten, (f"Tên tôi là: {nd['ho_ten']}\tBộ phận công tác: {nd['bo_phan']}", None))  # tab phải: Bộ phận sát lề phải
    p_xin = tim(ps, 'Xin đề nghị'); dat(p_xin, (f"Xin đề nghị thanh toán các khoản như sau: {c['noi_dung']}", None))
    i = ps.index(p_xin)
    p_dong, p_ghichu = ps[i + 1], ps[i + 2]
    dong, moi = c['dong_de_nghi'], p_dong
    for j, x in enumerate(dong):
        if j: moi = nhan_ban_sau(moi)
        dat(moi, (f"\t- {x['text']}: {vnd(x['so_tien'])} vnđ" + ('.' if j == len(dong) - 1 else ';'), None))
    dat(p_ghichu, (c.get('ghi_chu_de_nghi', '(Chi phí chi tiết xem bảng kê kèm theo).'), None))
    dat(tim(ps, 'Tổng cộng'), ('Tổng cộng: ', None), (f"{vnd(c['tong'])} vnđ", True))
    dat(tim(ps, 'Bằng chữ'), ('Bằng chữ: ', None), (bang_chu(c['tong']), True))
    p_vay, p_tk, p_stk, p_nh = tim(ps, 'Vậy đề nghị'), tim(ps, 'Tên TK'), tim(ps, 'STK'), tim(ps, 'NH:')
    nt = c['nhan_tien']
    if len(nt) == 1:
        dat(p_tk, (f"Tên TK: {nt[0]['ten']}", True)); dat(p_stk, (f"STK: {nt[0]['stk']}", True)); dat(p_nh, (f"NH: {nt[0]['ngan_hang']}", True))
    else:
        dat(p_vay, ('Vậy đề nghị Công ty thanh toán số tiền trên vào tài khoản của người đã chi trả như sau:', None))
        moi = p_tk
        for j, x in enumerate(nt):
            if j: moi = nhan_ban_sau(moi)
            dat(moi, (f"{j + 1}. {x['ten']} - STK: {x['stk']} - NH: {x['ngan_hang']} - Số tiền: {vnd(x['so_tien'])} vnđ", True))
        for p in (p_stk, p_nh): p._element.getparent().remove(p._element)
    dd, mm, yy = c['ngay_lap'].split('/')
    dat(tim(ps, 'Hà Nội'), (f"{c.get('dia_danh', 'Hà Nội')}, ngày {dd} tháng {mm} năm {yy}", None))
    d.save(f)


# ---------------- 3. Báo cáo kết quả công tác (chỉ khi là công tác phí) ----------------
def lap_bao_cao(c, f):
    bc, nd = c['bao_cao_cong_tac'], c['nguoi_de_nghi']
    d = Document(MAU / '03_Bao_cao_ket_qua_cong_tac.docx'); ps = d.paragraphs
    dat(tim(ps, 'Họ và tên'), (f"Họ và tên: {nd['ho_ten']}", None), (f"\t\t\t\tBộ phận: {nd['bo_phan']}", None))
    dat(tim(ps, 'Chức vụ'), (f"Chức vụ: {nd['chuc_vu']}", None))
    dd, mm, yy = bc.get('ngay', c['ngay_lap']).split('/')
    dat(tim(ps, 'Ngày'), (f'Ngày {dd} tháng {mm} năm {yy}', None))
    t = d.tables[0]; mau_tr = t.rows[1]._tr
    for j, x in enumerate(bc['dong']):
        if j: t._tbl.append(copy.deepcopy(mau_tr))
        noi = [[x['tu_ngay'], '-', x['den_ngay']] if x.get('den_ngay') else [x['tu_ngay']], [x['dia_diem']],
               x.get('noi_dung', []), x.get('ket_qua', []), [x.get('ghi_chu', '')]]  # ô mẫu đã có gạch đầu dòng
        for cell, dongs in zip(t.rows[j + 1].cells, noi):
            p0 = cell.paragraphs[0]
            for p in cell.paragraphs[1:]: p._element.getparent().remove(p._element)
            moi = p0
            for k, s in enumerate(dongs or ['']):
                if k: moi = nhan_ban_sau(moi)
                dat(moi, (s, None))
    dat(d.tables[1].rows[0].cells[0].paragraphs[-1], (nd['ho_ten'], None))
    d.save(f)


# ---------------- 2. Bảng kê (dựng bằng chính Excel để giữ định dạng in, không dùng openpyxl) ----------------
def lap_bang_ke(c, f, pdf, xl):
    nd = c['nguoi_de_nghi']
    hang = []  # (loại, dữ liệu, số TT)
    for gi, g in enumerate(c['nhom']):
        hang.append(('nhom', g, LA_MA[gi]))
        hang += [('khoan', k, ki + 1) for ki, k in enumerate(g['khoan'])]
    N, R0 = len(hang), 10  # mẫu: dòng 10 = mục, 11 = khoản, 12 = Tổng, 13 = Chênh lệch, 15 = ký
    wb = xl.Workbooks.Open(str(MAU / '02_Bang_ke_chung_tu.xlsx'), ReadOnly=True)
    wb.SaveAs(str(f), FileFormat=51)
    ws = wb.Worksheets(1); v = ws.Range
    if N > 2: ws.Rows(f'12:{12 + N - 3}').Insert()  # dòng chèn kế thừa định dạng dòng khoản
    v(f'A{R0}:F{R0 + N - 1}').ClearContents()
    v('A2').Value = f"Phòng ban: {nd['bo_phan']}"; v('A4').Value = f"Họ tên : {nd['ho_ten']}"; v('A5').Value = f"Chức vụ : {nd['chuc_vu']}"
    for i, (loai, x, stt) in enumerate(hang):
        r = R0 + i
        if loai == 'nhom':
            if r != R0: ws.Rows(R0).Copy(ws.Rows(r))
            v(f'A{r}').Value = stt; v(f'C{r}').Value = x['ten']
            v(f'D{r}').Formula = f"=SUM(D{r + 1}:D{r + len(x['khoan'])})"
        else:
            if r != R0 + 1 and hang[i - 1][0] == 'nhom': ws.Rows(R0 + 1).Copy(ws.Rows(r))  # trả lại định dạng khoản sau dòng mục
            v(f'A{r}').Value = stt
            v(f'B{r}').NumberFormat = '@'; v(f'B{r}').Value = x.get('ngay', '')
            v(f'C{r}').Value = x['noi_dung']; v(f'D{r}').Value = x['so_tien']
            if x.get('so_ct'):
                v(f'E{r}').NumberFormat = '@'; v(f'E{r}').Value = x['so_ct']
                if x.get('gia_tri_ct') is None: v(f'F{r}').Formula = f'=D{r}'
                else: v(f'F{r}').Value = x['gia_tri_ct']
    t = R0 + N  # dòng Tổng
    v(f'D{t}').Formula = f'=SUM(D{R0}:D{t - 1})/2'; v(f'F{t}').Formula = f'=SUM(F{R0}:F{t - 1})'; v(f'D{t + 1}').Formula = f'=F{t}-D{t}'
    v(f'C{R0}:C{t - 1}').WrapText = True; v(f'E{R0}:E{t - 1}').WrapText = True
    v(f'A{R0}:F{t - 1}').VerticalAlignment = -4108
    ws.Rows(f'{R0}:{t - 1}').AutoFit()
    for i in range(R0, t): ws.Rows(i).RowHeight = min(409, ws.Rows(i).RowHeight + 6)
    ps = ws.PageSetup
    ps.PrintArea = f'$A$1:$F${t + 8}'; ps.Zoom = False; ps.FitToPagesWide = 1; ps.FitToPagesTall = False
    ws.Activate(); v('A1').Select()
    xl.Calculate()
    tong_xl = int(round(v(f'D{t}').Value))
    assert tong_xl == c['tong'], f'Tổng trên Excel {tong_xl} khác tổng cấu hình {c["tong"]}'
    wb.Save()
    ws.ExportAsFixedFormat(0, str(pdf))
    wb.Close(False)


# ---------------- PDF ----------------
def anh_sang_pdf(anh, out):
    """Đặt ảnh chứng từ lên trang A4 (150 dpi), lề 15 mm, thu theo khổ giấy."""
    W, H, le = 1240, 1754, 90
    im = Image.open(anh).convert('RGB')
    k = min((W - 2 * le) / im.width, (H - 2 * le) / im.height, 1.6)
    im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    trang = Image.new('RGB', (W, H), 'white'); trang.paste(im, ((W - im.width) // 2, le))
    trang.save(out, 'PDF', resolution=150)


def gop_pdf(tep, out):
    kq = pdfium.PdfDocument.new()
    with tempfile.TemporaryDirectory() as tmp:
        for i, f in enumerate(tep):
            f = pathlib.Path(f)
            if f.suffix.lower() != '.pdf':
                p = pathlib.Path(tmp) / f'{i}.pdf'; anh_sang_pdf(f, p); f = p
            src = pdfium.PdfDocument(str(f)); kq.import_pages(src); src.close()
        kq.save(str(out))
    n = len(kq); kq.close()
    return n


def _nap_office_an():
    """Tìm và nạp module server/office_an.py của Kuro để xuất PDF chạy ngầm."""
    roots = [os.environ.get('KURO_ROOT', '')] + [str(p) for p in pathlib.Path(__file__).resolve().parents]
    for r in roots:
        if r and (pathlib.Path(r) / 'server' / 'office_an.py').is_file():
            srv = str(pathlib.Path(r) / 'server')
            if srv not in sys.path:
                sys.path.insert(0, srv)
            import office_an
            return office_an
    return None


def main(f_cau_hinh):
    c = doc_cau_hinh(f_cau_hinh)
    out = pathlib.Path(c['thu_muc_ra']); (out / '_pdf').mkdir(parents=True, exist_ok=True)
    ten = c['ten_ho_so']
    f_dn = out / f'01 Giay de nghi thanh toan - {ten}.docx'
    f_bk = out / f'02 Bang ke chung tu - {ten}.xlsx'
    f_bc = out / f'03 Bao cao ket qua cong tac - {ten}.docx'
    co_bc = bool(c.get('bao_cao_cong_tac'))
    lap_de_nghi(c, f_dn)
    if co_bc: lap_bao_cao(c, f_bc)
    office_an = _nap_office_an()
    if office_an:
        with office_an.excel_an() as xl:
            lap_bang_ke(c, f_bk, out / '_pdf' / (f_bk.stem + '.pdf'), xl)
        with office_an.word_an() as wd:
            for f in [f_dn] + ([f_bc] if co_bc else []):
                doc = wd.Documents.Open(str(f), ReadOnly=True)
                doc.ExportAsFixedFormat(str(out / '_pdf' / (f.stem + '.pdf')), 17); doc.Close(False)
    else:
        pythoncom.CoInitialize()
        xl = w32.DispatchEx('Excel.Application'); xl.Visible = False; xl.DisplayAlerts = False; xl.ScreenUpdating = False
        try: lap_bang_ke(c, f_bk, out / '_pdf' / (f_bk.stem + '.pdf'), xl)
        finally: xl.Quit()
        wd = w32.DispatchEx('Word.Application'); wd.Visible = False; wd.DisplayAlerts = 0; wd.ScreenUpdating = False
        try:
            for f in [f_dn] + ([f_bc] if co_bc else []):
                doc = wd.Documents.Open(str(f), ReadOnly=True)
                doc.ExportAsFixedFormat(str(out / '_pdf' / (f.stem + '.pdf')), 17); doc.Close(False)
        finally: wd.Quit()
    ct_dir = out / '_chung_tu'; ct_dir.mkdir(exist_ok=True)
    ct = []
    for i, x in enumerate(c.get('chung_tu', []), 1):
        src = pathlib.Path(x['tep']); dst = ct_dir / f"CT{i:02d} {x['ten']}{src.suffix.lower()}"
        if src.resolve() != dst.resolve(): shutil.copy2(src, dst)
        ct.append(dst)
    thu_tu = [out / '_pdf' / (f_dn.stem + '.pdf'), out / '_pdf' / (f_bk.stem + '.pdf')]
    if co_bc: thu_tu.append(out / '_pdf' / (f_bc.stem + '.pdf'))
    f_bo = out / f'00 BO HO SO THANH TOAN - {ten}.pdf'
    n = gop_pdf(thu_tu + ct, f_bo)
    print(f"Xong. Tổng: {vnd(c['tong'])} vnđ ({bang_chu(c['tong'])})")
    for x in c['nhan_tien']: print(f"  - {x['ten']}: {vnd(x['so_tien'])}")
    print(f'Bộ hồ sơ: {f_bo} ({n} trang); trang tự lập cần soát: 1..{len(thu_tu)}')


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit('Dùng: python lap_ho_so.py <cau_hinh.json>')
    main(sys.argv[1])
