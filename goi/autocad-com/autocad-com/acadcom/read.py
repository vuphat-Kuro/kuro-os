# -*- coding: utf-8 -*-
"""Doc ban ve qua COM (chi doc, khong sua gi): thong ke, chu, bang, khung ten."""
from __future__ import annotations

import collections
import re

from .core import retry


def clean_mtext(s: str) -> str:
    """Bo ma dinh dang MText (\\fArial...;  \\H2x;  \\P  {}) chi giu chu."""
    s = re.sub(r"\\[A-Za-z][^;\\{}]*;", "", s or "")
    s = s.replace("{", "").replace("}", "").replace("\\P", " ")
    return " ".join(s.split())


def survey(doc, max_texts: int = 300) -> dict:
    """Dem doi tuong theo loai, lop, block; lay mau chu. Moi doi tuong ton khoang 2-4 ms."""
    ms = retry(lambda: doc.ModelSpace)
    n = retry(lambda: ms.Count)
    types, layers, blocks = collections.Counter(), collections.Counter(), collections.Counter()
    texts = []
    for i in range(n):
        o = retry(lambda: ms.Item(i))
        on = o.ObjectName
        types[on] += 1
        layers[o.Layer] += 1
        if on in ("AcDbText", "AcDbMText") and len(texts) < max_texts:
            s = clean_mtext(o.TextString)
            if s:
                texts.append(s)
        elif on == "AcDbBlockReference":
            blocks[o.EffectiveName] += 1
    return {"ten": doc.Name, "so_doi_tuong": n, "loai": types.most_common(), "lop": layers.most_common(),
            "block": blocks.most_common(), "chu": list(dict.fromkeys(texts))}


def tables(doc) -> list[dict]:
    """Moi AcDbTable trong Model: handle, diem chen, noi dung tung o (da bo dinh dang)."""
    ms = retry(lambda: doc.ModelSpace)
    out = []
    for i in range(retry(lambda: ms.Count)):
        o = retry(lambda: ms.Item(i))
        if o.ObjectName != "AcDbTable":
            continue
        p = o.InsertionPoint
        rows = [[clean_mtext(o.GetText(r, c)) for c in range(o.Columns)] for r in range(o.Rows)]
        out.append({"handle": o.Handle, "x": p[0], "y": p[1], "rows": rows})
    return out


def title_blocks(doc, block_names: tuple[str, ...]) -> list[dict]:
    """Khung ten la block co thuoc tinh: tra ve khung bao va cac thuoc tinh (tag -> gia tri)."""
    ms = retry(lambda: doc.ModelSpace)
    out = []
    for i in range(retry(lambda: ms.Count)):
        o = retry(lambda: ms.Item(i))
        if o.ObjectName != "AcDbBlockReference" or o.EffectiveName not in block_names:
            continue
        mn, mx = o.GetBoundingBox()
        attrs = {a.TagString: a.TextString for a in o.GetAttributes()} if o.HasAttributes else {}
        out.append({"block": o.EffectiveName, "bbox": (mn[0], mn[1], mx[0], mx[1]), "attrs": attrs})
    return out


def frame_of(x: float, y: float, frames: list[dict]):
    """Khung ten chua diem (x, y), khong co thi None."""
    for f in frames:
        x0, y0, x1, y1 = f["bbox"]
        if x0 <= x <= x1 and y0 <= y <= y1:
            return f
    return None
