# -*- coding: utf-8 -*-
"""Khai kết nối nền tảng Bản đồ Cầu Đường cho màn Cài đặt › Plugins của Kuro (khóa `kiem_tra` trong goi.json).
status    : trạng thái (chua_cai = chưa khai hoặc đã ngắt, da_cai = đã kết nối, loi = kết nối hỏng)
install   : mở hộp khai địa chỉ Cổng (hoặc Bản đồ chạy riêng), tài khoản, mật khẩu (điền sẵn thông tin cũ), kiểm tra rồi lưu
uninstall : ngắt kết nối, vẫn giữ thông tin đã khai để lần khai lại chỉ sửa chỗ cần sửa
In ra một dòng JSON như các gói khác (goi/_chung/cai_phan_mem.py)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ket_noi as kn  # noqa: E402

NHAN = {"nhan_cai": "Khai kết nối", "nhan_go": "Ngắt kết nối",
        "xac_nhan_go": "Ngắt kết nối Kuro với nền tảng Bản đồ Cầu Đường? Thông tin đã khai vẫn giữ để khai lại nhanh."}


def out(d: dict, code: int = 0) -> None:
    print(json.dumps({**NHAN, "ok": True, "goi_y": [], **d}, ensure_ascii=False))
    sys.exit(code)


def trang_thai(kiem_tra_that: bool = True, thong_bao: str | None = None) -> None:
    cfg = kn.doc_cau_hinh()
    if not cfg or cfg.get("ngat"):
        out({"trang_thai": "chua_cai", "goi_y": ["install"], "thong_bao": thong_bao or (
            "Chưa khai kết nối. Bấm \"Khai kết nối\" để nhập địa chỉ Cổng làm việc chung và tài khoản Cổng của bạn." if not cfg
            else f"Đã ngắt kết nối với {cfg['dia_chi']}. Bấm \"Khai kết nối\" để nối lại (thông tin cũ được điền sẵn).")})
    if not kiem_tra_that:
        out({"trang_thai": "da_cai", "thong_bao": thong_bao or f"Đã kết nối{' qua Cổng' if cfg.get('kieu') == 'cong' else ''}: {cfg.get('ho_ten') or cfg['ten_dang_nhap']} tại {cfg['dia_chi']}."})
    try:
        kq = kn.NenTang.tu_cau_hinh().kiem_tra()
    except kn.LoiNenTang as e:
        out({"ok": False, "trang_thai": "loi", "goi_y": ["install"], "thong_bao": e.thong_bao})
    except OSError as e:
        out({"ok": False, "trang_thai": "loi", "goi_y": ["install"], "thong_bao": str(e)})
    out({"trang_thai": "da_cai", "thong_bao": thong_bao or (
        f"Đã kết nối{' qua Cổng' if cfg.get('kieu') == 'cong' else ''}: {kq['ho_ten']} tại {kq['dia_chi']} (nền tảng {kq['phien_ban_nen_tang']}, {kq['so_du_an']} dự án được vào). "
        "Đổi máy chủ: Ngắt kết nối rồi Khai kết nối, sửa địa chỉ.")})


def hop_khai() -> str | None:
    """Hộp tkinter trên máy người dùng. Trả thông báo kết quả, hoặc None khi người dùng huỷ."""
    import tkinter as tk
    cfg = kn.doc_cau_hinh() or {}
    kq = {"thong_bao": None}
    goc = tk.Tk()
    goc.title("Kuro - Khai kết nối Bản đồ Cầu Đường")
    goc.attributes("-topmost", True)
    goc.resizable(False, False)
    o = {}
    for i, (k, nhan, an) in enumerate([("dia_chi", "Địa chỉ Cổng hoặc Bản đồ", False), ("ten", "Tài khoản Cổng (mã nhân viên)", False), ("mk", "Mật khẩu", True)]):
        tk.Label(goc, text=nhan, anchor="w").grid(row=i, column=0, sticky="w", padx=10, pady=4)
        o[k] = tk.Entry(goc, width=40, show="•" if an else "")
        o[k].grid(row=i, column=1, padx=10, pady=4)
    o["dia_chi"].insert(0, cfg.get("dia_chi") or "http://")
    o["ten"].insert(0, cfg.get("ten_dang_nhap") or "")
    goi_y = tk.Label(goc, text=("Để trống mật khẩu để dùng mật khẩu đã lưu." if cfg.get("mat_khau") else "Mật khẩu được mã hoá theo tài khoản Windows này.")
                     + "\nBản đồ chưa nối Cổng thì nhập địa chỉ và tài khoản Bản đồ.", fg="#555", anchor="w", justify="left")
    goi_y.grid(row=3, column=0, columnspan=2, sticky="w", padx=10)
    ket_qua = tk.Label(goc, text="", wraplength=420, justify="left", anchor="w")
    ket_qua.grid(row=4, column=0, columnspan=2, sticky="w", padx=10, pady=6)

    def doc_o():
        mk = o["mk"].get() or (kn.giai_ma(cfg["mat_khau"]) if cfg.get("mat_khau") else "")
        return o["dia_chi"].get(), o["ten"].get().strip(), mk

    def kiem_tra(luu: bool):
        try:
            dia_chi, ten, mk = doc_o()
            if not ten or not mk:
                raise ValueError("Cần tên đăng nhập và mật khẩu.")
            nt = kn.NenTang(dia_chi, ten, mk)
            k = nt.kiem_tra()
        except (kn.LoiNenTang, ValueError, OSError) as e:
            ket_qua.config(text=getattr(e, "thong_bao", str(e)), fg="#b42318")
            return
        msg = f"Đã kết nối{' qua Cổng' if nt.kieu == 'cong' else ''}: {k['ho_ten']}, nền tảng {k['phien_ban_nen_tang']}, {k['so_du_an']} dự án được vào."
        if not luu:
            ket_qua.config(text=msg, fg="#15803d")
            return
        kn.luu_cau_hinh(dia_chi, ten, mk, k["ho_ten"], nt.kieu)
        kq["thong_bao"] = msg
        goc.destroy()

    def xoa_han():
        kn.xoa_cau_hinh()
        kq["thong_bao"] = "Đã xoá thông tin kết nối đã lưu trên máy này."
        goc.destroy()

    nut = tk.Frame(goc)
    nut.grid(row=5, column=0, columnspan=2, pady=8)
    tk.Button(nut, text="Kiểm tra", command=lambda: kiem_tra(False)).pack(side="left", padx=4)
    tk.Button(nut, text="Lưu", command=lambda: kiem_tra(True)).pack(side="left", padx=4)
    if cfg:
        tk.Button(nut, text="Xoá thông tin đã lưu", command=xoa_han).pack(side="left", padx=4)
    tk.Button(nut, text="Huỷ", command=goc.destroy).pack(side="left", padx=4)
    goc.after(200, lambda: (goc.lift(), goc.focus_force(), o["dia_chi"].focus_set()))
    goc.mainloop()
    return kq["thong_bao"]


def main() -> None:
    act = sys.argv[1] if len(sys.argv) > 1 else "status"
    if act == "status":
        trang_thai()
    elif act == "install":
        try:
            msg = hop_khai()
        except Exception as e:  # noqa: BLE001 - tkinter không mở được (vd không có phiên màn hình)
            out({"ok": False, "trang_thai": "loi", "goi_y": ["install"],
                 "thong_bao": f"Không mở được hộp khai kết nối ({e}). Mở Kuro bản máy tính (không phải trên điện thoại) rồi bấm lại."}, 1)
        trang_thai(kiem_tra_that=False, thong_bao=msg) if msg else trang_thai(kiem_tra_that=False)
    elif act == "uninstall":
        kn.ngat_ket_noi()
        trang_thai(kiem_tra_that=False)
    else:
        out({"ok": False, "trang_thai": "loi", "thong_bao": f"Hành động không hỗ trợ: {act}"}, 1)


if __name__ == "__main__":
    main()
