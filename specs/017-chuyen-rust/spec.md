# Đặc tả: Chuyển sang Rust những phần Kuro hưởng lợi thật

**Người yêu cầu**: anh Phát, 31/12/2026: "xem còn gì chuyển sang rust thì chuyển hết, từ tính toán, suy nghĩ hay các agent"
**Trạng thái**: anh Phát duyệt 31/12/2026, Giai đoạn A, B, C xong | **Nối tiếp**: `specs/016-vo-rust` (vỏ cửa sổ, đã xong Giai đoạn 0 - 2)

## 1. Vì sao

Kuro ngoài cửa sổ còn khoảng 15.900 dòng Python ở máy chủ, 104 đường gọi. Đã rà từng phần và đo trên máy anh ngày
31/12/2026. Chỉ chuyển phần mà đo thấy Python là chỗ chậm hoặc nặng; phần còn lại chờ mạng, chờ AI, hoặc đã là C/C++/Rust sẵn.

## 2. Kết quả rà

### Chuyển được và đáng chuyển

| Phần | Hiện nay | Với Rust |
|---|---|---|
| **A. Thống kê token** (`token_stats.py`): đọc 5,2 GB nhật ký AI trong 30 ngày | 18,9 giây lần đầu mở bảng; riêng phần đọc 10,8 giây | Bản thử: 2,7 giây, số khớp tuyệt đối. Nhớ kết quả tệp cũ thì các lần sau gần như tức thì |
| **B. Bộ công cụ cho Codex và Antigravity** (`kuro_mcp.py`) | Mỗi lượt hỏi bật một tiến trình Python: 0,7 giây, 63 MB | Ước dưới 0,05 giây và vài MB, chưa thử |
| **C. Đọc Excel lớn** (BCSL, dự toán, danh mục hợp đồng) | 60.000 dòng mất 3,2 giây | Ước nhanh hơn nhiều lần, chưa thử |
| **D. Kuro pet** (Giai đoạn 3 của 016) | Chỉ có ở vỏ Python | Có rồi thì bỏ được vỏ Python |

### Không chuyển, và lý do

| Phần | Lý do |
|---|---|
| **Suy nghĩ của AI** | Chạy trên máy chủ của Anthropic, OpenAI, Google. Mã trên máy anh không đụng tới được |
| **Codex** | Đã viết bằng Rust sẵn |
| **Claude Code, Antigravity** | Phần mềm đóng của hãng, chỉ gọi chứ không sửa được |
| **Các cộng sự (agent) và skill** | Là tệp chữ mô tả vai trò và quy trình, không phải chương trình. Không có gì để chạy nhanh hơn |
| **Phép tính kỹ thuật** (`tinh_python`) | AI viết đoạn Python mới cho từng bài, có nguồn và script để anh soát. Rust phải dựng lại mỗi bài, và mất thư viện tính sẵn |
| **Đọc PDF, nhận chữ trong ảnh** | Phần nặng đã chạy bằng C/C++ (pdfium, onnxruntime) |
| **Điều khiển Word, Excel** (`office_an.py`) | Thời gian là chờ Office |
| **Máy chủ và phần điều phối AI** (`main.py`, `engine.py`...) | Tốn khoảng 0,03 giây mỗi lượt. Bộ gọi Claude chính hãng chỉ có cho Python và TypeScript; viết lại dễ hỏng mà không nhanh hơn |

"Thông số ngữ cảnh" lần đầu mất 4 - 5 giây là chờ Claude Code trả lời, Rust không rút ngắn được.

## 3. Yêu cầu

- **Y1. Đúng số trước, nhanh sau.** Bản Rust phải cho kết quả giống hệt bản Python trên cùng dữ liệu, có test so hai bên.
- **Y2. Luôn có đường lui.** Thiếu tệp Rust hoặc nó lỗi thì Kuro tự dùng mã Python như cũ, không hiện lỗi cho người dùng.
- **Y3. Mọi máy, mọi bộ não.** Tệp chạy đi kèm repo, người dùng không cài Rust. Công cụ chạy với Claude, Codex, Antigravity,
  OpenRouter như hiện nay.
- **Y4. Giữ nguyên hàng rào an toàn.** Lệnh cấm xoá trên kho mạng công ty vẫn chỉ có MỘT nơi quyết định, là mã Python hiện
  có. Bản Rust không chép lại luật này mà gửi yêu cầu về máy chủ Kuro.
- **Y5. Một phép tính, một nơi.** Phần Rust thay hẳn thì mã Python cũ chỉ giữ làm đường lui, không thêm tính năng ở hai nơi.

## 4. Thứ tự làm (mỗi giai đoạn xong thì dừng để anh thử)

1. **A. Thống kê token**: nhỏ nhất, đã có bản thử khớp số.
2. **B. Bộ công cụ cho Codex và Antigravity**: máy chủ Kuro đang chạy thì gửi yêu cầu về đó; không chạy thì bật bản Python.
3. **C. Đọc Excel lớn**: đo trước trên một tệp BCSL thật, chỉ đọc. Không nhanh hơn ít nhất 3 lần thì bỏ mục này.
4. **D. Kuro pet**: viết kế hoạch riêng, theo `specs/016` mục R11.

## 5. Tiêu chí hoàn thành

- **TC1** Bảng token 30 ngày trên máy anh: lần đầu dưới 5 giây, lần sau dưới 1 giây kể cả sau khi mở lại Kuro.
- **TC2** Số token từng ngày, từng nguồn giống hệt bản Python.
- **TC3** Codex gọi công cụ Kuro: thời gian bật dưới 0,1 giây, bộ nhớ dưới 15 MB.
- **TC4** Cả 12 công cụ trả kết quả như cũ; lệnh xoá trên kho mạng vẫn bị chặn khi gọi qua đường mới.
- **TC5** Xoá tệp Rust đi: mọi thứ vẫn chạy bằng Python.
- **TC6** Đọc Excel cho đúng giá trị từng ô so với `openpyxl` trên tệp BCSL thật.

## 6. Ngoài phạm vi

Viết lại máy chủ, giao diện trang, skill và cộng sự; sửa Claude Code, Codex, Antigravity.
