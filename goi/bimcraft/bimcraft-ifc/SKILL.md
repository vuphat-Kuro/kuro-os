---
name: bimcraft-ifc
description: "CHỈ dùng khi người dùng muốn dựng, xem, sửa, đổi hoặc xuất mô hình BIM (tệp .ifc, .rvt, .bimc) bằng BIMCraft: đổi IFC/RVT, xuất mặt bằng/mặt cắt/3D ra PNG/SVG, lập bảng thống kê cấu kiện, hoặc hỏi BIMCraft đã cài chưa. Không dùng cho bản vẽ 2D DXF/DWG (cadcraft-dxf, pkttc-cad), chi tiết cơ khí 3D (solidcraft-3d)."
---

# BIMCraft (BIM/IFC, Rust, MIT OR Apache-2.0)

Nguồn: https://github.com/IPedrax/BIMCraft, danh sách lệnh https://github.com/IPedrax/BIMCraft/wiki/All-Commands. Đang phát triển nhanh (bản tiền phát hành). Bản portable x64 ghim `v1.0.0-pre.1` (~78 MB), kiểm SHA-256 theo `SHA256SUMS` của release, cài ở `%LOCALAPPDATA%\Programs\BIMCraft`. Bản Windows chưa ký số: SmartScreen có thể cảnh báo khi chạy `bimcraft.exe`.

Đọc/ghi IFC2x3, IFC4, IFC4.3; đọc Revit `.rvt` (chỉ đọc); nhập DWG/DXF, PDF, OBJ, glTF. Mô hình gốc là `.bimc`.

## Bước 0 - Đã cài chưa
`python scripts/bimcraft_setup.py status`. `chua_cai`: hỏi người dùng rồi `install` (tải nền, `status` báo `dang_cai` tới khi xong).

## Bước 1 - Dùng
Ưu tiên MCP `bimcraft` (headless, `bimcraft-cli mcp`; tool: `execute`, `script`, `list_commands`, `inspect_model`, `query_elements`, `schedule`, `render`, `new_model`, `open`, `save`). Hoặc `bimcraft-cli.exe` trong thư mục cài:
```
bimcraft-cli info building.ifc
bimcraft-cli convert building.rvt building.ifc
bimcraft-cli convert building.ifc building.bimc
bimcraft-cli convert house.bimc plan.svg
bimcraft-cli run --script house.txt --save house.ifc
bimcraft-cli run ... --cmd 'render {"view": "{3D}", "path": "house-3d.png"}'
bimcraft-cli commands                  # danh sách lệnh
```
- Người dùng muốn xem mô hình trực tiếp: mở `bimcraft.exe` (hoặc `bimcraft.exe --control PORT`), MCP gắn vào cửa sổ đang mở bằng `bimcraft-cli mcp --connect`; chỉ xem thì thêm `--read-only`.
- Khối lượng bóc từ mô hình chỉ đúng như mô hình: ghi rõ nguồn là tệp IFC/RVT nào, đối chiếu bản vẽ trước khi đưa vào hồ sơ QS. Con số tính thêm theo luật số liệu của Kuro (`tinh_python`, ghi nguồn).
- Tệp kết quả lưu vào thư mục dự án hiện hành, KHÔNG ghi vào kho mạng UNC công ty.
- Cú pháp lệnh chính xác: chạy `bimcraft-cli commands` hoặc `list_commands`, không đoán.
