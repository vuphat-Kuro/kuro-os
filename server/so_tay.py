# -*- coding: utf-8 -*-
"""Sổ tay kiểu Obsidian (specs/008): đọc kho ghi chú Markdown, tách [[liên kết]], #thẻ, dựng liên kết ngược cho giao diện;
đọc/ghi ghi chú an toàn. Ba kho: não Kuro, dự án đang mở, kho Obsidian riêng (KURO_OBSIDIAN_VAULT).

Phân giải [[tên]] như Obsidian: khớp đường dẫn tương đối, không thì khớp tên tệp (không phân biệt hoa thường); trùng tên
thì ưu tiên cùng thư mục với ghi chú đang trỏ, rồi đường dẫn ngắn nhất.
"""
import hashlib
import os
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

import config

TOI_DA, DO_SAU, TEP_TOI_DA = 3000, 8, 2_000_000   # số ghi chú, độ sâu thư mục, byte mỗi tệp
BO_QUA = {"node_modules", "__pycache__", "DuAn_KhoiTao"}   # cộng mọi thư mục bắt đầu bằng "." (.obsidian, .git, .trash...);
# DuAn_KhoiTao: dự án mặc định nằm trong não, là kho "Dự án đang mở" riêng, không tính vào não
WIKI = re.compile(r"!?\[\[([^\]\|#\n]*)(?:#[^\]\|\n]*)?(?:\|[^\]\n]*)?\]\]")
# [chữ](a b.md), [chữ](<a b.md>), [chữ](a%20b.md#mục)
MD_LINK = re.compile(r"\]\(<?([^)<>#\n]+?\.md)>?(?:#[^)]*)?\)", re.I)
THE = re.compile(r"(?<![\w&#/])#([^\W\d_][\w/-]*)", re.U)
KHOI_MA = re.compile(r"```.*?```|`[^`\n]*`", re.S)
NGAY_FM = re.compile(r"^(?:created|date|ngay|ngay_tao):\s*['\"]?(\d{4}-\d{2}-\d{2})", re.M)
_cache: dict[str, tuple[int, dict]] = {}          # đường dẫn tuyệt đối -> (mtime_ns, phân tích)


class XungDot(Exception):
    """Tệp đã bị đổi (vd AI vừa ghi ký ức) từ lúc người dùng mở để sửa."""


def kho_ds() -> list[dict]:
    """Não hiện hành, dự án đang mở, các thư mục làm việc gần đây trên máy (id ws-<băm>), kho Obsidian riêng."""
    import engine   # nhập muộn: engine nhập nhiều module nặng
    ds = [{"id": "nao", "ten": f"Não hiện hành ({config.BRAIN.name})", "goc": str(config.BRAIN)},
          {"id": "du_an", "ten": "Dự án đang mở", "goc": str(engine.active_workspace_dir())}]
    da = {str(Path(k["goc"]).resolve()).lower() for k in ds}
    for r in engine.get_workspaces_config().get("recent") or []:
        p = str(r.get("path") or "").strip() if isinstance(r, dict) else ""
        # bỏ kho mạng (kể cả thư mục NGHIA): quét đệ quy qua mạng chậm và trái luật tra cứu kho công ty
        if not p or config._chuan_hoa_unc(p).startswith("\\\\") or not Path(p).is_dir():
            continue
        rp = str(Path(p).resolve())
        if rp.lower() not in da:
            da.add(rp.lower())
            ds.append({"id": "ws-" + hashlib.sha1(rp.lower().encode("utf-8")).hexdigest()[:8],
                       "ten": r.get("name") or Path(rp).name, "goc": rp})
    v = os.getenv("KURO_OBSIDIAN_VAULT", "").strip().strip('"')
    if v and Path(v).is_dir():
        ds.append({"id": "obsidian", "ten": "Obsidian của tôi", "goc": v})
    return ds


def goc(kho: str) -> Path:
    if kho == "nao":   # đường nóng: tra ký ức mỗi câu hỏi, khỏi dựng cả danh sách kho
        return config.BRAIN.resolve()
    for k in kho_ds():
        if k["id"] == kho:
            return Path(k["goc"]).resolve()
    raise ValueError(f"Không có kho '{kho}'.")


def _quet(g: Path) -> tuple[list[str], bool]:
    """Đường dẫn tương đối (dấu /) các tệp .md, tối đa TOI_DA tệp, độ sâu DO_SAU. Trả (danh sách, có bị cắt)."""
    out, cat = [], False
    for r, ds, fs in os.walk(g):
        sau = len(Path(r).relative_to(g).parts)
        ds[:] = sorted(d for d in ds if not d.startswith(".") and d not in BO_QUA and sau < DO_SAU)
        for f in sorted(fs):
            if f.lower().endswith(".md"):
                if len(out) >= TOI_DA:
                    return out, True
                out.append((Path(r) / f).relative_to(g).as_posix())
    return out, cat


def _phan_tich(p: Path) -> dict:
    """Tiêu đề, thẻ, liên kết thô [(đích, dòng trích)] của một ghi chú (đệm theo mtime)."""
    st = p.stat()
    k = str(p)
    if k in _cache and _cache[k][0] == st.st_mtime_ns:
        return _cache[k][1]
    txt = p.read_text(encoding="utf-8", errors="replace") if st.st_size <= TEP_TOI_DA else ""
    sach = KHOI_MA.sub("", txt)
    tieu_de = next((d[2:].strip() for d in sach.splitlines() if d.startswith("# ")), "") or p.stem
    the = set(THE.findall(sach))
    m = re.match(r"---\n(.*?)\n---", txt, re.S)
    if m:   # frontmatter tags: [a, b] hoặc danh sách gạch đầu dòng
        tm = re.search(r"^tags:\s*(.*(?:\n\s*-\s*.*)*)", m.group(1), re.M)
        if tm:
            the |= {t.strip(" []'\"#") for t in re.split(r"[,\n]|\s-\s", tm.group(1)) if t.strip(" []'\"#-")}
    lk = []
    for dong in sach.splitlines():
        for x in WIKI.findall(dong):
            if x.strip():
                lk.append(("w", x.strip(), dong.strip()[:160]))
        for x in MD_LINK.findall(dong):
            lk.append(("m", unquote(x), dong.strip()[:160]))
    # ngày sinh ghi chú cho thanh thời gian Bộ não: sớm nhất của created/date trong frontmatter, ngày tạo tệp, ngày sửa
    # (clone git đặt ngày tạo tệp = ngày clone, nên frontmatter đi trước)
    ngay = []
    for x in (NGAY_FM.findall(m.group(1)) if m else []):
        try:
            ngay.append(datetime.strptime(x, "%Y-%m-%d").timestamp())
        except ValueError:   # ngày sai (2026-13-01) thì bỏ, không làm hỏng cả chỉ mục
            pass
    tao = int(min([getattr(st, "st_birthtime", st.st_ctime), st.st_mtime, *ngay]))
    kq = {"tieu_de": tieu_de, "the": sorted(the), "lk": lk, "noi_dung": txt, "tao": tao}
    _cache[k] = (st.st_mtime_ns, kq)
    return kq


def _bo_phan_giai(ds: list[str]):
    """Hàm (đích thô, kiểu, ghi chú nguồn) -> đường dẫn tương đối hoặc None."""
    theo_duong = {x.lower()[:-3]: x for x in ds}
    theo_ten: dict[str, list[str]] = {}
    for x in ds:
        theo_ten.setdefault(x.rsplit("/", 1)[-1].lower()[:-3], []).append(x)

    def giai(dich: str, kieu: str, tu: str) -> str | None:
        d = dich.replace("\\", "/").strip().lstrip("/")
        if kieu == "m":   # [chữ](a/b.md): tương đối với thư mục ghi chú nguồn
            d = os.path.normpath(os.path.join(os.path.dirname(tu), d)).replace("\\", "/")
        d = d.lower()[:-3] if d.lower().endswith(".md") else d.lower()
        if d in theo_duong:
            return theo_duong[d]
        ung = theo_ten.get(d.rsplit("/", 1)[-1], [])
        if not ung:
            return None
        thu_muc = os.path.dirname(tu)
        return min(ung, key=lambda x: (os.path.dirname(x) != thu_muc, x.count("/"), len(x)))
    return giai


def chi_muc(kho: str) -> dict:
    """Ghi chú + cạnh liên kết (kèm dòng trích) + liên kết chưa có ghi chú, cho cây, liên kết ngược và bản đồ."""
    g = goc(kho)
    if config.la_kho_mang(g):
        raise PermissionError("Dự án nằm trên kho mạng: Kuro không quét đệ quy kho mạng (chỉ mở từng tệp).")
    ds, cat = _quet(g)
    giai = _bo_phan_giai(ds)
    ghi_chu, canh, mo = [], [], []
    for rel in ds:
        try:
            a = _phan_tich(g / rel)
        except OSError:
            continue
        ghi_chu.append({"path": rel, "ten": a["tieu_de"], "the": a["the"], "sua": _cache[str(g / rel)][0] // 10**9,
                        "tao": a["tao"], "co": len(a["noi_dung"])})
        for kieu, dich, dong in a["lk"]:
            den = giai(dich, kieu, rel)
            if den:
                if den != rel:
                    canh.append({"tu": rel, "den": den, "dong": dong})
            elif kieu == "w":
                mo.append({"tu": rel, "dich": dich})
    return {"kho": kho, "goc": str(g), "ghi_chu": ghi_chu, "canh": canh, "mo": mo, "cat": cat, "toi_da": TOI_DA}


def _an_toan(kho: str, path: str) -> Path:
    g = goc(kho)
    p = (g / (path or "").replace("\\", "/").lstrip("/")).resolve()
    if p != g and g not in p.parents:
        raise ValueError("Đường dẫn ra ngoài kho.")
    if p.suffix.lower() != ".md":
        raise ValueError("Sổ tay chỉ mở tệp .md.")
    return p


def doc(kho: str, path: str) -> dict:
    p = _an_toan(kho, path)
    if not p.is_file():
        raise FileNotFoundError(path)
    if p.stat().st_size > TEP_TOI_DA:
        raise ValueError("Ghi chú quá lớn (> 2 MB).")
    a = _phan_tich(p)
    g = goc(kho)
    rel = p.relative_to(g).as_posix()
    ds, _ = _quet(g)
    giai = _bo_phan_giai(ds)
    # [[đích]] thô -> đường dẫn ghi chú (None = chưa có, giao diện hiện mờ); giao diện tự giải [chữ](x.md) tương đối
    lien_ket = {dich: giai(dich, "w", rel) for kieu, dich, _ in a["lk"] if kieu == "w"}
    return {"path": rel, "noi_dung": a["noi_dung"], "mtime": str(p.stat().st_mtime_ns), "lien_ket": lien_ket,
            "the": a["the"], "chi_doc": config.la_kho_mang(p), "tuyet_doi": str(p)}


def ghi(kho: str, path: str, noi_dung: str, mtime: str | None = None) -> dict:
    """Ghi ghi chú. mtime = giá trị lúc mở (None = tạo mới): tệp đã đổi hoặc đã tồn tại khi tạo mới -> XungDot."""
    p = _an_toan(kho, path)
    if config.la_kho_mang(p):
        raise PermissionError("Ghi chú trên kho mạng chỉ được đọc (trừ thư mục NGHIA).")
    if p.exists() and (mtime is None or str(p.stat().st_mtime_ns) != str(mtime)):
        raise XungDot("Ghi chú vừa bị đổi ở nơi khác (có thể AI vừa ghi). Mở lại để xem bản mới rồi sửa tiếp.")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(noi_dung.encode("utf-8"))   # mã hoá TRƯỚC khi mở tệp: ký tự lỗi (surrogate lẻ) không làm trắng bản cũ
    return {"path": p.relative_to(goc(kho)).as_posix(), "mtime": str(p.stat().st_mtime_ns)}


def tim(kho: str, q: str, toi_da: int = 50) -> list[dict]:
    """Tìm theo tên + nội dung (không phân biệt hoa thường), trả dòng trích đầu tiên khớp."""
    q = (q or "").strip().lower()
    if not q:
        return []
    g = goc(kho)
    if config.la_kho_mang(g):
        raise PermissionError("Dự án nằm trên kho mạng: không tìm đệ quy.")
    out = []
    for rel in _quet(g)[0]:
        try:
            a = _phan_tich(g / rel)
        except OSError:
            continue
        dong = next((d.strip()[:160] for d in a["noi_dung"].splitlines() if q in d.lower()), "")
        if q in rel.lower() or q in a["tieu_de"].lower() or dong:
            out.append({"path": rel, "ten": a["tieu_de"], "dong": dong})
            if len(out) >= toi_da:
                break
    return out
