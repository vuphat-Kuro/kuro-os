# -*- coding: utf-8 -*-
"""Do toc do COM tren may cua ban: ve N duong roi doc lai, trong mot ban ve moi.

Chay: python benchmark/do-toc-do.py [N]     (mac dinh N = 200)
Tuy chon: dat bien moi truong AUTOCAD_MCP_SRC tro toi thu muc src cua autocad-mcp
(vi du F:/vn-autocad-claude/src) de do them backend file IPC cua MCP tren cung may.
"""
import asyncio
import os
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from acadcom import Acad, retry  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
cad = Acad()
cad.new_drawing()
ms = cad.ms

t = time.perf_counter()
for i in range(N):
    cad.line(0, i * 10, 1000, i * 10)
com_ve = time.perf_counter() - t

t = time.perf_counter()
n = retry(lambda: ms.Count)
for i in range(n):
    retry(lambda: ms.Item(i)).Layer
com_doc = time.perf_counter() - t
print(f"COM: ve {N} duong {com_ve:.2f} s ({com_ve / N * 1000:.1f} ms/duong); doc {n} doi tuong {com_doc / n * 1000:.1f} ms/doi tuong")

src = os.environ.get("AUTOCAD_MCP_SRC")
if src:
    sys.path.insert(0, src)
    from autocad_mcp.backends.file_ipc import FileIPCBackend

    async def mcp():
        b = FileIPCBackend()
        r = await b.initialize()
        if not r.ok:
            print("MCP khong khoi dong duoc:", r.error)
            return
        k = 20
        t = time.perf_counter()
        for i in range(k):
            await b.create_line(2000, i * 10, 3000, i * 10)
        one = time.perf_counter() - t
        cmds = [{"command": "create-line", "params": {"x1": 4000, "y1": i * 10, "x2": 5000, "y2": i * 10}} for i in range(N)]
        t = time.perf_counter()
        await b.batch(cmds)
        bt = time.perf_counter() - t
        print(f"MCP tung lenh: {k} duong {one:.2f} s ({one / k * 1000:.0f} ms/duong)")
        print(f"MCP batch: {N} duong {bt:.2f} s ({bt / N * 1000:.1f} ms/duong)")

    asyncio.run(mcp())
    xs = [round(retry(lambda: ms.Item(i)).StartPoint[0]) for i in range(retry(lambda: ms.Count))]
    print("Kiem tra so duong thuc ve:", {x: xs.count(x) for x in sorted(set(xs))})
