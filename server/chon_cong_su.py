"""Tự chọn cộng sự cho hội thoại mới bằng từ khoá (specs/014): chạy trên máy, không gọi AI, không tốn token.

Không chắc (không khớp, hoà điểm, câu quá dài) thì trả "kuro-core". Tắt: KURO_TU_CHON_CONG_SU=0.
Giữa hội thoại thì `doi()` quyết định có đổi cộng sự theo câu hỏi mới không. Tắt: KURO_TU_DOI_CONG_SU=0.
Agent tự tạo muốn được tự chọn: thêm dòng `tu_khoa: [cụm 1, cụm 2]` vào phần đầu tệp .md của nó.
"""
import os
import re

import config
from dinh_tuyen import _bo_dau

# So trên chữ đã bỏ dấu, chữ thường. Điểm = tổng độ dài các cụm khớp: cụm dài (cụ thể) thắng cụm ngắn.
TU_KHOA = {
    "ky-su-bien-phap": ["bien phap", "bien phap thi cong", "bien phap to chuc thi cong", "bptc", "trinh tu thi cong",
                        "cong nghe thi cong"],
    "ky-su-kiem-toan-ho-mong-cvt": ["coc van thep", "vong vay", "ho mong", "larsen", "khung chong"],
    "ky-su-kiem-toan-phu-tro": ["kiem toan", "da giao", "van khuon", "ket cau phu tro", "tru tam", "san cong tac"],
    "ky-su-trac-dia": ["trac dia", "binh sai", "luoi khong che", "toa do", "cam coc", "tim tuyen", "toan dac",
                       "thuy chuan", "do dac", "quan trac lun", "moc cao do"],
    "ky-su-an-toan": ["an toan", "an toan lao dong", "huan luyen an toan", "lam viec tren cao", "bao ho lao dong",
                      "atld", "tai nan lao dong", "pccc", "ve sinh moi truong"],
    "ky-su-qs": ["khoi luong", "boc khoi luong", "do boc", "du toan", "don gia", "dinh muc", "phat sinh", "tien luong"],
    "ky-su-qaqc": ["nghiem thu", "bien ban nghiem thu", "ho so chat luong", "qaqc", "qa/qc", "hoan cong", "itp",
                   "nhat ky thi cong", "kiem soat chat luong"],
    "ky-su-vat-lieu": ["cap phoi", "thi nghiem", "nen mau", "mau be tong", "do sut", "chung chi vat lieu", "do chat",
                       "thanh phan hat", "chong tham"],
    "dieu-phoi-bim": ["bim", "ifc", "va cham", "revit", "tekla", "dynamo", "navisworks", "mo hinh 3d", "cde"],
    "ky-su-ke-hoach": ["tien do", "san luong", "bao cao san luong", "bcsl", "ke hoach san luong", "ke hoach thang",
                       "ke hoach tuan", "evm", "bu tien do"],
    "soan-thao-cong-van": ["cong van", "to trinh", "van ban hanh chinh", "soan thao van ban", "giay moi", "bm01", "bm03a"],
    "xac-nhan-thanh-quyet-toan": ["xac nhan khoi luong", "xnkl", "thanh toan", "quyet toan", "thanh quyet toan"],
    "ky-su-boc-bang-nguyen-tu": ["boc bang", "nguyen tu", "du lieu nguyen tu", "bang nguyen tu"],
    "to-tham-dinh-bien-phap": ["tham dinh", "tham dinh bien phap", "tham dinh phuong an"],
}
# Nhóm "Construction quốc tế": chỉ được chọn khi câu hỏi có thuật ngữ riêng; có thì thắng từ khoá thường ở trên.
THUAT_NGU = {
    "cq-chi-huy-truong-hien-truong": ["rfi", "punch list", "daily report", "weekly report", "meeting minutes"],
    "cq-dien-hoa-bim": ["render", "phoi canh", "dien hoa"],
    "cq-du-thau": ["bid/no-bid", "bid no bid", "go/no-go", "proposal", "case study", "constructability"],
    "cq-du-toan-khoi-luong": ["takeoff", "unit rate", "value engineering", "cost to complete", "job cost"],
    "cq-hop-dong-thanh-toan": ["change order", "pay application", "pay app", "notice letter", "scope gap",
                               "prequalification"],
    "cq-hse-an-toan": ["jsa", "jsha", "toolbox talk", "method statement", "near miss"],
    "cq-kien-truc-thiet-ke": ["design brief", "design review", "specification section", "load path", "mep"],
    "cq-qaqc-ban-giao": ["submittal", "closeout", "o&m", "warranty claim", "inspection and test plan"],
    "cq-tien-do-tre-han": ["lookahead", "look-ahead", "delay narrative", "time impact", "schedule narrative"],
}
_BO = ("he so an toan",)   # cụm dễ kéo nhầm: "hệ số an toàn" là kiểm toán, không phải an toàn lao động


def _tren_may() -> dict[str, list[str]]:
    """slug -> từ khoá riêng (`tu_khoa:` trong tệp) của các agent đang có trên máy."""
    kq: dict[str, list[str]] = {}
    for d in (config.BRAIN / "agents", config.ROOT / "agents"):
        if not d.is_dir():
            continue
        for p in d.glob("*.md"):
            if p.stem in kq:
                continue
            rieng: list[str] = []
            if p.stem not in TU_KHOA and p.stem not in THUAT_NGU:
                try:
                    with open(p, encoding="utf-8") as f:
                        dau = f.read(1500)
                except OSError:
                    dau = ""
                # shortcut: chỉ đọc dạng một dòng `tu_khoa: [a, b]`; cần dạng nhiều dòng thì đổi sang yaml
                m = re.search(r"^tu_khoa:\s*\[(.*)\]\s*$", dau, re.M)
                if m:
                    rieng = [_bo_dau(x).strip(" '\"") for x in m.group(1).split(",") if x.strip(" '\"")]
            kq[p.stem] = rieng
    return kq


def _diem(p: str, ds: list[str]) -> int:
    return sum(len(k) for k in ds if re.search(rf"(?<![a-z0-9]){re.escape(k)}(?![a-z0-9])", p))


def _chuan(text: str) -> str:
    p = _bo_dau(text)
    for b in _BO:
        p = p.replace(b, " ")
    return p


def _nhat(p: str, bang: dict[str, list[str]]) -> str:
    """Slug có điểm cao nhất và hơn hẳn slug thứ hai; không có thì ''."""
    diem = sorted(((_diem(p, ds), s) for s, ds in bang.items()), reverse=True)
    if not diem or diem[0][0] == 0 or (len(diem) > 1 and diem[0][0] == diem[1][0]):
        return ""
    return diem[0][1]


def chon(text: str) -> str:
    if os.getenv("KURO_TU_CHON_CONG_SU", "1").strip() == "0" or not text or len(text) > 600:
        return "kuro-core"
    p = _chuan(text)
    co = _tren_may()
    return (_nhat(p, {s: ds for s, ds in THUAT_NGU.items() if s in co})
            or _nhat(p, {s: TU_KHOA.get(s, []) + rieng for s, rieng in co.items() if s not in THUAT_NGU})
            or "kuro-core")


def doi(text: str, hien_tai: str) -> str:
    """Cộng sự cho một câu hỏi giữa hội thoại: chỉ đổi khi câu hỏi rõ là việc của cộng sự khác và không chạm
    việc của cộng sự đang làm; không chắc thì giữ nguyên (không tự quay về kuro-core)."""
    if os.getenv("KURO_TU_DOI_CONG_SU", "1").strip() == "0":
        return hien_tai
    moi = chon(text)
    if moi in ("kuro-core", hien_tai):
        return hien_tai
    if hien_tai != "kuro-core" and _diem(_chuan(text), THUAT_NGU.get(hien_tai, []) + TU_KHOA.get(hien_tai, [])
                                         + _tren_may().get(hien_tai, [])):
        return hien_tai
    return moi
