# -*- coding: utf-8 -*-
"""Vi du 01: thong ke mot ban ve dang mo (CHI DOC, khong sua gi).

Chay:
    python examples/01_thong-ke-ban-ve.py                                  # ban ve dang hien tren man hinh
    python examples/01_thong-ke-ban-ve.py "ten-file" [duong-dan.json]     # ban ve co ten chua "ten-file"
Ket qua: in tom tat ra man hinh va ghi file JSON vao thu muc lam viec hien hanh (hoac duong-dan.json neu truyen vao).
"""
import json
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from acadcom import Acad, read  # noqa: E402

cad = Acad()
doc = cad.find(sys.argv[1]) if len(sys.argv) > 1 else cad.active
print("Ban ve dang mo:", cad.drawings())
print("Dang doc:", doc.Name)

t = time.perf_counter()
s = read.survey(doc)
s["giay"] = round(time.perf_counter() - t, 1)

print(f"\n{s['so_doi_tuong']} doi tuong, doc het {s['giay']} giay")
print("Loai:", ", ".join(f"{k} {v}" for k, v in s["loai"][:10]))
print("Lop nhieu nhat:", ", ".join(f"{k} {v}" for k, v in s["lop"][:10]))
print("Block:", ", ".join(f"{k} {v}" for k, v in s["block"][:10]))
print("Mau chu:", " | ".join(s["chu"][:15]))

out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.cwd() / f"thong-ke-{Path(doc.Name).stem}.json"
out.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
print("\nDa ghi:", out)
