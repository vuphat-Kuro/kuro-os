# -*- coding: utf-8 -*-
"""App Bộ não (specs/009): phân tích mạng tri thức không tốn token, tra cứu ký ức theo câu hỏi (bớt token), ghi nhớ,
nhật ký não, tự học cuối ngày. Dùng chung chỉ mục của so_tay (specs/008). Thuần Python, không thêm thư viện.

- Liên kết ngầm: TF-IDF cosine >= NGUONG_NGAM giữa 2 ghi chú chưa nối, tối đa 3 mỗi ghi chú.
- Cụm: lan truyền nhãn (label propagation) có thứ tự cố định trên đồ thị liên kết thật + ngầm.
- Tra cứu: BM25 trên đoạn (tách theo dòng trống/tiêu đề) của memory/ + wiki/, cộng tiêu đề ghi chú nối 1 bước.
"""
import asyncio
import json
import math
import os
import re
import shutil
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import config
import so_tay

NGUONG_NGAM, NGAM_TOI_DA = 0.25, 3
KY_UC_GOC = ("memory/", "wiki/")      # phần não được nạp theo câu hỏi
CHU_TOI_DA = 6000                     # ~1.500 token đoạn nạp vào câu hỏi
NGUONG_NAP_NGUYEN = 1500              # MEMORY.md ngắn hơn thì vẫn nạp nguyên (engine.system_append)
LOAI_KY_UC = ("user", "preference", "business", "decision", "lesson")
BI_MAT = re.compile(r"sk-[A-Za-z0-9_-]{16,}|AIza[0-9A-Za-z_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[abpr]-|"
                    # nhánh cuối đòi 16 ký tự liền không dấu phân cách: không chặn nhầm tên tệp, mã hồ sơ dài
                    r"BEGIN [A-Z ]*PRIVATE KEY|freellmapi-[A-Za-z0-9]{8,}|"
                    r"(?<![\w/.])(?=[A-Za-z0-9+/_-]*?[A-Za-z0-9+]{16})[A-Za-z0-9+/_-]{40,}(?![\w/.])")
DUNG = set("và của là có cho các những được trong với không một này khi thì để từ theo đã sẽ ra vào lên đến nên như "
           "cũng hay hoặc nếu mà thế rồi vì bị tại sau trước về đó đây ai gì nào the a an of to and in is for on it "
           "md http https www com".split())
Y_GHI_NHO = re.compile(r"(?i)(?<!\w)(ghi nhớ|nhớ giúp|nhớ là|nhớ rằng|hãy nhớ|từ nay|từ giờ|từ lần sau|lần sau|"
                       r"luôn luôn|đừng bao giờ|quy ước|mặc định là)(?!\w)")
NHAT_KY = config.STATE / "bo-nao-nhat-ky.jsonl"
TU_HOC_TT = config.STATE / "tu-hoc.json"


# ---------- phân tích ----------
def _tu(txt: str) -> list[str]:
    return [w for w in re.findall(r"\w+", txt.lower()) if len(w) > 1 and w not in DUNG and not w.isdigit()]


def _noi_dung(kho: str, rel: str) -> str:
    try:
        return so_tay._phan_tich(so_tay.goc(kho) / rel)["noi_dung"]
    except OSError:
        return ""


def _tfidf(docs: dict[str, list[str]]) -> dict[str, dict[str, float]]:
    df = Counter(w for ws in docs.values() for w in set(ws))
    n = len(docs) or 1
    out = {}
    for k, ws in docs.items():
        tf = Counter(ws)
        v = {w: (c / len(ws)) * math.log(1 + n / df[w]) for w, c in tf.items()} if ws else {}
        chuan = math.sqrt(sum(x * x for x in v.values())) or 1
        out[k] = {w: x / chuan for w, x in v.items()}
    return out


def lien_ket_ngam(ds: list[str], co_canh: set, doc) -> list[dict]:
    """doc(path) -> nội dung ghi chú (một kho hoặc nhiều kho đã gộp)."""
    vec = _tfidf({p: _tu(doc(p)) for p in ds})
    top = {p: [w for w, _ in sorted(v.items(), key=lambda x: -x[1])[:15]] for p, v in vec.items()}
    chi_so = defaultdict(set)   # từ quan trọng -> ghi chú (chỉ so cặp có chung từ: tránh n^2 với kho lớn)
    for p, ws in top.items():
        for w in ws:
            chi_so[w].add(p)
    out = []
    for p, v in vec.items():
        ung = set().union(*(chi_so[w] for w in top[p])) - {p}
        diem = []
        for q in ung:
            if p < q and (p, q) not in co_canh and (q, p) not in co_canh:
                s = sum(x * vec[q].get(w, 0) for w, x in v.items())
                if s >= NGUONG_NGAM:
                    diem.append((s, q))
        out += [{"tu": p, "den": q, "do": round(s, 3)} for s, q in sorted(diem, reverse=True)[:NGAM_TOI_DA]]
    return out


CUM_NHO = 8   # nhóm liền mạch nhỏ hơn thì là một cụm (lan truyền nhãn hay xé chuỗi ngắn thành 2 cụm)


def chia_cum(nut: list[str], canh: list[tuple[str, str]]) -> dict[str, int]:
    ke = defaultdict(list)
    for a, b in canh:
        ke[a].append(b)
        ke[b].append(a)
    nhan = {n: i for i, n in enumerate(sorted(nut))}
    da, lon = set(), set()
    for n in sorted(nut):   # nhóm liền mạch (BFS)
        if n in da:
            continue
        nhom, hang = [], [n]
        da.add(n)
        while hang:
            x = hang.pop()
            nhom.append(x)
            for y in ke[x]:
                if y not in da:
                    da.add(y)
                    hang.append(y)
        if len(nhom) <= CUM_NHO:
            for x in nhom:
                nhan[x] = nhan[n]
        else:
            lon.update(nhom)
    nut = [n for n in nut if n in lon]
    for _ in range(20):
        doi = False
        for n in sorted(nut):
            if not ke[n]:
                continue
            dem = Counter(nhan[m] for m in ke[n])
            tot = min(l for l, c in dem.items() if c == max(dem.values()))
            if dem[nhan[n]] < dem[tot]:
                nhan[n], doi = tot, True
        if not doi:
            break
    return nhan


def _gop(khos: list[str]) -> tuple[dict, callable]:
    """Gộp chỉ mục nhiều kho thành một: path đổi thành '<kho>:<path>' cho khỏi trùng; kho đọc không được thì bỏ qua."""
    ten = {k["id"]: k["ten"] for k in so_tay.kho_ds()}
    goc, ghi_chu, canh, mo, bo_qua, cat = {}, [], [], [], [], False
    for k in khos:
        try:
            cm = so_tay.chi_muc(k)
        except (PermissionError, ValueError, OSError) as e:
            bo_qua.append({"kho": k, "ly_do": str(e)})
            continue
        goc[k], cat = Path(cm["goc"]), cat or cm["cat"]
        ghi_chu += [{**g, "path": f"{k}:{g['path']}", "kho": k} for g in cm["ghi_chu"]]
        canh += [{**c, "tu": f"{k}:{c['tu']}", "den": f"{k}:{c['den']}"} for c in cm["canh"]]
        mo += [{**m, "tu": f"{k}:{m['tu']}"} for m in cm["mo"]]

    def doc(p: str) -> str:
        k, rel = p.split(":", 1)
        try:
            return so_tay._phan_tich(goc[k] / rel)["noi_dung"]
        except OSError:
            return ""
    return {"kho": ",".join(goc), "goc": " + ".join(ten.get(k, k) for k in goc), "ghi_chu": ghi_chu, "canh": canh,
            "mo": mo, "cat": cat, "toi_da": so_tay.TOI_DA, "bo_qua": bo_qua}, doc


def phan_tich(kho: str) -> dict:
    """kho: một id ('nao') hoặc nhiều id cách nhau dấu phẩy ('nao,du_an,ws-1a2b3c4d') để xem chung một đồ thị."""
    khos = list(dict.fromkeys(k for k in kho.split(",") if k)) or ["nao"]
    if len(khos) == 1:
        kho = khos[0]
        cm = so_tay.chi_muc(kho)
        def doc(p: str, g0: Path = Path(cm["goc"])) -> str:   # gốc tính một lần, không dựng lại danh sách kho mỗi ghi chú
            try:
                return so_tay._phan_tich(g0 / p)["noi_dung"]
            except OSError:
                return ""
    else:
        cm, doc = _gop(khos)
        kho = "nao" if "nao" in khos else khos[0]   # ô token / nguồn gốc / tự học tính theo não
    ds = [g["path"] for g in cm["ghi_chu"]]
    that = {(c["tu"], c["den"]) for c in cm["canh"]}
    ngam = lien_ket_ngam(ds, that, doc)
    if len(khos) > 1:
        for x in ngam:   # liên kết ngầm giữa hai kho khác nhau: nối các thư mục làm việc
            x["cheo"] = x["tu"].split(":", 1)[0] != x["den"].split(":", 1)[0]
    bac = Counter()
    for a, b in that:
        bac[a] += 1
        bac[b] += 1
    nhan = chia_cum(ds, list(that) + [(x["tu"], x["den"]) for x in ngam])
    ten = {g["path"]: g["ten"] for g in cm["ghi_chu"]}
    nhom = defaultdict(list)
    for p, l in nhan.items():
        nhom[l].append(p)
    cum, so_cum = [], {}
    for ps in sorted(nhom.values(), key=lambda x: (-len(x), x[0])):
        if len(ps) < 2:
            continue
        tam = max(ps, key=lambda p: (bac[p], -len(p)))
        so_cum.update({p: len(cum) for p in ps})
        cum.append({"id": len(cum), "ten": ten[tam], "tam": tam, "so": len(ps)})
    for g in cm["ghi_chu"]:
        g["cum"] = so_cum.get(g["path"], -1)
        g["bac"] = bac[g["path"]]
    mem = so_tay.goc(kho) / "memory" / "MEMORY.md"
    tk_mem = len(mem.read_text(encoding="utf-8", errors="replace")) // 4 if mem.is_file() else 0
    return {**cm, "ngam": ngam, "cum": cum,
            "trung_tam": sorted((p for p in ds if bac[p]), key=lambda p: -bac[p])[:8],
            "mo_coi": [p for p in ds if not bac[p] and p not in {x["tu"] for x in ngam} | {x["den"] for x in ngam}],
            "token": {"ca_nao": sum(g["co"] for g in cm["ghi_chu"]) // 4, "memory_md": tk_mem,
                      "theo_cau_hoi": CHU_TOI_DA // 4, "nap_nguyen": tk_mem * 4 < NGUONG_NAP_NGUYEN},
            "nguon": nguon_goc(kho), "tu_hoc": {**trang_thai_tu_hoc(), "gio": os.getenv("KURO_TU_HOC", "17:00")}}


def nguon_goc(kho: str, toi_da: int = 30) -> list[dict]:
    """Tệp trong sources/ (tài liệu gốc, chỉ đọc) - ô NGUỒN GỐC."""
    d = so_tay.goc(kho) / "sources"
    if not d.is_dir() or config.la_kho_mang(d):
        return []
    ds = sorted((p for p in d.rglob("*") if p.is_file() and not any(x.startswith(".") for x in p.relative_to(d).parts)),
                key=lambda p: -p.stat().st_mtime)[:toi_da]
    return [{"path": p.relative_to(d).as_posix(), "kb": round(p.stat().st_size / 1024, 1)} for p in ds]


# ---------- tra cứu (bớt token) ----------
def _doan(txt: str) -> list[str]:
    txt = re.sub(r"^---\n.*?\n---\n?", "", txt, flags=re.S)
    out, cur = [], []
    for d in txt.splitlines():
        if (d.startswith("#") or not d.strip()) and cur:
            out.append("\n".join(cur).strip())
            cur = []
        if d.strip():
            cur.append(d)
    if cur:
        out.append("\n".join(cur).strip())
    return [x for x in out if len(x) > 20]


def tra(cau_hoi: str, n: int = 5, kho: str = "nao", goc_cho_phep=KY_UC_GOC, chu_toi_da: int = CHU_TOI_DA,
        diem_toi_thieu: float = 0.0) -> list[dict]:
    """BM25 trên đoạn ghi chú; tối đa 2 đoạn mỗi ghi chú; tổng chữ <= chu_toi_da."""
    q = set(_tu(cau_hoi))
    if not q:
        return []
    cm = so_tay.chi_muc(kho)
    doan = [(g["path"], g["ten"], d) for g in cm["ghi_chu"]
            if (not goc_cho_phep or g["path"].startswith(goc_cho_phep)) and not g["path"].endswith("MEMORY.md")   # mục lục
            for d in _doan(_noi_dung(kho, g["path"]))]
    if not doan:
        return []
    tok = [_tu(d) for _, _, d in doan]
    tb = sum(map(len, tok)) / len(tok)
    df = Counter(w for t in tok for w in set(t))
    N = len(doan)
    diem = []
    for i, t in enumerate(tok):
        tf = Counter(t)
        s = sum(math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5)) * tf[w] * 2.2 / (tf[w] + 1.2 * (0.25 + 0.75 * len(t) / tb))
                for w in q if w in tf)
        if s > diem_toi_thieu:
            diem.append((s, i))
    ke = defaultdict(set)
    for c in cm["canh"]:
        ke[c["tu"]].add(c["den"])
        ke[c["den"]].add(c["tu"])
    ten = {g["path"]: g["ten"] for g in cm["ghi_chu"]}
    out, dem, tong = [], Counter(), 0
    for s, i in sorted(diem, reverse=True):
        p, t, d = doan[i]
        if dem[p] >= 2 or len(out) >= n:
            continue
        d = d[:1500]
        if tong + len(d) > chu_toi_da:
            break
        dem[p] += 1
        tong += len(d)
        out.append({"path": p, "ten": t, "doan": d, "diem": round(s, 2), "lien_quan": [ten[x] for x in sorted(ke[p])][:5]})
    return out


def nap_theo_cau_hoi() -> bool:
    """MEMORY.md đã lớn: thôi nạp nguyên mỗi lượt, chuyển sang nạp đoạn liên quan vào câu hỏi."""
    p = config.BRAIN / "memory" / "MEMORY.md"
    return p.is_file() and len(p.read_text(encoding="utf-8", errors="replace")) >= NGUONG_NAP_NGUYEN


def khoi_ky_uc(cau_hoi: str, bo_qua: set | None = None) -> str:
    """Khối ký ức liên quan nạp vào CÂU HỎI (không vào system prompt) khi MEMORY.md đã lớn. Rỗng nếu không có gì khớp.
    bo_qua: tập (path, đoạn) đã gửi trong hội thoại này; đoạn đã gửi thì không gửi lại, đoạn mới gửi được thêm vào tập."""
    try:
        kq = tra(cau_hoi, n=4, diem_toi_thieu=1.0)
    except (OSError, ValueError, PermissionError):
        return ""
    if bo_qua is not None:
        kq = [x for x in kq if (x["path"], x["doan"]) not in bo_qua]
        bo_qua.update((x["path"], x["doan"]) for x in kq)
    if not kq:
        return ""
    ghi_song("tra", [x["path"] for x in kq], cau=cau_hoi, nguon="tu_nap")
    phan = [f"### {x['ten']} ({x['path']})\n{x['doan']}" + (f"\nLiên quan: {', '.join(x['lien_quan'])}" if x["lien_quan"] else "")
            for x in kq]
    return ("\n\n<ky_uc_lien_quan>\nKý ức Kuro tự lấy theo câu hỏi (cần thêm thì gọi tra_nao):\n" + "\n\n".join(phan)
            + "\n</ky_uc_lien_quan>")


def tra_van_ban(cau_hoi: str, n: int = 5) -> str:
    """Kết quả cho công cụ tra_nao (mọi bộ não)."""
    kq = tra(cau_hoi, n=max(1, min(int(n or 5), 8)), goc_cho_phep=(), chu_toi_da=8000)
    if not kq:
        return "Não chưa có ghi chú nào khớp câu hỏi."
    ghi_song("tra", [x["path"] for x in kq], cau=cau_hoi, nguon="tra_nao")
    return "\n\n".join(f"### {x['ten']} ({x['path']})\n{x['doan']}"
                       + (f"\nLiên quan: {', '.join(x['lien_quan'])}" if x["lien_quan"] else "") for x in kq)


DESC_TRA_NAO = ("Tra BỘ NÃO của Kuro (ký ức, wiki, tài liệu đã học) theo câu hỏi, trả các đoạn liên quan nhất + ghi chú "
                "nối với chúng. Dùng thay vì đọc cả tệp ký ức: rẻ token hơn. n: số đoạn (1-8).")
DESC_GHI_NHO = ("GHI NHỚ thông tin BỀN VỮNG vào não Kuro để mọi lần sau (mọi AI) đều biết: dự án, quy ước, quyết định, "
                "thói quen, cách làm người dùng đã chốt. Gọi ngay khi người dùng nói điều đáng nhớ ('từ nay...', 'nhớ là...'). "
                "chu_de: tên ngắn (trùng chủ đề cũ thì cập nhật); noi_dung: 1-5 câu, có nguồn/ngày nếu có; "
                "loai: user | preference | business | decision | lesson. KHÔNG ghi key, mật khẩu, số tài khoản.")


# ---------- ghi nhớ ----------
def _slug(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60] or "ky-uc"


def ghi_nhat_ky(loai: str, **kw) -> None:
    NHAT_KY.parent.mkdir(parents=True, exist_ok=True)
    with open(NHAT_KY, "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": time.time(), "loai": loai, **kw}, ensure_ascii=False) + "\n")


SONG = config.STATE / "bo-nao-song.jsonl"   # ghi chú vừa được tra (mọi bộ não, kể cả MCP Codex ở tiến trình khác)
SONG_GIU = 300


def ghi_song(loai: str, paths: list[str], **kw) -> None:
    """Sóng não: Bộ não đang mở thì làm sáng các ghi chú này. Lỗi ghi không được làm hỏng lượt chat."""
    try:
        SONG.parent.mkdir(parents=True, exist_ok=True)
        with open(SONG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.time(), "loai": loai, "paths": list(dict.fromkeys(paths))[:12],
                                **{k: str(v)[:120] for k, v in kw.items()}}, ensure_ascii=False) + "\n")
        if SONG.stat().st_size > 200_000:   # giữ đuôi, không phình
            SONG.write_text("\n".join(SONG.read_text(encoding="utf-8", errors="replace").splitlines()[-SONG_GIU:]) + "\n",
                            encoding="utf-8")
    except OSError:
        pass


def song(tu: float = 0) -> list[dict]:
    if not SONG.is_file():
        return []
    out = []
    for d in SONG.read_text(encoding="utf-8", errors="replace").splitlines()[-SONG_GIU:]:
        try:
            x = json.loads(d)
        except ValueError:
            continue
        if x.get("t", 0) > tu:
            out.append(x)
    return out


def nhat_ky(n: int = 60, tu: float = 0) -> list[dict]:
    if not NHAT_KY.is_file():
        return []
    out = []
    for d in NHAT_KY.read_text(encoding="utf-8", errors="replace").splitlines()[-2000:]:
        try:
            x = json.loads(d)
        except ValueError:
            continue
        if x.get("t", 0) >= tu:
            out.append(x)
    return out[-n:]


def ghi_nho(chu_de: str, noi_dung: str, loai: str = "user", nguon: str = "chat") -> dict:
    """Ghi/cập nhật memory/facts/<slug>.md + 1 dòng MEMORY.md. Từ chối nội dung giống bí mật."""
    chu_de, noi_dung = " ".join((chu_de or "").split())[:120], (noi_dung or "").strip()[:4000]
    if not chu_de or not noi_dung:
        raise ValueError("Cần chu_de và noi_dung.")
    if BI_MAT.search(chu_de + "\n" + noi_dung):
        raise ValueError("Nội dung giống key/mật khẩu/token: Kuro không ghi bí mật vào não.")
    loai = loai if loai in LOAI_KY_UC else "user"
    mem = config.BRAIN / "memory"
    slug = _slug(chu_de)
    p = mem / "facts" / f"{slug}.md"
    moi = not p.exists()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"---\nname: {slug}\ndescription: {chu_de}\ntype: {loai}\nngay: {datetime.now():%Y-%m-%d}\n"
                 f"nguon: {nguon}\n---\n\n{noi_dung}\n", encoding="utf-8")
    idx = mem / "MEMORY.md"
    dong = f"- [{chu_de}](facts/{slug}.md) - {' '.join(noi_dung.split())[:110]}"
    cu = idx.read_text(encoding="utf-8").splitlines() if idx.is_file() else ["# Kuro Memory - Index", ""]
    cu = [d for d in cu if f"(facts/{slug}.md)" not in d]
    idx.write_text("\n".join(cu + [dong]) + "\n", encoding="utf-8")
    rel = f"memory/facts/{slug}.md"
    ghi_nhat_ky("ghi_nho", path=rel, chu_de=chu_de, moi=moi, nguon=nguon)
    return {"path": rel, "chu_de": chu_de, "moi": moi}


def bo_ky_uc(path: str) -> dict:
    """Bấm Bỏ: chuyển ký ức vào memory/.bo/ (lấy lại được), gỡ dòng MEMORY.md."""
    rel = (path or "").replace("\\", "/")
    if not re.fullmatch(r"memory/facts/[a-z0-9-]+\.md", rel):
        raise ValueError("Chỉ bỏ được ký ức trong memory/facts/.")
    p = config.BRAIN / rel
    if not p.is_file():
        raise FileNotFoundError(rel)
    bo = config.BRAIN / "memory" / ".bo"
    bo.mkdir(parents=True, exist_ok=True)
    shutil.move(str(p), str(bo / f"{p.stem}-{int(time.time())}.md"))
    idx = config.BRAIN / "memory" / "MEMORY.md"
    if idx.is_file():
        idx.write_text("\n".join(d for d in idx.read_text(encoding="utf-8").splitlines() if f"(facts/{p.name})" not in d) + "\n",
                       encoding="utf-8")
    ghi_nhat_ky("bo", path=rel)
    return {"ok": True, "path": rel}


# ---------- tự học cuối ngày ----------
TU_HOC_PROMPT = """Bạn là thủ thư bộ não của Kuro. Dưới đây là các cuộc trò chuyện hôm nay giữa người dùng (kỹ sư hạ tầng) và
Kuro. KHÔNG dùng công cụ nào. Rút ra:
- ky_uc: thông tin BỀN VỮNG về người dùng/dự án/quy ước/quyết định (không phải chuyện chỉ của hôm nay), tối đa 8;
  loai là user | preference | business | decision.
- bai_hoc: điều Kuro học được để lần sau làm tốt hơn (lỗi đã sửa, cách làm đã chốt), tối đa 5.
Không ghi key, mật khẩu, số tài khoản. Bỏ những gì đã có trong mục lục ký ức dưới đây. Không có gì đáng nhớ thì trả mảng rỗng.
Trả lời ĐÚNG MỘT khối JSON, không chữ nào khác:
{"ky_uc": [{"chu_de": "...", "noi_dung": "...", "loai": "..."}], "bai_hoc": [{"tieu_de": "...", "noi_dung": "..."}]}

## Mục lục ký ức hiện có
{muc_luc}

## Trò chuyện hôm nay
{chat}"""


def trang_thai_tu_hoc() -> dict:
    try:
        return json.loads(TU_HOC_TT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def gom_chat(tu_ts: float, chu_toi_da: int = 30000) -> str:
    import store
    phan, tong, sid = [], 0, None
    for m in store.tin_tu(tu_ts):
        if m["session_id"] != sid:
            sid = m["session_id"]
            phan.append(f"\n--- Phiên {sid[:8]} ---")
        d = f"{'Người dùng' if m['role'] == 'user' else 'Kuro'}: {' '.join((m['text'] or '').split())[:600]}"
        if tong + len(d) > chu_toi_da:
            break
        phan.append(d)
        tong += len(d)
    return "\n".join(phan).strip()


def ap_dung_tu_hoc(kq: dict, ngay: str) -> dict:
    """Ghi kết quả JSON của AI vào não: ký ức qua ghi_nho, bài học vào wiki/hoc/<ngày>.md có [[liên kết]]."""
    ghi, loi = [], 0
    for x in (kq.get("ky_uc") or [])[:8]:
        try:
            ghi.append(ghi_nho(x.get("chu_de", ""), x.get("noi_dung", ""), x.get("loai", "user"), nguon=f"tự học {ngay}"))
        except (ValueError, AttributeError):
            loi += 1
    bh = [x for x in (kq.get("bai_hoc") or [])[:5] if isinstance(x, dict) and x.get("noi_dung") and not BI_MAT.search(str(x))]
    if bh or ghi:
        d = config.BRAIN / "wiki" / "hoc"
        d.mkdir(parents=True, exist_ok=True)
        txt = [f"# Kuro tự học {ngay}", ""]
        if bh:
            txt += ["## Bài học", ""] + [f"- **{x.get('tieu_de', '')}**: {x['noi_dung']}" for x in bh] + [""]
        if ghi:
            txt += ["## Ký ức mới", ""] + [f"- [[{Path(g['path']).stem}]] - {g['chu_de']}" for g in ghi] + [""]
        (d / f"{ngay}.md").write_text("\n".join(txt), encoding="utf-8")
    return {"ky_uc": len(ghi), "bai_hoc": len(bh), "loi": loi}


_KHOA_TU_HOC = asyncio.Lock()


async def tu_hoc(goi_ai=None, bay_gio: datetime | None = None) -> dict | None:
    """Chạy một lần mỗi ngày. goi_ai(prompt) -> chữ (thử thay được); mặc định gọi AI mặc định của Kuro, Claude dùng haiku."""
    async with _KHOA_TU_HOC:   # nút "Tự học ngay" bấm trùng vòng nền: lần sau chờ rồi thấy hôm nay đã học, không gọi AI lần hai
        return await _tu_hoc(goi_ai, bay_gio)


async def _tu_hoc(goi_ai, bay_gio: datetime | None) -> dict | None:
    bay_gio = bay_gio or datetime.now()
    ngay = f"{bay_gio:%Y-%m-%d}"
    if trang_thai_tu_hoc().get("ngay") == ngay:
        return None
    dau_ngay = bay_gio.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    chat = gom_chat(dau_ngay)
    tt = {"ngay": ngay, "luc": f"{bay_gio:%H:%M}", "da_quet": chat.count("--- Phiên "), "ky_uc": 0, "bai_hoc": 0}
    if not chat:   # chưa có chat: không khoá ngày, chat sau giờ tự học thì lần kiểm tra sau vẫn học (không gọi AI)
        return None
    if chat:
        idx = config.BRAIN / "memory" / "MEMORY.md"
        muc_luc = idx.read_text(encoding="utf-8")[:6000] if idx.is_file() else "(trống)"
        prompt = TU_HOC_PROMPT.replace("{muc_luc}", muc_luc).replace("{chat}", chat)
        chu = await (goi_ai or _goi_ai_mac_dinh)(prompt)
        m = re.search(r"\{.*\}", chu or "", re.S)
        if not m:
            tt["loi"] = "AI không trả JSON (mất mạng, hết hạn mức?); mai chạy lại."
            return tt   # không ghi trạng thái: lần kiểm tra sau trong ngày thử lại
        try:
            tt.update(ap_dung_tu_hoc(json.loads(m.group(0)), ngay))
        except ValueError:
            tt["loi"] = "JSON của AI hỏng."
            return tt
    TU_HOC_TT.write_text(json.dumps(tt, ensure_ascii=False), encoding="utf-8")
    ghi_nhat_ky("tu_hoc", **{k: v for k, v in tt.items() if k != "ngay"}, ngay=ngay)
    return tt


async def _goi_ai_mac_dinh(prompt: str) -> str:
    import engine   # nhập muộn: engine nhập bo_nao
    prov = config.PROVIDER or "claude"
    model = "haiku" if prov in ("claude", "anthropic") else None
    # hỏi một lần, không tool, không system prompt Kuro: tự học chỉ cần đọc chữ và trả JSON (lượt agent đủ tốn ~40k token)
    chu, loi = await engine.mot_lan(prompt, 300, provider=prov, model=model)
    return "" if loi else chu
