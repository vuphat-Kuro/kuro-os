"""Phiên con (specs/015): AI gợi ý tách việc bằng một khối đánh dấu ở cuối câu trả lời, Kuro tách khối ra và vẽ thành thẻ.
Dùng khối chữ thay cho công cụ để chạy được với mọi bộ não: Antigravity không cho Kuro thấy tham số công cụ, model
miễn phí có khi không gọi được công cụ, và gọi công cụ thì AI phải chạy thêm một vòng đọc lại cả hội thoại."""
import os
import re

TOI_DA = 3   # số gợi ý nhận trong một câu trả lời; khối thừa bị bỏ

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
