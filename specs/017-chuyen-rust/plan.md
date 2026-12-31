# Kế hoạch: Chuyển sang Rust những phần Kuro hưởng lợi thật

**Đặc tả**: `spec.md` (anh Phát duyệt 31/12/2026) | Mỗi giai đoạn lập kế hoạch chi tiết khi tới lượt.

## Quyết định chung

- **R1. Một tệp chạy.** Mọi phần Rust nằm trong `vo/kuro-vo.exe`, gọi bằng lệnh con. Không thêm tệp chạy thứ hai phải chép, phải kiểm.
- **R2. Chạy bản sao** trong `state/vo/` như vỏ cửa sổ (`chon_vo.ban_sao`), để không khoá tệp khi `git pull`.
- **R3. Mặc định bật cho mọi máy**, không cần `KURO_VO=rust`: người dùng không thấy gì khác ngoài nhanh hơn. Hỏng thì về Python.

## Giai đoạn A: Thống kê token

- **A1. Rust chỉ đọc nhật ký**, trả đúng thứ `_doc_claude` / `_doc_codex` trả cho từng tệp. Phép quy đổi, ngưỡng, xếp hạng giữ ở
  Python. `kuro-vo.exe doc-token`: vào là danh sách "loại<TAB>đường dẫn", ra là mỗi tệp một dòng JSON.
- **A2. Gặp gì lạ thì trả `null`**, Python đọc lại đúng tệp đó bằng mã cũ. Rust không đoán.
- **A3. Nhớ kết quả qua các lần mở Kuro**: `state/token-cache.json`, khoá theo giờ sửa và dung lượng tệp. Tệp không đổi thì không đọc lại.
- **A4. Đọc từng dòng, tối đa 8 luồng**: có nhật ký nặng 1,2 GB, nạp cả tệp thì tốn bộ nhớ.
- **Test**: cùng một bộ nhật ký mẫu có các ca khó, hai bên phải ra giống hệt; Rust hỏng thì vẫn có số.

## Giai đoạn B: Bộ công cụ cho Codex và Antigravity

- **B1. Rust chỉ là đường ống.** `kuro-vo.exe mcp [cổng]` nhận từng yêu cầu của Codex/agy rồi chuyển nguyên văn về máy chủ Kuro
  đang chạy (`POST /api/mcp`, chỉ máy này). Danh sách công cụ, lời mô tả, lệnh cấm xoá kho mạng vẫn chỉ nằm ở Python (Y4, Y5).
- **B2. Mỗi yêu cầu kèm thư mục dự án.** Trong máy chủ, thư mục hiện hành là thư mục Kuro; thiếu bước này thì tệp lưu nhầm chỗ.
- **B3. Đường lui.** Kuro không chạy, hoặc máy chủ là bản cũ chưa có `/api/mcp`: Rust bật `kuro_mcp.py` và nối thẳng vào, AI không hay
  biết. Lệnh đã gửi mà máy chủ tắt giữa chừng thì báo lỗi, KHÔNG tự gọi lại: lệnh có thể đã chạy rồi (ghi sổ, giao việc).
- **B4. Tên tệp cố định** `state/vo/kuro-mcp.exe`: agy ghi đường dẫn vào cấu hình toàn máy và được dùng cả khi Kuro tắt, nên không dùng
  tên có mã nội dung. Tệp đang chạy thì đổi tên nó đi rồi đặt bản mới vào.
- **B5. Thử trước khi khai.** Mỗi lần mở Kuro, tệp Rust phải chạy được thì mới khai cho Codex/agy; không thì khai Python như cũ.

## Giai đoạn C: Đọc Excel lớn

- **C0. Đã đo, đạt ngưỡng 3 lần**: 10-14 lần trên hồ sơ thanh toán thật, giá trị từng ô khớp `openpyxl` (bảng ở `tasks.md`).
- **C1. `kuro-vo.exe doc-excel <tệp> [trang tính]`** đọc xlsx, xlsm, xls, xlsb bằng thư viện `calamine`. Chỉ đọc, không ghi.
- **C2. AI dùng qua `server/doc_excel.py`**: hàm `ds_sheet`, `doc` trong script `tinh_python`, hoặc gõ lệnh. Trả đúng số dòng, chữ cột của
  Excel để ghi nguồn ô không lệch. Rust không đọc được thì tự dùng `openpyxl` / `xlrd`.
- **C3. Không dùng gói `python-calamine`**: phải tải thêm trên mọi máy, máy nào thiếu bản dựng sẵn thì hỏng cả lượt cập nhật.
- **C4. Không đổi `tra_cuu_hop_dong.py`**: không thử được khi ngoài mạng công ty.
