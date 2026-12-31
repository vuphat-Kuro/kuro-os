# 018 - Rust nằm thẳng trong Kuro

Yêu cầu (31/12/2026): "cài rust thẳng vào kuro luôn, kiểm tra lại toàn bộ dự án, cái nào đổi sang rust được thì đổi luôn".
Kế thừa yêu cầu Y1-Y5 của `specs/017-chuyen-rust/spec.md` (đúng số trước, luôn có đường lui, mọi máy, mọi bộ não, luật an toàn một chỗ).

## Soát toàn bộ

| Phần | Đo được | Quyết định |
|---|---|---|
| Phép tính thường của AI | 0,044 giây mỗi lần, gần hết là bật Python | **Chuyển**: `vo/src/tinh.rs`, công cụ `tinh_nhanh` |
| Cửa sổ | Python 3,4 giây, Rust 0,27 giây | **Đổi mặc định** sang Rust |
| MCP plugin (CADCraft, BIMCraft, SolidCraft, PdfCraft, HaTangBIM) | lớp Python đứng giữa: 0,1 giây, 25 MB mỗi MCP | **Bỏ lớp đó**, chạy thẳng phần mềm |
| Thẻ Plugins | 3,7 giây: 13 lần kiểm tra nối đuôi | **Chạy cùng lúc** (không cần Rust) |
| Thống kê token, đọc Excel, cầu MCP | đã là Rust từ 017 | Giữ |
| Các đường API còn lại của máy chủ | hầu hết dưới 0,1 giây, phần chậm là chờ mạng hoặc chờ Claude Code | Giữ Python: chuyển không nhanh hơn |
| Gọi AI (Agent SDK) | chỉ có bản Python và TypeScript | Giữ |
| Tiết diện, khung, IFC, PDF, OCR, Word/Excel | thư viện ngoài, không có bản Rust tương đương đã kiểm | Giữ |
| AI, agent, skill | AI chạy trên máy chủ của hãng; agent, skill là văn bản | Không có gì để chuyển |

Kết luận: chưa bỏ hẳn Python được.

## `tinh_nhanh`

- Đầu vào: mỗi dòng `tên = biểu thức  # đơn vị, nguồn`, cú pháp Python. Không vòng lặp, không đọc ghi tệp.
- Mọi số là f64. In 12 chữ số có nghĩa. So sánh bỏ qua lệch dưới 1e-12 (0.1+0.2 bằng 0.3), kẻo ĐẠT thành KHÔNG ĐẠT vì sai số máy.
- `round` như Python: đúng nửa về số chẵn (2.5 ra 2), khác ROUND của Excel.
- Ra số vô hạn hoặc không xác định thì báo lỗi kèm số dòng, không in `inf`, `nan`.
- Không kiểm đơn vị.
- Đường lui là `tinh_python`: `tinh_nhanh` không chạy được thì trả lời chỉ AI sang đó. Không viết bộ tính thứ hai bằng Python.

## Việc

- [x] `vo/src/tinh.rs` và test Rust
- [x] Nối vào Claude (`calc.py`), Codex và agy (`kuro_mcp.py`), định tuyến, lời nhắc, skill, agent
- [x] Cửa sổ Rust mặc định, `KURO_VO=python` để quay lại
- [x] `goi.lenh_mcp_that`: chạy thẳng phần mềm của plugin
- [x] Thẻ Plugins kiểm tra cùng lúc
- [x] So 3.000 biểu thức với Python, chạy đủ bộ test, một lượt Claude thật
- [ ] Thử trên máy khác, và lượt thật bằng Codex, agy
