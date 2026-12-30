# Đặc tả: Phiên con - Kuro gợi ý và tạo phiên riêng cho việc tách được

**Ngày**: 2026-12-30 | **Trạng thái**: anh Phát đã duyệt đặc tả 30/12/2026 (chốt cả 3 đề xuất ở mục 8); kế hoạch `plan.md` đã duyệt 30/12/2026, danh sách việc ở `tasks.md`
**Đầu vào**: ảnh cột trái của app Claude Code (các phiên thụt vào dưới phiên mẹ, phiên đang chạy có chấm tròn) kèm câu
"có thể cho kuro tạo phiên hoặc gợi ý phiên như thế này được không".

## 1. Hiện trạng (đã kiểm trong mã ngày 30/12/2026, bản v1.10.18)

- Kuro đã chạy được nhiều phiên cùng lúc: mỗi phiên một lượt AI riêng, phiên đang chạy có dấu ở cột trái.
- Cột trái gom phiên theo dự án (specs/014), trong mỗi dự án các phiên nằm phẳng một hàng, không có quan hệ mẹ - con.
- Bảng `sessions` chưa có cột nào ghi "phiên này sinh ra từ phiên nào".
- AI chưa có công cụ nào để mở hay đề nghị mở phiên. Muốn tách việc, người dùng tự bấm "Phiên mới" rồi gõ lại bối cảnh.
- Đã có sẵn đường cho mọi bộ não gọi công cụ Kuro: `server/calc.py` (Claude, bộ não API) và `server/kuro_mcp.py`
  (Codex, Antigravity). Công cụ `tien_do` (specs/007) là mẫu: AI gọi, Kuro vẽ khung trong khung chat.

## 2. Anh muốn gì

Khi đang làm một việc mà nảy ra việc khác tách được (ví dụ đang bóc khối lượng thì cần lập thêm bảng tiến độ), Kuro
đề nghị mở phiên riêng cho việc đó, hoặc mở luôn khi anh bảo. Phiên mới nằm thụt vào dưới phiên mẹ ở cột trái như
Claude Code, chạy song song, không làm phiên mẹ dài thêm.

## 3. Đề xuất (anh đổi được từng điểm)

### Y1. Cây phiên ở cột trái
- Phiên con thụt vào dưới phiên mẹ, phiên mẹ có mũi tên gập/mở. Phiên đang chạy có chấm tròn, chạy xong chưa đọc thì
  chấm đổi màu.
- Lưu được nhiều cấp (con của con), hiển thị thụt tối đa 2 cấp cho khỏi hẹp chữ.
- Xoá phiên mẹ: phiên con được giữ lại và trồi lên thành phiên thường. Không xoá dây chuyền.

### Y2. Kuro gợi ý phiên (mặc định)
- AI thấy một việc tách được thì viết một khối đánh dấu `<de_xuat_phien>` ở cuối câu trả lời (tiêu đề, nội dung giao
  việc; anh Phát duyệt đổi từ công cụ sang khối đánh dấu 30/12/2026, lý do ở `plan.md` Q1). Kuro tách khối ra, vẽ một thẻ
  trong khung chat: tên việc, 1 - 2 dòng mô tả, hai nút **Mở phiên** và **Làm tại đây**.
- Chưa bấm thì không tốn token nào cho việc đó. Bấm **Mở phiên**: Kuro tạo phiên con và gửi nội dung giao việc làm
  câu hỏi đầu tiên. Bấm **Làm tại đây**: AI làm tiếp ngay trong phiên đang mở.
- Tối đa 3 thẻ mỗi lượt. Thẻ lưu cùng tin nhắn nên tải lại trang vẫn còn; thẻ đã bấm thì ghi rõ đã mở phiên nào.

### Y3. Kuro tạo phiên ngay (chỉ khi anh nói rõ)
- Anh nói "tách việc này ra phiên riêng", "chạy song song", "mở phiên khác làm" thì Kuro mở luôn các phiên được gợi
  ý trong lượt đó, không chờ bấm. Máy chủ so chữ trong câu anh gõ để quyết định, không để AI quyết (`plan.md` Q2).
- AI KHÔNG tự mở phiên khi anh chưa nói: mỗi phiên con là một lượt AI tốn token, trái mục tiêu tiết kiệm.
- Thêm nút tay: menu "..." của một phiên có mục "Tách phiên con" để anh tự mở phiên con trống dưới phiên đó.

### Y4. Phiên con nhận gì, báo lại gì
- Phiên con bắt đầu sạch: chỉ nhận nội dung giao việc, cùng thư mục dự án, cùng bộ não và model của phiên mẹ. Không
  chép cả hội thoại mẹ sang (đây là chỗ tiết kiệm token). Cộng sự do Kuro tự chọn theo nội dung giao việc (specs/014).
- Phiên con xong: phiên mẹ hiện một dòng báo "Phiên con <tên> đã xong" kèm đường bấm sang. Dòng này do Kuro ghi,
  không gọi AI, không tốn token.

### Y5. Mọi bộ não
- Khối đánh dấu được tách ở một chỗ dùng chung (`engine.chat`), nên Claude, bộ não API, Codex, Antigravity đều gợi ý được.
- Tắt cả tính năng bằng `KURO_PHIEN_CON=0` trong `.env` (thêm vào `env.example`).

## 4. Tiêu chí nghiệm thu

- TC1: Hỏi một câu gồm hai việc tách được, Kuro hiện ít nhất một thẻ gợi ý; chưa bấm thì không có phiên mới nào.
- TC2: Bấm **Mở phiên**: phiên con hiện thụt dưới phiên mẹ, tự chạy, phiên mẹ vẫn gõ tiếp được.
- TC3: Nói "tách ra phiên riêng": phiên con được tạo và chạy mà không cần bấm.
- TC4: Phiên con xong: phiên mẹ có dòng báo, bấm vào sang đúng phiên con. Dòng báo không làm tăng token của phiên mẹ.
- TC5: Tải lại trang, đổi máy: cây phiên và các thẻ còn nguyên.
- TC6: Xoá phiên mẹ: phiên con còn và thành phiên thường.
- TC7: Làm lại TC1 - TC2 với ít nhất hai bộ não khác nhau (Claude và Codex).
- TC8: Phiên cũ trước bản này vẫn mở, vẫn hiện như cũ; toàn bộ test hiện có vẫn qua.

## 5. Ngoài phạm vi đợt này

- AI ở phiên mẹ tự đọc kết quả phiên con rồi làm tiếp (tốn token, cần bàn riêng).
- Phiên con nhận cả hội thoại mẹ ("fork").
- Gợi ý phiên qua Telegram và lịch hẹn.
- Kéo thả để đổi phiên mẹ.

## 6. Thứ tự làm (mỗi giai đoạn đẩy lên được riêng)

1. **Cây phiên + nút "Tách phiên con"** (ước 1 ngày): cột `parent` trong bảng phiên, vẽ cây ở cột trái. Dùng được
   ngay bằng tay, chưa cần AI.
2. **Thẻ gợi ý** (ước 1 đến 2 ngày): khối đánh dấu cho mọi bộ não, thẻ trong khung chat, hai nút.
3. **Tạo ngay + báo về phiên mẹ** (ước 1 ngày): tự mở khi anh nói rõ, dòng báo khi phiên con xong.

## 7. Rủi ro

- AI gợi ý quá nhiều gây phiền: giới hạn 3 thẻ mỗi lượt, lời dặn cho AI ghi chỉ gợi ý việc thật sự tách được.
- Nhiều phiên chạy cùng lúc làm máy yếu chậm và tốn token: Y3 chỉ chạy khi anh nói rõ; cần anh chốt có giới hạn số
  phiên con chạy cùng lúc không (đề xuất 3).
- Antigravity và bộ não API chưa thử thật được trên máy anh Phát (tài khoản agy bị khoá, chưa cấu hình model miễn
  phí), nên TC7 chỉ chắc với Claude và Codex.

## 8. Cần anh chốt

1. Kuro có được tự mở phiên con khi anh chưa nói không? Đề xuất: **không**, chỉ gợi ý bằng thẻ (Y2, Y3).
2. Phiên con xong, phiên mẹ chỉ hiện một dòng báo hay AI phải tự làm tiếp? Đề xuất: **chỉ dòng báo** (Y4).
3. Giới hạn số phiên con chạy cùng lúc? Đề xuất: **3**.
