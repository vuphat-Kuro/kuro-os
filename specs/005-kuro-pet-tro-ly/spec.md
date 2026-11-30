# Đặc tả tính năng: Kuro pet thành lối tắt làm việc

**Nhánh**: `005-kuro-pet-tro-ly` (làm trên `main`) | **Ngày tạo**: 2026-11-30 | **Trạng thái**: Đang làm

**Đầu vào**: "Nghĩ xem con pet này có thể làm gì nữa, nếu chỉ như thế này thì gỡ nó ra cho đỡ nặng" -> người dùng chọn
"làm hết (5 gợi ý) và thêm động tác của pet và chỉnh lại ngón tay của pet". Nối tiếp specs/004 (pet chạy song hành).

## Kịch bản sử dụng

1. **Thả tệp lên pet (P1)**: đang ở Explorer/AutoCAD, kéo bản vẽ PDF, Excel, ảnh thả vào pet -> chat nhỏ mở, đường
   dẫn tệp đã nằm trong ô chat (Kuro tự mở PDF như khi dán tệp), pet làm động tác "ăn" tệp.
2. **Chụp vùng màn hình hỏi Kuro (P1)**: menu pet "Chụp màn hình hỏi Kuro" -> công cụ khoanh vùng của Windows ->
   ảnh vùng đó gắn vào chat nhỏ.
3. **Bong bóng báo (P2)**: Kuro trả lời xong / gặp lỗi / ngữ cảnh gần đầy khi người dùng đang ở app khác -> bong bóng
   1-3 dòng cạnh pet trong 8 giây; bấm bong bóng mở chat nhỏ.
4. **Hỏi về thứ vừa copy (P2)**: menu "Hỏi về thứ vừa copy": chữ -> đưa vào ô chat dạng trích dẫn; ảnh -> gắn ảnh;
   tệp copy trong Explorer -> đường dẫn tệp.
5. **Pet báo động (P3)**: ngữ cảnh vượt ngưỡng hoặc lượt chat lỗi -> pet đổi nét lo lắng (đèn tai đỏ) tới khi người
   dùng mở lại Kuro.
6. **Động tác (P1)**: rảnh thì thở, chớp mắt, thỉnh thoảng vẫy tay, nhảy nhẹ, nghiêng đầu nhìn quanh; nghĩ thì nghiêng
   đầu; làm việc thì gõ bảng, gật đầu; bị kéo thì giật mình; nhận tệp thì há miệng "ăn".
6b. **Biểu cảm theo bảng sticker người dùng gửi (P1, thêm 2026-11-30)**: làm việc + `</>` (chạy công cụ), thắc mắc
   "?" (nghĩ), bóng đèn (viết), tích xanh + mắt ^^ (xong), tam giác đỏ + mắt >< (lỗi/ngữ cảnh đầy), ngủ "zzz" (rảnh
   5 phút), trái tim (nhận tệp, rảnh), lấp lánh (vẫy, nhảy), sóng âm (chờ chụp màn hình).
7. **Ngón tay (P1)**: tay giơ ngón cái có nắm tay rõ các ngón gập và móng ngón cái; tay cầm bảng có ngón ôm mép bảng.

8. **Hình chính thức (P1, thêm 2026-11-30)**: dùng bộ 9 trạng thái anh Nghĩa vẽ (idle, thinking, working, replying,
   success, error, sleeping, updating, connecting), bỏ hình vector Kuro tự vẽ.

## Yêu cầu chức năng

- **FR-001**: Thả tệp lên pet nhận được nhiều tệp một lần; chỉ chèn đường dẫn (không chép tệp lên kho mạng).
- **FR-002**: Chụp màn hình dùng công cụ khoanh vùng có sẵn của Windows (`ms-screenclip:`); máy không có thì chụp cả
  màn hình; người dùng bấm Esc thì không gắn gì.
- **FR-003**: Bong bóng chỉ hiện khi cửa sổ Kuro không được chọn; không lấy tiêu điểm; tự ẩn sau 8 giây.
- **FR-004**: Chữ từ clipboard cắt ở 6000 ký tự, người dùng tự gõ câu hỏi và tự gửi (pet không tự gửi).
- **FR-005**: Mọi động tác nằm trong cửa sổ pet (đã có lề trong suốt); CPU khi rảnh vẫn dưới 0,5%.
- **FR-006**: Chạy trên mọi máy cài Kuro (mã trong repo), lỗi một tính năng không làm hỏng pet hay Kuro.

## Tiêu chí thành công

- **SC-001**: Từ lúc thả tệp tới lúc đường dẫn nằm trong ô chat nhỏ dưới 2 giây.
- **SC-002**: Người dùng duyệt động tác và ngón tay là đẹp.
- **SC-003**: CPU khi rảnh < 0,5%; bộ nhớ khung hình < 30 MB ở cỡ lớn nhất.
