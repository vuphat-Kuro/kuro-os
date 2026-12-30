# Danh sách việc: Phiên con

**Kế hoạch**: `plan.md` (anh Phát duyệt 30/12/2026) | **Trạng thái**: chưa bắt đầu, chờ anh Phát cho làm Giai đoạn 1
Quy ước: `[ ]` chưa làm, `[x]` xong. Mỗi giai đoạn làm xong thì dừng, báo anh thử, anh đồng ý mới commit và đẩy.
Mã Q1 - Q10 là quyết định trong `plan.md` mục 2; TC1 - TC8 là tiêu chí trong `spec.md` mục 4.

## Giai đoạn 1: Cây phiên + nút "Tách phiên con" (ước 1 ngày)

- [x] T101 `git fetch`, gộp bản mới nhất của `main` trước khi sửa.
- [x] T102 Viết test trước trong `tests/test_soat_main.py`: phiên tạo kèm `parent` thì `store.sessions()` trả đúng
      `parent`; phiên cũ không có `parent` vẫn đọc được (TC8); xoá phiên mẹ thì phiên con còn và `parent` rỗng (TC6);
      `parent` trỏ tới phiên không tồn tại thì bỏ qua, không lỗi.
- [x] T103 `server/store.py`: thêm cột `parent` vào danh sách `ALTER TABLE`, hàm `dat_parent(sid, parent)`,
      `sessions()` trả thêm `parent`, `delete_session()` gỡ `parent` của các phiên con (Q3).
- [x] T104 `server/main.py`: câu hỏi đầu của phiên mới nhận `parent` từ giao diện và ghi lại; thiết bị khác thấy phiên lạ trong tin "session"
      thì tự tải lại danh sách (không cần thêm `parent` vào tin). Chạy T102 đến khi đạt.
- [x] T105 `dashboard/app.js` `renderSessionList()`: trong mỗi dự án xếp phiên con dưới phiên mẹ, thụt tối đa 2 cấp;
      phiên mẹ có mũi tên gập/mở, nhớ trong trình duyệt; phiên con mồ côi hiện như phiên thường; đang tìm kiếm thì
      hiện phẳng (Y1).
- [x] T106 `dashboard/app.js` `createSessionItem()`: thêm nút "Tách phiên con" cạnh nút đổi tên, xoá. Bấm: mở màn
      phiên mới, câu hỏi đầu gửi kèm mã phiên mẹ (Q6).
- [x] T107 `dashboard/index.html`: kiểu cho dòng thụt, mũi tên gập, ở cả nền sáng và nền tối.
- [x] T108 Thêm vào `tests/test_soat_ui.py`: mã cột trái có xếp theo `parent`, có nút "Tách phiên con".
- [x] T109 Chạy toàn bộ test. Mở bản Kuro thử: tạo phiên mẹ, tách 2 phiên con, tách 1 phiên cháu; gập/mở; tải lại
      trang (TC5); xoá phiên mẹ (TC6); nền sáng, nền tối, cửa sổ hẹp.
- [ ] T110 Dừng, báo anh Phát kèm ảnh chụp. Anh đồng ý thì tăng `VERSION`, ghi `CHANGELOG.md`, commit, đẩy.

## Giai đoạn 2: Thẻ gợi ý (ước 1 đến 2 ngày)

- [x] T201 `git fetch`, gộp bản mới.
- [x] T202 Viết test trước `tests/test_phien_con.py`: `tach()` với câu trả lời không có khối, 1 khối, 4 khối (chỉ lấy
      3), khối viết hỏng (bỏ qua, giữ nguyên chữ), khối nằm giữa câu, tiêu đề có dấu nháy; câu trả lời trả về không
      còn khối; `KURO_PHIEN_CON=0` thì không có lời dặn.
- [x] T203 Viết `server/phien_con.py`: lời dặn cho AI (ngắn, ghi chỉ gợi ý việc thật sự tách được), hàm `tach()` (Q1).
      Chạy T202 đến khi đạt. Đo số token của lời dặn, ghi vào `env.example`.
- [x] T204 `server/engine.py`: chèn lời dặn vào `options()` và lượt đầu của `cli_prompt()`; `chat()` gọi `tach()`,
      lưu câu trả lời sạch, ghi gợi ý vào `meta`, phát sự kiện cho giao diện. Thêm test vào `tests/test_soat_engine.py`.
- [x] T205 `server/main.py`: dời `run_session_turn` ra ngoài thành `_chay_luot` + `_bat_dau_luot`, chỉ dời chỗ (Q4).
      Chạy toàn bộ `tests/test_soat_main.py` ngay sau khi dời, trước khi làm việc khác.
- [x] T206 `server/main.py`: hàm `mo_phien_con(me, tieu_de, noi_dung)` và `POST /api/sessions/{sid}/con` (Q5). Test:
      phiên con cùng thư mục dự án, bộ não, model với phiên mẹ; có `parent`; lượt đầu được chạy.
- [x] T207 `dashboard/app.js`: vẽ thẻ gợi ý lúc đang chạy và khi mở lại phiên (đọc `meta`); nút **Mở phiên** gọi
      T206; nút **Làm tại đây** gửi câu hỏi thường (Q8); thẻ đã mở thì dẫn sang phiên con (Q7); ẩn khối đánh dấu
      trong lúc chữ đang chạy.
- [x] T208 `dashboard/index.html`: kiểu cho thẻ gợi ý. `env.example`: `KURO_PHIEN_CON=1` kèm chú thích.
- [x] T209 Chạy toàn bộ test. Thử thật trên bản Kuro thử với Claude rồi Codex: TC1, TC2, TC5, TC7; chạy 2 phiên
      song song để chắc việc dời ở T205 không làm hỏng gì.
- [ ] T210 Dừng, báo anh Phát kèm ảnh chụp và số token đo được. Anh đồng ý thì tăng `VERSION`, commit, đẩy.

## Giai đoạn 3: Tự mở khi anh nói rõ + dòng báo (ước 1 ngày)

- [x] T301 `git fetch`, gộp bản mới.
- [x] T302 Viết test trước: câu hỏi có "tách ra phiên riêng", "chạy song song", "phiên khác" thì các gợi ý của lượt đó
      được mở; câu hỏi thường thì không; `KURO_PHIEN_CON=0` thì không; đang có 3 phiên con chạy thì từ chối kèm lời
      báo; lượt đầu của phiên con xong thì phiên mẹ có thêm đúng một dòng báo, lượt sau không báo nữa.
- [x] T303 `server/phien_con.py`: hàm so chữ "anh nói rõ" (Q2). `server/main.py`: tự mở sau khi lượt có gợi ý, giới
      hạn 3 (Q5), dòng báo về phiên mẹ (Q9). Chạy T302 đến khi đạt.
- [x] T304 `dashboard/app.js`: vẽ dòng báo trong phiên mẹ, bấm sang phiên con; chấm tròn ở dòng phiên con đang chạy,
      đổi màu khi xong mà chưa đọc.
- [x] T305 Chạy toàn bộ test. Thử thật TC3, TC4 với Claude và Codex; so token của phiên mẹ trước và sau dòng báo (TC4).
- [ ] T306 Dừng, báo anh Phát. Anh đồng ý thì tăng `VERSION`, commit, đẩy.

## Sau cùng

- [x] T401 Soát lại TC1 - TC8 trong `spec.md`, ghi kết quả từng tiêu chí vào tệp này.
- [ ] T402 Nhờ một máy đang dùng Antigravity thử TC1 - TC2 (máy anh Phát không thử được vì tài khoản agy bị khoá).

## Kết quả soát tiêu chí (T401, 30/12/2026, bản Kuro thử trên trình duyệt)

- TC1 đạt: Codex và Claude đều ra thẻ gợi ý; chưa bấm thì không có phiên mới.
- TC2 đạt: bấm **Mở phiên**, phiên con thụt dưới phiên mẹ và tự chạy; cùng lúc gửi tiếp ở phiên mẹ, hai phiên chạy song song.
- TC3 đạt: câu có "tách ra phiên riêng" (Codex) và "chạy song song" (Claude) thì 2 phiên con tự mở, không cần bấm.
  Thêm ngoài kế hoạch: khi người dùng nói rõ, Kuro nhắc AI viết khối gợi ý ngay trong câu hỏi (lần thử đầu Codex bỏ qua
  lời dặn chung vì việc nhỏ).
- TC4 đạt phần hiển thị: phiên mẹ có dòng báo, bấm sang đúng phiên con. Phần token: kiểm bằng test (dòng báo bị lọc khỏi
  hội thoại gửi cho AI), chưa đo bằng số token thật. Thêm: phiên con lỗi thì dòng báo ghi "gặp lỗi", không ghi "đã xong".
- TC5 đạt trên một máy: tải lại trang cây phiên, thẻ, dòng báo, chấm chưa đọc còn nguyên. Chưa thử đổi máy (chấm chưa đọc
  lưu riêng từng thiết bị).
- TC6 đạt: xoá phiên mẹ, phiên con thành phiên thường, phiên cháu vẫn dưới phiên con.
- TC7 đạt: TC1 - TC2 làm với Codex; Claude làm TC1 và TC3 (chưa bấm tay **Mở phiên** với Claude).
- TC8 đạt: phiên cũ mở và hiện như cũ; toàn bộ test qua.
- Chưa thử: Antigravity (T402), bộ não API, cửa sổ app desktop, hai thiết bị cùng lúc, giới hạn 3 phiên con với AI thật
  (mới kiểm bằng test).
