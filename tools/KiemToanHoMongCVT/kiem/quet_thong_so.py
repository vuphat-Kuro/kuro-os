# -*- coding: utf-8 -*-
"""Quét độ nhạy từng thông số đầu vào: đổi MỘT thông số mỗi lần (số: tăng 10%; cao độ: nâng 0,5 m; ô chọn: đổi sang lựa chọn khác), chạy lại chương trình,
rồi ghi (1) chương trình có giữ giá trị đó không hay tự ghi đè, (2) nhóm mục kiểm nào đổi và đổi bao nhiêu, (3) với từng mục KHÔNG ĐẠT: thông số nào kéo tỷ số xuống nhiều nhất.

Dùng để lập bảng "thông số nào chỉnh được, ảnh hưởng mục nào" bằng số đo thật trên chính bộ số của dự án, trước khi đề xuất hướng điều chỉnh.
Chỉ đo, không sửa tệp vào, không tự chọn phương án. Mỗi lần thử độc lập với nhau (không cộng dồn).

Chạy:  python quet_thong_so.py [--config du_an.json] --out <thư mục>      (bộ T11: khoảng 3 đến 6 phút)
Kết quả: quet_thong_so.md (ba bảng), quet_thong_so.json (số thô)."""
import argparse, copy, glob, json, os, re, sys, time
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__)); GOI = os.path.dirname(HERE)
sys.path.insert(0, GOI)
from chay_kiem_toan import _bang, vn, _ngan

BO_QUA = re.compile(r'^(project|coords|fem_state|input_sources|midas_override|piles|stages_custom|schema_version|snapshot_version)(\.|$)|\.(fem_nodes|king_post_nodes|all_grid_nodes|selected_king_posts)(\.|$)')
CAO_DO = re.compile(r'(^|\.)(el|el_[a-z_]+|top|bot|mntc|mnn|mn_gd1|mn_max)$')
JS_CHAY = r"""t => { try { currentConfig = normalizeAndMigrateConfig(JSON.parse(t)); syncConfigToForm(); runCalculation();
  return { cfg: JSON.stringify(currentConfig), rows: v18Rows().map(x => [x.grp, x.item, x.stage, x.kind, (typeof x.ratio === 'number' && isFinite(x.ratio)) ? x.ratio : null, !!x.ok]) }; } catch (e) { return { loi: String(e) }; } }"""

def la(o, d=''):
    if isinstance(o, dict):
        for k, v in o.items(): yield from la(v, f'{d}.{k}' if d else str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from la(v, f'{d}.{i}')
    else: yield d, o

def lay(o, d):
    try:
        for k in d.split('.'): o = o[int(k)] if isinstance(o, list) else o[k]
    except (KeyError, IndexError, ValueError): return '(chương trình bỏ trường này)'
    return o

def dat(o, d, v):
    ks = d.split('.')
    for k in ks[:-1]: o = o[int(k)] if isinstance(o, list) else o[k]
    if isinstance(o, list): o[int(ks[-1])] = v
    else: o[ks[-1]] = v

def gia_tri_thu(d, v):
    """Giá trị thử cho một lá; None = không quét."""
    k = d.split('.')[-1]
    if isinstance(v, bool): return not v
    if isinstance(v, (int, float)):
        if CAO_DO.search(d): return round(v + 0.5, 6)
        if isinstance(v, int) and re.match(r'^(n_|nx$|ny$|corner_brace_count|strut_._num)', k): return v + 2
        return round(v * 1.1, 9) if abs(v) > 1e-12 else 0.1
    if isinstance(v, str):
        if d == 'sheet_pile.type': return 'FSP_VL' if v != 'FSP_VL' else 'Larsen_IV'
        if d == 'sheet_pile.steel_grade': return 'SY390' if v != 'SY390' else 'SY295'
        if d == 'sheet_pile.strut_grade': return 'manual' if v != 'manual' else 'SS400'
        if d == 'geometry.plan_shape': return 'circle' if v != 'circle' else 'rect'
        if k == 'type_group': return 'cohesionless' if v == 'cohesive' else 'cohesive'
        if k == 'sand_class': return 'coarse' if v != 'coarse' else 'silty'
        if k.endswith('_connection'): return 'hinged' if v != 'hinged' else 'rigid'
        if k.endswith('_orient'): return 'nam' if v == 'dung' else 'dung'
        if k.endswith('profile') and re.match(r'^(2x)?H\d', v): return 'H350x350' if 'H350x350' not in v else 'H300x300'
    return None

def khoa(r): return (r[0], re.sub(r'\s*\([^)]*\)', '', r[1]), r[2])

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config'); ap.add_argument('--out', required=True); ap.add_argument('--html'); ap.add_argument('--loc', help='chỉ quét các đường dẫn khớp biểu thức chính quy này')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    html = a.html or sorted(glob.glob(os.path.join(GOI, 'chuong_trinh', '*.html')))[-1]
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try: b = p.chromium.launch(headless=True)
        except Exception: b = p.chromium.launch(headless=True, channel='msedge')
        pg = b.new_context(accept_downloads=False).new_page()
        pg.goto('file:///' + os.path.abspath(html).replace('\\', '/')); pg.wait_for_function("typeof runCalculation === 'function' && typeof mctBuild === 'function'", timeout=60000)
        if a.config: goc_txt = open(a.config, encoding='utf-8-sig').read()
        else: pg.evaluate('() => runCalculation()'); goc_txt = pg.evaluate('() => JSON.stringify(currentConfig)')
        r0 = pg.evaluate(JS_CHAY, goc_txt)
        if 'loi' in r0: print('Bộ số gốc không chạy được:', r0['loi']); sys.exit(1)
        goc = json.loads(r0['cfg']); m0 = {khoa(r): r for r in r0['rows']}       # gốc = bộ số chương trình thực dùng (đã tự nhất quán)
        ds = [(d, v) for d, v in la(goc) if not BO_QUA.search(d) and (not a.loc or re.search(a.loc, d))]
        kq, t0 = [], time.time()
        for i, (d, v) in enumerate(ds):
            thu = gia_tri_thu(d, v)
            if thu is None: kq.append({'duong': d, 'goc': v, 'trang_thai': 'khong_quet'}); continue
            c = copy.deepcopy(goc); dat(c, d, thu); r = pg.evaluate(JS_CHAY, json.dumps(c, ensure_ascii=False))
            if 'loi' in r: kq.append({'duong': d, 'goc': v, 'thu': thu, 'trang_thai': 'loi', 'loi': r['loi'][:160]}); continue
            dung = lay(json.loads(r['cfg']), d); m1 = {khoa(x): x for x in r['rows']}
            nhom, doi_tt, chi_tiet = {}, 0, {}
            for kk in set(m0) | set(m1):
                x, y = m0.get(kk), m1.get(kk)
                if x is None or y is None: nhom.setdefault(kk[0], 0.0); doi_tt += 1; continue
                dts = (y[4] - x[4]) if (x[4] is not None and y[4] is not None) else (0.0 if x[4] is y[4] else float('nan'))
                if abs(dts) > 1e-6 or dts != dts or x[5] != y[5] or x[3] != y[3]:
                    nhom[kk[0]] = max(nhom.get(kk[0], 0.0), abs(dts) if dts == dts else 9.99); chi_tiet['|'.join(map(str, kk))] = [x[4], y[4], x[5], y[5]]
                    if x[5] != y[5]: doi_tt += 1
            kq.append({'duong': d, 'goc': v, 'thu': thu, 'dung': dung, 'trang_thai': 'ghi_de' if not _bang(dung, thu) else ('co_anh_huong' if nhom else 'khong_anh_huong'), 'nhom': nhom, 'doi_trang_thai': doi_tt, 'chi_tiet': chi_tiet})
            if (i + 1) % 20 == 0: print(f'  {i + 1}/{len(ds)} thông số, {time.time() - t0:.0f} s')
        rz = pg.evaluate(JS_CHAY, goc_txt); sach = 'loi' not in rz and {khoa(r): r for r in rz['rows']} == m0     # chạy lại bộ gốc: phải ra đúng như đầu
        b.close()
    json.dump({'goc_khong_doi_sau_quet': sach, 'ket_qua': kq}, open(os.path.join(a.out, 'quet_thong_so.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ten = {'ghi_de': 'BỊ GHI ĐÈ', 'co_anh_huong': 'chỉnh được, có ảnh hưởng', 'khong_anh_huong': 'chỉnh được, không đổi kết quả trên bộ số này', 'khong_quet': 'không quét (ô chữ, bố trí)', 'loi': 'LỖI khi thử'}
    L = ['# Quét độ nhạy thông số đầu vào', '', f"- Bộ số: `{a.config or 'mặc định của chương trình'}`; chương trình: `{os.path.basename(html)}`; ngày quét: {time.strftime('%Y-%m-%d %H:%M')}.",
         '- Cách thử: mỗi lần đổi một thông số (số tăng 10%, cao độ nâng 0,5 m, ô chọn đổi sang lựa chọn khác), các lần thử độc lập với nhau.',
         f"- Kiểm trạng thái: chạy lại bộ gốc sau khi quét {'ra đúng kết quả ban đầu' if sach else 'KHÔNG ra kết quả ban đầu (bảng dưới không tin được)'}.",
         '- "Không đổi kết quả" chỉ đúng với bộ số này: thông số có điều kiện (nhóm cát, nền yếu, phụ tải...) có thể ảnh hưởng ở bộ số khác.', '',
         '## 1. Từng thông số: chương trình có dùng không, đổi nhóm kiểm nào', '', '| Thông số | Giá trị gốc | Giá trị thử | Trạng thái | Nhóm kiểm bị đổi (mức đổi tỷ số lớn nhất) | Mục đổi đạt/không đạt |', '|---|---|---|---|---|---|']
    for x in kq:
        nh = '; '.join(f"{k} ({vn(v)})" for k, v in sorted((x.get('nhom') or {}).items(), key=lambda t: -t[1]))
        tt = ten[x['trang_thai']] + (f": chương trình dùng {_ngan(x['dung'], 30)}" if x['trang_thai'] == 'ghi_de' else '') + (f": {x['loi']}" if x['trang_thai'] == 'loi' else '')
        L.append(f"| `{x['duong']}` | {_ngan(x['goc'], 40)} | {_ngan(x.get('thu'), 40) if 'thu' in x else ''} | {tt} | {nh} | {x.get('doi_trang_thai') or ''} |")
    kd = [kk for kk, r in m0.items() if r[3] == 'check' and not r[5]]
    L += ['', '## 2. Với từng mục KHÔNG ĐẠT của bộ gốc: thông số nào kéo tỷ số xuống nhiều nhất', '',
          'Âm là giảm tỷ số (có lợi). Đây là số đo cho mức thử ở trên, không phải khuyến nghị; chỉnh thông số nào là do kỹ sư quyết.', '']
    for kk in sorted(kd, key=lambda k: -(m0[k][4] or 0)):
        key = '|'.join(map(str, kk)); ah = []
        for x in kq:
            ct = (x.get('chi_tiet') or {}).get(key)
            if ct and x['trang_thai'] == 'co_anh_huong' and ct[0] is not None and ct[1] is not None and abs(ct[1] - ct[0]) > 5e-4: ah.append((ct[1] - ct[0], x['duong'], x['goc'], x['thu'], ct[1], ct[3]))
        ah.sort()
        L += [f"### {kk[0]}, {kk[1]}" + (f", GĐ {kk[2]}" if kk[2] is not None else '') + f": tỷ số gốc {vn(m0[kk][4])}", '']
        if not ah: L += ['Không thông số nào trong phạm vi quét làm đổi tỷ số này.', '']; continue
        L += ['| Thông số | Gốc | Thử | Tỷ số mới | Đổi | Sau khi thử |', '|---|---|---|---|---|---|']
        L += [f"| `{d}` | {_ngan(g, 24)} | {_ngan(t, 24)} | {vn(ts)} | {('+' if dl > 0 else '') + vn(dl)} | {'ĐẠT' if ok else 'không đạt'} |" for dl, d, g, t, ts, ok in ah[:6] + [z for z in ah[-3:] if z not in ah[:6]]] + ['']
    open(os.path.join(a.out, 'quet_thong_so.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    dem = {}
    for x in kq: dem[x['trang_thai']] = dem.get(x['trang_thai'], 0) + 1
    print(f"Đã quét {len(kq)} thông số trong {time.time() - t0:.0f} s: " + '; '.join(f'{ten[k]}: {v}' for k, v in dem.items()) + f". Bộ gốc sau quét: {'giữ nguyên' if sach else 'ĐÃ ĐỔI'}. Kết quả ở {a.out}")

if __name__ == '__main__':
    main()
