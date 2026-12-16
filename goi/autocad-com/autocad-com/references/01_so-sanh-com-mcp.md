# So sánh COM và MCP khi dùng Claude với AutoCAD

## 1. Hai cách Claude điều khiển AutoCAD

**COM (ActiveX Automation).** AutoCAD bản đầy đủ trên Windows công bố mô hình đối tượng qua COM: ứng dụng, tài liệu, Model Space, lớp, block, bảng. Python (thư viện `pywin32`) gọi trực tiếp các đối tượng này. Claude viết một script Python, chạy một lần, script tạo hoặc đọc hàng trăm đến hàng chục nghìn đối tượng.

**MCP (Model Context Protocol).** Một máy chủ MCP cung cấp cho Claude các công cụ như `create_line`, `entity_list`, `screenshot`. Mỗi lần Claude gọi công cụ, máy chủ chuyển lệnh sang AutoCAD. Máy chủ MCP được đo trong tài liệu này dùng tệp trung gian: ghi lệnh ra tệp, kích hoạt một hàm AutoLISP trong AutoCAD đọc tệp, chạy lệnh và ghi kết quả.

## 2. Số đo thực tế

Điều kiện: AutoCAD 2027, Windows 11, bản vẽ mới trống, ngày 15/12/2026. Script: `benchmark/do-toc-do.py`. Số đo chỉ tính thời gian thực thi, chưa tính thời gian Claude suy nghĩ giữa các lượt gọi.

| Phép đo | Lần 1 | Lần 2 |
|---|---|---|
| COM, vẽ 200 đường thẳng, mỗi lệnh một đường | 0,25 s (1,3 ms/đường) | 1,01 s (5,1 ms/đường) |
| COM, đọc thuộc tính lớp từng đối tượng | 2,6 ms/đối tượng | 3,1 ms/đối tượng |
| MCP, vẽ 20 đường, mỗi lệnh một đường | 1,07 s (54 ms/đường) | 1,47 s (73 ms/đường) |
| MCP batch, vẽ 200 đường trong một lô | 0,91 s (4,6 ms/đường) | 1,85 s (9,3 ms/đường) |

Hai bài thực tế bằng COM:

| Việc | Kết quả |
|---|---|
| Dựng 4 mặt bằng nhà phố 8 x 20 m (tường tô đặc, cửa, cầu thang, kích thước, trục, tên phòng) | 462 đến 548 đối tượng, 8,6 đến 10,5 giây |
| Đọc toàn bộ một bộ bản vẽ chế tạo thiết bị nâng (17.879 đối tượng, 18 bảng) | 69 giây; bóc và soát 16 bảng kê ra Excel trong một lần chạy |

## 3. Chi phí thật nằm ở số lượt gọi

Tốc độ thực thi chỉ là một phần. Với MCP, mỗi lượt gọi công cụ là một vòng: Claude soạn tham số, máy chủ chạy, kết quả trả về và được đưa vào ngữ cảnh. Một mặt bằng 500 đối tượng nếu vẽ từng lệnh cần khoảng 500 vòng như vậy. Chế độ batch giảm số vòng, nhưng Claude vẫn phải liệt kê toàn bộ tham số của từng đối tượng trong lời gọi.

Với COM, Claude viết vòng lặp và hàm dùng lại (ví dụ hàm vẽ tường có lỗ cửa), nên mã nguồn ngắn hơn nhiều so với danh sách từng đối tượng. Kết quả trả về chỉ là vài dòng tóm tắt. Đây là lý do COM tiết kiệm token rõ rệt ở các việc lớn.

## 4. Điểm mạnh, điểm yếu

### COM

Điểm mạnh:
- Nhanh, không qua tệp trung gian.
- Truy cập gần như toàn bộ mô hình đối tượng: bảng (`AcDbTable`), thuộc tính block, khung tên, kích thước, hatch có lỗ.
- Logic tính toán (khối lượng, diện tích, đối chiếu) chạy trong Python, kết hợp được thư viện như `shapely`, `openpyxl`.
- Một script dùng lại được nhiều lần, dễ lưu thành công cụ của phòng ban.

Điểm yếu:
- Chỉ chạy trên Windows với AutoCAD bản đầy đủ đang mở; AutoCAD LT không hỗ trợ.
- AutoCAD đang bận (đang chạy lệnh, hộp thoại đang mở) sẽ từ chối lời gọi. Thư viện `acadcom` tự thử lại, nhưng người dùng nên để AutoCAD ở trạng thái chờ lệnh.
- Đọc từng đối tượng tốn vài mili giây; bản vẽ rất lớn cần vài phút.
- Claude cần quyền chạy Python trên máy.

### MCP

Điểm mạnh:
- Không cần viết mã; phù hợp thao tác lẻ trong cuộc trò chuyện.
- Có sẵn công cụ chụp màn hình để Claude tự nhìn kết quả.
- Các thao tác được định nghĩa sẵn nên dễ kiểm soát phạm vi.

Điểm yếu:
- Mỗi lệnh chậm hơn nhiều so với COM khi gọi từng lệnh.
- Tốn lượt gọi và token ở việc khối lượng lớn.
- Chỉ làm được các thao tác máy chủ hỗ trợ.
- Cần kiểm tra lại kết quả: trong lần đo, một lô batch có tên lệnh không hợp lệ vẫn báo thành công nhưng không vẽ đối tượng nào. Việc đếm lại bằng COM đã phát hiện lỗi này.

## 5. Nên dùng cách nào

| Việc | Nên dùng |
|---|---|
| Dựng cả mặt bằng, nhiều tầng, nhiều chi tiết lặp | COM |
| Đọc, thống kê, bóc khối lượng cả bộ bản vẽ | COM |
| Đối chiếu bảng kê với hình vẽ, kiểm tra số liệu | COM |
| Thêm một ghi chú, sửa một lớp, xem nhanh màn hình | MCP |
| Máy không cho chạy Python | MCP |
| Kiểm tra kết quả cuối bằng hình ảnh | MCP (chụp màn hình) hoặc tự xem trong AutoCAD |

Hai cách dùng song song được: COM làm phần nặng, MCP chụp màn hình để Claude tự soát.

## Nguồn

- Số đo: `benchmark/do-toc-do.py`, chạy ngày 15/12/2026 trên AutoCAD 2027.
- AutoCAD LT không hỗ trợ ActiveX từ chương trình bên ngoài: Autodesk, "About Developing Applications With ActiveX Automation" (AutoCAD 2025 Customization Guide), tra ngày 15/12/2026.
