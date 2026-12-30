# Kế hoạch kỹ thuật: Giao diện gọn, Kuro tự chọn cộng sự

**Ngày**: 2026-12-30 | **Đặc tả**: `spec.md` (đã duyệt) | **Trạng thái**: chờ anh Phát duyệt kế hoạch (chưa sửa mã)

## 1. Điều em tìm thấy trong mã (v1.10.14)

- Lượt chat từ giao diện đi qua `server/main.py:3619`: `agent = req.get("agent") or "kuro-core"`. Đây là chỗ duy nhất
  cần chèn việc tự chọn.
- `store.sessions(agent="all")` (`server/store.py:242`) đã trả hội thoại của mọi cộng sự: không phải sửa cơ sở dữ liệu.
- `store.set_agent` có sẵn nhưng chưa nơi nào gọi: dùng cho nút "đổi".
- `server/dinh_tuyen.py` đã có hàm bỏ dấu `_bo_dau` và cách so từ khoá: dùng lại, không viết mới.
- Cột trái (`#agents-sidebar`) có 2 tab "Cộng sự" và "Thư mục". Cột phải (`#history-sidebar`) có 2 tab "Lịch sử" và
  "Ngữ cảnh". Danh sách cộng sự đã có ô tìm kiếm (`#agent-search`).
- Thanh trên có 14 nút trong mã (ảnh anh gửi thấy khoảng 11 vì vài nút chỉ hiện trên điện thoại).
- Tên cộng sự đã hiện sẵn trên mỗi câu trả lời và ở đầu khung chat: không phải dựng nhãn mới, chỉ thêm chữ "đổi".
- Máy khác có thể giữ bản agent riêng trong bộ não (`brains/<tên>/agents`, được ưu tiên hơn `agents/` của repo).

## 2. Quyết định kỹ thuật

- **Q1. Bảng từ khoá nằm trong mã**, tệp mới `server/chon_cong_su.py`, không nằm trong tệp agent. Lý do: máy nào kéo
  bản mới cũng có, kể cả máy giữ bản agent riêng. Agent tự tạo muốn được tự chọn thì thêm dòng `tu_khoa: [...]` vào
  phần đầu tệp `.md` của nó.
- **Q2. Cách chấm điểm**: bỏ dấu, chữ thường; điểm của một cộng sự = tổng độ dài các từ khoá khớp (cụm dài, cụ thể
  thì thắng cụm ngắn). Cộng sự cao điểm nhất phải hơn hẳn cộng sự thứ hai, nếu hoà hoặc không khớp gì thì Kuro Core.
  Câu dài trên 600 ký tự (dán cả tài liệu) thì Kuro Core.
- **Q3. Nhóm "Construction quốc tế" (9 cộng sự `cq-*`) chỉ được tự chọn khi câu hỏi có thuật ngữ riêng của họ**
  (RFI, submittal, punch list, pay application, change order, bid/no-bid, toolbox talk, JSA, render, lookahead...).
  Câu tiếng Việt thường (dự toán, an toàn, tiến độ, nghiệm thu) giao cho cộng sự Việt Nam tương ứng. Lý do: hai nhóm
  trùng việc, cộng sự Việt Nam bám TCVN và hồ sơ công ty.
- **Q4. Chỉ chọn trong số cộng sự đang có trên máy** (`engine.list_agents_info()`); cộng sự đã bị xoá thì bỏ qua.
- **Q5. Giao diện gửi `agent: "auto"`** khi hội thoại mới và người dùng chưa chọn tay. Máy chủ: hội thoại đã có thì
  luôn giữ cộng sự của nó; hội thoại mới thì chấm điểm. Nút "đổi" gọi API riêng
  `POST /api/sessions/{sid}/agent` (sửa khi làm 30/12/2026: an toàn hơn khi hai máy cùng mở Kuro).
- **Q6. Tắt được**: `KURO_TU_CHON_CONG_SU=0` trong `.env` (ghi vào `env.example`), khi đó mọi hội thoại mới về
  Kuro Core như trước.
- **Q7. Không dựng bảng chọn cộng sự mới.** Danh sách cộng sự hiện có (đủ ô tìm kiếm, tạo, sửa) chuyển thành tab thứ
  ba, không mở mặc định. Khác đặc tả một chút (đặc tả ghi "nút mở bảng chọn"): kết quả với người dùng như nhau, ít mã
  hơn nhiều và ít xung đột với phần anh Nghĩa đang sửa.
- **Q8. Chuyển khối lịch sử sang cột trái bằng cách dời nguyên khối HTML, giữ nguyên các `id`**: mã JavaScript đang
  dùng các `id` này chạy tiếp, không phải viết lại.
- **Q9. Menu "..." cũng dời nguyên các nút cũ vào một khung thả xuống, giữ `id`**: chức năng từng nút không đổi.
- **Q10. Ngoài phạm vi**: Telegram, lịch hẹn, chuyển việc gọi thẳng `engine.chat` với cộng sự định sẵn, giữ nguyên.

## 3. Tệp chạm tới

| Tệp | Giai đoạn | Việc |
|---|---|---|
| `server/chon_cong_su.py` (mới, khoảng 80 dòng) | 1 | bảng từ khoá, hàm `chon(text)` |
| `server/main.py` | 1 | hàm nhỏ `_cong_su_cho_luot(...)` và gọi nó ở dòng 3619 |
| `env.example` | 1 | dòng `KURO_TU_CHON_CONG_SU` |
| `dashboard/app.js` | 1, 2, 3 | gửi `auto`, nhận cộng sự được chọn, danh sách hội thoại chung, 3 tab, menu "..." |
| `dashboard/index.html` | 1, 2, 3 | chữ "đổi", dời khối lịch sử, gom nút, cột chat giữa |
| `tests/test_chon_cong_su.py` (mới) | 1 | 30 câu mẫu, thời gian, tắt/bật |
| `tests/test_soat_main.py`, `tests/test_soat_ui.py` | 1, 2, 3 | thêm và sửa test theo thay đổi |
| `VERSION` | 1, 2, 3 | mỗi giai đoạn một bản |

Không đụng: `server/engine.py`, `server/store.py`, các tệp `agents/*.md`, `kuro.db`.

## 4. Từng giai đoạn

### Giai đoạn 1: Kuro tự chọn cộng sự (Y1)
1. Máy chủ chọn cộng sự cho hội thoại mới và báo về qua sự kiện `session` (đã có sẵn trường `agent`).
2. Giao diện: nút "Phiên mới" = chế độ tự chọn, đầu khung chat ghi "Kuro tự chọn". Bấm một cộng sự trong danh sách =
   chọn tay. Khi máy chủ báo cộng sự được chọn, giao diện chuyển sang cộng sự đó (tên trên câu trả lời, đầu khung chat).
3. Chữ "đổi" cạnh tên cộng sự ở đầu khung chat: mở danh sách cộng sự; chọn xong thì các lượt sau dùng cộng sự mới.
4. Ở giai đoạn này cột trái chưa đổi: sau khi Kuro chọn, cột trái tô sáng cộng sự được chọn.

### Giai đoạn 2: Cột trái là danh sách hội thoại (Y2)
1. Cột trái có 3 tab: "Hội thoại" (mặc định), "Thư mục", "Cộng sự".
2. Danh sách hội thoại gồm mọi cộng sự, mỗi dòng có nhãn nhỏ tên cộng sự. Mở một hội thoại thì giao diện tự chuyển
   sang cộng sự của hội thoại đó.
3. Bấm một cộng sự trong tab "Cộng sự": đang ở hội thoại trống thì mở phiên mới với cộng sự đó; đang ở hội thoại có
   nội dung thì đổi cộng sự cho hội thoại đó; xong quay về tab "Hội thoại".
4. Điện thoại: nút lịch sử mở ngăn trái ở tab "Hội thoại" (bố cục điện thoại không đổi gì khác).

### Giai đoạn 3: Gọn kiểu Claude Code (Y3)
1. Thanh trên còn 5 nút luôn hiện: thư mục dự án, phiên mới, ngữ cảnh, cài đặt, "...". Chín nút còn lại (phiên bản,
   kết nối từ xa, cây thư mục, bóng chat nổi, bộ não, Kuro pet, thông báo, token, sáng/tối) vào menu "...".
2. Cột phải chỉ còn "Ngữ cảnh", mặc định đóng, mở bằng nút ngữ cảnh.
3. Cột chat nằm giữa, rộng tối đa khoảng 820 px (chỉ sửa CSS). Màu, logo, tên Kuro giữ nguyên.

## 5. Bộ 30 câu hỏi mẫu cho TC1 (anh sửa được)

| # | Câu hỏi | Cộng sự mong đợi |
|---|---|---|
| 1 | Lập biện pháp thi công đào hố móng trụ T3 | Kỹ sư biện pháp thi công |
| 2 | Viết thuyết minh biện pháp thi công lao lắp dầm | Kỹ sư biện pháp thi công |
| 3 | Kiểm toán vòng vây cọc ván thép hố móng sâu 6 m | Kỹ sư Kiểm toán Hố móng CVT |
| 4 | Kiểm toán đà giáo đổ bê tông dầm hộp | Kỹ sư kiểm toán kết cấu phụ trợ |
| 5 | Tính ván khuôn thành mố | Kỹ sư kiểm toán kết cấu phụ trợ |
| 6 | Bình sai lưới khống chế mặt bằng | Kỹ sư Trắc địa |
| 7 | Tính tọa độ cắm cọc tim tuyến | Kỹ sư Trắc địa |
| 8 | Lập biện pháp an toàn làm việc trên cao | Kỹ sư An toàn Lao động |
| 9 | Soạn bài huấn luyện an toàn lao động cho công nhân mới | Kỹ sư An toàn Lao động |
| 10 | Bóc khối lượng bê tông mố M1 từ bản vẽ | Kỹ sư QS |
| 11 | Kiểm tra dự toán hạng mục cống hộp | Kỹ sư QS |
| 12 | Lập biên bản nghiệm thu cốt thép bệ trụ | Kỹ sư QA/QC |
| 13 | Lập danh mục hồ sơ chất lượng hạng mục nền đường | Kỹ sư QA/QC |
| 14 | Thiết kế cấp phối bê tông C30 | Kỹ sư Thí nghiệm Vật liệu |
| 15 | Đánh giá kết quả nén mẫu bê tông 28 ngày | Kỹ sư Thí nghiệm Vật liệu |
| 16 | Kiểm tra va chạm mô hình IFC cầu | Điều phối BIM |
| 17 | Lập kế hoạch thực hiện BIM cho gói thầu | Điều phối BIM |
| 18 | Lập báo cáo sản lượng tháng 12 | Kỹ sư kế hoạch |
| 19 | Lập tiến độ thi công tháng tới | Kỹ sư kế hoạch |
| 20 | Soạn công văn gửi tư vấn giám sát xin gia hạn | Soạn thảo Văn bản |
| 21 | Viết tờ trình xin tạm ứng | Soạn thảo Văn bản |
| 22 | Lập bảng xác nhận khối lượng thanh toán đợt 5 cho đội thi công | XNKL thanh, quyết toán |
| 23 | Bóc bảng thống kê cốt thép từ bản vẽ thành dữ liệu nguyên tử | Bóc bảng dữ liệu nguyên tử |
| 24 | Thẩm định biện pháp thi công lao lắp dầm | Tổ Thẩm định Biện pháp & An toàn |
| 25 | Soạn RFI hỏi tư vấn thiết kế về cao độ đáy bệ | Chỉ huy trưởng hiện trường (quốc tế) |
| 26 | Rà soát submittal thép dự ứng lực | Kỹ sư chất lượng, hồ sơ & bàn giao (quốc tế) |
| 27 | Đánh giá bid/no-bid gói thầu cầu vượt | Kỹ sư dự thầu (quốc tế) |
| 28 | Chào em | Kuro Core |
| 29 | Tóm tắt tệp PDF này giúp anh | Kuro Core |
| 30 | Hôm nay thời tiết Hà Nội thế nào | Kuro Core |

## 6. Kiểm thử

- Tự động: `tests/test_chon_cong_su.py` (30 câu, đạt từ 24; câu sai phải về Kuro Core; dưới 50 mili giây; tắt bằng env),
  test hàm `_cong_su_cho_luot` (mới, cũ, đổi), test giao diện bằng node theo cách của `tests/test_soat_ui.py`.
- Chạy toàn bộ test trước mỗi lần đẩy (hiện 264 test).
- Bằng tay sau mỗi giai đoạn: mở Kuro trên máy anh, hỏi 3 câu thuộc 3 nhóm, mở lại 2 hội thoại cũ, thử với Claude
  và một bộ não khác (Codex hoặc agy).

## 7. Rủi ro kỹ thuật

- `test_loadSessions_bo_ket_qua_cu_va_loi_server` và `test_su_kien_session_khong_keo_may_khac_doi_phien` kiểm đúng
  phần sẽ sửa: phải giữ ý nghĩa (máy khác không bị kéo đổi phiên), chỉ sửa cho khớp cách gọi mới.
- Hai máy cùng mở Kuro (máy tính và điện thoại): sự kiện đồng bộ `sync_active` mang theo cộng sự; giai đoạn 2 phải
  thử lại đồng bộ.
- Anh Nghĩa sửa `index.html`, `app.js` thường xuyên: `git fetch` và gộp trước khi bắt đầu mỗi giai đoạn.
