# Lịch sử phiên bản `pkttc-cad`

## 1.0.5 (02/12/2026)
- Quy tắc vẽ chỉ dùng bộ Arial: chữ Dim (`DIMTXSTY`) là `Arial` (`Arial-20` cho Dim chữ 2,0 mm), `TEXTSTYLE` mặc định `Arial`; 14-20 DimStyle trong các mẫu `.dwt/.dws` đã đặt lại, 10 chữ ký hiệu dùng `uv-abc` trong khung tên/thư viện Block đã chuyển sang Arial. `uv-abc` (SHX) vẫn tạo sẵn nhưng tùy chọn, không nằm trong quy tắc (`text_styles_standard` còn 4 style Arial).
- Menu KTTC: thử lại 40 lần (mỗi 2 giây) nếu AutoCAD khởi động bằng COM chưa sẵn sàng. Đã thử trên AutoCAD 2020: menu có đủ 2 nhóm, nhãn tiếng Việt, tab và macro đúng; `PKCAD_INIT` đổi tên style `Arial Unicode MS*` cũ thành `Arial*` đúng.

## 1.0.3 (01/12/2026)
- Font chuẩn đổi từ `Arial Unicode MS` sang `Arial` (có chữ đậm thật, có sẵn trong Windows, đẹp hơn): style `Arial-20`, `Arial`, `Arial-35` và `Arial-50` (đậm). `PKCAD_INIT` và `111` đổi tên style cũ `Arial Unicode MS*` rồi đặt font Arial; `UP` vẫn hiểu tên cũ.
- Tạo lại bộ mẫu `.dwt`, `.dws`, `PT-BLOCKS.dwg`, `PT-TITLEBLOCK.dwg` với style mới; Layout `A1/A3-NOIBO` đặt sẵn thiết bị `AutoCAD PDF (General Documentation)`.
- TextHub 0.9.4: font đích mặc định `Arial`.
- Thêm `references/KY_TU_DAC_BIET.md`: ký tự Arial không có và cách thay.

## 1.0.2 (01/12/2026)
- Menu `KTTC` viết bằng C# (`MenuKttc.cs`), tên lệnh tiếng Việt, cột phải là lệnh gốc; nhóm `Chung` (bỏ `RR`) và nhóm `Đổi font sang Unicode` (TextHub, AutoCAD 2020).
- Gộp TextHub (0.9.3) vào gói: `texthub-cad/`, `pkttc_setup.py` cài/gỡ cả 2 bundle.

## 1.0.0 (01/12/2026)
- Đóng gói `PKTTC.CAD.bundle` đa nhánh `.NET 4.8` (`R23.1-R24.3`) + `.NET 8.0` (`R25.0-R29.0`) + `Shared` (`R22.0-R29.0`).
- Tích hợp 76 Master Layers, 5 TextStyle Unicode (`uv-abc`, `Arial Unicode MS-20`, `Arial Unicode MS`, `Arial Unicode MS-35` Bold, `Arial Unicode MS-50` Bold), 12 tệp chuẩn `PT-CAD-v1`, 16 font SHX Unicode, kho 361 font TrueType/SHX và trọn bộ 83 tệp AutoLISP PKTTC đã kiểm thử trên AutoCAD 2020.
- Triển khai các lệnh .NET chính: `PKCAD_ABOUT`, `PKCAD_INIT`, `PKCAD_AUDIT`, `PKCAD_FIX_VPORT` (xử lý mọi Layout & Layer khóa), `PKCAD_DIM_OVERRIDES` (chỉ báo cáo, không xóa), `PKCAD_RELOAD`, `PKCAD_CHECK_UPDATE`.
- Triển khai `pkttc_setup.py` và `cai_dat.ps1` hỗ trợ cài đặt đa máy không cần Admin và cập nhật 3 đường an toàn.
