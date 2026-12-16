# Ra lệnh cho Claude làm việc với AutoCAD qua COM

## 1. Quy trình khuyến nghị

1. **Đọc trước.** Yêu cầu Claude thống kê bản vẽ (lớp, block, bảng, khung tên) trước khi bóc khối lượng hay sửa. Bước này giúp Claude hiểu cấu trúc bản vẽ, tránh đoán.
2. **Nêu rõ chỉ đọc hay được sửa.** Mặc định Claude chỉ đọc. Muốn sửa, nói rõ phạm vi sửa và yêu cầu lưu bản sao trước.
3. **Yêu cầu nguồn cho từng con số.** Với khối lượng, yêu cầu Claude ghi bảng nào, dòng nào, tờ bản vẽ nào.
4. **Kiểm tra kết quả.** Yêu cầu Claude đếm lại số đối tượng đã tạo, hoặc mở AutoCAD xem trực tiếp.

## 2. Mẫu câu lệnh

### Đọc và thống kê

> Đọc bản vẽ đang mở trong AutoCAD qua COM. Thống kê số đối tượng theo loại, theo lớp, các block có thuộc tính và các bảng. Chỉ đọc, không sửa gì.

### Bóc khối lượng từ bảng kê

> Trong bản vẽ "ten-ban-ve", đọc mọi bảng kê vật tư. Gán mỗi bảng vào tờ bản vẽ theo khung tên (block khung tên tên là "A3"). Tính lại khối lượng từng tấm thép theo dày x rộng x dài x 7850 kg/m³, kiểm tra tổng từng dòng và tổng bảng. Xuất Excel gồm sheet tổng hợp, sheet soát từng dòng và sheet các điểm cần xem lại. Số bộ của mỗi cụm lấy theo ghi chú dưới bảng; chỗ nào không ghi thì đánh dấu cần xác nhận.

### Dựng bản vẽ mới

> Mở bản vẽ mới, dựng mặt bằng nhà phố 5 x 20 m, 3 tầng. Tường ngoài 200, tường ngăn 110, đơn vị mm. Mỗi tầng có cửa đi, cửa sổ, cầu thang, tên phòng kèm diện tích, kích thước và lưới trục. Đặt lớp theo tiền tố A-WALL, A-DOOR, A-WIND. Vẽ xong đếm số đối tượng và báo thời gian.

### Đối chiếu

> So sánh khối lượng ghi trong bảng lắp của dầm biên với tổng bảng chi tiết của từng cụm con, báo các chỗ lệch kèm số bảng và số dòng.

## 3. Lưu ý khi dùng

- Để AutoCAD ở trạng thái chờ lệnh (không mở hộp thoại, không đang chạy lệnh) khi Claude chạy script.
- Bản vẽ lớn (trên 10.000 đối tượng) cần một đến vài phút để đọc hết. Yêu cầu Claude lưu kết quả đọc ra tệp JSON rồi xử lý tiếp từ tệp, tránh đọc lại nhiều lần.
- Chữ dùng font TCVN3 cũ (.VnArial) có thể hiện thành ký tự lạ khi đọc qua COM. Yêu cầu Claude chuyển mã sang Unicode khi tổng hợp.
- Bản vẽ của khách hàng chỉ xử lý trên máy; không đưa lên kho mã công khai.
