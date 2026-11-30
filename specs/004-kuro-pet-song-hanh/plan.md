# Kế hoạch kỹ thuật: Kuro pet chạy song hành

**Đặc tả**: [spec.md](spec.md) | **Ngày**: 2026-11-30 | **Trạng thái**: Đã làm

## Đo trên máy thật (nguyên tắc II)

pywebview 6.2.1, WebView2, Windows 11, màn hình 150% (DPI 144). Script đo: cửa sổ thứ hai frameless, on_top, vẽ một
hình tròn đỏ trên nền "trong suốt".

| Cách làm | Nền quanh hình | Bấm vào chỗ trống | Cướp con trỏ |
|---|---|---|---|
| `transparent=True` của pywebview | KHÔNG trong suốt (nền xám 240,240,240) | cửa sổ pet nhận | không (`focus=False`) |
| `TransparencyKey` (màu khoá) | KHÔNG (WebView2 vẽ đè, không bị khoét) | xuyên qua | CÓ (Windows tạo lại cửa sổ, mất cờ không kích hoạt) |
| Cắt cửa sổ có WebView2 theo hình (`SetWindowRgn`) | KHÔNG: còn khung #202020 (lần đầu đo nhầm vì app phía sau cùng màu #202020; người dùng chụp màn hình thấy khung đen) | xuyên qua | không |
| Như trên + nền WebView2 `Transparent` | KHÔNG: khung tối (34,29,42) trước nền trắng | xuyên qua | không |
| **Cửa sổ phân lớp Win32 (`UpdateLayeredWindow`) không WebView2** | **trong suốt thật**: (255,255,255) trước nền trắng, viền khử răng cưa | xuyên qua (theo độ trong suốt từng điểm) | không |

Nguyên nhân: WebView2 vẽ bằng DirectComposition, Windows không cắt lớp đó theo vùng cửa sổ.
Cách kiểm đúng: đặt pet trước một cửa sổ nền TRẮNG rồi đọc màu điểm ảnh quanh pet (không so với nền tối).

**Chọn**: cửa sổ phân lớp Win32. Dáng ngoài cố định trong mỗi khung, mọi cử động nằm trong dáng; "nhún khi rảnh" dời cả
cửa sổ 1-2 px. Thay cho "nghiêng đầu khi nghĩ" (FR-010): mắt đảo lên nhìn quanh + 3 chấm suy nghĩ trên kính.

## Kiến trúc

```
app_desktop.py (1 tiến trình pywebview)
 ├─ cửa sổ chính /?theme=..   (Alt+K: đầy đủ <-> chat nhỏ)
 │     pet.js: vẽ 21 khung hình PNG từ SVG vector đúng cỡ điểm ảnh thật -> api.pet_khung(w, h, khung)
 │     app.js: đổi trạng thái -> api.pet_trang_thai("nghi|lam|viet|tin_moi|ranh")
 └─ PetController: luồng riêng, cửa sổ Win32 "KuroPet" (LAYERED | TOOLWINDOW | TOPMOST | NOACTIVATE)
       PNG -> bitmap BGRA nhân trước alpha -> UpdateLayeredWindow, hẹn giờ lật khung theo ms của từng khung
       bấm (DragDetect: kéo hay bấm) -> menu Windows / vòng kéo của Windows; MA_NOACTIVATE khi bấm
```

- **Trạng thái đi qua Python, không qua máy chủ**: cửa sổ chính đã biết bận/rảnh/công cụ (luồng ws hiện có).
- **Khung hình vẽ lại** khi tạo pet và khi phóng to/thu nhỏ (khoảng 1-2 giây), không vẽ lại mỗi khung.
- **"Có tin mới"**: trả lời xong mà cửa sổ chính không có tiêu điểm hoặc đang thu nhỏ -> `tin_moi`; cửa sổ chính
  được bấm vào (sự kiện `focus`) -> `ranh`.
- CPU đo 2026-11-30: 0,01-0,07% ở mọi trạng thái (trước đó cửa sổ WebView2 chạy CSS hoạt hình: 2-4%).

## Thay đổi theo tệp

| Tệp | Việc |
|---|---|
| `dashboard/pet.js` (mới) | SVG Kuro vector (mũ vàng có gờ và vệt sáng, đầu trắng bóng, kính xanh đậm có phản quang, mắt xanh phát sáng, tai nghe xanh, tay giơ ngón cái, tay cầm máy tính bảng), bảng khung hình 5 trạng thái, vẽ ra PNG |
| `app_desktop.py` | `PetController` (cửa sổ phân lớp Win32, lật khung, nhún, menu, kéo + lưu vị trí, cỡ 5 mức, ẩn/hiện), tạo sau khi trang chính tải xong; `DesktopApi.pet_khung/pet_trang_thai/pet_hien`; lưu `state/floating_window.json` khoá `pet`; gỡ chế độ bubble và mã pixel của 59464c2 |
| `dashboard/app.js` | Gửi trạng thái cho pet; `tin_moi`/`ranh` theo tiêu điểm cửa sổ; nút ẩn/hiện pet trên thanh trên cùng (chỉ app desktop); Alt+K và nút trong chat nhỏ không còn bước bong bóng; gỡ `veKuroPet` |
| `dashboard/index.html` | Nút `#btn-pet`; gỡ `#kuro-bubble-view` và CSS bong bóng/pet pixel |
| `dashboard/kuro_pet.json` | Xoá |
| `tests/test_core.py` | Đọc/ghi cài đặt pet (kẹp cỡ 1-5, toạ độ ngoài màn hình kéo về) |

## Rủi ro và cách xử lý

| Rủi ro | Xử lý |
|---|---|
| Đổi `ShowInTaskbar` làm Windows tạo lại cửa sổ, mất cờ không kích hoạt (đã thấy khi đo màu khoá) | Không dùng `ShowInTaskbar`; tự đặt `WS_EX_TOOLWINDOW`, bỏ `WS_EX_APPWINDOW`, giữ `WS_EX_NOACTIVATE` bằng `SetWindowLongW`, đo lại |
| Cửa sổ thứ hai làm mở app chậm (SC-001: ≤ 0,5 s) | Tạo pet sau khi trang chính tải xong, trong luồng nền; đo thời gian |
| Máy không tạo được cửa sổ pet (FR-008) | Bọc try/except, ghi `state/desktop.log`, Kuro chạy tiếp không có pet |
| Hoạt hình tốn CPU (SC-003: ≤ 2%) | Chỉ CSS transform/opacity; nhún 3 lần dời cửa sổ mỗi giây khi rảnh; đo bằng Task Manager |
| Hai bản Kuro cùng máy | Như cũ: bản sau tắt bản trước, pet theo tiến trình nên tắt theo |

## Kiểm tra

- Tự động: `tests/test_core.py` (logic cài đặt, vùng cắt).
- Trên máy: mở app thật, chụp màn hình pet ở 100% và 150%, gõ trong Kuro/Notepad 1 phút xem có mất con trỏ,
  chạy một lượt chat có công cụ xem 4 trạng thái, đo thời gian mở app và CPU.
- Người dùng duyệt hình pet (ảnh xem trước gửi trước khi nối vào app).
