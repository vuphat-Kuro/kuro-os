# Kế hoạch kỹ thuật: Phiên con

**Ngày**: 2026-12-30 | **Đặc tả**: `spec.md` (anh Phát duyệt 30/12/2026, chốt cả 3 đề xuất ở mục 8) | **Trạng thái**: anh Phát duyệt kế hoạch 30/12/2026, kể cả Q1 (khối đánh dấu thay công cụ); danh sách việc ở `tasks.md`, chưa sửa mã

## 1. Điều em tìm thấy trong mã (v1.10.18)

- Bảng `sessions` thêm cột bằng danh sách `ALTER TABLE` trong `store.init()` (`server/store.py:34-43`): thêm cột mới
  không đụng dữ liệu cũ. `store.sessions()` (`store.py:248`) là chỗ duy nhất trả danh sách phiên cho cột trái.
- Hàm chạy một lượt AI `run_session_turn` nằm LỒNG trong vòng lặp WebSocket (`server/main.py:3727`). Máy chủ vì thế
  chưa tự mở được lượt cho phiên khác: phải đưa hàm này ra ngoài mới làm được nút "Mở phiên" và tự mở khi anh nói rõ.
- Xoá phiên (`main.py:1689`, `store.py:228`) chỉ xoá đúng một phiên.
- Câu trả lời và dữ liệu kèm theo (`meta`: tiến trình, token, ghi nhớ) được lưu ở MỘT chỗ cho mọi bộ não:
  `engine.chat()` (`server/engine.py:1469-1472`). Khung chat đọc lại `meta` khi mở phiên (`dashboard/app.js:1959`).
- Kuro thấy được tham số công cụ của Claude (`engine.py:1159`) và Codex (`server/cli_engines.py:303`), nhưng với
  Antigravity chỉ thấy TÊN công cụ, không thấy tham số (`cli_engines.py:362`).
- Công cụ Kuro còn bị lọc theo nhóm câu hỏi (`server/dinh_tuyen.py:20-28`): công cụ mới muốn luôn có mặt phải vào
  nhóm nền, tốn token ở mọi lượt.
- Cột trái vẽ ở `renderSessionList()` (`app.js:1635`), mỗi dòng ở `createSessionItem()` (`app.js:1799`). Dòng phiên
  hiện có 2 nút khi rê chuột (đổi tên, xoá), không có menu "...".

## 2. Quyết định kỹ thuật

- **Q1. Một chỗ khác với đặc tả: gợi ý bằng khối đánh dấu trong câu trả lời, không bằng công cụ.**
  AI viết ở cuối câu trả lời: `<de_xuat_phien tieu_de="...">nội dung giao việc</de_xuat_phien>`. Kuro tách khối này
  ra khỏi câu trả lời và vẽ thành thẻ. Lý do:
  - Chạy được với Antigravity và cả model không có công cụ (xem mục 1: Kuro không đọc được tham số công cụ của agy).
  - Không tốn thêm một vòng gọi AI. Gọi công cụ thì AI phải chạy thêm một vòng đọc lại cả hội thoại.
  - Chỉ sửa một chỗ (`engine.chat`) thay vì 4 tệp công cụ (`calc.py`, `kuro_mcp.py`, `cli_engines.py`, `dinh_tuyen.py`).
  - Đổi lại: thêm khoảng 60 - 80 token hướng dẫn vào lời dặn hệ thống (em sẽ đo số thật khi làm).
- **Q2. Kuro quyết định mở ngay, không phải AI.** AI chỉ gợi ý. Nếu câu anh vừa gõ có "tách ... phiên", "phiên riêng",
  "phiên khác", "phiên con", "chạy song song" thì máy chủ tự mở các phiên được gợi ý trong lượt đó. So chữ trên máy,
  không tin vào AI, nên AI không thể tự ý mở phiên (Y3 của đặc tả). Bỏ tham số `chay_ngay`.
- **Q3. Cột `parent`** (mã phiên mẹ, rỗng = phiên thường) trong bảng `sessions`. Xoá phiên mẹ: đặt `parent` của các
  phiên con về rỗng.
- **Q4. Đưa `run_session_turn` ra ngoài** thành hàm cấp tệp `_chay_luot` + `_bat_dau_luot` trong `main.py`. Chỉ dời
  chỗ, không đổi cách chạy. Vòng lặp WebSocket gọi lại đúng hàm đó.
- **Q5. Một hàm `mo_phien_con(me, tieu_de, noi_dung)`** trên máy chủ: tạo phiên con (cùng thư mục dự án, bộ não,
  model của phiên mẹ; cộng sự do `chon_cong_su.chon` chọn), phát cho mọi thiết bị, rồi chạy lượt đầu. Dùng chung cho
  nút **Mở phiên** (`POST /api/sessions/{sid}/con`) và việc tự mở ở Q2. Quá 3 phiên con đang chạy thì từ chối kèm lời báo.
- **Q6. Nút tay "Tách phiên con"** trên dòng phiên: không tạo phiên rỗng. Giao diện mở màn phiên mới và gửi kèm mã
  phiên mẹ ở câu hỏi đầu tiên; máy chủ ghi `parent` lúc tạo.
- **Q7. Thẻ đã mở hay chưa** suy từ dữ liệu sẵn có: phiên đang xem có phiên con cùng tên với thẻ thì thẻ ghi "đã mở"
  và dẫn sang phiên đó. Không ghi thêm gì vào cơ sở dữ liệu. Giới hạn: đổi tên phiên con thì thẻ hiện lại hai nút.
- **Q8. Nút "Làm tại đây"**: giao diện gửi một câu hỏi thường vào phiên đang mở ("Làm luôn tại đây: <tên việc>" kèm
  nội dung). Không cần mã máy chủ.
- **Q9. Dòng báo phiên con xong**: lượt ĐẦU của phiên con xong thì máy chủ ghi một dòng vào phiên mẹ và phát sự kiện
  cho giao diện. Không gọi AI. Các lượt sau của phiên con không báo nữa.
- **Q10. Công tắc**: `KURO_PHIEN_CON=0` tắt lời dặn gợi ý và việc tự mở. Cây phiên và nút tay vẫn dùng được. Giới hạn
  3 phiên con chạy cùng lúc là hằng số trong mã, không thêm công tắc.

## 3. Tệp chạm tới

| Tệp | Việc |
|---|---|
| `server/store.py` | cột `parent`, `dat_parent()`, `sessions()` trả `parent`, xoá mẹ thì gỡ `parent` của con |
| `server/phien_con.py` (mới) | lời dặn cho AI, hàm `tach(câu trả lời)` trả (câu trả lời sạch, danh sách gợi ý, tối đa 3), hàm so chữ "anh nói rõ" |
| `server/engine.py` | chèn lời dặn vào `options()` và lượt đầu của `cli_prompt()`; `chat()` gọi `tach`, lưu gợi ý vào `meta`, phát sự kiện |
| `server/main.py` | dời `run_session_turn` ra ngoài; nhận `parent` ở câu hỏi đầu; `mo_phien_con`; `POST /api/sessions/{sid}/con`; tự mở (Q2); dòng báo (Q9) |
| `dashboard/app.js` | vẽ cây ở cột trái, nút "Tách phiên con", thẻ gợi ý với 2 nút, ẩn khối đánh dấu lúc chữ đang chạy, dòng báo |
| `dashboard/index.html` | kiểu chữ cho dòng thụt, mũi tên gập, thẻ gợi ý |
| `env.example` | `KURO_PHIEN_CON=1` |
| `tests/` | `test_phien_con.py` (mới), thêm vào `test_soat_main.py`, `test_soat_engine.py`, `test_soat_ui.py` |

Không chạm: `calc.py`, `kuro_mcp.py`, `cli_engines.py`, `dinh_tuyen.py`.

## 4. Từng giai đoạn

### Giai đoạn 1: Cây phiên + nút "Tách phiên con" (Y1, ước 1 ngày)
- `store.py`: Q3. `main.py`: nhận `parent` ở câu hỏi đầu, thêm `parent` vào tin "session" phát cho các thiết bị.
- `app.js`: trong mỗi dự án, xếp phiên con dưới phiên mẹ, thụt tối đa 2 cấp, mũi tên gập nhớ trong trình duyệt. Phiên
  con mà phiên mẹ không có trong danh sách (đã xoá, hoặc nằm ngoài 100 phiên gần nhất) thì hiện như phiên thường. Đang
  tìm kiếm thì hiện phẳng. Thêm nút "Tách phiên con" (Q6).
- Kiểm: TC2 (phần cây), TC5, TC6, TC8.

### Giai đoạn 2: Thẻ gợi ý (Y2, ước 1 đến 2 ngày)
- `phien_con.py`, `engine.py`: Q1. `main.py`: Q4, Q5 và điểm cuối cho nút **Mở phiên**.
- `app.js`: thẻ trong khung chat lúc đang chạy và khi mở lại phiên (đọc từ `meta`); Q7, Q8.
- Kiểm: TC1, TC2, TC5, TC7.

### Giai đoạn 3: Tự mở khi anh nói rõ + dòng báo (Y3, Y4, ước 1 ngày)
- `main.py`: Q2, Q9, giới hạn 3. `app.js`: vẽ dòng báo, bấm sang phiên con.
- Kiểm: TC3, TC4, và chạy lại toàn bộ TC1 - TC8.

Mỗi giai đoạn: `git fetch` trước khi làm, chạy toàn bộ test, thử trên bản Kuro thử (cổng riêng, dữ liệu riêng), dừng
báo anh. Anh đồng ý mới tăng `VERSION`, commit, đẩy.

## 5. Kiểm thử

- Tự động: tách khối đánh dấu (không có, 1 khối, 4 khối chỉ lấy 3, khối viết hỏng, khối nằm giữa câu); `parent` được
  ghi và trả về; xoá mẹ thì con thành phiên thường; quá 3 phiên con thì từ chối; chỉ tự mở khi câu hỏi có cụm chữ ở
  Q2; `KURO_PHIEN_CON=0` thì không có lời dặn; phiên cũ không có `parent` vẫn đọc được.
- Thử thật: Claude và Codex trên bản Kuro thử, mỗi bộ não một lần TC1 - TC4. Đo số token lời dặn thêm vào.
- Không thử thật được: Antigravity (tài khoản bị khoá), bộ não API (chưa cấu hình model miễn phí). Hai nhóm này chỉ
  có test tự động cho phần tách khối, vì phần đó không phụ thuộc bộ não.

## 6. Rủi ro kỹ thuật

- AI không viết khối đánh dấu, hoặc viết sai mẫu: khi đó không có thẻ, câu trả lời vẫn bình thường. Nút tay ở Giai
  đoạn 1 luôn dùng được.
- Khối đánh dấu lộ ra trong lúc chữ đang chạy: giao diện ẩn phần từ `<de_xuat_phien` trở đi khi vẽ.
- Dời `run_session_turn` là sửa đường chạy chính của mọi lượt chat: chỉ dời chỗ, giữ nguyên nội dung, có
  `tests/test_soat_main.py` chắn; thử thật 2 phiên chạy song song trước khi đẩy.
- Hội thoại Codex/agy mở TRƯỚC bản này không có lời dặn (lời dặn của hai bộ não này chỉ gửi ở lượt đầu): chúng không
  gợi ý phiên cho tới khi mở hội thoại mới.
- Anh Nghĩa hay sửa `main.py`, `engine.py`, `app.js`: `git fetch` trước mỗi giai đoạn, commit xong mới mở lại Kuro.
