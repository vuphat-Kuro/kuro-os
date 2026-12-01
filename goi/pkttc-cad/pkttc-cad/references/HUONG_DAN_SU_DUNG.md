# Hướng dẫn sử dụng PKTTC CAD Standard (`pkttc-cad`)

## 1. Khởi tạo & Chuẩn hóa bản vẽ mới hoặc bản vẽ cũ
- **Bằng lệnh .NET (`PKCAD_INIT`):** Tạo tức thì `76` Master Layer, `5` TextStyle Unicode (`uv-abc`, `Arial Unicode MS-20`, `Arial Unicode MS`, `Arial Unicode MS-35` Bold, `Arial Unicode MS-50` Bold), hệ DimStyle cơ sở `D50`/`DA3-50`/`DM500` và đồng bộ `LTSCALE = 1`, `PSLTSCALE = 1`, `MSLTSCALE = 1`.
- **Bằng lệnh AutoLISP (`111`):** Cho phép chọn lọc từng nhóm `[General/Road/Bridge/Temp/All]` và đơn vị `[mm/m]`.

## 2. Kiểm toán & Xử lý bản vẽ thực tế
- `PKCAD_AUDIT`: Đọc toàn bộ ModelSpace và mọi PaperSpace Layout, xuất dòng tóm tắt `PKCAD_AUDIT_SUMMARY|...`.
- `PKCAD_FIX_VPORT`: Khóa 100% Viewport (`vp.Locked = true`) trên mọi Layout và chuyển về lớp không in `GN-VPORT-NP` (`BYLAYER`). Tự xử lý an toàn cả khi Viewport đang nằm trên Layer bị khóa.
- `PKCAD_DIM_OVERRIDES`: Thống kê mọi Dimension bị ghi đè số đo để kỹ sư soát xét thủ công, không tự ý xóa dữ liệu của người thiết kế.

## 3. Lưu ý 3 nhóm lệnh LISP đã chuẩn hóa tên (tránh trùng lệnh)
- `CLEL`: Gom Leader về lớp `AN-DIM` `BYLAYER` (trước đây đặt nhầm là `CLL`; lệnh `CLL` được giữ nguyên cho chọn Line theo chiều dài).
- `STT2`: Đánh số thứ tự nhanh Text/Att/Dim (trước đây trùng với `STT` của Lee Mac NumInc).
- `??`: Hiển thị bảng tra cứu lệnh thống nhất PKTTC; các bảng hướng dẫn riêng dùng `HELP_TCD`, `HELP_DT`, `HELP_STT2`.
