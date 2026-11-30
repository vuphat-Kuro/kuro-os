# Kế hoạch kỹ thuật: Kuro pet thành lối tắt làm việc

**Đặc tả**: [spec.md](spec.md) | **Nền**: specs/004 (cửa sổ phân lớp Win32 + khung hình vẽ từ SVG trong `pet.js`)

## Cách làm

| Việc | Cách | Tệp |
|---|---|---|
| Động tác | SVG chia nhóm có tâm xoay (`#tren`, `#dau`, `#tay-trai`, `#tay-phai`, `#chan`); khung hình = biến đổi từng nhóm. viewBox có lề (-10 -14 140 158) để vẫy tay, nhảy không bị cắt. Trạng thái lặp: ranh, nghi, lam, viet, tin_moi, lo, keo. Một lần: an, vay, nhay, ngo (rảnh lâu thì Python chọn ngẫu nhiên). Bỏ nhún bằng dời cửa sổ (nay thở trong khung) | `pet.js`, `app_desktop.py` |
| Ngón tay | Nắm tay có 3 nếp ngón gập + ngón cái bo tròn có móng; tay phải 3 ngón ôm mép bảng | `pet.js` |
| Thả tệp | `DragAcceptFiles` + `WM_DROPFILES` trên cửa sổ pet -> mở chat nhỏ -> `__petGanTep(paths)` chèn đường dẫn như dán tệp từ Explorer | `app_desktop.py`, `app.js` |
| Chụp vùng | `ms-screenclip:` rồi chờ clipboard đổi (`GetClipboardSequenceNumber`, tối đa 90 s) -> `ImageGrab.grabclipboard()` -> PNG -> `__petGanAnh(b64)` -> `uploadImageFile` | `app_desktop.py`, `app.js` |
| Thứ vừa copy | `ImageGrab.grabclipboard()`: danh sách tệp -> `__petGanTep`; ảnh -> `__petGanAnh`; không thì chữ (CF_UNICODETEXT) -> `__petHoiDoan` | `app_desktop.py`, `app.js` |
| Bong bóng | `pet.js` vẽ bong bóng ra PNG (canvas, chữ xuống dòng, đuôi chỉ về pet) -> `api.pet_bong_bong` -> cửa sổ phân lớp thứ hai cạnh pet, hẹn giờ ẩn, bấm mở chat nhỏ | `pet.js`, `app_desktop.py`, `app.js` |
| Báo động | `kiemTraTokenLuot` vượt ngưỡng / `turn_error` -> `__petCanhBao(chu)`: trạng thái `lo` + bong bóng; hết khi cửa sổ chính được chọn | `app.js` |

Ưu tiên trạng thái khi rảnh: tin_moi > lo > ranh; khi bận: nghi/lam/viet. Bị kéo: keo (đè mọi trạng thái).

## Kiểm tra

- Bộ thử cửa sổ phân lớp trước nền trắng (như 004): chụp đủ trạng thái, đo CPU, đo bộ nhớ.
- Thả tệp thật bằng `WM_DROPFILES` giả lập (DragQueryFile) không làm được từ ngoài -> thử bằng tay; logic chèn đường
  dẫn thử bằng giả lập API trong trình duyệt.
- `tests/test_core.py`: hàm thuần (chọn trạng thái hiển thị, cắt chữ clipboard).
