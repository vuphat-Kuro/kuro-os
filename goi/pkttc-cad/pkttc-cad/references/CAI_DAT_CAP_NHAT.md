# Cài đặt đa máy và cập nhật (`pkttc-cad`)

## 1. Cài trên máy mới (không cần Admin)
Máy đã cài Kuro (clone từ GitHub, có sẵn `goi/pkttc-cad`):
1. **Cài đặt -> Plugins -> Làm việc với AutoCAD (chuẩn PKTTC) -> Cài đặt.** Nút này chạy `scripts/pkttc_setup.py install`: kiểm `SHA-256` theo `MANIFEST.txt`, chép `PKTTC.CAD.bundle` và `PKTTC.TextHub.bundle` vào `%APPDATA%\Autodesk\ApplicationPlugins`, nạp kho font và bật 2 skill `pkttc-cad`, `texthub-cad` trong Kuro.
2. Font `Arial` có sẵn trong Windows; hiếm khi thiếu thì bấm **Cài font** (chép từ kho vào thư mục font của người dùng, ghi HKCU).
3. Mở lại AutoCAD, gõ `PKCAD_ABOUT`.

Máy chưa cài Kuro (dự phòng): chạy `powershell -ExecutionPolicy Bypass -File goi\pkttc-cad\pkttc-cad\payload\cai_dat.ps1`. Cách này chỉ chép `PKTTC.CAD.bundle` (không có TextHub, kho font); cần đủ bộ thì cài qua Kuro.

## 2. Cập nhật
- **Một nút trong Kuro:** sau `cap-nhat.bat` (kéo bản mới), trạng thái hiện `Có bản mới`; lưu và đóng AutoCAD rồi bấm **Cập nhật**. Bản cũ đổi tên `PKTTC.CAD.old`, chép bản mới, kiểm lại `SHA-256`; lỗi thì tự hoàn tác.
- **Nạp nóng** khi chỉ đổi LISP/JSON/Template/CTB và không muốn đóng AutoCAD: `python scripts/pkttc_setup.py install --hot-shared` (hoặc `cai_dat.ps1 -HotShared`), rồi gõ `PKCAD_RELOAD` trong AutoCAD.

## 3. Lưu ý máy khác
1. **Bản AutoCAD:** 2020-2024 nạp `Win_net48`, 2025-2027+ nạp `Win_net8`. AutoCAD LT không hỗ trợ `.NET`/AutoLISP mở rộng; bộ cài tự phát hiện và báo.
2. **`SECURELOAD`:** nếu AutoCAD hỏi "Always Load" lần đầu hoặc chặn (`SECURELOAD = 2`), chọn Always Load hoặc thêm `%APPDATA%\Autodesk\ApplicationPlugins\PKTTC.CAD.bundle` vào Options -> Files -> Trusted Locations.
3. **Đường dẫn hỗ trợ quá dài:** biến `ACAD` vượt `2047` ký tự có thể bị cắt đuôi. Dọn bớt đường dẫn thư viện LISP cũ trong Options -> Files -> Support File Search Path.
4. **Hai bundle:** `PKCAD_*` và `PKTEXT*` không trùng lệnh. Menu `KTTC` do `Pkttc.Cad.dll` tạo cho cả hai; nếu thiếu, xem `%LOCALAPPDATA%\PKTTC\menu.log`. Kho font `%LOCALAPPDATA%\PKTTC\KhoFont`, gỡ plugin không xóa kho.
5. **`PKCAD_CHECK_UPDATE`:** bộ cài ghi vị trí gói vào `%LOCALAPPDATA%\PKTTC\pkttc_cad_source.txt` để lệnh này đối chiếu đúng phiên bản trên máy đó (hoặc biến môi trường `KURO_ROOT`).
