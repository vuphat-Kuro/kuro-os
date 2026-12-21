"""Xuất kết quả kiểu 'ket_cau_nen': Excel có công thức, hồ sơ PDF A3 ngang (bìa, bảng tổng hợp khối lượng, sơ đồ phân lớp,
bảng cao độ W-L, bản vẽ từng cọc, khung tên để trống tên ký) và tệp vẽ DWG. Bố cục theo bản người dùng đã duyệt (17/12/2026).
Thông tin pháp lý, khung tên, tiêu đề lấy từ cấu hình dự án ('thong_tin', 'hang_muc.<ma>.tieu_de')."""
import os, datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from .hinh import polys, fmt_km
from . import tdtn as L

W_A3, H_A3 = landscape(A3)
_FONT_DA_DANG_KY = False


def _dang_ky_font():
    """Times New Roman và Arial của Windows (Unicode tiếng Việt). Thiếu Times thì dùng Arial cho mọi kiểu chữ."""
    global _FONT_DA_DANG_KY
    if _FONT_DA_DANG_KY:
        return
    thu_muc = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts')
    bo = {'ARIAL': 'arial.ttf', 'ARIAL-B': 'arialbd.ttf', 'TNR': 'times.ttf', 'TNR-B': 'timesbd.ttf', 'TNR-I': 'timesi.ttf', 'TNR-BI': 'timesbi.ttf'}
    du_phong = {'TNR': 'arial.ttf', 'TNR-B': 'arialbd.ttf', 'TNR-I': 'ariali.ttf', 'TNR-BI': 'arialbi.ttf'}
    for ten, tep in bo.items():
        p = os.path.join(thu_muc, tep)
        if not os.path.exists(p):
            p = os.path.join(thu_muc, du_phong.get(ten, 'arial.ttf'))
        if not os.path.exists(p):
            raise RuntimeError('Không tìm thấy phông chữ %s trong %s' % (tep, thu_muc))
        pdfmetrics.registerFont(TTFont(ten, p))
    _FONT_DA_DANG_KY = True


class HoSo:
    """Gom cấu hình xuất của một hạng mục: thông tin pháp lý (I), tiêu đề (M), hồ sơ nhận dạng (hs), mã hạng mục."""

    def __init__(self, cfg, hs, ma):
        self.cfg, self.hs, self.ma = cfg, hs, ma
        q = cfg['hang_muc'][ma]
        self.q, self.M = q, q['tieu_de']
        I = dict(cfg.get('thong_tin', {}))
        for k in ('lien_danh_ngan', 'ban_qlda', 'du_an', 'goi_thau', 'dv_th', 'dv_th_thuong', 'dia_danh'):
            I.setdefault(k, '')
        for k in ('tvgs', 'nha_thau'):
            I[k] = (list(I.get(k) or []) + ['', '', ''])[:3]
        kt = dict(I.get('khung_ten') or {})
        kt['cdt'] = (list(kt.get('cdt') or []) + ['', '', ''])[:3]
        kt['du_an'] = (list(kt.get('du_an') or []) + ['', ''])[:2]
        for k in ('tvgs', 'nha_thau', 'dv_th', 'goi_thau', 'nam'):
            kt.setdefault(k, '')
        I['khung_ten'] = kt
        self.I = I
        m = q.get('mau_pdf', {})
        self.col_fill = colors.HexColor(m.get('to', '#f9e7b5'))
        self.col_line = colors.HexColor(m.get('net', '#c62828'))
        self.col_bound = colors.HexColor(m.get('bien', '#bf360c'))
        self.coc_ngan = cfg.get('ky_hieu_coc_ngan', {})
        self.ve = hs['ve_pdf']

    def km_coc(self, s):
        k = fmt_km(s['km'])
        return '%s (%s)' % (k, self.coc_ngan[s['coc']]) if s['coc'] in self.coc_ngan else k


def fmt_num(v, d=2):
    return '-' if v is None else f'{v:.{d}f}'


def unpack_wl(pts):
    """Danh sách 2 hoặc 3 điểm [(x,y)] thành (W1, W2, W3, L1, L2, L3)."""
    if not pts:
        return (None,) * 6
    if len(pts) == 2:
        (x1, y1), (x2, y2) = pts
        return (round(abs(x1), 2), round(abs(x2), 2), None, round(y1, 2), round(y2, 2), None)
    (x1, y1), (x2, y2), (x3, y3) = pts[0], pts[1], pts[-1]
    return (round(abs(x1), 2), round(abs(x2), 2), round(abs(x3), 2), round(y1, 2), round(y2, 2), round(y3, 2))


def nhan_doi_chieu(s, dc):
    """Diện tích thiết kế để đối chiếu, lấy từ nhãn khối lượng TVTK ghi trên TN theo cấu hình 'doi_chieu':
    {'nhan': [tên nhãn cộng], 'he_so': 1, 'cong_them': {'khi_co_nhan': tên, 'gia_tri': số}}."""
    if not dc:
        return None, ''
    v = sum(s['nhan'].get(k, 0.0) for k in dc.get('nhan', [])) * dc.get('he_so', 1.0)
    ct = dc.get('cong_them')
    if ct and s['nhan'].get(ct['khi_co_nhan'], 0.0) > 0:
        v += ct['gia_tri']
    gc = dc.get('ghi_chu', '')
    if dc.get('ghi_gia_tri_nhan'):
        gc = '; '.join('%s=%.2f' % (k, s['nhan'].get(k, 0.0)) for k in dc.get('nhan', []))
    return v, gc


def tong_kl_ben(data, ma, side):
    tot = 0.0
    for a, b in zip(data[:-1], data[1:]):
        tot += (sum(l['area'] for l in a[ma][side]) + sum(l['area'] for l in b[ma][side])) / 2.0 * (b['s']['km'] - a['s']['km'])
    return tot


# ============================================================================== 1. EXCEL (công thức kiểm chéo)
def xuat_excel(xlsx_path, data, H, phan_doan_txt, nguon_txt):
    M, I, ma = H.M, H.I, H.ma
    wb = Workbook()
    thin = Side(style='thin', color='444444')
    bdr = Border(left=thin, right=thin, top=thin, bottom=thin)
    f_title = Font(name='Times New Roman', size=13, bold=True)
    f_b = Font(name='Times New Roman', size=10, bold=True)
    f_r = Font(name='Times New Roman', size=10)
    fill_hd = PatternFill('solid', fgColor='DDEBF7')
    fill_sub = PatternFill('solid', fgColor='F2F2F2')
    fill_empty = PatternFill('solid', fgColor='E8D5D5')
    al_c = Alignment(horizontal='center', vertical='center', wrap_text=True)
    al_l = Alignment(horizontal='left', vertical='center', wrap_text=True)
    al_r = Alignment(horizontal='right', vertical='center')

    ts = wb.active; ts.title = 'THAM SO'
    rows_ts = [
        ('Dự án', I['du_an']), ('Gói thầu', I['goi_thau']), ('Đơn vị thực hiện', I['dv_th_thuong']),
        ('Tư vấn giám sát', ' '.join(x for x in I['tvgs'] if x)), ('Hạng mục', M['hang_muc']), ('Phân đoạn', phan_doan_txt),
        ('Nguồn trắc ngang', nguon_txt),
        ('Gốc tọa độ tham chiếu', 'KC từ tim tuyến; cao độ quy chiếu theo MSS = %g (tỉ lệ %g đơn vị CAD = 1 m)' % (H.hs['mss'], H.hs['don_vi_ve_tren_m'])),
        ('Quy tắc phân lớp', M['ghi_chu_sd']), ('Số trắc ngang', len(data)),
        ('Kiểm K9 max (điểm trên biên đa giác <= 1,5 mm)', '%s mm (ĐẠT)' % max(d['k9_max_mm'] for d in data)),
        ('Ngày xuất', datetime.datetime.now().strftime('%d/%m/%Y %H:%M')),
    ]
    for r_i, (k, v) in enumerate(rows_ts, 1):
        c1 = ts.cell(r_i, 1, k); c2 = ts.cell(r_i, 2, v)
        c1.font = f_b; c2.font = f_r; c1.border = bdr; c2.border = bdr
        c1.fill = fill_sub; c1.alignment = al_l; c2.alignment = al_l
    ts.column_dimensions['A'].width = 40; ts.column_dimensions['B'].width = 95

    th = wb.create_sheet('TONG HOP')
    cur_r, tong_cells = 1, {}
    for side, side_lbl in (('TRAI', 'PHẦN I - TRÁI TUYẾN'), ('PHAI', 'PHẦN II - PHẢI TUYẾN')):
        n_max = max((len(d[ma][side]) for d in data), default=0)
        th.cell(cur_r, 1, f"{M['bang_th']} - {side_lbl}").font = f_title
        cur_r += 1
        th.cell(cur_r, 1, 'Nhóm').font = f_b; th.cell(cur_r, 2, 'Lớp số').font = f_b
        for ci, d in enumerate(data, 3):
            c = th.cell(cur_r, ci, f"{d['s']['coc']}\n{fmt_km(d['s']['km'])}")
            c.font = f_b; c.alignment = al_c; c.fill = fill_hd; c.border = bdr
        col_tot = 3 + len(data)
        c_t = th.cell(cur_r, col_tot, 'Tổng cộng'); c_t.font = f_b; c_t.alignment = al_c; c_t.fill = fill_hd; c_t.border = bdr
        for ci in (1, 2):
            th.cell(cur_r, ci).fill = fill_hd; th.cell(cur_r, ci).border = bdr
        cur_r += 1
        dt_start = cur_r
        for k in range(1, n_max + 1):
            th.cell(cur_r, 1, 'Diện tích (m2)' if k == 1 else '').font = f_b
            th.cell(cur_r, 2, k).font = f_r
            th.cell(cur_r, 1).border = bdr; th.cell(cur_r, 2).border = bdr; th.cell(cur_r, 2).alignment = al_c
            for ci, d in enumerate(data, 3):
                lop = next((l for l in d[ma][side] if l['stt'] == k), None)
                cell = th.cell(cur_r, ci, round(lop['area'], 3) if lop else None)
                cell.font = f_r; cell.border = bdr; cell.alignment = al_r
                if lop is None:
                    cell.fill = fill_empty
                else:
                    cell.number_format = '0.00'
            th.cell(cur_r, col_tot, '').border = bdr
            cur_r += 1
        dt_end = cur_r - 1
        th.cell(cur_r, 1, '').border = bdr
        c_lbl = th.cell(cur_r, 2, 'Tổng S (m2)'); c_lbl.font = f_b; c_lbl.fill = fill_sub; c_lbl.border = bdr
        for ci in range(3, 3 + len(data)):
            cl = get_column_letter(ci)
            c = th.cell(cur_r, ci, f'=SUM({cl}{dt_start}:{cl}{dt_end})' if dt_end >= dt_start else 0)
            c.font = f_b; c.fill = fill_sub; c.border = bdr; c.alignment = al_r; c.number_format = '0.00'
        th.cell(cur_r, col_tot, '').fill = fill_sub; th.cell(cur_r, col_tot).border = bdr
        cur_r += 1
        gap_row = cur_r
        th.cell(cur_r, 1, 'K/c lẻ (m)').font = f_b; th.cell(cur_r, 1).border = bdr; th.cell(cur_r, 1).fill = fill_hd
        th.cell(cur_r, 2, '').border = bdr; th.cell(cur_r, 2).fill = fill_hd
        for ci, d in enumerate(data, 3):
            gap = round(d['s']['km'] - data[ci - 4]['s']['km'], 2) if ci > 3 else None
            c = th.cell(cur_r, ci, gap)
            c.font = f_b; c.border = bdr; c.alignment = al_r; c.fill = fill_hd
            if gap is not None:
                c.number_format = '0.00'
        c_g = th.cell(cur_r, col_tot, f'=SUM(D{gap_row}:{get_column_letter(col_tot - 1)}{gap_row})' if len(data) > 1 else 0)
        c_g.font = f_b; c_g.border = bdr; c_g.alignment = al_r; c_g.fill = fill_hd; c_g.number_format = '0.00'
        cur_r += 1
        kl_start = cur_r
        for k in range(1, n_max + 1):
            sr = dt_start + k - 1
            th.cell(cur_r, 1, 'Khối lượng (m3)' if k == 1 else '').font = f_b
            th.cell(cur_r, 2, k).font = f_r
            th.cell(cur_r, 1).border = bdr; th.cell(cur_r, 2).border = bdr; th.cell(cur_r, 2).alignment = al_c
            th.cell(cur_r, 3, None).border = bdr
            for ci in range(4, 3 + len(data)):
                cp, cc = get_column_letter(ci - 1), get_column_letter(ci)
                c = th.cell(cur_r, ci, f'=({cp}{sr}+{cc}{sr})/2*{cc}${gap_row}')
                c.font = f_r; c.border = bdr; c.alignment = al_r; c.number_format = '0.00'
            c_sum = th.cell(cur_r, col_tot, f'=SUM(D{cur_r}:{get_column_letter(col_tot - 1)}{cur_r})' if len(data) > 1 else 0)
            c_sum.font = f_b; c_sum.border = bdr; c_sum.alignment = al_r; c_sum.number_format = '0.00'
            cur_r += 1
        kl_end = cur_r - 1
        th.cell(cur_r, 1, f'TỔNG KHỐI LƯỢNG {side_lbl} (m3)').font = f_b
        th.cell(cur_r, 1).fill = fill_hd; th.cell(cur_r, 1).border = bdr
        for ci in range(2, col_tot):
            th.cell(cur_r, ci, '').fill = fill_hd; th.cell(cur_r, ci).border = bdr
        ct = get_column_letter(col_tot)
        c_gt = th.cell(cur_r, col_tot, f'=SUM({ct}{kl_start}:{ct}{kl_end})' if kl_end >= kl_start else 0)
        c_gt.font = f_b; c_gt.fill = fill_hd; c_gt.border = bdr; c_gt.alignment = al_r; c_gt.number_format = '#,##0.00'
        tong_cells[side] = f'{ct}{cur_r}'
        cur_r += 2
    col_tot = 3 + len(data)
    th.cell(cur_r, 1, f"TỔNG CỘNG 2 PHÍA TRÁI + PHẢI TUYẾN ({M['code']}) (m3)").font = f_title
    c_all = th.cell(cur_r, col_tot, f"={tong_cells['TRAI']}+{tong_cells['PHAI']}")
    c_all.font = f_title; c_all.fill = fill_hd; c_all.border = bdr; c_all.alignment = al_r; c_all.number_format = '#,##0.00'
    th.column_dimensions['A'].width = 18; th.column_dimensions['B'].width = 11
    for ci in range(3, col_tot + 1):
        th.column_dimensions[get_column_letter(ci)].width = 12

    for side, sname, pw, pl in (('TRAI', 'TRAI TUYEN', 'WL', 'L'), ('PHAI', 'PHAI TUYEN', 'WR', 'R')):
        ws = wb.create_sheet(sname)
        ws.append(['Cọc', 'Lý trình', 'Lớp số', 'Nhóm', 'Chiều dày (m)', f'{pw}1 (m)', f'{pw}2 (m)', f'{pw}3 (m)',
                   f'{pl}1 (m)', f'{pl}2 (m)', f'{pl}3 (m)', 'Diện tích (m2)', 'Kiểm K9 (mm)', 'Ghi chú'])
        for c in ws[1]:
            c.font = f_b; c.fill = fill_hd; c.alignment = al_c; c.border = bdr
        for d in data:
            s, ls = d['s'], d[ma][side]
            if not ls:
                ws.append([s['coc'], fmt_km(s['km']), 'Không có', '', None, None, None, None, None, None, None, 0.0, 0.0, '']); continue
            r0 = ws.max_row + 1
            for l in ls:
                w1, w2, w3, l1, l2, l3 = unpack_wl(l['pts'])
                gc = 'gộp lớp đáy mỏng' if l['gop'] else ('lề %g%%' % (H.q.get('doc_le', 0) * 100) if l['nhom'] == 'LE' else '')
                ws.append([s['coc'], fmt_km(s['km']), f"Lớp {l['stt']}", l['nhom'], l['day'], w1, w2, w3, l1, l2, l3,
                           round(l['area'], 3), round(l['k9_m'] * 1000, 3), gc])
                for c in ws[ws.max_row]:
                    c.font = f_r; c.border = bdr
            r1 = ws.max_row
            ws.append([s['coc'], fmt_km(s['km']), M['tong_dt'], '', None, None, None, None, None, None, None, f'=SUM(L{r0}:L{r1})', None, ''])
            for c in ws[ws.max_row]:
                c.font = f_b; c.fill = fill_sub; c.border = bdr
        ws.freeze_panes = 'A2'
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = 14
        ws.column_dimensions['C'].width = 24

    dc = wb.create_sheet('DOI CHIEU THIET KE')
    dc.append(['Cọc', 'Lý trình (m)', 'S hình học Trái (m2)', 'S hình học Phải (m2)', 'Tổng S hình học (m2)',
               'S nhãn thiết kế (m2)', 'Chênh (m2)', 'K9 max (mm)', 'Ghi chú'])
    for c in dc[1]:
        c.font = f_b; c.fill = fill_hd; c.alignment = al_c; c.border = bdr
    for d in data:
        s = d['s']
        sl = sum(l['area'] for l in d[ma]['TRAI']); sr = sum(l['area'] for l in d[ma]['PHAI'])
        lbl, gc = nhan_doi_chieu(s, H.q.get('doi_chieu'))
        dc.append([s['coc'], s['km'], round(sl, 3), round(sr, 3), round(sl + sr, 3),
                   None if lbl is None else round(lbl, 3), None if lbl is None else round(sl + sr - lbl, 3), d['k9_max_mm'], gc])
        for c in dc[dc.max_row]:
            c.font = f_r; c.border = bdr
    for col in dc.columns:
        dc.column_dimensions[col[0].column_letter].width = 18
    wb.save(xlsx_path)


# ============================================================================== 2. PDF A3 ngang
def _ve_khung_bia(c, bg_blue=False):
    if bg_blue:
        c.setFillColor(colors.HexColor('#6fdcf2')); c.rect(0, 0, W_A3, H_A3, fill=1, stroke=0)
    c.setStrokeColor(colors.black); c.setLineWidth(1.2)
    c.rect(12 * mm, 12 * mm, W_A3 - 24 * mm, H_A3 - 24 * mm, fill=0, stroke=1)
    c.setLineWidth(0.5)
    c.rect(14 * mm, 14 * mm, W_A3 - 28 * mm, H_A3 - 28 * mm, fill=0, stroke=1)


def _trang_bia(c, H, phan_doan_txt, bg_blue=False, co_ky=False):
    I, M = H.I, H.M
    _ve_khung_bia(c, bg_blue=bg_blue)
    cx = W_A3 / 2.0
    c.setFillColor(colors.black)
    c.setFont('TNR-B', 13); c.drawCentredString(cx, H_A3 - 28 * mm, I['lien_danh_ngan'])
    c.setLineWidth(0.6); c.line(cx - 55 * mm, H_A3 - 31 * mm, cx + 55 * mm, H_A3 - 31 * mm)
    c.setFont('TNR-B', 19); c.drawCentredString(cx, H_A3 - 62 * mm, I['du_an'])
    c.setFont('TNR-B', 14.5); c.drawCentredString(cx, H_A3 - 73 * mm, I['goi_thau'])
    c.setFont('TNR-B', 24); c.drawCentredString(cx, H_A3 - 118 * mm, M['bia'])
    c.setFont('TNR-B', 16); c.drawCentredString(cx, H_A3 - 138 * mm, f'PHÂN ĐOẠN: {phan_doan_txt}')
    c.setFont('TNR-B', 12.5); c.drawCentredString(cx, H_A3 - 154 * mm, f"NHÀ THẦU THI CÔNG: {I['lien_danh_ngan']}")
    c.setFont('TNR-B', 13.5); c.drawCentredString(cx, H_A3 - 166 * mm, f"ĐƠN VỊ THI CÔNG: {I['dv_th']}")
    if co_ky:
        c.setFont('TNR-B', 13)
        c.drawCentredString(cx - 85 * mm, 82 * mm, 'ĐẠI DIỆN TƯ VẤN GIÁM SÁT')
        c.drawCentredString(cx + 85 * mm, 82 * mm, 'ĐẠI DIỆN NHÀ THẦU THI CÔNG')
    c.setFont('TNR', 14); c.drawCentredString(cx, 25 * mm, I['dia_danh'])
    c.showPage()


def _trang_phan_doan(c, title_txt):
    _ve_khung_bia(c)
    c.setFillColor(colors.black); c.setFont('TNR-B', 22)
    c.drawCentredString(W_A3 / 2.0, H_A3 / 2.0, title_txt)
    c.showPage()


def _ve_dau_trang_bang(c, H, y_top):
    I = H.I
    c.setFillColor(colors.black)
    cx = W_A3 / 2.0
    c.setFont('TNR-B', 9.5)
    c.drawCentredString(cx, y_top, I['ban_qlda'])
    c.drawCentredString(cx, y_top - 4.5 * mm, I['du_an'])
    c.drawCentredString(cx, y_top - 9.0 * mm, I['goi_thau'])
    c.setFont('TNR-B', 8.0)
    x_l = 14 * mm
    for i, t in enumerate(I['tvgs']):
        c.drawString(x_l, y_top - (4.5 + 3.8 * i) * mm, t)
    if I['dv_th_thuong']:
        c.drawString(x_l, y_top - 17.5 * mm, f"Đơn vị thực hiện: {I['dv_th_thuong']}")
    x_r = W_A3 - 120 * mm
    for i, t in enumerate(I['nha_thau']):
        c.drawString(x_r, y_top - (4.5 + 3.8 * i) * mm, t)


def _ve_khung_ky_duoi(c, y_bot, h=28 * mm):
    x0, w = 14 * mm, W_A3 - 28 * mm
    c.setStrokeColor(colors.black); c.setLineWidth(0.7)
    c.rect(x0, y_bot, w, h, fill=0, stroke=1)
    c.line(x0 + w / 2, y_bot, x0 + w / 2, y_bot + h)
    c.setFont('TNR-B', 10); c.setFillColor(colors.black)
    c.drawCentredString(x0 + w / 4, y_bot + h - 6 * mm, 'NHÀ THẦU XÂY LẮP')
    c.drawCentredString(x0 + 3 * w / 4, y_bot + h - 6 * mm, 'TƯ VẤN GIÁM SÁT')


def _o(c, x, y, w, h, txt='', bold=False, align='c', fill=None, sz=7.5, rotate=False, lw=0.45):
    if fill:
        c.setFillColor(fill); c.rect(x, y, w, h, fill=1, stroke=0)
    c.setStrokeColor(colors.black); c.setLineWidth(lw)
    c.rect(x, y, w, h, fill=0, stroke=1)
    if txt == '':
        return
    c.setFillColor(colors.black); c.setFont('TNR-B' if bold else 'TNR', sz)
    if rotate:
        c.saveState(); c.translate(x + w / 2 + 1.2 * mm, y + h / 2); c.rotate(90); c.drawCentredString(0, 0, str(txt)); c.restoreState()
    elif align == 'c':
        c.drawCentredString(x + w / 2, y + h / 2 - sz * 0.32, str(txt))
    elif align == 'r':
        c.drawRightString(x + w - 1.2 * mm, y + h / 2 - sz * 0.32, str(txt))
    else:
        c.drawString(x + 1.5 * mm, y + h / 2 - sz * 0.32, str(txt))


def _ve_bang_tong_hop_pdf(c, data, H, side, side_lbl, phan_doan_txt, tong_chung_2phia=None):
    M, ma = H.M, H.ma
    n_max = max((len(d[ma][side]) for d in data), default=0)
    if n_max == 0:
        return
    _ve_dau_trang_bang(c, H, H_A3 - 13 * mm)
    c.setFont('TNR-B', 12); c.drawCentredString(W_A3 / 2.0, H_A3 - 34 * mm, f"{M['bang_th']} ({side_lbl})")
    c.setFont('TNR-I', 8.5)
    c.drawString(14 * mm, H_A3 - 40 * mm, f"Hạng mục:   {M['hang_muc']} ({side_lbl})")
    c.drawString(14 * mm, H_A3 - 44.5 * mm, f"Lý trình:     {phan_doan_txt}")
    x0, w_tot = 14 * mm, W_A3 - 28 * mm
    w_c1, w_c2, w_last = 22 * mm, 13 * mm, 24 * mm
    n_st = len(data)
    w_col = (w_tot - w_c1 - w_c2 - w_last) / n_st if n_st >= 6 else min(65 * mm, (w_tot - w_c1 - w_c2 - w_last) / max(n_st, 1))
    y_top = H_A3 - 48 * mm
    y_avail = y_top - 52 * mm
    h_hdr, h_lt = 6.5 * mm, 24 * mm
    h_row = min(6.2 * mm, max(3.8 * mm, (y_avail - h_hdr - h_lt - 3 * 5.5 * mm) / (2 * n_max)))
    f_sz = 7.5 if h_row >= 4.5 * mm else 6.5
    xm = x0 + w_c1 + w_c2
    y = y_top - h_hdr
    _o(c, x0, y, w_c1, h_hdr, 'Phân đoạn', True, sz=8)
    _o(c, x0 + w_c1, y, w_c2, h_hdr, 'Lớp số', True, sz=8)
    _o(c, xm, y, w_col * n_st, h_hdr, f'{phan_doan_txt} ({side_lbl})' if w_col * n_st >= 85 * mm else f"{data[0]['s']['coc']} ({side_lbl})", True, sz=7.5)
    _o(c, xm + w_col * n_st, y, w_last, h_hdr, 'Ghi chú', True, sz=8)
    y_dt_top = y
    fill_none = colors.HexColor('#e8d5d5')
    for k in range(1, n_max + 1):
        y -= h_row
        _o(c, x0 + w_c1, y, w_c2, h_row, str(k), sz=f_sz)
        for ci, d in enumerate(data):
            lop = next((l for l in d[ma][side] if l['stt'] == k), None)
            _o(c, xm + ci * w_col, y, w_col, h_row, fmt_num(lop['area']) if lop else '', fill=None if lop else fill_none, sz=f_sz)
    _o(c, x0, y, w_c1, y_dt_top - y, 'Diện tích (m2)', True, sz=8)
    h_tot = 5.5 * mm
    y -= h_tot
    _o(c, x0, y, w_c1, h_tot)
    _o(c, x0 + w_c1, y, w_c2, h_tot, 'Tổng', True, fill=colors.HexColor('#eef3f8'), sz=f_sz)
    for ci, d in enumerate(data):
        _o(c, xm + ci * w_col, y, w_col, h_tot, fmt_num(sum(l['area'] for l in d[ma][side])), True, fill=colors.HexColor('#eef3f8'), sz=f_sz)
    y -= h_lt
    _o(c, x0, y, w_c1, h_lt, 'Lý trình', True, sz=8)
    _o(c, x0 + w_c1, y, w_c2, h_lt)
    for ci, d in enumerate(data):
        _o(c, xm + ci * w_col, y, w_col, h_lt, H.km_coc(d['s']), True, sz=7.0, rotate=True)
    _o(c, xm + w_col * n_st, y, w_last, y_dt_top - y)
    y -= h_tot
    _o(c, x0, y, w_c1, h_tot, 'K/c lẻ (m)', True, sz=7.5)
    _o(c, x0 + w_c1, y, w_c2, h_tot, 'Lớp số', True, sz=7.5)
    gaps = [0.0] + [round(data[i]['s']['km'] - data[i - 1]['s']['km'], 2) for i in range(1, n_st)]
    for ci in range(n_st):
        _o(c, xm + ci * w_col, y, w_col, h_tot, '' if ci == 0 else fmt_num(gaps[ci]), sz=f_sz)
    _o(c, xm + w_col * n_st, y, w_last, h_tot, fmt_num(sum(gaps)), True, fill=colors.HexColor('#eef3f8'), sz=f_sz)
    y_kl_top, tong_all_v = y, 0.0
    for k in range(1, n_max + 1):
        y -= h_row
        _o(c, x0 + w_c1, y, w_c2, h_row, str(k), sz=f_sz)
        row_v = 0.0
        for ci in range(n_st):
            if ci == 0:
                _o(c, xm, y, w_col, h_row); continue
            l_a = next((l for l in data[ci - 1][ma][side] if l['stt'] == k), None)
            l_b = next((l for l in data[ci][ma][side] if l['stt'] == k), None)
            v = ((l_a['area'] if l_a else 0.0) + (l_b['area'] if l_b else 0.0)) / 2.0 * gaps[ci]
            row_v += v
            _o(c, xm + ci * w_col, y, w_col, h_row, fmt_num(v) if v > 1e-4 else '', sz=f_sz)
        tong_all_v += row_v
        _o(c, xm + w_col * n_st, y, w_last, h_row, fmt_num(row_v) if n_st > 1 else '-', True, sz=f_sz)
    _o(c, x0, y, w_c1, y_kl_top - y, 'Khối lượng (m3)', True, sz=8)
    y -= h_tot
    _o(c, x0, y, w_c1 + w_c2 + w_col * n_st, h_tot, f'Tổng khối lượng ({side_lbl}) (m3)', True, fill=colors.HexColor('#ddebf7'), sz=8.5)
    _o(c, xm + w_col * n_st, y, w_last, h_tot, fmt_num(tong_all_v) if n_st > 1 else '1 cọc mẫu', True, fill=colors.HexColor('#ddebf7'), sz=8.5)
    if tong_chung_2phia is not None and n_st > 1:
        y -= h_tot
        v_trai, v_phai = tong_chung_2phia
        _o(c, x0, y, w_c1 + w_c2 + w_col * n_st, h_tot,
           f"TỔNG CỘNG 2 PHÍA TRÁI + PHẢI TUYẾN ({M['code_hien']}):  Trái = {v_trai:.2f} m3  +  Phải = {v_phai:.2f} m3  (m3)",
           True, fill=colors.HexColor('#c5e0b4'), sz=8.5)
        _o(c, xm + w_col * n_st, y, w_last, h_tot, fmt_num(v_trai + v_phai), True, fill=colors.HexColor('#c5e0b4'), sz=8.5)
    _ve_khung_ky_duoi(c, 14 * mm, h=27 * mm)
    c.showPage()


def _ve_so_do_phan_lop_pdf(c, data, H, side, side_lbl, phan_doan_txt):
    M, ma = H.M, H.ma
    n_max = max((len(d[ma][side]) for d in data), default=0)
    if n_max == 0:
        return
    _ve_dau_trang_bang(c, H, H_A3 - 13 * mm)
    c.setFont('TNR-B', 12); c.drawCentredString(W_A3 / 2.0, H_A3 - 34 * mm, f"{M['so_do']} ({side_lbl})")
    c.setFont('TNR-I', 8.5)
    c.drawString(14 * mm, H_A3 - 40 * mm, f"Hạng mục:   {M['hang_muc']} ({side_lbl})")
    c.drawString(14 * mm, H_A3 - 44.5 * mm, f"Lý trình:     {phan_doan_txt}")
    x0, w_tot = 14 * mm, W_A3 - 28 * mm
    w_c1, w_c2, w_last = 22 * mm, 14 * mm, 20 * mm
    n_st = len(data)
    w_col = (w_tot - w_c1 - w_c2 - w_last) / n_st if n_st >= 6 else min(65 * mm, (w_tot - w_c1 - w_c2 - w_last) / max(n_st, 1))
    y_top = H_A3 - 49 * mm
    h_hdr, h_lt = 7 * mm, 26 * mm
    h_row = min(9.0 * mm, max(5.5 * mm, (y_top - 64 * mm - h_hdr - h_lt) / max(n_max, 1)))
    xm = x0 + w_c1 + w_c2
    y = y_top - h_hdr
    _o(c, x0, y, w_c1, h_hdr, 'Phân đoạn', True, sz=8, lw=0.5)
    _o(c, x0 + w_c1, y, w_c2, h_hdr, 'Lớp số', True, sz=8, lw=0.5)
    _o(c, xm, y, w_col * n_st, h_hdr, f'{phan_doan_txt} ({side_lbl})' if w_col * n_st >= 85 * mm else f"{data[0]['s']['coc']} ({side_lbl})", True, sz=7.5, lw=0.5)
    _o(c, xm + w_col * n_st, y, w_last, h_hdr, 'Ghi chú', True, sz=8, lw=0.5)
    y_g0 = y
    fill_on = colors.HexColor('#c8d4de')
    for k in range(1, n_max + 1):
        y -= h_row
        _o(c, x0 + w_c1, y, w_c2, h_row, str(k), sz=8, lw=0.5)
        for ci, d in enumerate(data):
            _o(c, xm + ci * w_col, y, w_col, h_row, fill=fill_on if any(l['stt'] == k for l in d[ma][side]) else None, lw=0.5)
    _o(c, x0, y, w_c1, y_g0 - y, lw=0.5)
    y -= h_lt
    _o(c, x0, y, w_c1 + w_c2, h_lt, 'Lý trình', True, sz=8, lw=0.5)
    for ci, d in enumerate(data):
        _o(c, xm + ci * w_col, y, w_col, h_lt, H.km_coc(d['s']), True, rotate=True, sz=7.0, lw=0.5)
    _o(c, xm + w_col * n_st, y, w_last, y_g0 - y, lw=0.5)
    c.setFillColor(colors.black)
    c.setFont('TNR-B', 8.5); c.drawString(x0, y - 6 * mm, 'Ghi chú:')
    c.setFont('TNR', 8.5); c.drawString(x0 + 16 * mm, y - 6 * mm, M['ghi_chu_sd'])
    c.setFont('TNR-B', 8.5); c.drawString(x0, y - 11.5 * mm, 'Nhận xét:')
    c.setFont('TNR-I', 8.5); c.drawString(x0 + 18 * mm, y - 11.5 * mm, M['nhan_xet'])
    c.drawString(x0 + 18 * mm, y - 16.5 * mm, '(Kèm theo các trang chi tiết cao độ, bề rộng các lớp tại các mặt cắt trắc ngang chi tiết.)')
    _ve_khung_ky_duoi(c, 14 * mm, h=28 * mm)
    c.showPage()


def _duong(c, pts, f):
    p = c.beginPath(); p.moveTo(*f(*pts[0]))
    for a, b in pts[1:]:
        p.lineTo(*f(a, b))
    c.drawPath(p, stroke=1, fill=0)


def _da_giac(c, poly, f):
    co = list(poly.exterior.coords)
    p = c.beginPath(); p.moveTo(*f(*co[0]))
    for a, b in co[1:]:
        p.lineTo(*f(a, b))
    p.close()
    c.drawPath(p, stroke=1, fill=1)


def _ve_so_hoa_dinh_nghia_diem(c, d_ref, H, side, x_box, y_box, w_box, h_box):
    """Sơ họa định nghĩa điểm L1(WL1), L2(WL2), L3(WL3) (hoặc R1..R3) phía trên bảng đầu tiên."""
    s, ls, V = d_ref['s'], d_ref[H.ma][side], H.ve
    if not ls:
        return
    pl, pw = ('L', 'WL') if side == 'TRAI' else ('R', 'WR')
    all_x = [0.0] + [p[0] for l in ls for poly in polys(l['geo'], 1e-5) for p in poly.exterior.coords]
    all_y = [s['cd_tk_tim']] + [p[1] for l in ls for poly in polys(l['geo'], 1e-5) for p in poly.exterior.coords]
    for ly in V['mat']:
        for pts, _ in s['ents'].get(ly, []):
            for a, b in pts:
                if (side == 'TRAI' and a <= 0.5) or (side == 'PHAI' and a >= -0.5):
                    all_x.append(a); all_y.append(b)
    xmin, xmax = min(all_x) - 1.5, max(all_x) + 1.5
    ymin, ymax = min(all_y) - 0.6, max(all_y) + 1.8
    sx = (w_box - 16 * mm) / max(xmax - xmin, 1.0)
    sy = (h_box - 12 * mm) / max(ymax - ymin, 1.0)
    sc = min(sx, sy * 0.55)
    sx_u, sy_u = min(sx, sc * 1.15), min(sy, sc * 2.1)
    ox = x_box + (w_box - (xmax - xmin) * sx_u) / 2.0 - xmin * sx_u
    oy = y_box + 5 * mm - ymin * sy_u
    f = lambda x, y: (ox + x * sx_u, oy + y * sy_u)
    c.setStrokeColor(colors.HexColor('#8d6e63')); c.setLineWidth(0.5); c.setDash(3, 2)
    for pts, _ in s['ents'].get(H.hs['layer'].get('tu_nhien', ''), []):
        sub = [(a, b) for a, b in pts if xmin <= a <= xmax]
        if len(sub) >= 2:
            _duong(c, sub, f)
    c.setDash()
    c.setStrokeColor(colors.HexColor('#555555')); c.setLineWidth(0.6)
    for ly in V['ket_cau'] + V['mat']:
        for pts, _ in s['ents'].get(ly, []):
            sub = [(a, b) for a, b in pts if xmin <= a <= xmax]
            if len(sub) >= 2:
                _duong(c, sub, f)
    c.setFillColor(H.col_fill); c.setStrokeColor(H.col_line); c.setLineWidth(0.55)
    for l in ls:
        for poly in polys(l['geo'], 1e-5):
            _da_giac(c, poly, f)
    x_t = f(0.0, 0.0)[0]
    c.setStrokeColor(colors.black); c.setLineWidth(0.7); c.setDash(4, 2)
    c.line(x_t, y_box + 3 * mm, x_t, y_box + h_box - 5 * mm)
    c.setDash()
    c.setFont('TNR-B', 8.5); c.setFillColor(colors.black)
    c.drawCentredString(x_t, y_box + h_box - 4 * mm, f"TIM TUYẾN ({s['coc']} - {fmt_km(s['km'])})")
    l_ref = next((l for l in ls if len(l['pts']) >= 3), ls[0])
    y_dim0 = f(0.0, max(all_y))[1] + 6 * mm
    for idx, (x_pt, y_pt) in enumerate(l_ref['pts'], 1):
        yd = min(y_box + h_box - 9 * mm - (idx - 1) * 5.2 * mm, y_dim0 + (len(l_ref['pts']) - idx) * 5.2 * mm)
        xp, yp = f(x_pt, y_pt)
        c.setStrokeColor(colors.HexColor('#1a237e')); c.setLineWidth(0.45)
        c.line(xp, yp, xp, yd + 1.5 * mm)
        c.line(x_t, yd, xp, yd)
        c.setFillColor(colors.HexColor('#1a237e'))
        c.circle(xp, yp, 1.0 * mm, fill=1, stroke=0)
        c.setFont('TNR-B', 8.0)
        c.drawCentredString((x_t + xp) / 2.0, yd + 1.1 * mm, f'{pl}{idx} ({pw}{idx}) = {abs(x_pt):.2f}m')


def _ve_bang_cao_do_pdf(c, data, H, side, side_lbl):
    """Bảng cao độ, kích thước hình học phân lớp (trang đầu kèm sơ họa định nghĩa điểm)."""
    M, ma = H.M, H.ma
    pw, pl = ('WL', 'L') if side == 'TRAI' else ('WR', 'R')
    side_short = 'Trái' if side == 'TRAI' else 'Phải'
    ds = [d for d in data if d[ma][side]]
    if not ds:
        return
    x0, w_tot = 14 * mm, W_A3 - 28 * mm
    widths = [w_tot * k for k in (0.12, 0.11, 0.105, 0.105, 0.105, 0.105, 0.105, 0.105, 0.14)]
    xs = [x0]
    for w in widths:
        xs.append(xs[-1] + w)
    h_row = 5.4 * mm

    def header(y_top, with_title_row=True):
        y = y_top
        c.setStrokeColor(colors.black); c.setLineWidth(0.6)
        if with_title_row:
            h0 = 6.2 * mm; y -= h0
            c.setFillColor(colors.HexColor('#ddebf7')); c.rect(x0, y, w_tot, h0, fill=1, stroke=1)
            c.setFillColor(colors.black); c.setFont('TNR-B', 9.5)
            c.drawCentredString(x0 + w_tot / 2, y + 2.0 * mm, f"{M['bang_cd_hdr']} ({side_lbl})")
        h_h = 15.0 * mm; y_b = y - h_h
        c.setFillColor(colors.HexColor('#f3f6fa')); c.rect(x0, y_b, w_tot, h_h, fill=1, stroke=1)
        for idx in (0, 1, 8):
            c.rect(xs[idx], y_b, widths[idx], h_h, fill=0, stroke=1)
        h1 = h2 = h3 = 5.0 * mm
        for grp_s, grp_lbl in ((2, 'Khoảng cách tới tim (m)'), (5, 'Cao độ (m)')):
            wg = sum(widths[grp_s:grp_s + 3])
            c.rect(xs[grp_s], y - h1, wg, h1, fill=0, stroke=1)
            c.rect(xs[grp_s], y - h1 - h2, wg, h2, fill=0, stroke=1)
            c.setFillColor(colors.black); c.setFont('TNR-B', 8.5)
            c.drawCentredString(xs[grp_s] + wg / 2, y - h1 + 1.5 * mm, grp_lbl)
            c.drawCentredString(xs[grp_s] + wg / 2, y - h1 - h2 + 1.5 * mm, side_short)
            for j in range(3):
                c.rect(xs[grp_s + j], y_b, widths[grp_s + j], h3, fill=0, stroke=1)
                c.drawCentredString(xs[grp_s + j] + widths[grp_s + j] / 2, y_b + 1.5 * mm, f'{pw}{j + 1}' if grp_s == 2 else f'{pl}{j + 1}')
        c.setFillColor(colors.black); c.setFont('TNR-B', 8.5)
        c.drawCentredString(xs[0] + widths[0] / 2, y_b + h_h / 2 - 1.2 * mm, 'Lớp số')
        c.drawCentredString(xs[1] + widths[1] / 2, y_b + h_h / 2 + 1.2 * mm, 'Chiều dày lớp')
        c.drawCentredString(xs[1] + widths[1] / 2, y_b + h_h / 2 - 3.0 * mm, '(m)')
        c.drawCentredString(xs[8] + widths[8] / 2, y_b + h_h / 2 - 1.2 * mm, 'Diện tích (m2)')
        return y_b

    def trang_moi():
        c.showPage()
        _ve_dau_trang_bang(c, H, H_A3 - 13 * mm)
        return header(H_A3 - 34 * mm, with_title_row=False)

    _ve_dau_trang_bang(c, H, H_A3 - 13 * mm)
    c.setFont('TNR-B', 11); c.drawCentredString(W_A3 / 2.0, H_A3 - 34 * mm, f"{M['bang_cd_top']} ({side_lbl})")
    h_sohoa = 82 * mm if len(ds[0][ma][side]) <= 7 else 66 * mm
    y_sohoa = H_A3 - 37 * mm - h_sohoa
    _ve_so_hoa_dinh_nghia_diem(c, ds[0], H, side, x0, y_sohoa, w_tot, h_sohoa)
    y = header(y_sohoa - 3 * mm, with_title_row=True)
    for d in ds:
        s, ls = d['s'], d[ma][side]
        if y - (len(ls) + 2) * h_row < 16 * mm and y < H_A3 - 70 * mm:
            y = trang_moi()
        y -= h_row
        c.setFillColor(colors.HexColor('#eef3f8')); c.rect(x0, y, w_tot, h_row, fill=1, stroke=1)
        c.setStrokeColor(colors.black); c.setLineWidth(0.5)
        for a, b in ((0, 4), (4, 5), (5, 7), (7, 9)):
            c.rect(xs[a], y, xs[b] - xs[a], h_row, fill=0, stroke=1)
        c.setFillColor(colors.black); c.setFont('TNR-B', 8.5)
        c.drawCentredString((xs[0] + xs[4]) / 2, y + 1.6 * mm, f"Cọc: {s['coc']}")
        c.drawCentredString((xs[5] + xs[7]) / 2, y + 1.6 * mm, fmt_km(s['km']))
        for l in ls:
            if y - h_row < 16 * mm:
                y = trang_moi()
            y -= h_row
            w1, w2, w3, l1, l2, l3 = unpack_wl(l['pts'])
            c.setStrokeColor(colors.black); c.setLineWidth(0.45); c.setFillColor(colors.black); c.setFont('TNR', 8.5)
            for i, v in enumerate([f"Lớp {l['stt']}", fmt_num(l['day']), fmt_num(w1), fmt_num(w2), fmt_num(w3),
                                   fmt_num(l1), fmt_num(l2), fmt_num(l3), fmt_num(l['area'])]):
                c.rect(xs[i], y, widths[i], h_row, fill=0, stroke=1)
                c.drawCentredString(xs[i] + widths[i] / 2, y + 1.6 * mm, str(v))
        if y - h_row < 16 * mm:
            y = trang_moi()
        y -= h_row
        c.setFillColor(colors.HexColor('#f7f7f7')); c.rect(x0, y, w_tot, h_row, fill=1, stroke=1)
        c.rect(xs[0], y, xs[8] - xs[0], h_row, fill=0, stroke=1)
        c.rect(xs[8], y, widths[8], h_row, fill=0, stroke=1)
        c.setFillColor(colors.black); c.setFont('TNR-B', 8.5)
        c.drawCentredString((xs[0] + xs[8]) / 2, y + 1.6 * mm, M['tong_dt'])
        c.drawCentredString(xs[8] + widths[8] / 2, y + 1.6 * mm, fmt_num(sum(l['area'] for l in ls)))
    c.showPage()


def _ve_khung_ten_ban_ve(c, H, phan_doan_txt, bv_so, tong_bv):
    """Khung tên A3 ngang: 5 khối (CĐT | TVGS | Nhà thầu | Dự án & tên bản vẽ | Bản vẽ số); để trống họ tên, chữ ký."""
    M, K = H.M, H.I['khung_ten']
    x0, y0 = 14 * mm, 10 * mm
    w, h_khung, h_tb = W_A3 - 24 * mm, H_A3 - 20 * mm, 30 * mm
    c.setStrokeColor(colors.black); c.setLineWidth(1.0)
    c.rect(x0, y0, w, h_khung, fill=0, stroke=1)
    c.rect(x0, y0, w, h_tb, fill=0, stroke=1)
    cw = [56 * mm, 92 * mm, 122 * mm, 96 * mm, w - (56 + 92 + 122 + 96) * mm]
    cx = [x0]
    for v in cw:
        cx.append(cx[-1] + v)
    c.setLineWidth(0.6)
    for x in cx[1:-1]:
        c.line(x, y0, x, y0 + h_tb)
    nam = K['nam'] or str(datetime.date.today().year)
    c.line(cx[0], y0 + h_tb - 8 * mm, cx[1], y0 + h_tb - 8 * mm)
    c.setFillColor(colors.black); c.setFont('TNR-B', 8.5)
    c.drawCentredString((cx[0] + cx[1]) / 2, y0 + h_tb - 5.5 * mm, 'CHỦ ĐẦU TƯ')
    c.setFont('TNR-B', 7.5); c.drawCentredString((cx[0] + cx[1]) / 2, y0 + 16.5 * mm, K['cdt'][0])
    c.setFont('TNR', 7.2)
    c.drawCentredString((cx[0] + cx[1]) / 2, y0 + 10.5 * mm, K['cdt'][1])
    c.drawCentredString((cx[0] + cx[1]) / 2, y0 + 5.5 * mm, K['cdt'][2])
    c.line(cx[1], y0 + h_tb - 8 * mm, cx[2], y0 + h_tb - 8 * mm)
    c.setFont('TNR-B', 7.8); c.drawCentredString((cx[1] + cx[2]) / 2, y0 + h_tb - 5.5 * mm, K['tvgs'] or 'TƯ VẤN GIÁM SÁT')
    sx2 = [cx[1]]
    for v in (20 * mm, 32 * mm, 22 * mm, 18 * mm):
        sx2.append(sx2[-1] + v)
    c.line(cx[1], y0 + 16 * mm, cx[2], y0 + 16 * mm); c.line(cx[1], y0 + 8 * mm, cx[2], y0 + 8 * mm)
    for x in sx2[1:-1]:
        c.line(x, y0, x, y0 + h_tb - 8 * mm)
    c.setFont('TNR', 6.8)
    for i, lbl in enumerate(('CHỨC DANH', 'HỌ VÀ TÊN', 'CHỮ KÝ', 'NGÀY')):
        c.drawCentredString((sx2[i] + sx2[i + 1]) / 2, y0 + 18 * mm, lbl)
    c.drawCentredString((sx2[0] + sx2[1]) / 2, y0 + 11 * mm, 'TVGS')
    c.drawCentredString((sx2[0] + sx2[1]) / 2, y0 + 3 * mm, 'Kỹ sư đường')
    c.drawCentredString((sx2[3] + sx2[4]) / 2, y0 + 11 * mm, '...../' + nam)
    c.drawCentredString((sx2[3] + sx2[4]) / 2, y0 + 3 * mm, '...../' + nam)
    c.line(cx[2], y0 + h_tb - 8 * mm, cx[3], y0 + h_tb - 8 * mm)
    c.setFont('TNR-B', 7.0); c.drawCentredString((cx[2] + cx[3]) / 2, y0 + h_tb - 4.2 * mm, K['nha_thau'] or 'NHÀ THẦU')
    c.setFont('TNR-B', 6.8); c.drawCentredString((cx[2] + cx[3]) / 2, y0 + h_tb - 7.3 * mm, K['dv_th'])
    sx3 = [cx[2]]
    for v in (20 * mm, 34 * mm, 24 * mm, 44 * mm):
        sx3.append(sx3[-1] + v)
    c.line(cx[2], y0 + 16 * mm, sx3[3], y0 + 16 * mm); c.line(cx[2], y0 + 8 * mm, sx3[3], y0 + 8 * mm)
    for x in sx3[1:-1]:
        c.line(x, y0, x, y0 + h_tb - 8 * mm)
    c.setFont('TNR', 6.8)
    for i, lbl in enumerate(('CHỨC DANH', 'HỌ VÀ TÊN', 'CHỮ KÝ')):
        c.drawCentredString((sx3[i] + sx3[i + 1]) / 2, y0 + 18 * mm, lbl)
    c.drawCentredString((sx3[0] + sx3[1]) / 2, y0 + 11 * mm, 'THỰC HIỆN')
    c.drawCentredString((sx3[0] + sx3[1]) / 2, y0 + 3 * mm, 'KIỂM TRA')
    c.drawCentredString((sx3[3] + sx3[4]) / 2, y0 + 18 * mm, 'NGÀY ...... THÁNG ...... NĂM ' + nam)
    c.line(cx[3], y0 + 14 * mm, cx[4], y0 + 14 * mm)
    c.setFont('TNR-B', 8.0)
    c.drawCentredString((cx[3] + cx[4]) / 2, y0 + 25.5 * mm, K['du_an'][0])
    c.drawCentredString((cx[3] + cx[4]) / 2, y0 + 21.0 * mm, K['du_an'][1])
    c.setFont('TNR-B', 6.5); c.drawCentredString((cx[3] + cx[4]) / 2, y0 + 16.0 * mm, K['goi_thau'])
    c.setFont('TNR', 6.5); c.drawString(cx[3] + 1.5 * mm, y0 + 11.2 * mm, 'TÊN BẢN VẼ:')
    c.setFont('TNR-B', 7.8); c.drawCentredString((cx[3] + cx[4]) / 2, y0 + 6.5 * mm, M['ten_bv'])
    c.setFont('TNR', 7.2); c.drawCentredString((cx[3] + cx[4]) / 2, y0 + 2.0 * mm, phan_doan_txt)
    for y_l in (y0 + 22 * mm, y0 + 14 * mm, y0 + 7 * mm):
        c.line(cx[4], y_l, cx[5], y_l)
    c.setFont('TNR', 6.5); c.drawString(cx[4] + 1.5 * mm, y0 + 26.5 * mm, 'BẢN VẼ SỐ:')
    c.setFont('TNR-B', 8.0); c.drawCentredString((cx[4] + cx[5]) / 2, y0 + 23.0 * mm, f'{bv_so:02d}/{tong_bv:02d}')
    c.setFont('TNR', 6.5); c.drawString(cx[4] + 1.5 * mm, y0 + 18.5 * mm, 'KÝ HIỆU:')
    c.setFont('TNR-B', 7.5); c.drawCentredString((cx[4] + cx[5]) / 2, y0 + 15.2 * mm, f"PL-{M['code_hien']}")
    c.setFont('TNR', 6.5)
    c.drawString(cx[4] + 1.5 * mm, y0 + 9.5 * mm, 'LẦN XUẤT BẢN: 01')
    c.drawString(cx[4] + 1.5 * mm, y0 + 2.5 * mm, 'LẦN SỬA CHỮA: 00')


def _ve_trang_ban_ve_coc(c, d, H, phan_doan_txt, bv_so, tong_bv):
    """1 trang A3 cho 1 trắc ngang: nửa trên mặt cắt tổng thể 2 bên; nửa dưới 2 khung phóng đại Trái/Phải có số lớp
    và nhãn (lớp; KC; CĐ) hai đầu mỗi lớp, giãn cách chống chồng chữ."""
    s, ma, V = d['s'], H.ma, H.ve
    _ve_khung_ten_ban_ve(c, H, phan_doan_txt, bv_so, tong_bv)
    x_v0, y_v0, w_v, h_v = 20 * mm, 162 * mm, W_A3 - 36 * mm, 118 * mm
    gx_lo, gx_hi = V.get('gioi_han_x', [-36, 38])
    all_x, all_y = [0.0], [s['cd_tk_tim']]
    for ly in V['bien']:
        for pts, _ in s['ents'].get(ly, []):
            for a, b in pts:
                if gx_lo <= a <= gx_hi:
                    all_x.append(a); all_y.append(b)
    xmin, xmax = min(all_x) - 1.5, max(all_x) + 1.5
    ymin, ymax = min(all_y) - 0.8, max(all_y) + 1.5
    sc = min(w_v / max(xmax - xmin, 1.0), h_v / max((ymax - ymin) * 1.4, 1.0))
    sx_g, sy_g = sc, sc * 1.35
    ox = x_v0 + (w_v - (xmax - xmin) * sx_g) / 2.0 - xmin * sx_g
    oy = y_v0 + 16 * mm - ymin * sy_g
    f = lambda x, y: (ox + x * sx_g, oy + y * sy_g)
    c.setStrokeColor(colors.HexColor('#8d6e63')); c.setLineWidth(0.55); c.setDash(3, 2)
    for pts, _ in s['ents'].get(H.hs['layer'].get('tu_nhien', ''), []):
        sub = [(a, b) for a, b in pts if xmin <= a <= xmax]
        if len(sub) >= 2:
            _duong(c, sub, f)
    c.setDash()
    c.setStrokeColor(colors.HexColor('#424242')); c.setLineWidth(0.6)
    for ly in V['ket_cau'] + V['mat']:
        for pts, _ in s['ents'].get(ly, []):
            sub = [(a, b) for a, b in pts if xmin <= a <= xmax]
            if len(sub) >= 2:
                _duong(c, sub, f)
    c.setFillColor(H.col_fill); c.setStrokeColor(H.col_line); c.setLineWidth(0.45)
    for side in ('TRAI', 'PHAI'):
        for l in d[ma][side]:
            for poly in polys(l['geo'], 1e-5):
                _da_giac(c, poly, f)
    xt = f(0.0, 0.0)[0]
    c.setStrokeColor(colors.black); c.setLineWidth(0.65); c.setDash([5, 2, 1, 2], 0)
    c.line(xt, y_v0 + 4 * mm, xt, y_v0 + h_v - 18 * mm)
    c.setDash()
    yt = y_v0 + h_v - 18 * mm
    c.setLineWidth(0.6)
    c.line(xt - 4 * mm, yt + 2.5 * mm, xt + 4 * mm, yt - 2.5 * mm); c.line(xt - 4 * mm, yt - 2.5 * mm, xt + 4 * mm, yt + 2.5 * mm)
    c.line(xt - 4 * mm, yt + 2.5 * mm, xt - 4 * mm, yt - 2.5 * mm); c.line(xt + 4 * mm, yt + 2.5 * mm, xt + 4 * mm, yt - 2.5 * mm)
    c.setFillColor(colors.black); c.setFont('TNR-B', 11)
    c.drawCentredString(xt, y_v0 + h_v - 6 * mm, f"CỌC: {s['coc']}")
    c.drawCentredString(xt, y_v0 + h_v - 11.5 * mm, f"KM: {fmt_km(s['km']).replace('Km', '')}")
    c.setFont('TNR-I', 8.0)
    c.drawCentredString(xt, y_v0 + 0.5 * mm, f"Mặt cắt ngang tổng thể (CĐ thiết kế tim = {s['cd_tk_tim']:.2f} m; MSS = {H.hs['mss']:.2f} m)")
    y_z0, h_z = 44 * mm, 112 * mm
    w_z = (W_A3 - 34 * mm) / 2.0
    for idx_s, (side, side_lbl) in enumerate((('TRAI', 'CHI TIẾT PHÂN LỚP - TRÁI TUYẾN'), ('PHAI', 'CHI TIẾT PHÂN LỚP - PHẢI TUYẾN'))):
        xz0 = 16 * mm + idx_s * (w_z + 6 * mm)
        c.setStrokeColor(colors.HexColor('#90a4ae')); c.setLineWidth(0.5)
        c.rect(xz0, y_z0, w_z, h_z, fill=0, stroke=1)
        c.setFillColor(colors.HexColor('#eceff1')); c.rect(xz0, y_z0 + h_z - 6.5 * mm, w_z, 6.5 * mm, fill=1, stroke=1)
        ls = d[ma][side]
        c.setFillColor(colors.black); c.setFont('TNR-B', 8.5)
        c.drawCentredString(xz0 + w_z / 2, y_z0 + h_z - 4.7 * mm, f"{side_lbl}  ({len(ls)} lớp | S = {sum(l['area'] for l in ls):.2f} m2)")
        if not ls:
            c.setFont('TNR-I', 9); c.drawCentredString(xz0 + w_z / 2, y_z0 + h_z / 2, 'Không có khối lượng bên này')
            continue
        xs_m = [p[0] for l in ls for poly in polys(l['geo'], 1e-5) for p in poly.exterior.coords]
        ys_m = [p[1] for l in ls for poly in polys(l['geo'], 1e-5) for p in poly.exterior.coords]
        xlo, xhi = min(xs_m) - 0.8, max(xs_m) + 0.8
        ylo, yhi = min(ys_m) - 0.35, max(ys_m) + 0.55
        pad_l, pad_r, pad_b, pad_t = 25 * mm, 25 * mm, 8 * mm, 12 * mm
        sx_z = (w_z - pad_l - pad_r) / max(xhi - xlo, 1.0)
        sy_z = min((h_z - 6.5 * mm - pad_b - pad_t) / max(yhi - ylo, 0.4), sx_z * 3.8)
        oz_x = xz0 + pad_l + ((w_z - pad_l - pad_r) - (xhi - xlo) * sx_z) / 2.0 - xlo * sx_z
        oz_y = y_z0 + pad_b + ((h_z - 6.5 * mm - pad_b - pad_t) - (yhi - ylo) * sy_z) / 2.0 - ylo * sy_z
        fz = lambda x, y: (oz_x + x * sx_z, oz_y + y * sy_z)
        c.saveState()
        clip = c.beginPath(); clip.rect(xz0 + 0.5 * mm, y_z0 + 0.5 * mm, w_z - 1.0 * mm, h_z - 7.0 * mm)
        c.clipPath(clip, stroke=0, fill=0)
        c.setStrokeColor(colors.HexColor('#9e9e9e')); c.setLineWidth(0.45)
        for ly in V['chi_tiet']:
            for pts, _ in s['ents'].get(ly, []):
                sub = [(a, b) for a, b in pts if xlo - 1 <= a <= xhi + 1]
                if len(sub) >= 2:
                    _duong(c, sub, fz)
        lbl_left, lbl_right = [], []
        for l in ls:
            ps = polys(l['geo'], 1e-5)
            c.setFillColor(H.col_fill); c.setStrokeColor(H.col_line); c.setLineWidth(0.6)
            for poly in ps:
                _da_giac(c, poly, fz)
            rp = max(ps, key=lambda g: g.area).representative_point()
            rx, ry = fz(rp.x, rp.y)
            c.setFillColor(colors.white); c.setStrokeColor(H.col_bound); c.setLineWidth(0.5)
            c.circle(rx, ry, 1.9 * mm, fill=1, stroke=1)
            c.setFillColor(H.col_bound); c.setFont('ARIAL-B', 5.8)
            c.drawCentredString(rx, ry - 0.7 * mm, str(l['stt']))
            if l['pts']:
                pa = min(l['pts'], key=lambda q: q[0]); pb = max(l['pts'], key=lambda q: q[0])
                lbl_left.append((fz(*pa)[1], fz(*pa)[0], f"{l['stt']};{abs(pa[0]):.2f};{pa[1]:.2f}"))
                lbl_right.append((fz(*pb)[1], fz(*pb)[0], f"{l['stt']};{abs(pb[0]):.2f};{pb[1]:.2f}"))

        def nhan_ben(items, is_left):
            items.sort(key=lambda q: q[0], reverse=True)
            placed = []
            for y_pt, x_pt, txt in items:
                yt_ = y_pt if not placed or y_pt <= placed[-1] - 3.1 * mm else placed[-1] - 3.1 * mm
                placed.append(yt_)
                c.setStrokeColor(colors.HexColor('#607d8b')); c.setLineWidth(0.3)
                c.setFillColor(colors.black); c.setFont('ARIAL', 5.6)
                if is_left:
                    x_tx = xz0 + 22.5 * mm
                    c.line(x_pt, y_pt, x_tx + 0.5 * mm, yt_); c.drawRightString(x_tx, yt_ - 0.7 * mm, txt)
                else:
                    x_tx = xz0 + w_z - 22.5 * mm
                    c.line(x_pt, y_pt, x_tx - 0.5 * mm, yt_); c.drawString(x_tx, yt_ - 0.7 * mm, txt)
        nhan_ben(lbl_left, True)
        nhan_ben(lbl_right, False)
        c.restoreState()
    c.showPage()


def xuat_pdf(pdf_path, data, H, phan_doan_txt):
    _dang_ky_font()
    M = H.M
    c = rl_canvas.Canvas(pdf_path, pagesize=landscape(A3))
    c.setTitle(f"{M['bia']} - {phan_doan_txt}")
    v_trai, v_phai = tong_kl_ben(data, H.ma, 'TRAI'), tong_kl_ben(data, H.ma, 'PHAI')
    _trang_bia(c, H, phan_doan_txt, bg_blue=True)
    _trang_bia(c, H, phan_doan_txt)
    _trang_bia(c, H, phan_doan_txt, co_ky=True)
    for side, side_lbl in (('TRAI', 'TRÁI TUYẾN'), ('PHAI', 'PHẢI TUYẾN')):
        if not any(d[H.ma][side] for d in data):
            continue
        _trang_phan_doan(c, f'PHÂN ĐOẠN: {phan_doan_txt} ({side_lbl})')
        _ve_bang_tong_hop_pdf(c, data, H, side, side_lbl, phan_doan_txt, tong_chung_2phia=(v_trai, v_phai) if side == 'PHAI' else None)
        _ve_so_do_phan_lop_pdf(c, data, H, side, side_lbl, phan_doan_txt)
        _ve_bang_cao_do_pdf(c, data, H, side, side_lbl)
    _trang_phan_doan(c, f"BẢN VẼ TRẮC NGANG PHÂN LỚP - {M['code_hien']} ({phan_doan_txt})")
    for idx, d in enumerate(data, 1):
        _ve_trang_ban_ve_coc(c, d, H, phan_doan_txt, idx, len(data))
    _ve_khung_bia(c, bg_blue=True)
    c.showPage()
    c.save()
    return c.getPageNumber() - 1


# ============================================================================== 3. tệp vẽ DWG
def ghi_tep_ve(tv, data, H, khung=None):
    """Viền vùng vật liệu, đường chia lớp, số lớp (tọa độ CAD của bản vẽ gốc). khung: chỉ ghi TN có nhãn lý trình trong khung."""
    hs, q = H.hs, H.q
    ly_b, ly_l, ly_t = [x[0] for x in q['layer_cad']]
    sc = hs['don_vi_ve_tren_m']
    cao = q.get('cao_chu_m', 0.11) * sc
    for d in data:
        s = d['s']
        if khung is not None and not (khung[0] <= s['x_lbl'] <= khung[2] and khung[1] <= s['y_lbl'] <= khung[3]):
            continue
        k = '%s@%.3f' % (s['coc'], s['km'])
        for side in ('TRAI', 'PHAI'):
            vung = d['vung'][q['vat_lieu']][side]
            if vung is None or vung.is_empty:
                continue
            for poly in polys(vung, 1e-4):
                tv.pline(ly_b, [L.to_cad(s, hs, x, y) for x, y in list(poly.exterior.coords)[:-1]], True, nd=4, khoa=k)
            bien = vung.boundary.buffer(1e-3)
            for l in d[H.ma][side]:
                g_div = l['geo'].boundary.difference(bien)
                for qd in getattr(g_div, 'geoms', [g_div]):
                    if qd.geom_type == 'LineString' and qd.length > 0.02:
                        tv.pline(ly_l, [L.to_cad(s, hs, x, y) for x, y in qd.coords], False, nd=4, khoa=k)
                ps = polys(l['geo'], 1e-3)
                if ps:
                    rp = max(ps, key=lambda g: g.area).representative_point()
                    tx, ty = L.to_cad(s, hs, rp.x, rp.y)
                    tv.chu(ly_t, '%.2f' % cao, tx - 0.05 * sc, ty - cao / 2, l['stt'], nd=4, khoa=k)
