# Danh sách việc: Sổ tay kiểu Obsidian

[P] = làm song song được.

## Giai đoạn 1: Máy chủ

- [x] T001 `server/so_tay.py`: `kho()`, `chi_muc(kho)` (quét .md, tiêu đề, thẻ, liên kết, liên kết ngược, nút + cạnh
  cho bản đồ, giới hạn 3000/độ sâu 8, không quét kho mạng), `doc(kho, path)`, `ghi(kho, path, noi_dung, mtime_cu)`
- [x] T002 `server/main.py`: 4 API sổ tay; `server/config.py` + `env.example`: `KURO_OBSIDIAN_VAULT`
- [x] T003 [P] `tests/test_core.py`: phân giải liên kết, liên kết ngược, chặn `..`, chặn kho mạng, xung đột mtime, giới hạn

## Giai đoạn 2: Giao diện

- [x] T004 `dashboard/index.html`: nút Sổ tay, khung 3 cột (dialog toàn màn hình), CSS sáng/tối + điện thoại, script
  force-graph@1.52.0
- [x] T005 `dashboard/so-tay.js`: chọn kho, cây + tìm, xem (md() có sẵn + `[[...]]` bấm được), liên kết ngược/đi
- [x] T006 `dashboard/so-tay.js`: Sửa/Lưu (Ctrl+S, báo xung đột), tạo ghi chú từ liên kết mờ, Hỏi Kuro
- [x] T007 `dashboard/so-tay.js`: bản đồ toàn kho / quanh ghi chú, bấm chấm mở ghi chú
- [x] T008 ⚙ Cài đặt: ô đường dẫn kho Obsidian

## Giai đoạn 3: Kiểm tra

- [x] T009 Chạy thật trên não Kuro + dự án đang mở, chụp màn hình; thử cỡ điện thoại
