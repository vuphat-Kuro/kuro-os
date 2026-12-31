# Đặc tả: Vỏ cửa sổ Kuro viết bằng Rust

**Ngày**: 2026-12-31 | **Trạng thái**: anh Phát đã duyệt đặc tả 31/12/2026 (chốt cả 3 đề xuất ở mục 8)
**Đầu vào**: anh Phát muốn chuyển Kuro sang Rust "để tăng tốc và giảm dung lượng lưu trữ", và chọn vẫn làm Rust sau
khi xem số đo ngày 31/12/2026.

## 1. Hiện trạng (kiểm trong mã và đo trên máy anh Phát ngày 31/12/2026, bản v1.10.23)

- Vỏ cửa sổ là `app_desktop.py`, 1.954 dòng Python, dùng thư viện `pywebview`. Vỏ mở trang Kuro trong WebView2 (nhân
  Edge có sẵn của Windows).
- Vỏ và máy chủ Kuro chạy chung một tiến trình. Cửa sổ chỉ hiện SAU KHI máy chủ sẵn sàng (vỏ chờ tối đa 30 giây), nên
  bấm biểu tượng xong anh không thấy gì trong lúc chờ.
- Vỏ chạy chế độ riêng tư: mỗi lần tắt là xoá hết những gì trang ghi nhớ (bề rộng cột trái, chấm "chưa đọc", nhóm dự
  án đang gập, mức suy nghĩ...). Riêng màu Sáng/Tối được lưu ra tệp nên còn.
- Trang gọi vỏ qua `window.pywebview.api`, 14 lệnh.
- Máy anh Phát đã có đủ đồ dựng Rust (cargo 1.98.1, Visual Studio Build Tools 2022). Máy người dùng khác thì không.

| Số đo | Giá trị |
|---|---|
| Kuro tự xử lý trong một lượt hỏi (AI giả lập, chưa gồm lúc chuẩn bị lời dặn và gọi chương trình AI) | khoảng 0,03 giây |
| Nạp mã máy chủ | khoảng 1 giây (lần đầu 2 giây) |
| Các thư viện Python chỉ vỏ dùng (`pywebview`, `pythonnet`, `clr_loader`) | khoảng 3 MB |
| Từ lúc bấm biểu tượng tới lúc thấy cửa sổ; bộ nhớ của vỏ | chưa đo, đo ở Giai đoạn 0 |

## 2. Được gì và không được gì

**Kỳ vọng được:**
- Bấm biểu tượng là thấy cửa sổ gần như ngay, máy chủ nạp phía sau.
- Máy chủ lỗi thì cửa sổ vẫn còn, hiện lỗi và nút "Khởi động lại", không tắt cả ứng dụng.
- Trang nhớ được cài đặt giữa các lần mở.

**Không được, nói rõ để không kỳ vọng nhầm:**
- AI không trả lời nhanh hơn và không tốn ít token hơn.
- Ổ đĩa không giảm: bỏ được khoảng 3 MB thư viện nhưng thêm một tệp chạy Rust cỡ vài MB. Python và các thư viện tính
  toán vẫn phải giữ. Muốn giảm dung lượng thì dọn tệp video, là việc riêng.

## 3. Yêu cầu

### Y1. Mở nhanh
- Cửa sổ hiện ngay với màn hình chờ mang logo Kuro, đúng màu Sáng/Tối đã lưu. Máy chủ sẵn sàng thì chuyển sang trang Kuro.
- Máy chủ không lên: ghi lý do, cách sửa như hiện nay (thiếu thư viện, cổng bị chiếm) và nút "Khởi động lại".

### Y2. Máy chủ Python là tiến trình con của vỏ
- Vỏ bật máy chủ bằng Python trong `.venv`, không hiện cửa sổ đen.
- Tắt vỏ, kể cả khi vỏ bị tắt đột ngột, thì máy chủ và các chương trình AI con tắt theo, không để sót tiến trình.
- Bấm đúp biểu tượng hai lần chỉ có một Kuro chạy; lần hai đưa cửa sổ đang mở lên trước.

### Y3. Đủ tính năng vỏ hiện có
- Cửa sổ chính: cỡ nhỏ nhất 960x620, biểu tượng, màu thanh tiêu đề theo Sáng/Tối, F5 / Ctrl+R / Ctrl+F5 tải lại.
- Chọn thư mục, dán tệp đã copy từ Explorer.
- Chat nhỏ: kéo, đổi cỡ 8 cạnh, luôn nổi, tự mờ khi rời chuột, phím tắt Alt+K, nhớ vị trí.
- Kuro pet: hiện, kéo, đổi cỡ, động tác, bong bóng chữ, thả tệp lên pet, bảng tuỳ chọn, chụp màn hình, hỏi thứ vừa
  copy, lệnh nhanh, nhập giọng nói, kiểm tra AutoCAD/Revit/Tekla/Navisworks.

### Y4. Trang Kuro không phải viết lại
- Vỏ Rust cung cấp đúng 14 lệnh trang đang gọi, cùng tên, cùng kiểu trả về. `dashboard/` chạy được với cả hai vỏ.
- Vỏ chỉ nhận lệnh từ trang Kuro trên máy này (`127.0.0.1`, đúng cổng). Trang web khác mở trong cửa sổ không gọi được.

### Y5. Nhớ cài đặt của trang
- Tắt mở lại vẫn còn bề rộng cột trái, chấm chưa đọc, nhóm đang gập, mức suy nghĩ. Cập nhật Kuro xong không bị dính
  giao diện cũ do bộ nhớ đệm.

### Y6. Máy khác dùng được mà không cài Rust
- Người dùng nhận vỏ mới bằng đúng cách cập nhật hiện nay, không cài thêm gì.
- Vỏ đang chạy không được làm hỏng việc cập nhật (Windows khoá tệp chạy đang mở).

### Y7. Luôn có đường lui
- Giữ `app_desktop.py`. Tệp Rust thiếu, bị phần mềm diệt virus chặn hoặc không chạy được thì tự mở vỏ Python.
- Công tắc `KURO_VO=python|rust` trong `.env`. Mặc định vẫn là `python` cho tới khi anh duyệt đổi.

## 4. Không làm trong đặc tả này

- Không viết lại máy chủ, công cụ tính toán, đọc PDF/Excel, điều khiển AutoCAD/Office.
- Không đổi giao diện trang Kuro.
- Không làm bản Mac/Linux.
- Không gỡ thư viện Python nào, vì vỏ Python còn là đường lui.

## 5. Chia giai đoạn

| Giai đoạn | Làm gì | Xong khi |
|---|---|---|
| 0. Đo và thử | Đo vỏ Python; dựng vỏ Rust tối thiểu: màn hình chờ, bật máy chủ, mở trang | Có bảng so sánh thật; anh quyết làm tiếp hay dừng |
| 1. Cửa sổ chính | Y1, Y2, Y4, Y5, Y6, Y7 và phần cửa sổ chính của Y3 | Dùng hằng ngày được, chưa có chat nhỏ và pet |
| 2. Chat nhỏ | Phần chat nhỏ của Y3 | Ngang vỏ Python, trừ pet |
| 3. Kuro pet | Phần pet của Y3 | Đủ tính năng; anh duyệt thì đổi mặc định |

## 6. Tiêu chí nghiệm thu

- **TC1** Thời gian từ lúc bấm tới lúc thấy cửa sổ: dưới 1 giây, và nhanh hơn vỏ Python đo cùng máy.
- **TC2** Thời gian từ lúc bấm tới lúc gõ được câu hỏi: không chậm hơn vỏ Python.
- **TC3** Bộ nhớ của vỏ và máy chủ cộng lại (không tính WebView2): không nhiều hơn vỏ Python.
- **TC4** Tệp chạy Rust không quá 10 MB.
- **TC5** Tắt vỏ bằng nút X và bằng Task Manager: không còn tiến trình Python hay AI nào của Kuro.
- **TC6** Đặt cột trái rộng 450, tắt hẳn rồi mở lại: vẫn 450.
- **TC7** Đổi tên tệp Rust cho nó mất đi: Kuro vẫn mở bằng vỏ Python.
- **TC8** Đang mở vỏ Rust mà bấm cập nhật: cập nhật xong và mở lại được.
- **TC9** Trang web lạ mở trong cửa sổ gọi lệnh của vỏ: bị từ chối.
- **TC10** Chạy được trên ít nhất một máy khác không cài Rust.

## 7. Rủi ro

- **Diệt virus**: tệp chạy tự dựng, chưa ký số, có thể bị Windows hoặc phần mềm công ty chặn. Y7 là đường lui.
- **Hai vỏ song song**: sửa vỏ phải sửa hai nơi cho tới khi đổi mặc định. Trong lúc đó không thêm tính năng mới cho vỏ.
- **Thêm một ngôn ngữ**: người sửa vỏ (anh Phát, anh Nghĩa) phải cài đồ dựng Rust.
- **Pet khó nhất**: 666 dòng gọi thẳng Windows nên để cuối, và có thể dừng ở Giai đoạn 2.

## 8. Cần anh chốt (em đề xuất sẵn, duyệt là lấy theo đề xuất)

1. **Mức dừng sau Giai đoạn 0**: nếu không đạt TC1 thì dừng, giữ vỏ Python. *Đề xuất: có.*
2. **Đưa tệp Rust tới các máy**: để thẳng trong repo, chỉ thêm bản mới khi vỏ đổi. Cập nhật như cũ nhưng mỗi lần đổi vỏ
   repo nặng thêm vài MB. *Đề xuất: để trong repo.*
3. **Lỗi mất cài đặt khi tắt Kuro (Y5)**: sửa trước ở vỏ Python ngay trong Giai đoạn 0, không chờ vỏ Rust.
   *Đề xuất: sửa trước.*
