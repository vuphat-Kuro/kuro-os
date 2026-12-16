# -*- coding: utf-8 -*-
"""Ket noi AutoCAD qua COM, tu thu lai khi AutoCAD ban, ham ve co ban.

Dung:
    from acadcom import Acad
    cad = Acad()                     # noi vao AutoCAD dang mo
    cad.new_drawing()                # hoac cad.find("ten-file") / cad.active
    cad.line(0, 0, 1000, 0)
"""
from __future__ import annotations

import math
import time

import pythoncom
import pywintypes
import win32com.client as wc

# AutoCAD tra cac ma nay khi dang ban (dang chay lenh, dang ve lai man hinh)
_BUSY = (-2147418111, -2147417846)  # RPC_E_CALL_REJECTED, RPC_E_SERVERCALL_RETRYLATER


def retry(fn, tries: int = 100, wait: float = 0.1):
    """Goi fn(); AutoCAD ban thi cho roi thu lai, loi khac thi nem ra ngay."""
    for _ in range(tries):
        try:
            return fn()
        except pywintypes.com_error as e:
            if e.hresult in _BUSY:
                time.sleep(wait)
                continue
            raise
    raise TimeoutError("AutoCAD ban qua lau, thu lai sau")


def vec(*c) -> wc.VARIANT:
    """Mang so thuc kieu VARIANT ma COM cua AutoCAD can cho toa do."""
    return wc.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(x) for x in c])


def objs(items) -> wc.VARIANT:
    """Mang doi tuong COM (dung cho bien hatch)."""
    return wc.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, list(items))


class Acad:
    """Mot phien lam viec voi AutoCAD dang mo."""

    def __init__(self):
        try:
            self.app = wc.GetActiveObject("AutoCAD.Application")
        except pywintypes.com_error:
            raise RuntimeError("Chua mo AutoCAD. Mo AutoCAD truoc roi chay lai.") from None
        self.doc = None
        self.ox = 0.0  # goc dich chuyen, tien ve nhieu hinh canh nhau
        self.oy = 0.0
        self.count = 0
        self._layer = None

    # ---------- chon ban ve ----------
    @property
    def active(self):
        self.doc = retry(lambda: self.app.ActiveDocument)
        return self.doc

    def drawings(self) -> list[str]:
        n = retry(lambda: self.app.Documents.Count)
        return [retry(lambda: self.app.Documents.Item(i).Name) for i in range(n)]

    def find(self, name_part: str):
        """Lay ban ve dang mo co ten chua name_part (khong phan biet hoa thuong)."""
        n = retry(lambda: self.app.Documents.Count)
        for i in range(n):
            d = retry(lambda: self.app.Documents.Item(i))
            if name_part.lower() in d.Name.lower():
                self.doc = d
                return d
        raise LookupError(f"Khong thay ban ve nao ten chua '{name_part}'. Dang mo: {self.drawings()}")

    def new_drawing(self):
        self.doc = retry(lambda: self.app.Documents.Add())
        time.sleep(1)
        self._layer = None
        self.setvar("INSUNITS", 4)  # mm
        return self.doc

    @property
    def ms(self):
        return retry(lambda: self.doc.ModelSpace)

    def setvar(self, name, value):
        retry(lambda: self.doc.SetVariable(name, value))

    def text_font(self, font: str = "Arial"):
        """Font TrueType de hien dung tieng Viet co dau."""
        retry(lambda: self.doc.ActiveTextStyle.SetFont(font, False, False, 0, 0))

    # ---------- lop ----------
    def layer(self, name: str, color: int = 7, linetype: str = "Continuous", lineweight: int | None = None):
        """Tao (neu chua co) va dat lop hien hanh. lineweight theo 1/100 mm: 25, 40, 50..."""
        try:
            L = retry(lambda: self.doc.Layers.Item(name))
        except pywintypes.com_error:
            L = retry(lambda: self.doc.Layers.Add(name))
            retry(lambda: setattr(L, "color", color))
            if linetype != "Continuous":
                self.load_linetype(linetype)
                retry(lambda: setattr(L, "Linetype", linetype))
            if lineweight:
                retry(lambda: setattr(L, "Lineweight", lineweight))
        if self._layer != name:
            retry(lambda: setattr(self.doc, "ActiveLayer", L))
            self._layer = name
        return L

    def load_linetype(self, name: str):
        try:
            retry(lambda: self.doc.Linetypes.Load(name, "acadiso.lin"))
        except pywintypes.com_error:
            pass  # da co san

    # ---------- ve ----------
    def _p(self, x, y):
        return vec(x + self.ox, y + self.oy, 0)

    def _done(self, e):
        self.count += 1
        return e

    def line(self, x1, y1, x2, y2):
        return self._done(retry(lambda: self.ms.AddLine(self._p(x1, y1), self._p(x2, y2))))

    def pline(self, pts, closed=False):
        flat = []
        for x, y in pts:
            flat += [x + self.ox, y + self.oy]
        p = retry(lambda: self.ms.AddLightWeightPolyline(vec(*flat)))
        if closed:
            retry(lambda: setattr(p, "Closed", True))
        return self._done(p)

    def rect(self, x0, y0, x1, y1):
        return self.pline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], closed=True)

    def circle(self, x, y, r):
        return self._done(retry(lambda: self.ms.AddCircle(self._p(x, y), r)))

    def arc(self, x, y, r, a0, a1):
        """Cung tron, goc bang radian, ve nguoc chieu kim dong ho tu a0 toi a1."""
        return self._done(retry(lambda: self.ms.AddArc(self._p(x, y), r, a0, a1)))

    def ellipse(self, x, y, major_x, major_y, ratio):
        return self._done(retry(lambda: self.ms.AddEllipse(self._p(x, y), vec(major_x, major_y, 0), ratio)))

    def text(self, s, x, y, h=250, rot=0.0, center=True):
        t = retry(lambda: self.ms.AddText(s, self._p(x, y), h))
        if center:
            retry(lambda: setattr(t, "Alignment", 10))  # giua
            retry(lambda: setattr(t, "TextAlignmentPoint", self._p(x, y)))
        if rot:
            retry(lambda: setattr(t, "Rotation", rot))
        return self._done(t)

    def dim(self, x1, y1, x2, y2, tx, ty):
        return self._done(retry(lambda: self.ms.AddDimAligned(self._p(x1, y1), self._p(x2, y2), self._p(tx, ty))))

    def solid_hatch(self, loops):
        """To dac mot vung: loops[0] la bien ngoai, cac loop sau la lo. Moi loop la list (x, y)."""
        tmp = [self.pline(l, closed=True) for l in loops]
        h = retry(lambda: self.ms.AddHatch(1, "SOLID", False))
        retry(lambda: h.AppendOuterLoop(objs([tmp[0]])))
        for t in tmp[1:]:
            retry(lambda: h.AppendInnerLoop(objs([t])))
        retry(lambda: h.Evaluate())
        for t in tmp:
            retry(lambda: t.Delete())
        self.count -= len(tmp)
        return self._done(h)

    def arrow(self, pts, head=200):
        """Duong mui ten, dau mui o diem cuoi."""
        self.pline(pts)
        (xa, ya), (xb, yb) = pts[-2], pts[-1]
        L = math.hypot(xb - xa, yb - ya)
        ux, uy = (xb - xa) / L, (yb - ya) / L
        h = self.pline([(xb - ux * head * 1.6, yb - uy * head * 1.6), (xb, yb)])
        retry(lambda: h.SetWidth(0, head, 0))

    def zoom(self, x0, y0, x1, y1):
        retry(lambda: self.app.ZoomWindow(vec(x0, y0, 0), vec(x1, y1, 0)))

    def zoom_all(self):
        retry(lambda: self.app.ZoomExtents())
