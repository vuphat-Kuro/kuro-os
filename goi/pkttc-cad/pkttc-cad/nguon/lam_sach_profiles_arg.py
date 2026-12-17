# -*- coding: utf-8 -*-
"""Loc thong tin rieng khoi tep Profile AutoCAD (.arg) truoc khi dua vao goi (kho Kuro la kho cong khai).
Giu thiet lap Options; bo lich su tep (MRU, Recent, Drawing Recovery), ten tai khoan, moi gia tri chua duong dan o dia/may rieng.
    python lam_sach_profiles_arg.py <Profiles.arg goc> <tep ra>
Tep .arg la REGEDIT4 (ANSI, CRLF): doc ghi bang latin-1 de giu nguyen tung byte cua phan khong dung toi.
"""
import re
import sys

BO_CA_KHOA = ("BlockContent\\Recent", "Drawing Recovery\\Unresolved")   # khoa chi chua lich su tep
GIU_TEN = {"MenuFile"}                                                  # LOPC tu doi sang tep giao dien cua may dang chay
RIENG = re.compile(r"[A-Za-z]:\\\\|%UserProfileFolder%|\\\\\\\\", re.I)  # o dia, thu muc nguoi dung, duong dan mang
HEX = re.compile(r"^hex(?:\((\d+)\))?:(.*)$", re.S)


def giai_hex(data):
    """hex(2)/hex(7)/hex: -> chuoi de soi duong dan (khong sua gia tri)."""
    m = HEX.match(data)
    if not m:
        return data
    try:
        b = bytes(int(x, 16) for x in re.sub(r"[\\\s]", "", m.group(2)).split(",") if x)
    except ValueError:
        return data
    return (b.decode("latin-1") + " " + b.decode("utf-16-le", "replace")).replace("\\", "\\\\")


def lam_sach(text):
    out, bo, khoa, i = [], [], "", 0
    lines = text.split("\r\n")
    while i < len(lines):
        ln = lines[i]
        j = i
        while lines[j].endswith("\\") and j + 1 < len(lines) and not lines[j].rstrip().endswith('"'):   # gia tri hex nhieu dong
            j += 1
        khoi = lines[i:j + 1]
        i = j + 1
        m = re.match(r"\[[^\]]*\\Profiles\\[^\\\]]+\\?(.*)\]$", ln)
        if m:
            khoa = m.group(1)
            out.extend(khoi)
            continue
        v = re.match(r'^"([^"]*)"=(.*)$', "".join(khoi), re.S)
        if not v:
            out.extend(khoi)
            continue
        ten, data = v.group(1), v.group(2)
        if any(khoa.endswith(k) for k in BO_CA_KHOA) or (khoa == "" and ten == "UserName"):
            bo.append((khoa, ten))
        elif ten == "ACAD" and khoa == "General":
            giu = [x for x in data.strip('"').split(";") if x.startswith(("%RoamableRootFolder%", "%InstallFolder%"))]
            out.append('"ACAD"="%s;"' % ";".join(giu))
        elif ten not in GIU_TEN and RIENG.search(giai_hex(data)):
            bo.append((khoa, ten))
        else:
            out.extend(khoi)
    moi = "\r\n".join(out)
    # Hai khoi XML cuoi tep (__BEGIN_..._STORAGE_R16__): bo danh sach tep vua mo va duong dan xem truoc o thu muc Temp cua tai khoan cu
    moi, n1 = re.subn(r"<MRU_FILE\b[^>]*?/>|<MRU_FILE\b[^>]*>.*?</MRU_FILE>", "", moi, flags=re.S)
    moi, n2 = re.subn(r"<Preview>[A-Za-z]:\\[^<]*</Preview>", "<Preview></Preview>", moi)
    return moi, bo + [("XML", "MRU_FILE")] * n1 + [("XML", "Preview")] * n2


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    text = open(src, "rb").read().decode("latin-1")
    moi, bo = lam_sach(text)
    con = [l[:120] for l in moi.split("\r\n") if not l.startswith('"MenuFile"=')
           and (RIENG.search(giai_hex(l.split("=", 1)[-1])) or re.search(r"(?<![A-Za-z])[A-Za-z]:\\", l))]
    assert not con, "Con gia tri chua duong dan rieng: %s" % con[:5]
    assert moi.startswith("REGEDIT4") and moi.count("[") == text.count("["), "Hong cau truc tep .arg"
    open(dst, "wb").write(moi.encode("latin-1"))
    print("da bo %d gia tri (%d khoa); con %d dong" % (len(bo), len({k for k, _ in bo}), moi.count("\r\n")))
