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
| `khong_ho_tro` | Nói rõ bản AutoCAD nào chưa hỗ trợ (`autocad[].ly_do`). KHÔNG thử cài. |
| `khong_co_autocad` | Báo máy không có AutoCAD đầy đủ. |
| `loi` | Báo `thong_bao`, dừng. |

- `can_dong_autocad_de_cai: true` hoặc `install` trả `can_dong_autocad`: nhờ người dùng LƯU rồi ĐÓNG AutoCAD, rồi chạy lại. Không đóng AutoCAD thay họ. Chỉ đổi LISP/JSON/Template thì `install --hot-shared` rồi gõ `PKCAD_RELOAD` trong AutoCAD.
- Cài xong: mở lại AutoCAD, gõ `PKCAD_ABOUT` kiểm tra. Máy có `SECURELOAD` chặn thì thêm thư mục bundle vào Trusted Locations.
- Gỡ: `uninstall` (chỉ khi người dùng yêu cầu). Giữ kho font và `PKTTC.TextHub.bundle`.

## Kho font: dùng chung với TextHub, gói này không mang font

Kho 361 tệp SHX/TTF nằm ở gói `texthub` (`goi/texthub/texthub-cad/payload/KhoFont`). `install` gọi `texthub_setup.py` để chép kho vào `%LOCALAPPDATA%\PKTTC\KhoFont` và `fontstore.txt` (đã có thì bỏ qua; `--no-fonts` để bỏ qua).
- `status.font_can_thiet`: `Arial Unicode MS` (font TrueType của 5 TextStyle chuẩn). `da_cai: false` và `co_trong_kho: true` thì hỏi người dùng, đồng ý thì `python scripts/pkttc_setup.py fonts-install` (ghi HKCU, mở lại AutoCAD). Arial Unicode MS thuộc Microsoft Office: chỉ cài trên máy có giấy phép.
- Kho riêng của người dùng: `python scripts/pkttc_setup.py fontstore --set "<thư mục>"`.
- `goi_y` có `cai_texthub`: máy thiếu gói texthub, báo người dùng cài plugin TextHub trước khi cài font.

## 2. Lệnh .NET trong AutoCAD
- `PKCAD_ABOUT` (`PTCAD_ABOUT`): phiên bản, nhánh `.NET` đang nạp, `PKTTC.TextHub.bundle`.
- `PKCAD_INIT`: tạo `76` Master Layer, `5` TextStyle Unicode, DimStyle `D50`/`DA3-50`/`DM500`, `LTSCALE = 1.0`, `PSLTSCALE = 1`, `MSLTSCALE = 1`.
- `PKCAD_AUDIT`: kiểm toán ModelSpace + mọi Layout (tỷ lệ `BYLAYER`, `Dim Override`, `Viewport` khóa/NoPlot, `XREF` đường dẫn tuyệt đối).
- `PKCAD_FIX_VPORT`: khóa 100% Viewport trên mọi Layout (kể cả Layer khóa), chuyển sang `GN-VPORT-NP`.
- `PKCAD_DIM_OVERRIDES`: liệt kê Dimension sửa tay số đo để kỹ sư soát; không tự xóa.
- `PKCAD_RELOAD`: nạp nóng `pkttc_standard.json` và 83 AutoLISP.
- `PKCAD_CHECK_UPDATE`: đối chiếu phiên bản đang chạy với gói Kuro trên máy.

Lệnh ghi vào bản vẽ do người dùng gõ trong AutoCAD; Kuro không tự chạy thay họ. Con số kích thước, cao độ, khối lượng vẫn tính bằng `tinh_python`.
