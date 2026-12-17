# -*- coding: utf-8 -*-
"""BIMCraft: status | install | uninstall. Dung goi/_chung/cai_phan_mem.py (tai portable ghim v1.0.0-pre.1, kiem SHA-256)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "_chung"))
import cai_phan_mem as cp

CFG = {
    "id": "bimcraft", "ten": "BIMCraft", "repo": "IPedrax/BIMCraft", "tag": "v1.0.0-pre.1", "tien_to": "bimcraft-",
    "exe": "bimcraft.exe", "cli": "bimcraft-cli.exe", "sums": "SHA256SUMS",
    "nhan_cai": "Tải và cài BIMCraft v1.0.0-pre.1", "nhan_go": "Gỡ BIMCraft",
    "xac_nhan_go": "Gỡ BIMCraft khỏi máy tính này? (tệp của bạn không bị xóa)",
}

if __name__ == "__main__":
    cp.chay(CFG)
