# Danh sách việc: Vỏ cửa sổ Kuro viết bằng Rust

**Kế hoạch**: `plan.md` (anh Phát duyệt 31/12/2026) | **Trạng thái**: Giai đoạn 1, 2, 3 (đủ pet) làm xong 31/12/2026, chờ anh Phát dùng thử
Quy ước: `[ ]` chưa làm, `[x]` xong. Mỗi giai đoạn làm xong thì dừng, báo anh thử, anh đồng ý mới commit và đẩy.
Mã R1 - R11 là quyết định trong `plan.md` mục 2; TC1 - TC10 là tiêu chí trong `spec.md` mục 6.

## Giai đoạn 0: Đo và thử

- [x] T001 `git fetch`, gộp bản mới nhất của `main`.
- [x] T002 Tập lệnh đo dùng chung cho hai vỏ: lúc thấy cửa sổ, lúc trang tải xong, bộ nhớ của vỏ và máy chủ. Chạy trên
      cổng 7799, `state` tạm; kiểm trước là không đóng nhầm Kuro đang mở và không ghi đè vị trí cửa sổ của anh.
- [x] T003 Đo vỏ Python 5 lần, ghi vào `plan.md` mục 1.
- [x] T004 Sửa lỗi quên cài đặt ở vỏ Python (R9). Kiểm: kéo cột trái 450, tắt hẳn, mở lại vẫn 450 (TC6); đổi nội dung
      `app.js` rồi mở lại thì thấy bản mới.
- [x] T005 Dựng `vo/` bản tối thiểu: màn hình chờ, bật máy chủ trong Job, mở trang (R1, R5).
- [x] T006 Đo vỏ Rust 5 lần xen kẽ với vỏ Python. So TC1, TC2, TC3, TC4.
- [x] T007 Thử tắt vỏ bằng nút X và bằng Task Manager: không sót tiến trình (TC5).
- [x] T008 **Điểm quyết định**: báo anh bảng so sánh. Không đạt TC1 thì dừng, chỉ giữ T004.

## Giai đoạn 1: Cửa sổ chính

- [x] T101 Viết test trước trong `tests/test_vo.py`: chọn vỏ theo `KURO_VO`; thiếu tệp Rust, vỏ Rust chết sớm hoặc không
      báo sau 8 giây thì về vỏ Python; hỏng một lần thì lần sau không thử lại (R2, R3, mục 5).
- [x] T102 `app_desktop.py`: đoạn chọn vỏ, chép tệp chạy sang `state/vo/`, dọn bản cũ (R2-R4).
- [x] T103 `vo/src/cau_noi.rs`: khung gọi lệnh và trả kết quả, lọc nguồn lệnh, mở liên kết ngoài bằng trình duyệt (R7, R8).
- [x] T104 Các lệnh của cửa sổ chính: chọn thư mục, tệp trong clipboard, tải lại, màu thanh tiêu đề. Kiểm trang khi
      chưa có các lệnh chat nhỏ và pet.
- [x] T105 Cửa sổ chính: cỡ nhỏ nhất, biểu tượng, F5 / Ctrl+R / Ctrl+F5, màu theo Sáng/Tối đã lưu.
- [x] T106 Màn hình lỗi và nút "Khởi động lại" khi máy chủ không lên hoặc chết giữa chừng (Y1).
- [x] T107 Một Kuro duy nhất; vỏ mới thay vỏ đã mất máy chủ (R6, không cần cờ `--thay-the`, không sửa `server/updater.py`).
- [x] T108 `vo/dung.py`, `.gitattributes`, `env.example`, test mã nguồn khớp tệp chạy (R10).
- [x] T109 Thử thật TC5 - TC9, đo lại TC1 - TC4. Chạy đủ bộ test.
- [x] T110 Báo anh dùng thử với `KURO_VO=rust`. Anh đồng ý mới commit và đẩy; mặc định vẫn là `python`.
- [ ] T111 Nhờ máy anh Nghĩa thử (TC10).

## Giai đoạn 2: Chat nhỏ

- [x] T201 Viết test cho phần tính vị trí, đổi cỡ, kẹp vào màn hình; đọc tệp vị trí của vỏ Python.
- [x] T202 Chuyển qua lại lớn - nhỏ, không viền, luôn nổi, nhớ vị trí.
- [x] T203 Kéo và đổi cỡ 8 cạnh.
- [x] T204 Phím tắt Alt+K, tự mờ khi rời chuột.
- [x] T205 Khai báo 5 lệnh chat nhỏ, thử cạnh vỏ Python, chạy đủ bộ test, báo anh.

## Giai đoạn 3: Kuro pet (`plan.md` mục 6, mã P1 - P9)

- [x] T301 Viết kế hoạch chi tiết và thử điểm khó. Anh Phát duyệt 31/12/2026.

### Bước 3a: Thấy pet, dùng được hằng ngày

- [x] T311 Test trước: thứ tự biểu cảm, kẹp màn hình, cài đặt pet, ghi chung tệp với chat nhỏ, từ chối khung hình hỏng (P3, P6).
- [x] T312 `pet.rs`: luồng, cửa sổ, nhận khung, cử động, trạng thái (P1, P2, P4, P9).
- [x] T313 Bấm pet mở Kuro / chat nhỏ và lên trước mặt. Kiểm ngay, không được thì dừng báo anh.
- [x] T314 Kéo, nhớ chỗ, 5 cỡ, ẩn/hiện, nút Pet trên thanh, bong bóng bấm được.
- [x] T315 Menu các mục của bước 3a (P5). Máy chủ dừng thì ẩn pet (P7).
- [x] T316 Thử thật, chạy đủ bộ test, báo anh thử.

Kết quả 3a (31/12/2026, cổng 7799, bấm bằng chuột thật): bấm pet, menu, bong bóng đều đưa Kuro lên trước, kể cả khi đang thu nhỏ; kéo
được sang màn hình thứ hai; tin hỏng từ trang không làm sập Kuro; tắt không sót tiến trình. Tệp chạy 1,5 MB. Có một lần kịch bản
thử không nhận ra cửa sổ Kuro lúc mở dù Kuro vẫn chạy, 3 lần khác không gặp lại, chưa rõ vì sao.

### Bước 3b: Các việc của pet

- [x] T321 Test trước: đọc lệnh nhanh, điền mẫu; tách tệp mẫu dùng chung (P8).
- [x] T322 Thả tệp; hỏi thứ vừa copy (chữ, ảnh, tệp).
- [x] T323 Chụp màn hình, lệnh nhanh, Win+H, kiểm tra AutoCAD / Revit.
- [x] T324 Đi hết bảng 6.3 cạnh vỏ Python, đo lại TC1 - TC4, chạy đủ bộ test, báo anh thử.

Kết quả 3b (31/12/2026): chữ, tệp, ảnh vừa copy, kéo thả tệp, khoanh vùng màn hình đều vào đúng ô chat; ảnh đúng từng điểm ảnh; lệnh
nhanh điền giống vỏ Python. Win+H chỉ kiểm tới lúc gửi phím (không bật micro). Chưa bấm thử: "Sửa danh sách lệnh nhanh", máy không
có công cụ khoanh vùng của Windows.

Đo lại 4 lần xen kẽ, trung vị (chậm nhất), vỏ Rust đã có pet:

| | Vỏ Python | Vỏ Rust |
|---|---|---|
| Thấy cửa sổ (TC1) | 3,39 s (4,52) | 0,25 s (3,10, lần đầu chạy tệp mới) |
| Trang dùng được (TC2) | 5,95 s (6,34) | 2,89 s (3,13) |
| Bộ nhớ vỏ + máy chủ (TC3) | 159 MB | 112 MB |
| Tệp chạy (TC4) | - | 1,5 MB |

### Đổi mặc định

- [ ] T303 Anh dùng thử ít nhất một tuần, và T111 (máy anh Nghĩa) đạt. Anh đồng ý mới đổi mặc định sang `rust`.
