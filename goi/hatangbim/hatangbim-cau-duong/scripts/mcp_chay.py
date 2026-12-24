# -*- coding: utf-8 -*-
"""HaTangBIM: MCP stdio (hatangbim-cli mcp). Tham so them duoc chuyen tiep: `mcp_chay.py --connect` gan vao cua so
HaTangBIM dang mo (cua so phai bat cong dieu khien), `--read-only` chi cho doc. Dung goi/_chung/cai_phan_mem.py ."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hatangbim_setup import CFG, cp  # noqa: E402

if __name__ == "__main__":
    cp.mcp_chay(CFG, "hatangbim-cli.exe", ["mcp", *sys.argv[1:]])
