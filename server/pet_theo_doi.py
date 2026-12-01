"""Theo dõi tệp mới trong thư mục dự án đang mở để Kuro pet báo (specs/006).

Quét `01_TAI_LIEU/` (đầu vào của dự án chuẩn Kuro); dự án không có thư mục đó thì quét gốc dự án 1 cấp. Chỉ tệp hồ sơ,
chỉ tệp đã đứng yên qua 2 lần quét (chép xong). Không quét dự án trên kho mạng công ty: nặng và là kho chỉ đọc.
"""
from pathlib import Path

import config

DUOI = {".pdf", ".dwg", ".dxf", ".xls", ".xlsx", ".xlsm", ".doc", ".docx", ".jpg", ".jpeg", ".png", ".ifc", ".rvt",
        ".csv", ".zip", ".rar", ".7z"}
TOI_DA = 3000   # số mục duyệt tối đa mỗi lần quét


class TheoDoi:
    def __init__(self):
        self.goc = None
        self.da_thay: dict[str, tuple] = {}   # tệp đã biết -> (cỡ, giờ sửa)
        self.cho: dict[str, tuple] = {}       # tệp mới thấy 1 lần, chờ lần sau xem đã chép xong chưa

    def _ds(self, goc: Path) -> dict[str, tuple]:
        tl = goc / "01_TAI_LIEU"
        out = {}
        for i, f in enumerate(tl.rglob("*") if tl.is_dir() else goc.iterdir()):
            if i > TOI_DA:
                break
            try:
                if f.suffix.lower() in DUOI and not f.name.startswith(("~$", ".")) and f.is_file():
                    st = f.stat()
                    out[str(f)] = (st.st_size, st.st_mtime)
            except OSError:
                continue
        return out

    def quet(self, goc) -> list[str]:
        """Tệp mới đã chép xong kể từ lần quét trước. Lần đầu hoặc vừa đổi dự án thì chỉ ghi nhận, không báo."""
        goc = Path(goc)
        if not goc.is_dir() or config.la_kho_mang(goc):
            self.goc = None
            return []
        hien = self._ds(goc)
        if self.goc != goc:
            self.goc, self.da_thay, self.cho = goc, hien, {}
            return []
        moi = []
        for p, v in hien.items():
            if p in self.da_thay:
                continue
            if self.cho.get(p) == v:
                moi.append(p)
                self.da_thay[p] = v
                del self.cho[p]
            else:
                self.cho[p] = v
        for p in [p for p in self.da_thay if p not in hien]:   # tệp đã xoá/đổi tên: quên, lần sau xuất hiện lại thì báo
            del self.da_thay[p]
        return sorted(moi)
