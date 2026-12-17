---
name: pkttc-cad
description: "CHỈ dùng khi người dùng muốn VẼ, CHUẨN HÓA hoặc KIỂM bản vẽ AutoCAD theo chuẩn PT-CAD STANDARD của Phòng KT-TC (layer, TextStyle Unicode, DimStyle, Viewport, bộ mẫu .dwt/.ctb, 83 lệnh AutoLISP PKTTC, lệnh PKCAD_*), hoặc hỏi/cài/cập nhật/gỡ plugin PKTTC.CAD.bundle. Không dùng để đổi chữ TCVN3/VNI sang Unicode (skill texthub-cad), không dùng khi chỉ đọc nội dung bản vẽ."
---

# PKTTC CAD Standard (`pkttc-cad`)

Plugin chạy TRONG AutoCAD của người dùng: `.NET 4.8` (AutoCAD 2020-2024) hoặc `.NET 8.0` (2025-2027+), kèm `Contents/Shared/` (`pkttc_standard.json`, `12` tệp `Templates/`, `16` SHX Unicode, `83` AutoLISP nạp qua `PKTTC_Loader.lsp`). Không cần Admin. AutoCAD LT không dùng được.
Script ở `scripts/` của skill này, chạy bằng `python`. Chi tiết: `references/`.

## Bước 0 - Plugin đã cài chưa

```
python scripts/pkttc_setup.py status
```
Đọc `trang_thai` và `thong_bao`, nói lại bằng lời thường (không dán JSON):

| `trang_thai` | Việc làm |
|---|---|
| `chua_cai` hoặc `co_ban_moi` | Hỏi người dùng có cài/cập nhật không. Đồng ý thì `python scripts/pkttc_setup.py install`. |
| `da_cai` | Dùng lệnh ở mục 2. |
| `da_cai_ban_moi_hon` | Máy đang có bản mới hơn gói: KHÔNG cài (`install` tự từ chối, trả `ha_cap: true`). Báo người dùng cập nhật Kuro. Chỉ thêm `--force` khi người dùng yêu cầu rõ việc hạ cấp. |
| `khong_ho_tro` | Nói rõ bản AutoCAD nào chưa hỗ trợ (`autocad[].ly_do`). KHÔNG thử cài. |
| `khong_co_autocad` | Báo máy không có AutoCAD đầy đủ. |
| `loi` | Báo `thong_bao`, dừng. |

- `can_dong_autocad_de_cai: true` hoặc `install` trả `can_dong_autocad`: nhờ người dùng LƯU rồi ĐÓNG AutoCAD, rồi chạy lại. Không đóng AutoCAD thay họ. Chỉ đổi LISP/JSON/Template thì `install --hot-shared` rồi gõ `PKCAD_RELOAD` trong AutoCAD.
- Cài xong: mở lại AutoCAD, gõ `PKCAD_ABOUT` kiểm tra. Plugin nạp qua `ApplicationPlugins` (không dùng Startup Suite/APPLOAD). Tiện ích hiện ở thanh menu **KTTC** (tên lệnh tiếng Việt, lệnh gốc ở cột phải): nhóm **Chung** (chuẩn PT-CAD, Dim, Hatch, Layer, Viewport, Block, tiện ích) và nhóm **Đổi font sang Unicode** (TextHub, chỉ AutoCAD 2020). Menu không hiện: xem `%LOCALAPPDATA%\PKTTC\menu.log`. Máy có `SECURELOAD` chặn thì thêm thư mục bundle vào Trusted Locations.
- Gỡ: `uninstall` (chỉ khi người dùng yêu cầu) gỡ cả 2 bundle, giữ kho font và `_backup`.

## Gộp TextHub và kho font

`install` cài CẢ HAI bundle: `PKTTC.CAD.bundle` (gói này) và `PKTTC.TextHub.bundle` (đổi chữ TCVN3/VNI sang Unicode, skill `texthub-cad` đi cùng gói). Đổi chữ trong bản vẽ: dùng skill `texthub-cad`. `status.texthub` là trạng thái phần TextHub.

Kho 360 tệp SHX/TTF nằm ở `texthub-cad/payload/KhoFont`. `install` gọi `texthub_setup.py` để chép kho vào `%LOCALAPPDATA%\PKTTC\KhoFont` và `fontstore.txt` (đã có thì bỏ qua; `--no-fonts` để bỏ qua).
- `status.font_can_thiet`: `Arial` (font TrueType của 4 TextStyle chuẩn, có sẵn trong Windows). `da_cai: false` (hiếm) và `co_trong_kho: true` thì hỏi người dùng, đồng ý thì `python scripts/pkttc_setup.py fonts-install` (ghi HKCU, mở lại AutoCAD). Tên style chuẩn: `Arial-20`, `Arial` (2,5), `Arial-35` và `Arial-50` (đậm thật). Bản vẽ cũ có style `Arial Unicode MS*`: `PKCAD_INIT`/`111` tự đổi tên và đổi font sang Arial.
- In PDF: dùng thiết bị `AutoCAD PDF (General Documentation)` hoặc `High Quality Print`. `DWG To PDF` và `Smallest File` không nhúng Arial thường, máy xem PDF không có Arial mất chữ Việt. Ký tự ngoài Arial và cách xử lý: `references/KY_TU_DAC_BIET.md`.
- Kho riêng của người dùng: `python scripts/pkttc_setup.py fontstore --set "<thư mục>"`.
- Thiếu thư mục `texthub-cad` cạnh `pkttc-cad` (cập nhật Kuro chưa đủ): `install` chỉ cài phần PKTTC.CAD, báo người dùng chạy `cap-nhat.bat`.

## 2. Lệnh .NET trong AutoCAD
- `PKCAD_ABOUT` (`PTCAD_ABOUT`): phiên bản, nhánh `.NET` đang nạp, `PKTTC.TextHub.bundle`.
- Quy tắc vẽ chỉ dùng bộ Arial (chữ, Dim, khung tên). `uv-abc` (SHX) vẫn được tạo sẵn để dùng khi cần, không nằm trong quy tắc; PDF cho AI đọc nên dùng TTF vì SHX không có lớp chữ.
- `PKCAD_INIT`: tạo `76` Master Layer, `4` TextStyle Arial, DimStyle `D50`/`DA3-50`/`DM500`, `LTSCALE = 1.0`, `PSLTSCALE = 1`, `MSLTSCALE = 1`.
- `PKCAD_AUDIT`: kiểm toán ModelSpace + mọi Layout (tỷ lệ `BYLAYER`, `Dim Override`, `Viewport` khóa/NoPlot, `XREF` đường dẫn tuyệt đối).
- `PKCAD_FIX_VPORT`: khóa 100% Viewport trên mọi Layout (kể cả Layer khóa), chuyển sang `GN-VPORT-NP`.
- `PKCAD_DIM_OVERRIDES`: liệt kê Dimension sửa tay số đo để kỹ sư soát; không tự xóa.
- `PKCAD_RELOAD`: nạp nóng `pkttc_standard.json` và 83 AutoLISP.
- `PKCAD_CHECK_UPDATE`: đối chiếu phiên bản đang chạy với gói Kuro trên máy.

Lệnh ghi vào bản vẽ do người dùng gõ trong AutoCAD; Kuro không tự chạy thay họ. Con số kích thước, cao độ, khối lượng vẫn tính bằng `tinh_python`.
