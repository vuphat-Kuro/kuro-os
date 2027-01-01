---
name: hatangbim-cau-duong
description: "CHỈ dùng khi người dùng muốn dựng, xem hoặc xuất mô hình hạ tầng giao thông bằng HaTangBIM: nhập tuyến và địa hình LandXML từ Civil 3D, tra toạ độ/cao độ theo lý trình, dựng cầu dầm theo tuyến, nền mặt đường và bảng đào đắp, lập bản vẽ trắc dọc/trắc ngang/bình đồ/bố trí chung cầu ra PDF/DXF, xuất IFC 4.3, chạy sơ đồ nút (.sodo), hoặc hỏi HaTangBIM đã cài chưa. Không dùng cho mô hình nhà thuần IFC/RVT (bimcraft-ifc), bản vẽ 2D DXF/DWG (cadcraft-dxf, pkttc-cad), chi tiết cơ khí 3D (solidcraft-3d)."
---

# HaTangBIM (BIM cầu đường, Rust, MIT OR Apache-2.0)

Nguồn: kho riêng tư https://github.com/vuphat-Kuro/HaTangBIM (sửa đổi từ IPedrax/BIMCraft v1.0.0-pre.1). **Bản thử**: kích thước mặc định của dầm, trụ, mố, nền đường là số minh hoạ, chưa đối chiếu TCVN; cách trình bày bản vẽ chưa đối chiếu mẫu hồ sơ nào; khối lượng đào đắp chưa so với Civil 3D. Cài ở `%LOCALAPPDATA%\Programs\HaTangBIM`. Bản Windows chưa ký số: SmartScreen có thể cảnh báo khi chạy `hatangbim.exe`.

Đọc LandXML 1.2 (tuyến, trắc dọc, trắc ngang, mặt TIN), IFC2x3/IFC4/IFC4.3, Revit `.rvt` (chỉ đọc), DWG/DXF làm nền. Mô hình gốc là `.bimc`. Mạng tắt theo mặc định.

## Bước 0 - Đã cài chưa
`python scripts/hatangbim_setup.py status`. `chua_cai`: kho riêng tư nên KHÔNG tự tải; hỏi người dùng để tệp `HaTangBIM-1.0.0-pre.1-Windows.zip` vào thư mục Downloads (xin qua Zalo hoặc tải ở mục Releases khi đã được mời) rồi chạy `install` (kiểm SHA-256 đã ghim, không khớp thì từ chối).

## Bước 1 - Dùng
Ưu tiên MCP `hatangbim` (headless, `hatangbim-cli mcp`; tool: `execute`, `script`, `list_commands`, `inspect_model`, `query_elements`, `schedule`, `render`, `new_model`, `open`, `save`). Hoặc `hatangbim-cli.exe` trong thư mục cài:
```
hatangbim-cli info tuyen.xml
hatangbim-cli run tuyen.xml --cmd "alignment_point {\"station\": \"Km0+300\"}"
hatangbim-cli run tuyen.xml --script cac-lenh.txt --save cau-duong.bimc
hatangbim-cli commands                  # danh sách lệnh và tham số
```
Tệp script: mỗi dòng một lệnh `tên {json}`. Trình tự thường dùng (đơn vị mét, lý trình viết `Km0+200` hoặc số mét):
```
import_landxml {"path": "dia_hinh.xml"}
profile {"pvis": [{"station": 0, "elevation": 22}, {"station": 500, "elevation": 27, "curve": 200}, {"station": 1000, "elevation": 23}]}
bridge {"name": "Cầu 1", "start": 200, "spans": [33, 33, 33]}
corridor {"name": "Đường 1", "from": 400, "to": 600}
earthwork {"name": "Đường 1", "path": "dao-dap.xlsx"}
road_drawing {"kind": "profile"}
road_drawing {"kind": "bridge"}
export {"format": "pdf", "views": ["TD-01", "BTC-01"], "path": "ban-ve.pdf"}
export {"format": "ifc4x3", "path": "cau-duong.ifc"}
```
- **Nhiều lệnh liên tiếp: gửi MỘT lần bằng công cụ `script`** (tham số `text`, mỗi dòng `lệnh {json}`; đặt tên dòng bằng `@tên = lệnh {json}` rồi dòng sau dùng `@tên` hoặc `$last` làm mã của kết quả trước), không gọi `execute` từng lệnh. HaTangBIM chạy mỗi lệnh vài mili giây, còn mỗi lần gọi công cụ AI mất vài giây: gom 10 lệnh là nhanh hơn khoảng 10 lần. Script dừng ở dòng đầu tiên bị từ chối và ghi rõ dòng nào; các dòng trước đó đã làm xong: sửa dòng lỗi rồi gửi tiếp từ dòng đó, không gửi lại từ đầu.
- `profile {}` không có `pvis` là ĐỌC trắc dọc; có `pvis` là THAY trắc dọc.
- `road_drawing` có bốn loại: `profile` (trắc dọc), `sections` (trắc ngang), `plan` (bình đồ), `bridge` (bố trí chung cầu). Số tờ lấy từ kết quả trả về.
- Lệnh từ chối thì đọc câu báo, sửa tham số, không đoán: ví dụ cầu bị từ chối "bệ kê gối ... thấp hơn mặt bệ móng" nghĩa là đường đỏ đi sát mặt đất, phải nâng trắc dọc hoặc dời cầu.
- Sơ đồ nút: `graph_nodes {}` (các loại nút), `graph_check {"path": "x.sodo"}`, `graph_run {"path": "x.sodo", "inputs": {...}}`.
- Người dùng muốn xem mô hình trực tiếp: mở `hatangbim.exe --control 7979 tep.bimc`, MCP gắn vào cửa sổ đang mở bằng `hatangbim-cli mcp --connect` (hoặc `scripts/mcp_chay.py --connect`); chỉ xem thì thêm `--read-only`. Trong cửa sổ, AI không được mở hay tạo dự án mới thay người dùng.
- Mọi con số lấy từ mô hình (toạ độ, cao độ, khối lượng đào đắp, số cấu kiện) chỉ đúng như số liệu đầu vào và mẫu mặt cắt: ghi rõ nguồn là tệp LandXML/IFC nào, ghi "(cần xác minh)" cho kích thước mặc định, đối chiếu bản vẽ trước khi đưa vào hồ sơ. Con số tính thêm theo luật số liệu của Kuro (`tinh_python`, ghi nguồn).
- Tệp kết quả lưu vào thư mục dự án hiện hành, KHÔNG ghi vào kho mạng UNC công ty.
- Cú pháp lệnh chính xác: chạy `hatangbim-cli commands` hoặc `list_commands`, không đoán.
