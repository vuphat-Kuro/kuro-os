"""Phiên con (specs/015): AI gợi ý tách việc bằng một khối đánh dấu ở cuối câu trả lời, Kuro tách khối ra và vẽ thành thẻ.
Dùng khối chữ thay cho công cụ để chạy được với mọi bộ não: Antigravity không cho Kuro thấy tham số công cụ, model
miễn phí có khi không gọi được công cụ, và gọi công cụ thì AI phải chạy thêm một vòng đọc lại cả hội thoại."""
import json
import os
import re
import subprocess
import threading
import unicodedata

import chon_vo
import config
import store

TOI_DA = 3   # số gợi ý nhận trong một câu trả lời; khối thừa bị bỏ
TOI_DA_CHAY = 3   # số phiên con chạy cùng lúc trên một máy; quá thì từ chối mở thêm

# ~540 ký tự; đo trên Codex 30/12/2026: thêm ~175 token vào lời dặn hệ thống (Claude đọc từ bộ nhớ đệm từ lượt 2).
LOI_DAN = (
    "\n\n## Gợi ý phiên con\n"
    "Việc người dùng giao có phần TÁCH RIÊNG được (độc lập, không cần kết quả của phần đang làm, đáng một phiên làm việc "
    "riêng) thì gợi ý tối đa 3 phiên con ở CUỐI câu trả lời, mỗi phiên một khối:\n"
    '<de_xuat_phien tieu_de="tên việc ngắn">nội dung giao việc đủ để phiên mới tự làm: mục tiêu, tệp, số liệu, kết quả cần có'
    "</de_xuat_phien>\n"
    "Phiên con KHÔNG thấy hội thoại này. Kuro vẽ khối thành thẻ để người dùng bấm mở: không nhắc tới khối trong lời văn. "
    "Việc nhỏ, việc một bước, hoặc việc phải làm nối tiếp nhau thì KHÔNG gợi ý.\n"
)

_KHOI = re.compile(r"<de_xuat_phien\s+tieu_de=([\"'])(.*?)\1\s*>(.*?)</de_xuat_phien>", re.S)

# Người dùng NÓI RÕ muốn tách phiên (Q2): máy chủ so chữ trong câu họ gõ, không để AI quyết định mở phiên
_NOI_RO = re.compile(r"tách\b[^.\n]{0,40}phiên|phiên\s+(?:riêng|khác|con)|chạy\s+song\s+song", re.I)


def noi_ro(text: str) -> bool:
    """Câu người dùng gõ có nói rõ muốn tách việc ra phiên khác không ("tách ra phiên riêng", "chạy song song"...)."""
    return bool(_NOI_RO.search(unicodedata.normalize("NFC", text or "")))

# Chèn vào câu hỏi khi người dùng nói rõ muốn tách phiên: AI hay bỏ qua lời dặn chung với việc nhỏ (Codex, thử 30/12/2026),
# và hội thoại Codex/agy mở trước bản này chưa có lời dặn. ~60 token, chỉ ở các lượt có nói rõ.
NHAC = ('\n\n(Kuro: người dùng muốn tách việc ra phiên riêng. Ở CUỐI câu trả lời viết cho MỖI việc cần tách một khối '
        '<de_xuat_phien tieu_de="tên việc ngắn">nội dung giao việc đủ để phiên mới tự làm</de_xuat_phien>, kể cả việc nhỏ; '
        'Kuro sẽ tự mở các phiên đó. Không làm các việc đã tách ở đây.)')


_KHOA_XEP = threading.Lock()   # hai lần chuyển cùng lúc: lần sau phải thấy cây của lần trước, kẻo thành vòng


def chuyen_nhom(chuyen: list[str], vao: str) -> list[str]:
    """Đưa các phiên vào dưới phiên `vao` ("" = ra ngoài). Luật xếp nằm ở vo/src/xep_phien.rs (specs/019). Trả các phiên đã đổi."""
    with _KHOA_XEP:
        yeu_cau = json.dumps({"phien": store.cay_phien(), "chuyen": chuyen, "vao": vao}, ensure_ascii=False)
        try:
            r = subprocess.run([str(chon_vo.ban_sao(config.ROOT)), "xep-phien"], input=yeu_cau.encode("utf-8"), capture_output=True,
                               timeout=20, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            kq = json.loads(r.stdout)
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            raise RuntimeError("Máy này không chạy được vo/kuro-vo.exe nên chưa gom nhóm được (thường do phần mềm diệt virus chặn).") from e
        if "loi" in kq:
            raise ValueError(kq["loi"])
        store.doi_parent(kq["doi"], vao)
        return kq["doi"]


def bat() -> bool:
    """KURO_PHIEN_CON=0 tắt lời dặn và thẻ gợi ý; cây phiên và nút "Tách phiên con" vẫn dùng được."""
    return os.getenv("KURO_PHIEN_CON", "1").strip() != "0"


def loi_dan() -> str:
    return LOI_DAN if bat() else ""


def tach(text: str) -> tuple[str, list[dict]]:
    """Trả (câu trả lời đã bỏ các khối gợi ý, tối đa 3 gợi ý {tieu_de, noi_dung}).
    Khối viết sai mẫu (thiếu thẻ đóng, thiếu tieu_de) không khớp nên để nguyên trong câu trả lời."""
    ds: list[dict] = []

    def _bo(m: re.Match) -> str:
        tieu_de, noi_dung = " ".join(m.group(2).split())[:80], m.group(3).strip()[:4000]
        if tieu_de and noi_dung and len(ds) < TOI_DA:
            ds.append({"tieu_de": tieu_de, "noi_dung": noi_dung})
        return ""

    sach = _KHOI.sub(_bo, text or "")
    if sach == (text or ""):
        return text, []
    return re.sub(r"\n{3,}", "\n\n", sach).strip(), ds
