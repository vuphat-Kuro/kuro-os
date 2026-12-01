# Lịch sử phiên bản `pkttc-cad`

## 1.0.0 (01/12/2026)
- Đóng gói `PKTTC.CAD.bundle` đa nhánh `.NET 4.8` (`R23.1-R24.3`) + `.NET 8.0` (`R25.0-R29.0`) + `Shared` (`R22.0-R29.0`).
- Tích hợp 76 Master Layers, 5 TextStyle Unicode (`uv-abc`, `Arial Unicode MS-20`, `Arial Unicode MS`, `Arial Unicode MS-35` Bold, `Arial Unicode MS-50` Bold), 12 tệp chuẩn `PT-CAD-v1`, 16 font SHX Unicode, kho 361 font TrueType/SHX và trọn bộ 83 tệp AutoLISP PKTTC đã kiểm thử trên AutoCAD 2020.
- Triển khai các lệnh .NET chính: `PKCAD_ABOUT`, `PKCAD_INIT`, `PKCAD_AUDIT`, `PKCAD_FIX_VPORT` (xử lý mọi Layout & Layer khóa), `PKCAD_DIM_OVERRIDES` (chỉ báo cáo, không xóa), `PKCAD_RELOAD`, `PKCAD_CHECK_UPDATE`.
- Triển khai `pkttc_setup.py` và `cai_dat.ps1` hỗ trợ cài đặt đa máy không cần Admin và cập nhật 3 đường an toàn.
