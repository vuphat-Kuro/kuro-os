# Lỗi thường gặp

| Hiện tượng | Nguyên nhân | Cách xử lý |
|---|---|---|
| `Chua mo AutoCAD` hoặc `Operation unavailable` khi kết nối | AutoCAD chưa chạy, hoặc khác quyền chạy với Python | Mở AutoCAD trước; chạy Python và AutoCAD cùng quyền (cùng thường hoặc cùng quản trị) |
| `Failed to get the Document object` | AutoCAD đang ở màn hình Start, chưa có bản vẽ nào | Mở hoặc tạo một bản vẽ, hoặc dùng `cad.new_drawing()` |
| `Call was rejected by callee` | AutoCAD đang bận | Thư viện `acadcom` tự thử lại tối đa 10 giây; để AutoCAD ở trạng thái chờ lệnh |
| Lỗi kiểu dữ liệu khi truyền tọa độ | COM cần mảng số thực dạng VARIANT | Dùng hàm `vec(x, y, 0)` của `acadcom` |
| Chữ tiếng Việt hiện ô vuông | Kiểu chữ dùng font SHX không có tiếng Việt | Gọi `cad.text_font("Arial")` trước khi viết chữ |
| Chữ đọc ra thành `VËn tèc`, `Tæng` | Chữ gốc gõ bằng bảng mã TCVN3 | Chuyển mã TCVN3 sang Unicode khi xử lý |
| `AcDbZombieEntity` trong thống kê | Đối tượng của ứng dụng khác (ví dụ AutoCAD Mechanical) mà bản đang chạy không đọc được | Bỏ qua khi bóc khối lượng; mở bằng đúng ứng dụng nếu cần đọc |
| Hatch báo lỗi khi `Evaluate` | Biên không kín hoặc tự cắt | Kiểm tra lại tọa độ biên, dùng `shapely` để hợp nhất trước khi tô |
| Đọc bản vẽ lớn rất lâu | Mỗi đối tượng tốn vài mili giây qua COM | Lọc theo loại cần đọc, lưu kết quả ra JSON để dùng lại |
| AutoCAD LT không kết nối được | AutoCAD LT không hỗ trợ ActiveX từ chương trình bên ngoài | Dùng AutoCAD bản đầy đủ |
