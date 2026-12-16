# -*- coding: utf-8 -*-
"""Boc va soat bang ke vat tu (bang co cot Mo ta, Day, Rong, Dai, So luong, KL chi tiet, KL tong)."""
from __future__ import annotations

import re

RHO_STEEL = 7.85e-6  # kg/mm3 (7850 kg/m3)


def _num(s):
    s = (s or "").replace("bộ", "").replace("set", "").replace(",", ".").strip()
    try:
        return float(s)
    except ValueError:
        return None


def _find_cols(header_rows: list[list[str]]) -> dict | None:
    """Tim vi tri cot theo ten tieu de (gop 2 dong tieu de dau). Khong du cot thi None."""
    ncol = len(header_rows[0])
    joined = [" ".join(r[c] for r in header_rows).lower() for c in range(ncol)]
    want = {"mo_ta": ("mô tả", "description"), "day": ("dày", "thick"), "rong": ("rộng", "wide"),
            "dai": ("dài", "long"), "sl": ("số lượng", "q'ty", "qty"), "kct": ("chi tiết", "part"),
            "ktg": ("tổng", "total")}
    cols = {}
    for key, names in want.items():
        for c, h in enumerate(joined):
            if any(n in h for n in names) and c not in cols.values():
                cols[key] = c
                break
    return cols if {"mo_ta", "sl", "kct", "ktg"} <= cols.keys() else None


def check_table(rows: list[list[str]], rho: float = RHO_STEEL, tol_pct: float = 1.0) -> dict:
    """Soat mot bang ke. Tra ve cac dong da doc, tong ghi, tong cong lai va danh sach nhan xet.

    Bang ke duoc nhan ra nho 2 dong tieu de dau co cac chu: Mo ta, So luong, Chi tiet, Tong
    (them Day, Rong, Dai de tinh lai khoi luong tam thep PL).
    """
    if len(rows) < 3:
        return {"la_bang_ke": False}
    cols = _find_cols(rows[:2])
    if not cols:
        return {"la_bang_ke": False}
    items, notes, total_written, total_sum = [], [], None, 0.0
    for ri, r in enumerate(rows[2:], start=3):
        first = r[0].lower()
        if first.startswith(("tổng", "total")):
            total_written = next((_num(x) for x in reversed(r) if _num(x) is not None), None)
            continue
        if first.startswith(("bảng kê", "this table", "ghi chú")):
            continue
        get = lambda k: r[cols[k]] if k in cols else ""
        mt = get("mo_ta")
        if not mt:
            continue
        d, w, l = _num(get("day")), _num(get("rong")), _num(get("dai"))
        n, ct, tg = _num(get("sl")), _num(get("kct")), _num(get("ktg"))
        if tg:
            total_sum += tg
        calc, nx = None, []
        mtn = mt.replace(" ", "")
        if mtn.upper().startswith("PL") and d and w and l and "%%C" not in mtn.upper():
            calc = d * w * l * rho
            m = re.match(r"PL(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)", mtn, re.I)
            if m and [float(v) for v in m.groups()] != [d, w, l]:
                nx.append(f"Mô tả {mt} khác cột quy cách {d:g}x{w:g}x{l:g}")
            if ct is not None and abs(ct - calc) > max(0.05, tol_pct / 100 * calc):
                lech = ct - calc
                why = " (nhỏ hơn: có thể đã trừ lỗ, vát góc)" if lech < 0 else ""
                nx.append(f"KL chi tiết ghi {ct:.2f}, tính lại {calc:.2f} kg, lệch {lech:+.2f}{why}")
        if n and ct and tg and abs(tg - n * ct) > n * 0.006 + 0.02:
            nx.append(f"Tổng {tg:.2f} khác SL x KL chi tiết = {n * ct:.2f}")
        items.append({"dong": ri, "mo_ta": mt, "day": d, "rong": w, "dai": l, "sl": n, "kct": ct, "ktg": tg,
                      "tinh_lai": calc, "nhan_xet": "; ".join(nx)})
        notes += [(ri, mt, x) for x in nx]
    if total_written is not None and abs(total_written - total_sum) > 0.05:
        notes.append(("-", "Dòng tổng", f"Tổng ghi {total_written:.2f}, cộng các dòng {total_sum:.2f}"))
    return {"la_bang_ke": True, "items": items, "tong_ghi": total_written, "tong_cong": total_sum, "nhan_xet": notes}
