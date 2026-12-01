# -*- coding: utf-8 -*-
"""Tiến trình giai đoạn của một lượt chat (specs/007): AI gọi công cụ `tien_do` với CẢ danh sách giai đoạn, Kuro vẽ khung
trong chat. Dùng chung cho Claude (calc.py) và Codex (kuro_mcp.py); engine đọc lời gọi để phát sự kiện "tien_do"."""

MO_TA = ("Báo TIẾN TRÌNH việc dài cho người dùng xem trong khung chat. Việc từ 3 giai đoạn trở lên (bóc nhiều bảng, soát "
         "cả bộ hồ sơ, vẽ nhiều phần...): gọi NGAY ĐẦU việc với cả danh sách giai đoạn, rồi gọi lại mỗi khi xong một "
         "giai đoạn, LUÔN gửi CẢ danh sách. buoc: [{ten, trang_thai}], ten: tiếng Việt, ngắn (dưới 60 ký tự); "
         "trang_thai: xong | dang_lam | chua (chỉ 1 giai đoạn dang_lam). Việc ngắn 1-2 bước: KHÔNG gọi.")

TOI_DA = 12
_TT = {"xong": "xong", "completed": "xong", "done": "xong",
       "dang_lam": "dang_lam", "in_progress": "dang_lam", "đang làm": "dang_lam",
       "chua": "chua", "pending": "chua", "chưa": "chua"}


def chuan_hoa(buoc) -> list[dict] | None:
    """Danh sách hợp lệ [{ten, trang_thai}] hoặc None nếu dữ liệu hỏng (bỏ qua lần gọi đó)."""
    if isinstance(buoc, dict):   # AI có khi gửi {"buoc": [...]}
        buoc = buoc.get("buoc")
    if not isinstance(buoc, list):
        return None
    out = []
    for b in buoc[:TOI_DA]:
        if isinstance(b, str):
            b = {"ten": b}
        if not isinstance(b, dict):
            continue
        ten = " ".join(str(b.get("ten") or b.get("content") or b.get("subject") or "").split())[:120]
        if ten:
            tt = str(b.get("trang_thai") or b.get("status") or "").strip().lower()
            out.append({"ten": ten, "trang_thai": _TT.get(tt, "chua")})
    return out or None


def tra_loi(buoc) -> str:
    """Câu công cụ trả cho AI (ngắn để đỡ token)."""
    ds = chuan_hoa(buoc)
    if not ds:
        return "[LỖI] buoc phải là danh sách [{ten, trang_thai}]"
    return f"Đã cập nhật: {sum(b['trang_thai'] == 'xong' for b in ds)}/{len(ds)} xong."
