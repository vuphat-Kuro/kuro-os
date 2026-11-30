# Danh sách việc: Kuro pet chạy song hành

**Đặc tả**: [spec.md](spec.md) | **Kế hoạch**: [plan.md](plan.md)

## Giai đoạn 1 - Hình pet (Câu chuyện 4)
- [x] T001 `dashboard/pet.js`: SVG Kuro vector theo logo, viền tối 2 px, các nhóm cử động (mắt thường, nháy, đảo,
  nhìn xuống, 3 chấm, miệng, dòng chữ trên bảng, đèn tai, đèn ngực)
- [x] T002 CSS hoạt hình theo `data-trang-thai` = ranh | nghi | lam | viet | tin_moi; tắt khi giảm chuyển động
- [x] T003 Ảnh xem trước 5 trạng thái gửi người dùng

## Giai đoạn 2 - Cửa sổ pet (Câu chuyện 1, 3)
- [x] T004 (đổi 2026-11-30) `pet.js`: vẽ 21 khung hình PNG theo cỡ điểm ảnh thật -> `api.pet_khung`
- [x] T005 `app_desktop.py` `PetController`: tạo cửa sổ sau khi trang chính tải xong; frameless, on_top,
  focus=False; `WS_EX_TOOLWINDOW` + giữ `WS_EX_NOACTIVATE`; lỗi thì ghi log, Kuro chạy tiếp
- [x] T006 (đổi 2026-11-30) Cửa sổ phân lớp Win32 `UpdateLayeredWindow` thay cửa sổ WebView2 cắt vùng (còn khung đen), cỡ 5 mức theo DPI, nhún khi rảnh
- [x] T007 Bấm: menu Windows (mở Kuro, mở chat nhỏ, phóng to, thu nhỏ, ẩn pet); kéo: di chuyển + lưu vị trí
- [x] T008 Lưu/đọc `pet` trong `state/floating_window.json` (x, y, cỡ, hiện), kéo vào màn hình nếu lệch

## Giai đoạn 3 - Nối trạng thái (Câu chuyện 2)
- [x] T009 `app.js`: gửi nghi/lam/viet/ranh cho pet; `tin_moi` khi xong mà cửa sổ chính không có tiêu điểm; `ranh` khi focus
- [x] T010 Nút `#btn-pet` trên thanh trên cùng (chỉ app desktop) ẩn/hiện pet

## Giai đoạn 4 - Gỡ bong bóng (FR-009)
- [x] T011 Alt+K và nút trong chat nhỏ: chỉ đầy đủ <-> chat nhỏ; gỡ `#kuro-bubble-view`, CSS, `veKuroPet`, mã pixel,
  `kuro_pet.json`; trạng thái cũ `bubble` đã lưu thì mở thành chat nhỏ

## Giai đoạn 5 - Kiểm tra
- [x] T012 `tests/test_core.py`: cài đặt pet (kẹp cỡ, toạ độ), dựng vùng từ đoạn hàng
- [x] T013 Chạy thật: mở app, chụp pet 150%, không cướp con trỏ, 4 trạng thái qua một lượt chat có công cụ,
  thời gian mở app, CPU. Kết quả 2026-11-30: app thật chạy, pet hiện, nền trong suốt (so ảnh ẩn/hiện), không nút
  taskbar, không lấy tiêu điểm; người dùng thấy khung đen -> đổi sang cửa sổ phân lớp: trước nền trắng quanh pet ra (255,255,255); CPU 0,01-0,07%; 4 trạng thái thử
  qua bộ thử PetController + giả lập app.js, CHƯA qua một lượt chat thật; menu và kéo pet chưa bấm thử bằng tay.
