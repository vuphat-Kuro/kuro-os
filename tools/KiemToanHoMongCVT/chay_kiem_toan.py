# -*- coding: utf-8 -*-
"""Chạy chương trình kiểm toán vòng vây cọc ván thép (HTML một tệp) KHÔNG cần mở trình duyệt bằng tay, để agent hoặc người dùng gọi từ dòng lệnh.

Nguyên tắc: chương trình tính đúng theo số liệu vào, đạt hay không đạt đều báo thật. Script này chỉ nạp số liệu, bấm tính, đọc kết quả,
và bảo đảm kết quả in ra ứng đúng với bộ số người dùng đưa vào (so tệp vào với số liệu chương trình thực dùng).

Cách dùng (cần Python 3 và gói playwright, trình duyệt Chromium hoặc Edge):
    python chay_kiem_toan.py                                   # bộ số mặc định (T11 Ninh Cơ)
    python chay_kiem_toan.py --config du_an.json --out kq_v1   # dự án khác (JSON xuất từ chương trình)
    python chay_kiem_toan.py --config du_an_v2.json --out kq_v2 --so-voi kq_v1   # chạy lại sau khi chỉnh, kèm bảng trước và sau
    python chay_kiem_toan.py --config du_an.json --out kq --chap-nhan-khac       # chấp nhận các chỗ chương trình tự bù, tự ghi đè
    python chay_kiem_toan.py --config du_an.json --khung-json T2:4 --khong-excel --khong-mct   # số khung chống tầng T2 giai đoạn 4 để so Midas
    python chay_kiem_toan.py --hoi-quy                         # so 5 mốc hồi quy với bộ số mặc định (thoát 1 nếu lệch)

Đầu vào --config: tệp JSON xuất từ chương trình (menu Công cụ, "Xuất JSON").
Đầu ra (thư mục --out): tong_hop.md (kết luận, bảng tách 4 loại dòng, hệ số thực dùng, cảnh báo, phạm vi chưa tính), tong_hop.json (số từng giai đoạn),
so_lieu_thuc_dung.json (bộ số chương trình thực dùng), doi_chieu_dau_vao.md (khi tệp vào khác số thực dùng), so_sanh.md (khi có --so-voi),
mct/*.mct (kèm dump_dam_cu.json, dump_khung.json để kiểm tệp MCT), thuyet_minh.xlsx, ghi_chu.txt. Không ghi đè tệp chương trình, không gửi gì ra ngoài.
Mã thoát: 0 chạy xong; 1 hồi quy lệch; 2 DỪNG vì tệp vào khác số liệu thực dùng (chưa có --chap-nhan-khac)."""
import argparse, base64, glob, hashlib, json, math, os, re, sys, time
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
# 5 mốc hồi quy của bộ số mặc định T11 (đo 15/12/2026, chương trình v2.1, khung v1.5). Mốc v2.0 (11/11/2026): 68b005dd, feeb1273, b187c6dd, 6104f99f, e2741f1c
# Chương trình v2.2 (16/12/2026, khung v1.6: thêm dạng hố dài 2 hàng cừ song song) giữ nguyên 5 mốc này: vòng vây chữ nhật, tròn không đổi
MOC = {'tong_hop': 'cbede7aa', 'chi_tiet': '2a1117c8', 'khung_mat_bang': 'c8e4a9f2', 'thuyet_minh_cu': '7ad96c86', 'ty_so_40': 'db8ca97a'}

JS_TOM_TAT = r"""() => {
  const c = calcResults, cfg = currentConfig, out = { du_an: (cfg.project || {}).name || '', so_giai_doan: (c.dynamicStages || []).length };
  const fin = v => (typeof v === 'number' && !isFinite(v)) ? null : v;
  const prim = o => { const r = {}; Object.keys(o || {}).forEach(k => { const v = o[k]; if (['number', 'boolean', 'string'].includes(typeof v)) r[k] = fin(v); }); return r; };
  out.bit_day = prim(c.modA); out.on_dinh_day_ho = prim(c.modB);
  try { const cf = v11Coefficients(), dd = v11FinalDredge(), ds = v11SoilAt(dd - 0.01);
    out.he_so = Object.assign(prim(cf), { lop_dat_day_dao: ds.name, cao_do_day_dao: dd, loai_cu: cfg.sheet_pile.type, mac_cu: cfg.sheet_pile.steel_grade, Wx: cfg.sheet_pile.Wx, Ix: cfg.sheet_pile.Ix, he_so_vuot_tai: prim(cfg.load_factors) });
  } catch (e) { out.he_so = { loi: String(e) }; }
  try { out.ma_tran = v18Rows().map(x => ({ nhom: x.grp, muc: x.item, vi_tri: x.where, giai_doan: x.stage, loai: x.kind, ty_so: fin(x.ratio), vo_cung: typeof x.ratio === 'number' && !isFinite(x.ratio), dat: x.ok, can_cu: x.dc, dieu: x.ref || '', ghi_chu: x.note || '' })); } catch (e) { out.ma_tran = String(e); }
  const tenChong = new Set((cfg.struts || []).map(s => s.name));
  const tenSoDo = ps => (typeof V11_SCHEME_NAME !== 'undefined' && V11_SCHEME_NAME[ps]) || ps || '';
  const gdh1 = (ps, g) => ({ so_do: ps, on_dinh: !!(g.stable && g.solverOk !== false), s: g.s, gc: g.gc, b: g.b, so_lo_xo: g.n, so_lo_xo_lam_viec: g.n_on, tong_luc_lo_xo: g.R_spr_total, tong_phan_luc_goi: g.R_pins, tong_tai: g.Q_total, u_max_mm: g.u_max, sig_max: g.sig_max,
    doan_chuyen_vi: g.defl ? g.defl.segs.map(x => ({ ten: x.name, L: x.L, u_mm: fin(x.u), gioi_han_mm: fin(x.lim), dat: !!x.ok })) : [],
    a7_chi_tiet: g.a7 ? { alpha: g.a7.alpha, aL: g.a7.aL, eta2: g.a7.eta2, do_sau: (g.a7.depths || []).map(x => ({ z: x.z, v_mm: x.v_mm, sig: x.sig, cho_phep: x.allow, dat: !!x.ok })) } : null,
    chuyen_vi: g.defl ? { dat: !!g.defl.ok, u_mm: g.defl.gov ? fin(g.defl.gov.u) : null, gioi_han_mm: g.defl.gov ? fin(g.defl.gov.lim) : null, doan: g.defl.gov ? g.defl.gov.name : '' } : null,
    a7: g.a7 && g.a7.enabled ? { dat: !!g.a7.ok } : null,
    hoi_tu: g.hoi_tu ? { dat: !!g.hoi_tu.ok, dM: fin(g.hoi_tu.dM), du: fin(g.hoi_tu.du), ds: fin(g.hoi_tu.ds) } : null });
  const gd1 = (s, b, o0) => { const o = o0 || {};
    const act = (s.active_struts && s.active_struts.length) ? s.active_struts : (s.pivot_strut ? [s.pivot_strut] : []);
    return {
    so: s.stage_num, ten: s.name, nuoc_trong: s.water_inside, day_dao: s.dredge_el, bit_day: !!s.has_seal,
    chong: act.map(a => ({ ten: a.name, cao_do: a.el })), goi_them: (s.extra_supports || []).map(a => ({ ten: a.name, cao_do: a.el })),
    co_dam_cu: !!b, so_do: b && b.pressure_scheme, ten_so_do: b && tenSoDo(b.pressure_scheme), to_hop: b && b.combo, goi_duoi: b && b.el_bot_sup, t_dung: b && b.t_used, L: b && b.L_beam,
    M_max: b && b.M_max, sigma: b && b.sigma, sigma_cho_phep: b && b.sigma_allow, ty_so_cu: b && fin(b.ratio), dat_cu: b && b.is_safe,
    chuyen_vi_mm: b && b.max_defl, phan_luc: b && (b.reactions || []).map(r => ({ gối: r.name, R: r.R, so_do: r.scheme || b.pressure_scheme, la_thanh_chong: tenChong.has(r.name), da_loai: !!r.released })), quy_tac: b && b.rule,
    bao: b ? (b.envelope || [{ ps: b.pressure_scheme, M_max: b.M_max, reactions: b.reactions || [], released: (b.tension_released || []).map(z => z.name), kept: b.tension_kept ? b.tension_kept.name : null, el_bot_sup: b.el_bot_sup }]).map(e => ({ so_do: e.ps, ten_so_do: tenSoDo(e.ps), M_max: e.M_max, goi_duoi: e.el_bot_sup, R: e.reactions.map(x => ({ gối: x.name, R: x.R })), da_loai: e.released || [], keo_khong_loai: e.kept || null })) : [],
    goi_dan_hoi: b ? (b.gdh_all ? b.gdh_all.map(a => gdh1(a.ps, a.gdh)) : (b.gdh ? [gdh1(b.pressure_scheme, b.gdh)] : [])) : [], goi_dan_hoi_bi_chan: (b && b.gdh_blocked) || null,
    lat: (!o0 || o.not_required) ? null : { so_do: o.pressure_scheme, cong_thuc: o.formula, M_lat: fin(o.M_l), M_giu: fin(o.M_g), m: o.m_work, FS: fin(o.FS_overturn), dat: !!o.is_safe, t_can: fin(o.t_stab), t_co: fin(o.t_avail) },
    thanh_chong: (s.strutCheck || []).map(t => ({ ten: t.name, ty_so: fin(t.ratio), dat: t.is_safe })),
    khung_mat_bang: Object.fromEntries(Object.entries(s.frame2D_results || {}).filter(([k, f]) => f).map(([k, f]) => [k, { ty_so_max: fin(Math.max(...f.elements.map(e => e.check.ratio))), so_thanh_khong_dat: f.elements.filter(e => !e.check.is_safe).length, so_thanh: f.elements.length, chuyen_vi_max_mm: f.maxDisplacement, q_T_m: f.q_line }]))
  }; };
  out.hai_vach = !!c.two_sides; out.on_dinh_day_ho_B = c.modB_B ? prim(c.modB_B) : null;
  out.giai_doan = (c.dynamicStages || []).map(s => { const g = gd1(s, s.beam, s.overturn); g.vach_B = s.sideB ? gd1(s, s.sideB.beam, s.sideB.overturn) : null;
    g.phan_luc_chi_phoi = s.gov_reactions ? s.gov_reactions.map(r => ({ gối: r.name, R: r.R, R_A: r.R_A, R_B: r.R_B, vach: r.side })) : null; return g; });
  try { out.pham_vi_chua_tinh = (typeof kqScope === 'function' ? kqScope() : KQ_SCOPE).map(r => ({ ma: r[0], hang_muc: r[1], ly_do: r[2], dieu: r[3] })); } catch (e) { out.pham_vi_chua_tinh = null; }
  try { out.gia_thiet = kqAssume().filter(r => r[0]).map(r => ({ noi_dung: r[1], can_cu: r[2], nhan: r[3] })); } catch (e) { out.gia_thiet = null; }
  return out; }"""
# Số chương trình đã giải, để kiem/kiem_mct_cu.py và kiem/kiem_mct.py so với kết quả giải lại từ nội dung tệp MCT
JS_DUMP_CU = r"""() => { const B = {}; calcResults.dynamicStages.forEach((s, i) => { const b = s.beam, m = b && b.mct; if (!m) return; B[i] = { X: m.X, EI: m.EI, mom: b.moments.map(p => [p.x, p.M, p.v]), Mtot: m.M }; }); return B; }"""
JS_DUMP_KHUNG = r"""() => { const K = {}; calcResults.dynamicStages.forEach(s => Object.entries(s.frame2D_results || {}).forEach(([nm, f]) => { if (!f || !f.nodes) return; (K[nm] = K[nm] || []).push({ tag: 'GD' + s.stage_num, nodes: f.nodes.map(n => [n.x, n.y, n.u, n.v, n.theta]), elements: f.elements.map(e => ({ M: e.internal ? [e.internal.M1, e.internal.M2] : null })) }); })); return K; }"""
JS_MCT = r"""() => { const o = []; mctTiers().forEach(t => { const r = mctBuild(t); o.push({ loai: 'khung', ten: t, err: r.err || null, file: r.fileName, text: r.text || null, ghi_chu: r.notes || [], canh_bao: r.warn || [] }); });
  mctStages().forEach(s => { const r = mctBuildPile(s.i); o.push({ loai: 'dam_cu', ten: s.s.name, err: r.err || null, file: r.fileName, text: r.text || null, ghi_chu: r.notes || [], canh_bao: r.warn || [] }); }); return o; }"""
# Chi tiết từng phép kiểm thanh chống, cấu kiện khung, mối hàn, cột chống tạm: đầu vào cho kiem/kiem_doc_lap_khung_han.py
JS_CHI_TIET = r"""() => {
  const num = o => { const r = {}; Object.keys(o || {}).forEach(k => { const v = o[k]; if (['number', 'boolean', 'string'].includes(typeof v) || v === null) r[k] = v; }); return r; };
  const out = { he_so: num(calcResults.coef), E: E_STEEL_V11, ng: (currentConfig.load_factors || {}).ng, han_cau_hinh: v21Weld(), bang_D3: V14_TABLE_D3, tiet_dien: {}, kich_thuoc: {}, giai_doan: [], cot_chong_tam: null };
  const dung = p => { const k = String(p || '').replace(/^2x/i, ''); if (STRUT_SECTIONS[p]) out.tiet_dien[p] = num(STRUT_SECTIONS[p]); else if (typeof WALER_SECTIONS !== 'undefined' && WALER_SECTIONS[p]) out.tiet_dien[p] = num(WALER_SECTIONS[p]); if (V14_HDIM[k]) out.kich_thuoc[k] = num(V14_HDIM[k]); };
  calcResults.dynamicStages.forEach(s => {
    const g = { so: s.stage_num, thanh_chong: (s.strutCheck || []).map(sc => { dung(sc.profile); return Object.assign(num(sc), { chk: Object.assign(num(sc.chk), { checks: sc.chk.checks.map(num) }) }); }), khung: {},
      han: (s.weldJoints || []).map(j => Object.assign(num(j), { gr: num(j.gr), F: num(j.F) })) };
    Object.entries(s.frame2D_results || {}).forEach(([nm, f]) => { if (!f) return;
      g.khung[nm] = { q_line: f.q_line, tong_tai: [f.totalAppliedX, f.totalAppliedY], tong_phan_luc: [f.totalReactionX, f.totalReactionY],
        thanh: f.elements.map(e => { dung(e.profile); return Object.assign(num(e), { internal: num(e.internal), check: Object.assign(num(e.check), { checks: (e.check.checks || []).map(num) }) }); }) }; });
    out.giai_doan.push(g);
  });
  try { const kp = calcResults.kingPosts; if (kp) { dung((currentConfig.king_post || {}).profile); out.cot_chong_tam = JSON.parse(JSON.stringify(kp)); out.cot_chong_tam.profile = (currentConfig.king_post || {}).profile; } } catch (e) { out.cot_chong_tam = { loi: String(e) }; }
  return out; }"""
JS_XLSX = r"""async () => { const b = await tmBuildWorkbook(); let s = ''; const u = new Uint8Array(b); for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(s); }"""

# ---------------- So tệp vào với số liệu chương trình thực dùng ----------------
DAN_XUAT = re.compile(r'(king_post_nodes|all_grid_nodes|fem_nodes)\.\d+\.z$|^fem_state\.')  # cao độ nút khung đi theo cao độ tầng chống
GOI_Y = {
    'sheet_pile.Wx': 'tra theo loại cừ (sheet_pile.type); muốn nhập tay thì để type rỗng',
    'sheet_pile.Ix': 'tra theo loại cừ (sheet_pile.type); muốn nhập tay thì để type rỗng',
    'sheet_pile.weight_m': 'tra theo loại cừ (sheet_pile.type)',
    'sheet_pile.R': 'lấy theo mác thép cừ (sheet_pile.steel_grade)',
    'sheet_pile.k': 'chương trình tự tra theo TCVN 11815 Điều 7.3.2.8 (vòng vây trong nước 1,1; còn lại 1,0), không nhập được',
    'sheet_pile.m_work': 'chương trình tự tra theo Điều 7.3.4.2, 7.3.5.2, không nhập được',
    'sheet_pile.eta_w': 'trường không dùng; hệ số thật tra theo Điều 7.3.2.9 từ ô nền yếu của lớp đất tại đáy đào',
    'sheet_pile.type': 'tên loại cừ không có trong danh mục của chương trình: chương trình bỏ tên và tính theo Wx, Ix đang có',
    'sheet_pile.strut_grade': 'chỉ nhận "SS400"; chế độ nhập tay f_y là KHÔNG có khóa này (khi đó dùng sheet_pile.strut_fy): xóa khóa khỏi tệp vào',
}

def _so(x):
    if isinstance(x, bool): return None
    if isinstance(x, (int, float)): return float(x)
    if isinstance(x, str):
        try: return float(x)
        except ValueError: return None
    return None

def _bang(a, b):
    if isinstance(a, bool) or isinstance(b, bool): return isinstance(a, bool) and isinstance(b, bool) and a == b
    x, y = _so(a), _so(b)
    if x is not None and y is not None: return abs(x - y) <= 1e-9 * max(1.0, abs(x), abs(y))
    return a == b

def so_cay(vao, dung, duong=''):
    """So đệ quy tệp vào với số liệu thực dùng. Trả về [(đường dẫn, loại, giá trị vào, giá trị dùng)]; loại: ghi_de | bu_mac_dinh | bo."""
    kq = []
    if isinstance(vao, dict) and isinstance(dung, dict):
        for k in dict.fromkeys(list(vao) + list(dung)):
            d = f'{duong}.{k}' if duong else str(k)
            if k not in vao: kq.append((d, 'bu_mac_dinh', None, dung[k]))
            elif k not in dung: kq.append((d, 'bo', vao[k], None))
            else: kq += so_cay(vao[k], dung[k], d)
    elif isinstance(vao, list) and isinstance(dung, list):
        if len(vao) != len(dung): kq.append((duong, 'ghi_de', f'{len(vao)} phần tử', f'{len(dung)} phần tử'))
        else:
            for i, (a, b) in enumerate(zip(vao, dung)): kq += so_cay(a, b, f'{duong}.{i}')
    elif not _bang(vao, dung): kq.append((duong, 'ghi_de', vao, dung))
    return kq

def _ten_khoa(o, s=None):
    s = set() if s is None else s
    if isinstance(o, dict):
        for k, v in o.items(): s.add(str(k)); _ten_khoa(v, s)
    elif isinstance(o, list):
        for v in o: _ten_khoa(v, s)
    return s

def _ngan(v, n=70):
    t = json.dumps(v, ensure_ascii=False)
    return t if len(t) <= n else t[:n - 3] + '...'

def doi_chieu_dau_vao(raw, dung, html_text):
    """Trả về dict: mau_cu, chan (chỗ khác phải dừng), dan_xuat (đi theo thông số khác, chỉ báo), khoa_la (tên khóa chương trình không dùng)."""
    mau_cu = isinstance(raw, dict) and any(k in raw for k in ('info', 'geo', 'soil', 'bd'))
    ds = [] if mau_cu else so_cay(raw, dung)
    chan = [{'duong': d, 'loai': l, 'vao': a, 'dung': b, 'goi_y': GOI_Y.get(d, '')} for d, l, a, b in ds if not DAN_XUAT.search(d)]
    dan = [{'duong': d, 'vao': a, 'dung': b} for d, l, a, b in ds if DAN_XUAT.search(d)]
    la = sorted(k for k in _ten_khoa(raw) if not re.search(r'(?<![A-Za-z0-9_])' + re.escape(k) + r'(?![A-Za-z0-9_])', html_text)) if not mau_cu else []
    return {'mau_cu': mau_cu, 'chan': chan, 'dan_xuat': dan, 'khoa_la': la}

TEN_LOAI = {'ghi_de': 'Chương trình ghi đè', 'bu_mac_dinh': 'Tệp vào thiếu, chương trình tự bù', 'bo': 'Chương trình bỏ'}

def md_doi_chieu(dc, tep, chap_nhan):
    L = ['# Đối chiếu tệp số liệu vào với số liệu chương trình thực dùng', '', f'Tệp vào: `{tep}`', '']
    if dc['mau_cu']:
        L += ['Tệp vào theo mẫu cũ (có khóa info, geo, soil, bd): chương trình đã chuyển đổi sang cấu trúc mới và tự bù các trường mẫu cũ không có.',
              'Bộ số sau chuyển đổi nằm ở `so_lieu_thuc_dung.json`: mở ra soát từng trường, rồi chạy lại với chính tệp đó làm `--config`.', '']
    if dc['chan']:
        L += [f"Có {len(dc['chan'])} chỗ số liệu chương trình thực dùng KHÁC tệp vào:", '', '| Thông số | Loại | Trong tệp vào | Chương trình dùng | Ghi chú |', '|---|---|---|---|---|']
        for x in dc['chan']:
            L.append(f"| `{x['duong']}` | {TEN_LOAI[x['loai']]} | {'(không có)' if x['loai'] == 'bu_mac_dinh' else _ngan(x['vao'])} | {'(bỏ)' if x['loai'] == 'bo' else _ngan(x['dung'])} | {x['goi_y']} |")
        L.append('')
    if dc['dan_xuat']:
        L += [f"{len(dc['dan_xuat'])} trường dẫn xuất (cao độ nút khung chống) đã đi theo cao độ tầng chống, không cần xử lý.", '']
    if dc['khoa_la']:
        L += ['Tên khóa trong tệp vào mà chương trình không hề dùng (có thể gõ sai tên, giá trị của chúng KHÔNG vào phép tính): ' + ', '.join(f'`{k}`' for k in dc['khoa_la']), '']
    if not (dc['mau_cu'] or dc['chan']):
        L += ['Khớp hoàn toàn: mọi trường trong tệp vào đều được chương trình dùng đúng giá trị.', '']
    elif chap_nhan:
        L += ['Người chạy đã chọn `--chap-nhan-khac`: kết quả tính theo cột "Chương trình dùng".', '']
    else:
        L += ['**ĐÃ DỪNG, chưa xuất kết quả.** Cách xử lý, chọn một:',
              '1. Sửa tệp vào cho đúng ý (xem cột Ghi chú), rồi chạy lại.',
              '2. Chấp nhận bộ số chương trình dùng: chạy lại với `--config so_lieu_thuc_dung.json`.',
              '3. Chạy lại với `--chap-nhan-khac` (kết quả sẽ ghi rõ các chỗ khác này).', '']
    return '\n'.join(L) + '\n'

# ---------------- Bảng tổng hợp ----------------
def vn(x, n=3):
    if x is None: return ''
    if isinstance(x, bool): return 'có' if x else 'không'
    if isinstance(x, (int, float)): return f'{x:.{n}f}'.replace('.', ',')
    return str(x)

def phan_loai(r):
    """4 loại dòng của ma trận chương trình -> nhãn báo cáo."""
    if r['loai'] == 'check': return 'DAT' if r['dat'] else 'KHONG_DAT'
    if r['loai'] == 'na': return 'KHONG_AP_DUNG' if r['dat'] else 'CHUA_KIEM'
    return {'ref': 'THAM_KHAO', 'advisory': 'KHUYEN_NGHI'}.get(r['loai'], 'KHAC')

GOI_MOT_CHIEU = ('Seal', 'Chèn bệ')  # cùng thanh chống: chỉ tì, không chịu kéo

def canh_bao(tt):
    """Cảnh báo hợp lý: tải đảo chiều, gối tì một chiều đã loại, phản lực gối đổi dấu còn lại, tỷ số vô cùng, gối đàn hồi. Gắn thêm nhãn vào dòng ma trận liên quan."""
    cb, dao_gd = [], {}
    # Khung v1.6: hố 2 hàng cừ có hai vách khác nhau thì mỗi giai đoạn có thêm bộ số vách B (g['vach_B']); nhãn GĐ của vách B là "n, vách B"
    cac_vach = [x for g0 in tt['giai_doan'] for x in ([g0] + ([dict(g0['vach_B'], so=f"{g0['so']}, vách B")] if g0.get('vach_B') else []))]
    for g in cac_vach:
        if not g.get('co_dam_cu'): continue
        dao = {}
        for e in g.get('bao') or []:
            tong = sum(r['R'] for r in e['R']); lon = max((abs(r['R']) for r in e['R']), default=0.0)
            dao[e['so_do']] = tong > max(0.01, 1e-6 * lon)   # quy ước chương trình: tải đẩy vào hố cho phản lực âm
        dao_gd[g['so']] = dao
        if dao.get(g.get('so_do')):
            e = next(x for x in g['bao'] if x['so_do'] == g['so_do']); khac = [x for x in g['bao'] if x['so_do'] != g['so_do']]
            cb.append({'loai': 'tai_dao_chieu', 'giai_doan': g['so'], 'noi_dung':
                f"GĐ {g['so']} ({g['ten']}): sơ đồ chi phối ({e['ten_so_do']}) có hợp lực tải hướng RA PHÍA ĐẤT (tổng phản lực {vn(sum(r['R'] for r in e['R']), 2)} T/m, ngược dấu giai đoạn hút nước). "
                f"M_max = {vn(g['M_max'], 2)} T.m, tỷ số cừ {vn(g['ty_so_cu'])} và phản lực gối của giai đoạn này lấy từ tải đảo chiều, không phản ánh trạng thái chịu lực thật"
                + (f"; sơ đồ còn lại cho M = {', '.join(vn(x['M_max'], 2) for x in khac)} T.m" if khac else '') + '. Kỹ sư phải xem lại trước khi kết luận (references/phuong-phap.md, mục Tải đảo chiều).'})
        for e in g.get('bao') or []:
            if dao[e['so_do']]: continue
            for r in e['R']:
                mot_chieu = r['gối'] in GOI_MOT_CHIEU or r['gối'].startswith('Chèn') or any(c['ten'] == r['gối'] for c in g.get('chong') or [])
                if mot_chieu and r['R'] > 0.01:   # từ chương trình v2.1 gối kéo đã bị loại; còn lại là gối không loại được
                    vi = ('là gối trung gian cuối cùng nên chương trình không loại được (hệ sẽ biến hình)' if r['gối'] == e.get('keo_khong_loai')
                          else 'là gối dưới cùng, chương trình không loại')
                    cb.append({'loai': 'phan_luc_doi_dau', 'giai_doan': g['so'], 'noi_dung':
                        f"GĐ {g['so']}, gối {r['gối']}, {e['ten_so_do']}: phản lực {vn(r['R'], 2)} T/m đổi dấu (gối phải KÉO cừ vào hố), {vi}. "
                        "Gối chỉ tì, không chịu kéo: kỹ sư phải xem sơ đồ gối của giai đoạn này; chương trình vẫn kiểm theo trị tuyệt đối."})
        loai = {}
        for e in g.get('bao') or []:
            for ten in e.get('da_loai') or []: loai.setdefault(ten, []).append(e['so_do'])
        if loai:
            cb.append({'loai': 'goi_da_loai', 'giai_doan': g['so'], 'noi_dung':
                f"GĐ {g['so']}: gối tì một chiều (khung v1.5), đã loại " + '; '.join(f"{t} ở {', '.join(ps)}" for t, ps in loai.items())
                + " vì phản lực kéo, rồi giải lại dầm cừ. M cừ và phản lực các gối còn lại của giai đoạn này là số sau khi loại (xem `quy_tac` trong tong_hop.json)."})
        for d in g.get('goi_dan_hoi') or []:
            if not d['on_dinh']: cb.append({'loai': 'goi_dan_hoi', 'giai_doan': g['so'], 'noi_dung': f"GĐ {g['so']}, {d['so_do']}: giải lặp lò xo chỉ chịu nén không ổn định."})
            if d.get('hoi_tu') and not d['hoi_tu']['dat']: cb.append({'loai': 'goi_dan_hoi', 'giai_doan': g['so'], 'noi_dung': f"GĐ {g['so']}, {d['so_do']}: kết quả còn phụ thuộc khoảng cách lò xo (lệch so với s/2 quá 1%), nên giảm s."})
        if g.get('goi_dan_hoi_bi_chan'): cb.append({'loai': 'goi_dan_hoi', 'giai_doan': g['so'], 'noi_dung': f"GĐ {g['so']}: {g['goi_dan_hoi_bi_chan']}."})
    # Khung v1.6: phần chênh phản lực giữa hai vách của hố 2 hàng cừ
    for g in tt['giai_doan']:
        for p in g.get('phan_luc_chi_phoi') or []:
            if p.get('R_B') is None or not any(c['ten'] == p['gối'] for c in g.get('chong') or []): continue
            a, b = abs(p['R_A']), abs(p['R_B'])
            if max(a, b) > 0.01 and abs(a - b) > 0.01:
                cb.append({'loai': 'hai_vach_lech_tai', 'giai_doan': g['so'], 'noi_dung':
                    f"GĐ {g['so']}, tầng {p['gối']}: phản lực vách A {vn(a, 2)} T/m, vách B {vn(b, 2)} T/m, chênh {vn(abs(a - b), 2)} T/m ({vn(100 * abs(a - b) / max(a, b), 0)}% trị lớn). "
                    f"Thanh chống và vành đai kiểm theo vách {p['vach']}; vách còn lại bị ép ngược về phía đất bằng phần chênh, chương trình không mô hình hóa (phạm vi chưa tính C17)."})
    rows = tt['ma_tran'] if isinstance(tt.get('ma_tran'), list) else []
    gd = {g['so']: g for g in cac_vach}
    for r in rows:
        r['nhan'] = []; g = gd.get(f"{r['giai_doan']}, vách B" if 'vách B' in r['muc'] else r['giai_doan'])
        if r.get('vo_cung'):
            r['nhan'].append('TỶ SỐ VÔ CÙNG')
            cb.append({'loai': 'vo_cung', 'giai_doan': r['giai_doan'], 'noi_dung': f"{r['nhom']}, {r['muc']}: tỷ số vô cùng (khả năng bằng 0, độ mảnh vượt giới hạn hoặc thiếu số liệu tiết diện); xem {r['can_cu']}."})
        if not g: continue
        dao = dao_gd.get(g['so'], {})
        if r['nhom'] == 'Độ bền cọc ván':
            if dao.get(g.get('so_do')): r['nhan'].append('TẢI ĐẢO CHIỀU')
            ld = []
            if g.get('ty_so_cu') is not None and g['ty_so_cu'] > 1 + 1e-9: ld.append('ứng suất vượt [σ]')
            for d in g.get('goi_dan_hoi') or []:
                if d.get('chuyen_vi') and not d['chuyen_vi']['dat']: ld.append(f"chuyển vị {vn(d['chuyen_vi']['u_mm'], 1)} mm vượt L/400 = {vn(d['chuyen_vi']['gioi_han_mm'], 1)} mm ({d['chuyen_vi']['doan']}, {d['so_do']})")
                if d.get('a7') and not d['a7']['dat']: ld.append(f"áp lực nền không đạt (A.7) TCVN 10304 ({d['so_do']})")
                if not d['on_dinh']: ld.append(f"giải lặp lò xo không ổn định ({d['so_do']})")
            if g.get('goi_dan_hoi_bi_chan'): ld.append('thiếu hệ số k: chưa có căn cứ')
            if not r['dat'] and ld: r['ly_do'] = '; '.join(dict.fromkeys(ld))
        elif 'cấu tạo' not in r['muc']:   # dòng cấu tạo đường hàn không phụ thuộc tải
            m = re.match(r'Tầng ([^\s:(]+)', r['muc'])
            pl = next((p for p in g.get('phan_luc') or [] if m and p['gối'] == m.group(1)), None)
            if pl and dao.get(pl.get('so_do')): r['nhan'].append('TẢI ĐẢO CHIỀU')
    return cb

def md_bang(tt):
    rows = tt.get('ma_tran'); L = [f"# Tổng hợp kiểm toán: {tt['du_an']}", '']
    dv, ct = tt.get('dau_vao') or {}, tt.get('chuong_trinh') or {}
    L.append(f"- Chương trình: `{ct.get('ten', '')}` (SHA-256 {ct.get('sha256', '')[:12]}); thời điểm chạy: {tt.get('thoi_gian', '')}.")
    if dv.get('tep'):
        L.append(f"- Tệp số liệu vào: `{dv['tep']}` (SHA-256 {dv['sha256'][:12]}); số liệu thực dùng: `so_lieu_thuc_dung.json` (SHA-256 {dv['sha256_thuc_dung'][:12]}).")
        n = len(dv.get('khac') or [])
        L.append('- Đối chiếu đầu vào: ' + ('khớp hoàn toàn, mọi trường được dùng đúng giá trị.' if not n and not dv.get('mau_cu') else f"**có {n} chỗ khác{' (tệp mẫu cũ đã chuyển đổi)' if dv.get('mau_cu') else ''}, người chạy đã chấp nhận**; kết quả dưới đây tính theo số liệu thực dùng, xem `doi_chieu_dau_vao.md`."))
        if dv.get('khoa_la'): L.append('- Tên khóa chương trình không dùng (có thể gõ sai): ' + ', '.join(f'`{k}`' for k in dv['khoa_la']) + '.')
    else:
        L.append(f"- Số liệu vào: bộ mặc định của chương trình (lưu ở `so_lieu_thuc_dung.json`, SHA-256 {dv.get('sha256_thuc_dung', '')[:12]}).")
    L += [f"- Số giai đoạn: {tt['so_giai_doan']}.", '']
    if not isinstance(rows, list):
        return '\n'.join(L + ['**Không đọc được ma trận kết quả:** ' + str(rows), '']) + '\n'
    nh = {}
    for r in rows: nh.setdefault(phan_loai(r), []).append(r)
    kd, d, ck = nh.get('KHONG_DAT', []), nh.get('DAT', []), nh.get('CHUA_KIEM', [])
    dao = [r for r in kd if 'TẢI ĐẢO CHIỀU' in r.get('nhan', [])]
    L += ['## Kết luận', '']
    if kd: L.append(f"**KHÔNG ĐẠT: {len(kd)} trên {len(kd) + len(d)} mục kiểm không đạt.**")
    elif ck: L.append(f"**ĐẠT PHẦN ĐÃ KIỂM: {len(d)} trên {len(d)} mục kiểm đạt, còn {len(ck)} mục chưa kiểm vì thiếu số liệu.**")
    else: L.append(f"**ĐẠT: {len(d)} trên {len(d)} mục kiểm đạt.**")
    L.append(f"Chưa kiểm vì thiếu số liệu: {len(ck)}. Không áp dụng: {len(nh.get('KHONG_AP_DUNG', []))}. Tham khảo: {len(nh.get('THAM_KHAO', []))}. Khuyến nghị: {len(nh.get('KHUYEN_NGHI', []))}. Tỷ số = tác dụng / khả năng, không đạt khi trên 1,000.")
    if dao: L.append(f"Trong {len(kd)} mục không đạt có {len(dao)} mục thuộc giai đoạn TẢI ĐẢO CHIỀU (xem Cảnh báo): kỹ sư phải xem lại trước khi coi là không đạt thật.")
    L.append('Kết luận này chỉ phủ các mục chương trình có tính; xem "Phạm vi chưa tính" ở cuối.')
    L.append('')
    hs = tt.get('he_so') or {}
    if hs and 'loi' not in hs:
        vt = hs.get('he_so_vuot_tai') or {}
        L += ['## Hệ số thực dùng', '', '| Hệ số | Giá trị | Căn cứ chương trình ghi |', '|---|---|---|',
              f"| k (độ tin cậy) | {vn(hs.get('k'), 2)} | {hs.get('k_ref', '')} |",
              f"| η_w (giảm W_x do khóa cừ) | {vn(hs.get('eta_w'), 2)} | {hs.get('eta_ref', '')}; xét lớp đất tại đáy đào {vn(hs.get('cao_do_day_dao'), 2)} m: \"{hs.get('lop_dat_day_dao', '')}\", nền yếu: {vn(bool(hs.get('weak')))} |",
              f"| k_hm (hao mòn cừ) | {vn(hs.get('wear'), 2)} | người dùng khai |",
              f"| m (điều kiện làm việc, độ bền cừ) | {vn(hs.get('m_str'), 2)} | {hs.get('m_str_ref', '')} |",
              f"| γ_M | {vn(hs.get('gammaM'), 2)} | người dùng khai |",
              f"| f_yd cừ; [σ] cừ | {vn(hs.get('fyd'), 0)}; {vn(hs.get('sigma_allow'), 1)} kg/cm² | [σ] = m · f_yd / k |",
              f"| Cừ | {hs.get('loai_cu') or '(nhập tay)'}, {hs.get('mac_cu', '')}: W_x = {vn(hs.get('Wx'), 0)} cm³/m, I_x = {vn(hs.get('Ix'), 0)} cm⁴/m | danh mục cừ của chương trình |",
              f"| Hệ số vượt tải | chủ động {vn(vt.get('na'), 2)}; bị động {vn(vt.get('nb'), 2)}; nước {vn(vt.get('nw'), 2)}; bản thân khung {vn(vt.get('ng'), 2)} | người dùng khai |", '']
    dau = '| Nhóm | Mục | Vị trí | GĐ | Tỷ số | Giá trị tính và giới hạn | Điều khoản | Ghi chú |'
    def bang(ds, sx=True):
        ds = sorted(ds, key=lambda r: -(r['ty_so'] if r['ty_so'] is not None else (1e9 if r.get('vo_cung') else -1))) if sx else ds
        out = [dau, '|---|---|---|---|---|---|---|---|']
        for r in ds:
            gc = '; '.join(x for x in (', '.join(f'[{n}]' for n in r.get('nhan', [])), r.get('ly_do', ''), 'SÁT' if (r['dat'] and r['loai'] == 'check' and r['ty_so'] is not None and r['ty_so'] >= 0.9) else '', r.get('ghi_chu', '')) if x)
            out.append(f"| {r['nhom']} | {r['muc']} | {r['vi_tri']} | {'' if r['giai_doan'] is None else r['giai_doan']} | {'vô cùng' if r.get('vo_cung') else vn(r['ty_so'])} | {r['can_cu']} | {r['dieu']} | {gc} |".replace('\n', ' '))
        return out + ['']
    if kd: L += [f'## Mục kiểm KHÔNG ĐẠT ({len(kd)}), tỷ số giảm dần', ''] + bang(kd)
    if ck: L += [f'## Chưa kiểm vì thiếu số liệu ({len(ck)}), không coi là đạt', ''] + bang(ck, False)
    cb = tt.get('canh_bao') or []
    L += ['## Cảnh báo hợp lý', ''] + ([f"- [{c['loai']}] {c['noi_dung']}" for c in cb] if cb else ['Không có cảnh báo.']) + ['']
    if d: L += [f'## Mục kiểm ĐẠT ({len(d)}), tỷ số giảm dần (còn dư càng nhiều càng ở dưới)', ''] + bang(d)
    khac = nh.get('THAM_KHAO', []) + nh.get('KHUYEN_NGHI', []) + nh.get('KHONG_AP_DUNG', [])
    if khac:
        L += ['## Tham khảo, khuyến nghị, không áp dụng (không tính vào kết luận)', '', '| Loại | Nhóm | Mục | Tỷ số | Giá trị | Ghi chú |', '|---|---|---|---|---|---|']
        ten = {'THAM_KHAO': 'Tham khảo', 'KHUYEN_NGHI': 'Khuyến nghị', 'KHONG_AP_DUNG': 'Không áp dụng'}
        L += [f"| {ten[phan_loai(r)]} | {r['nhom']} | {r['muc']} | {vn(r['ty_so'])} | {r['can_cu']} | {r.get('ghi_chu', '')} |" for r in khac] + ['']
    L += ['## Giai đoạn: sơ đồ tải, gối và nội lực cừ', '', '| GĐ | Tên | Nước trong hố | Đáy đào | Sơ đồ chi phối, tổ hợp | Gối dưới | M_max (T.m) | σ / [σ] (kg/cm²) | Phản lực gối (T/m, âm = cừ tì vào gối) | M theo từng sơ đồ (T.m) |', '|---|---|---|---|---|---|---|---|---|---|']
    for g in [x for g0 in tt['giai_doan'] for x in ([g0] + ([dict(g0['vach_B'], so=f"{g0['so']}, vách B")] if g0.get('vach_B') else []))]:
        if not g.get('co_dam_cu'): L.append(f"| {g['so']} | {g['ten']} | {vn(g.get('nuoc_trong'), 2)} | {vn(g.get('day_dao'), 2)} | (không có dầm cừ) | | | | | |"); continue
        L.append(f"| {g['so']} | {g['ten']} | {vn(g.get('nuoc_trong'), 2)} | {vn(g.get('day_dao'), 2)} | {g.get('ten_so_do', '')}; {g.get('to_hop', '')} | {vn(g.get('goi_duoi'), 2)} | {vn(g['M_max'], 2)} | {vn(g['sigma'], 0)} / {vn(g['sigma_cho_phep'], 0)} | "
                 + '; '.join(f"{p['gối']} {vn(p['R'], 2)}" + (' (đã loại)' if p.get('da_loai') else '') for p in g['phan_luc']) + ' | ' + '; '.join(f"{e['so_do']}: {vn(e['M_max'], 2)}" for e in g.get('bao') or []) + ' |')
    L.append('')
    pv = tt.get('pham_vi_chua_tinh')
    L += ['## Phạm vi chưa tính (phải in vào mọi hồ sơ, không coi là đạt)', '']
    L += (['| Mã | Hạng mục | Lý do | Điều khoản |', '|---|---|---|---|'] + [f"| {x['ma']} | {x['hang_muc']} | {x['ly_do']} | {x['dieu']} |" for x in pv] if pv else ['Không đọc được danh sách từ chương trình: xem khung phương pháp v1.3 Phần C.']) + ['']
    gt = tt.get('gia_thiet')
    if gt: L += ['## Giả thiết và quy ước đang dùng trong lần tính này', '', '| Nội dung | Căn cứ | Nhãn |', '|---|---|---|'] + [f"| {x['noi_dung']} | {x['can_cu']} | {x['nhan']} |" for x in gt] + ['']
    return '\n'.join(L) + '\n'

# ---------------- So với lần chạy trước ----------------
def _khoa(rows_a, rows_b):
    def dem(rows):
        c = {}
        for r in rows: k = (r['nhom'], re.sub(r'\s*\([^)]*\)', '', r['muc'])); c[k] = c.get(k, 0) + 1
        return c
    ca, cb = dem(rows_a), dem(rows_b)
    def k(r):
        b = (r['nhom'], re.sub(r'\s*\([^)]*\)', '', r['muc']))
        return b if ca.get(b, 0) <= 1 and cb.get(b, 0) <= 1 else b + (r['giai_doan'],)
    return k

def md_so_sanh(truoc, sau, cfg_truoc, cfg_sau, ten_truoc, ten_sau):
    L = ['# So sánh hai lần chạy', '', f'- Trước: `{ten_truoc}`', f'- Sau: `{ten_sau}`', '']
    if cfg_truoc is not None and cfg_sau is not None:
        ds = [(d, a, b) for d, l, a, b in so_cay(cfg_truoc, cfg_sau) if not DAN_XUAT.search(d)]
        L += [f'## Số liệu vào đã đổi ({len(ds)} chỗ)', ''] + (['| Thông số | Trước | Sau |', '|---|---|---|'] + [f'| `{d}` | {_ngan(a)} | {_ngan(b)} |' for d, a, b in ds] if ds else ['Hai lần chạy dùng cùng một bộ số.']) + ['']
    else:
        L += ['## Số liệu vào', '', 'Lần chạy trước không có `so_lieu_thuc_dung.json` nên không so được số liệu vào.', '']
    ra, rb = truoc.get('ma_tran'), sau.get('ma_tran')
    if not (isinstance(ra, list) and isinstance(rb, list)): return '\n'.join(L + ['Không so được ma trận kết quả.', '']) + '\n'
    def dem(rows):
        c = {}
        for r in rows: c[phan_loai(r)] = c.get(phan_loai(r), 0) + 1
        return c
    da, db = dem(ra), dem(rb)
    L += ['## Kết luận', '', '| | Trước | Sau |', '|---|---|---|'] + [f'| {t} | {da.get(k, 0)} | {db.get(k, 0)} |' for k, t in (('KHONG_DAT', 'Mục kiểm không đạt'), ('DAT', 'Mục kiểm đạt'), ('CHUA_KIEM', 'Chưa kiểm vì thiếu số liệu'))] + ['']
    k = _khoa(ra, rb); ma, mb = {k(r): r for r in ra}, {k(r): r for r in rb}
    doi_tt, doi_ts = [], []
    for key in ma:
        if key not in mb: continue
        a, b = ma[key], mb[key]; pa, pb = phan_loai(a), phan_loai(b)
        ta, tb = a['ty_so'], b['ty_so']
        if pa != pb: doi_tt.append((a, b))
        elif ta is not None and tb is not None and abs(ta - tb) >= 0.0005: doi_ts.append((a, b))
        elif (ta is None) != (tb is None): doi_ts.append((a, b))
    ten = {'DAT': 'ĐẠT', 'KHONG_DAT': 'KHÔNG ĐẠT', 'CHUA_KIEM': 'CHƯA KIỂM', 'KHONG_AP_DUNG': 'KHÔNG ÁP DỤNG', 'THAM_KHAO': 'THAM KHẢO', 'KHUYEN_NGHI': 'KHUYẾN NGHỊ'}
    def dong(a, b):
        ta, tb = a['ty_so'], b['ty_so']
        pt = f'{(tb / ta - 1) * 100:+.1f}%'.replace('.', ',') if (ta and tb is not None) else ''
        return f"| {b['nhom']} | {b['muc']} | {'' if b['giai_doan'] is None else b['giai_doan']} | {vn(ta)} {ten[phan_loai(a)]} | {vn(tb)} {ten[phan_loai(b)]} | {pt} |"
    dau = ['| Nhóm | Mục | GĐ | Trước | Sau | Tỷ số đổi |', '|---|---|---|---|---|---|']
    L += [f'## Mục đổi trạng thái ({len(doi_tt)})', ''] + (dau + [dong(a, b) for a, b in doi_tt] if doi_tt else ['Không có.']) + ['']
    doi_ts.sort(key=lambda p: -abs((p[1]['ty_so'] or 0) - (p[0]['ty_so'] or 0)))
    L += [f'## Mục giữ trạng thái nhưng đổi tỷ số ({len(doi_ts)}), mức đổi giảm dần', ''] + (dau + [dong(a, b) for a, b in doi_ts] if doi_ts else ['Không có.']) + ['']
    chi = [('trước', r) for kk, r in ma.items() if kk not in mb] + [('sau', r) for kk, r in mb.items() if kk not in ma]
    if chi: L += [f'## Mục chỉ có ở một lần chạy ({len(chi)})', '', '| Chỉ có ở | Nhóm | Mục | GĐ | Tỷ số |', '|---|---|---|---|---|'] + [f"| {w} | {r['nhom']} | {r['muc']} | {'' if r['giai_doan'] is None else r['giai_doan']} | {vn(r['ty_so'])} {ten[phan_loai(r)]} |" for w, r in chi] + ['']
    return '\n'.join(L) + '\n', len(doi_tt), len(doi_ts)

def _sach(o):
    """Số vô cùng, NaN -> None để tệp JSON hợp lệ."""
    if isinstance(o, float) and not math.isfinite(o): return None
    if isinstance(o, dict): return {k: _sach(v) for k, v in o.items()}
    if isinstance(o, list): return [_sach(v) for v in o]
    return o

def _sha(b): return hashlib.sha256(b).hexdigest()

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--html', help='đường dẫn chương trình HTML (mặc định: bản mới nhất trong chuong_trinh/)')
    ap.add_argument('--config', help='JSON số liệu xuất từ chương trình')
    ap.add_argument('--out', help='thư mục kết quả (mặc định ket_qua_<thời gian>)')
    ap.add_argument('--chap-nhan-khac', action='store_true', help='vẫn xuất kết quả khi chương trình tự bù hoặc ghi đè số liệu vào (kết quả ghi rõ các chỗ khác)')
    ap.add_argument('--so-voi', help='thư mục kết quả (hoặc tong_hop.json) của lần chạy trước: ghi so_sanh.md')
    ap.add_argument('--luu-config', help='ghi số liệu đang dùng (sau chuẩn hóa) ra tệp JSON, dùng lại bằng --config')
    ap.add_argument('--khung-json', help='TANG:GD, ví dụ T2:4: ghi số từng thanh khung chống (N, V, M, A, W, L, q) vào khung_<TANG>_GD<n>.json để đối soát Midas bằng kiem/so_midas_khung.py')
    ap.add_argument('--chi-tiet', action='store_true', help='ghi chi_tiet_kiem.json (từng phép kiểm thanh chống, cấu kiện khung, mối hàn, cột chống tạm) để chạy kiem/kiem_doc_lap_khung_han.py')
    ap.add_argument('--khong-mct', action='store_true'); ap.add_argument('--khong-excel', action='store_true')
    ap.add_argument('--hoi-quy', action='store_true', help='so 5 mốc hồi quy (chỉ với bộ số mặc định)')
    a = ap.parse_args()
    html = a.html or sorted(glob.glob(os.path.join(HERE, 'chuong_trinh', '*.html')))[-1]
    out = a.out or os.path.join(os.getcwd(), 'ket_qua_' + time.strftime('%Y%m%d_%H%M%S'))
    os.makedirs(out, exist_ok=True)
    ghi = lambda ten, nd: open(os.path.join(out, ten), 'w', encoding='utf-8').write(nd)
    html_b = open(html, 'rb').read()
    raw_txt = open(a.config, encoding='utf-8-sig').read() if a.config else None
    raw = json.loads(raw_txt) if raw_txt is not None else None
    from playwright.sync_api import sync_playwright
    errs = []; code = 0
    with sync_playwright() as p:
        try: b = p.chromium.launch(headless=True)
        except Exception: b = p.chromium.launch(headless=True, channel='msedge')
        pg = b.new_context(accept_downloads=False).new_page()
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e))); pg.on('console', lambda m: errs.append('console.error: ' + m.text) if m.type == 'error' and 'favicon' not in m.text else None)
        pg.goto('file:///' + os.path.abspath(html).replace('\\', '/')); pg.wait_for_function("typeof runCalculation === 'function' && typeof mctBuild === 'function'", timeout=60000)
        if raw_txt is not None:
            pg.evaluate("t => { currentConfig = normalizeAndMigrateConfig(JSON.parse(t)); syncConfigToForm(); runCalculation(); }", raw_txt)
        else:
            pg.evaluate("() => runCalculation()")
        dung_txt = pg.evaluate('() => JSON.stringify(currentConfig, null, 1)'); dung = json.loads(dung_txt)
        ghi('so_lieu_thuc_dung.json', dung_txt)
        if a.luu_config: open(a.luu_config, 'w', encoding='utf-8').write(dung_txt)
        dv = {'tep': os.path.abspath(a.config) if a.config else None, 'sha256': _sha(raw_txt.encode('utf-8')) if raw_txt is not None else None,
              'sha256_thuc_dung': _sha(json.dumps(dung, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')), 'khac': [], 'khoa_la': [], 'mau_cu': False}
        if raw is not None:
            dc = doi_chieu_dau_vao(raw, dung, html_b.decode('utf-8', 'replace'))
            dv.update(khac=dc['chan'], khoa_la=dc['khoa_la'], mau_cu=dc['mau_cu'], dan_xuat=len(dc['dan_xuat']))
            ghi('doi_chieu_dau_vao.md', md_doi_chieu(dc, dv['tep'], a.chap_nhan_khac))
            if (dc['chan'] or dc['mau_cu']) and not a.chap_nhan_khac:
                b.close()
                tb = f"DỪNG: tệp vào khác số liệu chương trình thực dùng ở {len(dc['chan'])} chỗ" + (' (tệp mẫu cũ đã chuyển đổi)' if dc['mau_cu'] else '') + '. Chưa xuất kết quả.'
                ghi('tong_hop.md', f"# {tb}\n\nXem `doi_chieu_dau_vao.md` trong cùng thư mục để biết từng chỗ và cách xử lý.\n")
                json.dump(_sach({'dung': True, 'ly_do': tb, 'dau_vao': dv}), open(os.path.join(out, 'tong_hop.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, allow_nan=False)
                ghi('ghi_chu.txt', tb + '\n')
                print(tb)
                for x in dc['chan'][:25]: print(f"  {TEN_LOAI[x['loai']]}: {x['duong']}: vào {'(không có)' if x['loai'] == 'bu_mac_dinh' else _ngan(x['vao'], 40)} -> dùng {_ngan(x['dung'], 40)}" + (f" ({x['goi_y']})" if x['goi_y'] else ''))
                if len(dc['chan']) > 25: print(f"  ... còn {len(dc['chan']) - 25} chỗ, xem doi_chieu_dau_vao.md")
                print(f"Xử lý: sửa tệp vào, hoặc chạy lại với --config {os.path.join(out, 'so_lieu_thuc_dung.json')}, hoặc thêm --chap-nhan-khac. Chi tiết ở {os.path.join(out, 'doi_chieu_dau_vao.md')}")
                sys.exit(2)
        tt = _sach(pg.evaluate(JS_TOM_TAT))
        tt['dau_vao'] = dv; tt['chuong_trinh'] = {'ten': os.path.basename(html), 'sha256': _sha(html_b)}; tt['thoi_gian'] = time.strftime('%Y-%m-%d %H:%M:%S')
        tt['canh_bao'] = canh_bao(tt)
        json.dump(tt, open(os.path.join(out, 'tong_hop.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, allow_nan=False)
        ghi('tong_hop.md', md_bang(tt))
        if a.chi_tiet: json.dump(_sach(pg.evaluate(JS_CHI_TIET)), open(os.path.join(out, 'chi_tiet_kiem.json'), 'w', encoding='utf-8'), ensure_ascii=False, allow_nan=False)
        if a.khung_json:
            tang, gd = a.khung_json.split(':')
            kj = pg.evaluate("([t, g]) => { const st = calcResults.dynamicStages.find(s => s.stage_num === +g && s.frame2D_results && s.frame2D_results[t]); if (!st) return null; const f = st.frame2D_results[t]; return { q: f.q_line, els: f.elements.map(e => ({ name: e.name, prof: e.profile, orient: e.orient, A: e.A, W: e.W, I: e.I, L: e.L, q: e.q, rel: e.release, N: e.internal.N, V1: e.internal.V1, V2: e.internal.V2, M1: e.internal.M1, M2: e.internal.M2 })) }; }", [tang, gd])
            if kj is None: errs.append(f'--khung-json: không có khung tầng {tang} giai đoạn {gd}')
            else: json.dump(kj, open(os.path.join(out, f'khung_{tang}_GD{gd}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        if not a.khong_mct:
            os.makedirs(os.path.join(out, 'mct'), exist_ok=True); n = 0
            for m in pg.evaluate(JS_MCT):
                if m['err']: errs.append(f"MCT {m['loai']} {m['ten']}: {m['err']}"); continue
                open(os.path.join(out, 'mct', m['file']), 'w', encoding='ascii', newline='').write(m['text']); n += 1
            for ten, js in (('dump_dam_cu.json', JS_DUMP_CU), ('dump_khung.json', JS_DUMP_KHUNG)):
                json.dump(_sach(pg.evaluate(js)), open(os.path.join(out, 'mct', ten), 'w', encoding='utf-8'), ensure_ascii=False, allow_nan=False)
            print('MCT đã ghi:', n)
        if not a.khong_excel:
            try: open(os.path.join(out, 'thuyet_minh.xlsx'), 'wb').write(base64.b64decode(pg.evaluate(JS_XLSX)))
            except Exception as e: errs.append('Excel: ' + str(e))
        if a.hoi_quy:
            if a.config: print('Bỏ qua hồi quy: chỉ so được với bộ số mặc định.')
            else:
                pg.add_script_tag(path=os.path.join(HERE, 'kiem', 'hoi_quy_T11.js')); pg.evaluate("() => switchTab('kq')")
                r = pg.evaluate("async () => await hoiQuyT11()")
                bad = {k: (r[k].split(' ')[0], MOC[k]) for k in MOC if r[k].split(' ')[0] != MOC[k]}
                print('Hồi quy:', json.dumps(r, ensure_ascii=False)); print('KHỚP 5 mốc' if not bad else f'LỆCH: {bad}'); code = 0 if not bad else 1
        b.close()
    if a.so_voi:
        ft = os.path.join(a.so_voi, 'tong_hop.json') if os.path.isdir(a.so_voi) else a.so_voi
        try:
            truoc = json.load(open(ft, encoding='utf-8'))
            fc = os.path.join(os.path.dirname(ft), 'so_lieu_thuc_dung.json')
            kq = md_so_sanh(truoc, tt, json.load(open(fc, encoding='utf-8')) if os.path.exists(fc) else None, dung, os.path.abspath(os.path.dirname(ft)), os.path.abspath(out))
            ghi('so_sanh.md', kq[0] if isinstance(kq, tuple) else kq)
            if isinstance(kq, tuple): print(f'So với lần trước: {kq[1]} mục đổi trạng thái, {kq[2]} mục đổi tỷ số. Xem so_sanh.md')
        except (OSError, ValueError, KeyError) as e: errs.append(f'--so-voi: không so được với {ft}: {e}')
    ghi('ghi_chu.txt', '\n'.join(errs) + '\n' if errs else 'Không có lỗi console, không có tầng hoặc giai đoạn bị từ chối khi xuất MCT.\n')
    if isinstance(tt.get('ma_tran'), list):
        c = {}
        for r in tt['ma_tran']: c[phan_loai(r)] = c.get(phan_loai(r), 0) + 1
        dem = f"kiểm {c.get('DAT', 0) + c.get('KHONG_DAT', 0)} mục: đạt {c.get('DAT', 0)}, KHÔNG ĐẠT {c.get('KHONG_DAT', 0)}; chưa kiểm vì thiếu số liệu {c.get('CHUA_KIEM', 0)}; không áp dụng {c.get('KHONG_AP_DUNG', 0)}; tham khảo {c.get('THAM_KHAO', 0)}; khuyến nghị {c.get('KHUYEN_NGHI', 0)}"
    else: dem = 'không đọc được ma trận kết quả'
    print(f"{tt['du_an']}: {tt['so_giai_doan']} giai đoạn, {dem}; {len(tt['canh_bao'])} cảnh báo hợp lý. Kết quả ở {out}" + (f"; {len(errs)} ghi chú lỗi" if errs else ''))
    sys.exit(code)

if __name__ == '__main__':
    main()
