# Danh sách việc: Giao diện gọn, Kuro tự chọn cộng sự

**Kế hoạch**: `plan.md` | **Trạng thái**: cả 3 giai đoạn làm xong 30/12/2026, chưa commit; chờ anh Phát thử (T111, T209, T308). T201 (báo anh Nghĩa) chưa làm
Quy ước: `[ ]` chưa làm, `[x]` xong. Mỗi giai đoạn làm xong thì dừng, báo anh thử, anh đồng ý mới commit và đẩy.

## Giai đoạn 1: Kuro tự chọn cộng sự (ước 1 đến 2 ngày)

- [x] T101 `git fetch`, gộp bản mới nhất của `main` trước khi sửa.
- [x] T102 Viết test trước: `tests/test_chon_cong_su.py` với 30 câu ở `plan.md` mục 5 (đạt từ 24; câu sai phải về
      `kuro-core`), thời gian dưới 50 mili giây, `KURO_TU_CHON_CONG_SU=0` thì luôn `kuro-core`, cộng sự không có
      trên máy thì bỏ qua.
- [x] T103 Viết `server/chon_cong_su.py`: bảng từ khoá cho 23 cộng sự, đọc thêm `tu_khoa` trong tệp agent, hàm
      `chon(text)` theo quyết định Q2, Q3, Q4. Chạy T102 đến khi đạt.
- [x] T104 `server/main.py`: thêm hàm `_cong_su_cho_luot(agent_gui_len, phien_da_co, text)` và gọi ở dòng 3619;
      hội thoại đã có mà gửi cộng sự khác thì `store.set_agent`. Thêm test vào `tests/test_soat_main.py`
      (hội thoại mới, hội thoại cũ, đổi cộng sự).
- [x] T105 `env.example`: thêm dòng `KURO_TU_CHON_CONG_SU=1` kèm chú thích tiếng Việt.
- [x] T106 `dashboard/app.js`: gửi `agent: "auto"` khi hội thoại mới và chưa chọn tay; nút "Phiên mới" đưa về chế độ
      tự chọn; bấm cộng sự = chọn tay.
- [x] T107 `dashboard/app.js`: khi sự kiện `session` của chính máy này báo cộng sự khác, chuyển giao diện sang cộng sự
      đó. Máy khác không bị kéo theo (giữ test `test_su_kien_session_khong_keo_may_khac_doi_phien`).
- [x] T108 `dashboard/index.html` + `app.js`: đầu khung chat ghi "Kuro tự chọn" khi chưa có cộng sự, thêm chữ "đổi"
      cạnh tên cộng sự.
- [x] T109 Thêm test node cho T106, T107 vào `tests/test_soat_ui.py`.
- [x] T110 Chạy toàn bộ test. Mở Kuro trên máy, hỏi 3 câu thuộc 3 nhóm, thử "đổi", thử với Claude và một bộ não khác.
      Kết quả: 30/30 câu mẫu đúng, 0,5 mili giây mỗi câu, 274 test đạt; thử thật với Claude (chọn Kỹ sư QS) và
      Codex (chọn Kỹ sư kế hoạch), nút "đổi" lưu đúng vào hội thoại.
      Khác kế hoạch: "đổi" đi qua API `POST /api/sessions/{sid}/agent` (không dựa vào tên cộng sự gửi kèm tin
      nhắn); nút "đổi" là danh sách thả xuống ở đầu khung chat; "Phiên mới với cộng sự" ở cột phải vẫn giữ
      cộng sự đang chọn, nút "+" ở thanh trên mới là tự chọn.
- [ ] T111 Dừng, báo anh Phát kết quả và số câu đạt trong 30 câu. Anh đồng ý thì tăng `VERSION`, commit, đẩy.

## Giai đoạn 2: Cột trái là danh sách hội thoại (ước 2 đến 3 ngày)

- [ ] T201 Báo anh Nghĩa trước (4 cộng sự PKTTC sẽ nằm trong tab "Cộng sự"). `git fetch`, gộp bản mới.
- [x] T202 `dashboard/index.html`: cột trái thành 3 tab "Hội thoại" (mặc định), "Thư mục", "Cộng sự"; dời nguyên khối
      lịch sử (`.history-actions`, `#sessions`) từ cột phải sang, giữ `id`. Sửa chữ "Phiên mới với cộng sự" thành
      "Phiên mới", ô tìm thành "Tìm trong hội thoại...".
- [x] T203 `dashboard/app.js`: `switchSidebarTab` chạy với 3 tab, nhớ tab đang mở; `loadSessions` lấy hội thoại của
      mọi cộng sự (`agent=all`).
- [x] T204 `dashboard/app.js`: mỗi dòng hội thoại có nhãn nhỏ tên cộng sự; `openSession` chuyển giao diện sang cộng sự
      của hội thoại đó.
- [x] T205 `dashboard/app.js`: bấm cộng sự trong tab "Cộng sự" theo kế hoạch mục 4, giai đoạn 2, ý 3; xong quay về
      tab "Hội thoại".
- [x] T206 Điện thoại: nút lịch sử mở ngăn trái ở tab "Hội thoại". Thử ở khổ màn hình 375 px.
- [x] T207 Sửa `test_loadSessions_bo_ket_qua_cu_va_loi_server` cho khớp cách gọi mới, thêm test: khối lịch sử nằm
      trong `#agents-sidebar`, mở hội thoại thì đổi đúng cộng sự.
- [x] T208 Chạy toàn bộ test. Mở Kuro: mở 2 hội thoại cũ của 2 cộng sự khác nhau và hỏi tiếp được (TC4), thử đồng
      bộ giữa máy tính và điện thoại.
- [ ] T209 Dừng, báo anh Phát. Anh đồng ý thì tăng `VERSION`, commit, đẩy.

## Giai đoạn 3: Gọn kiểu Claude Code (ước 2 đến 3 ngày)

- [x] T301 `git fetch`, gộp bản mới.
- [x] T302 `dashboard/index.html`: thanh trên giữ 4 nút (thư mục dự án, phiên mới, ngữ cảnh, cài đặt) và thêm nút
      "..."; dời 9 nút còn lại vào khung thả xuống, giữ `id`.
- [x] T303 `dashboard/app.js`: mở, đóng menu "..." (bấm ra ngoài hoặc phím Esc thì đóng).
- [x] T304 Cột phải chỉ còn "Ngữ cảnh", mặc định đóng; nút ngữ cảnh ở thanh trên mở nó. Bỏ tab "Lịch sử" ở cột phải.
- [x] T305 CSS: cột chat nằm giữa, rộng tối đa khoảng 820 px; ô nhập cùng bề rộng.
- [x] T306 Thêm test: thanh trên có không quá 5 nút luôn hiện (TC5); 9 nút cũ vẫn còn trong trang.
- [x] T307 Chạy toàn bộ test. Mở Kuro: bấm thử cả 9 nút trong menu "...", giao diện sáng và tối, điện thoại.
- [ ] T308 Dừng, báo anh Phát kèm ảnh chụp trước và sau. Anh đồng ý thì tăng `VERSION`, commit, đẩy.

## Ghi chú khi làm Giai đoạn 2, 3 (30/12/2026, theo ảnh Claude Code anh Phát gửi)

- Hội thoại gom theo dự án (thư mục làm việc) thay cho gom theo ngày: dự án đang mở đứng đầu và mở sẵn, dự án khác
  thu gọn, bấm tên dự án để thu/mở. Bấm hội thoại của dự án khác thì Kuro chuyển thư mục dự án trước (không tự tạo
  lại thư mục đã mất).
- Cộng sự ẩn hẳn khỏi cột trái: mở bằng menu "..." -> "Cộng sự". Bấm một cộng sự = phiên mới với cộng sự đó.
- Thanh trên còn 5 nút: thư mục dự án, phiên mới, cây thư mục, bảng Ngữ cảnh, "...". Thêm nút ẩn/hiện cột trái ở
  góc trái. Menu "..." chứa: Cộng sự, phiên bản, đồng bộ ĐT, bóng chat, bộ não, pet, thông báo, token, sáng/tối, cài đặt.
- Bảng phải chỉ còn Ngữ cảnh, đóng sẵn. Cột chat ở giữa, rộng tối đa 1280 px (ban đầu 860 px, anh Phát thấy thừa khoảng trống nên nới 30/12/2026).
- Kết quả: 277 test đạt; bấm thử trên bản Kuro riêng ở khổ 1440 và khổ điện thoại 375.
- Chưa làm: T201 báo anh Nghĩa; chưa thử hai máy cùng mở; nhãn tên trên câu trả lời cũ lấy theo cộng sự hiện tại
  của hội thoại (có từ trước).

## Bổ sung: tự đổi cộng sự giữa hội thoại (30/12/2026, anh Phát hỏi "cài tự động đổi được ko")

- [x] T351 `server/chon_cong_su.py`: hàm `doi(text, hien_tai)`. Chỉ đổi khi câu hỏi rõ là việc của cộng sự khác và
      không chạm từ khoá của cộng sự đang làm; không chắc thì giữ, không tự quay về Kuro Core. Tắt: `KURO_TU_DOI_CONG_SU=0`.
- [x] T352 `server/store.py`: cột `agent_tay` (mặc định 1 = ghim). Hội thoại Kuro tự chọn lưu 0 nên được tự đổi;
      hội thoại cũ, Telegram, lịch hẹn, hội thoại chọn tay thì ghim.
- [x] T353 `server/main.py`: `_cong_su_cho_luot` gọi `doi()` cho hội thoại chưa ghim, lưu cộng sự mới, báo dòng
      "Kuro đổi cộng sự: A → B" trong khung trả lời. API `/api/sessions/{sid}/agent`: chọn tay = ghim, `auto` = bỏ ghim.
- [x] T354 `server/engine.py` (`_vai_luot`): vai mới gửi kèm câu hỏi, hướng dẫn đầu hội thoại giữ nguyên nên bộ nhớ đệm
      còn dùng được; quay lại cộng sự đã có hồ sơ trong hội thoại thì chỉ nhắc tên. Sửa luôn lỗi Codex/agy không nhận
      vai mới khi bấm "đổi".
- [x] T355 `dashboard/app.js`: nhãn "đã ghim · đổi", mục "Kuro tự chọn" để bỏ ghim.
- [x] T356 Test: 279 test qua. Thử thật trên bản chạy riêng: Codex (đổi, quay lại, câu nối tiếp, ghim, bỏ ghim) và
      Claude Opus 5.6 (lượt đổi đọc lại 31.759 token từ đệm, chỉ ghi thêm 10.029 token là hồ sơ Kỹ sư QS).
- Chưa làm: Kuro khởi động lại rồi đổi cộng sự ngay lượt kế thì Codex/agy không được báo vai mới (ghi `shortcut` trong mã).
  Chưa thử agy, bộ não API, hai máy cùng mở.

## Sau cùng

- [ ] T401 Soát lại 7 tiêu chí TC1 đến TC7 trong `spec.md`, ghi kết quả từng tiêu chí vào cuối tệp này.
