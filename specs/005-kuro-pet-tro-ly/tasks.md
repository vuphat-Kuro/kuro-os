# Danh sách việc: Kuro pet thành lối tắt làm việc

- [x] T001 `pet.js`: SVG chia nhóm + lề, sửa ngón tay, bảng khung hình mọi trạng thái/động tác
- [x] T002 `pet.js`: vẽ bong bóng ra PNG
- [x] T003 `app_desktop.py`: khung một lần (an, vay, nhay, ngo) + keo khi kéo; bỏ nhún dời cửa sổ
- [x] T004 `app_desktop.py`: thả tệp (WM_DROPFILES)
- [x] T005 `app_desktop.py`: chụp vùng màn hình, thứ vừa copy, menu mới
- [x] T006 `app_desktop.py`: cửa sổ bong bóng
- [x] T007 `app.js`: `__petGanTep`, `__petGanAnh`, `__petHoiDoan`, bong bóng khi xong/lỗi, báo động ngữ cảnh, trạng thái `lo`
- [x] T008 Kiểm tra: bộ thử nền trắng, CPU, bộ nhớ, test thuần, giả lập API

**Ghi chú 2026-11-30**: chụp vùng màn hình (ms-screenclip) và "hỏi thứ vừa copy" chưa thử bằng tay (cần người dùng thao tác).
Hình 30/11 (sau): người dùng chép bộ 9 trạng thái anh Nghĩa vẽ vào `kuro_os_pet_assets/` (512x512 nền trong suốt) và yêu
cầu bỏ hình cũ. Đã chép bản WebP 512 vào `dashboard/pet/<trạng thái>.webp`, `pet.js` chỉ còn dựng khung từ bộ hình này
(bỏ hình vector tự vẽ). CPU pet: 0-0,02% (rảnh, ngủ).
