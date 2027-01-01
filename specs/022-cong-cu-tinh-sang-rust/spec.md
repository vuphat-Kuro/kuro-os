# Đặc tả 022: Công cụ tính toán, dựng mô hình, đọc bản vẽ - phần nào chuyển sang Rust

Ngày: 01/01/2027. Người yêu cầu: anh Phát: "kiểm tra toàn bộ các công việc công cụ tính toán chạy bằng Python, nếu được chuyển thẳng
thành Rust để tính toán hay vẽ các mô hình và điều khiển các ứng dụng, ví dụ HaTangBIM, để dựng mô hình, xuất khối lượng, đọc bản vẽ
với tốc độ nhanh và chính xác".
Kế thừa yêu cầu của `specs/017-chuyen-rust`: đúng số trước, luôn có đường lui, mọi máy, mọi bộ não, luật an toàn một chỗ.
Trạng thái: đã kiểm kê, đo và làm xong việc 1, việc 2 (bản 1.12.1, chưa đẩy lên GitHub). Kết quả ở mục 4.

## 1. Kiểm kê và số đo (máy anh Phát, 01/01/2027)

| Việc | Đang chạy bằng gì | Đo được | Quyết định |
|---|---|---|---|
| Dựng mô hình, xuất khối lượng bằng HaTangBIM | `hatangbim-cli` viết bằng **Rust**. Kuro nối AI thẳng vào nó, không qua Python (từ specs/018) | Bật 15 ms. Dựng 9.521 cấu kiện 0,23 giây. Mỗi lệnh 1 - 12 ms. Xuất IFC nhà mẫu 0,33 giây | Đã là Rust. Chỗ chậm là số lần AI gọi công cụ (mỗi lần vài giây): **việc 2** |
| CADCraft, BIMCraft, SolidCraft, PdfCraft | Rust, nối thẳng như trên | như trên | Đã là Rust |
| Phép tính thường (`tinh_nhanh`) | **Rust** (`vo/src/tinh.rs`) | 17 ms | Đã là Rust |
| Phép tính cần thư viện, đọc tệp (`tinh_python`) | Python, AI viết script cho từng bài | Bật Python 33 ms; nạp numpy 0,16, ifcopenshell 0,26, openpyxl 0,4, ezdxf 0,5, pandas 0,6 giây | **Giữ**. Rust phải dựng lại mỗi bài và mất thư viện tính sẵn; thời gian chờ là của AI |
| Mở PDF: xuất ảnh trang | **Rust** (specs/020) | 33 trang A2: 1,1 giây | Đã là Rust |
| Mở PDF: trích chữ | Python, mỗi ký tự 2 lần gọi sang pdfium, một luồng | Riêng trích chữ: bộ 83 trang 2,3 giây, bộ 126 trang 2,5 giây. Mở lại cùng tệp ở phiên khác vẫn trích lại từ đầu | **Chuyển: việc 1** |
| Đọc số trên ảnh (OCR) | Python gọi onnxruntime (C++) | Nửa trang A3 dày chữ: 7,1 giây, trong đó 6,5 giây (91%) nằm trong onnxruntime | **Giữ**. Viết lại bằng Rust vẫn gọi đúng thư viện đó, bớt được dưới 9% mà có rủi ro đọc khác chữ |
| Đọc Excel lớn, thống kê token, cầu MCP cho Codex/Antigravity | **Rust** (specs/017) | - | Đã là Rust |
| Ghi bảng khối lượng ra Excel (`luu_khoi_luong`) | Python, openpyxl | Vài chục ms sau lần đầu | Giữ |
| Phân lớp đắp nền đường (`skills/phan-lop-dat-dap`, 3.241 dòng) | Python: ezdxf, shapely, numpy | Đã kiểm trùng từng ô trên 155 trắc ngang thật | **Giữ**. Viết lại là phải kiểm lại từ đầu trên hồ sơ thật; chưa có số đo nào cho thấy nó chậm |
| AutoCAD (COM, PKTTC, TextHub), Revit | Plugin C# chạy trong AutoCAD/Revit; Python chỉ gửi lệnh | Thời gian là của AutoCAD/Revit | Giữ |
| Word, Excel chạy ẩn (`office_an.py`) | Python gọi Office | Thời gian là chờ Office | Giữ |
| IFC qua ifcopenshell (skill trong kho) | Thư viện C++ | - | Giữ. Mô hình IFC cũng mở được bằng BIMCraft/HaTangBIM (Rust) |
| Diễn hoạ bản vẽ (`dien_hoa.py`) | ComfyUI, chạy trên card đồ hoạ | - | Giữ |

Kết luận thẳng: phần dựng mô hình, điều khiển ứng dụng và phép tính thường **đã chạy bằng Rust**. Chỗ Python còn làm chậm thật và đo được
chỉ còn một: trích chữ khi mở PDF. Độ chính xác không phụ thuộc Rust hay Python mà phụ thuộc số liệu lấy từ đâu (mô hình, bản vẽ, OCR)
và có kiểm chéo không; luật số liệu của Kuro giữ nguyên.

## 2. Việc làm

### Việc 1. Trích chữ PDF bằng Rust, nhiều trang cùng lúc, nhớ kết quả
- `kuro-vo.exe ve-pdf` (`vo/src/ve_pdf.rs`) trong lúc xuất ảnh trang thì ghi luôn chữ của trang đó ra `trang_NNN.chu`:
  các đoạn `[tên font, chữ]`, lấy bằng đúng các hàm pdfium mà bản Python đang gọi.
- Đổi font TCVN3 sang Unicode vẫn ở MỘT chỗ là `doi_ky_tu` trong `server/doc_pdf.py` (Rust không chép bảng mã).
- Lần sau mở lại cùng tệp (chưa sửa): đọc lại `trang_NNN.chu`, không trích lại.
- Đường lui: thiếu tệp `.chu` của trang nào thì Python trích trang đó như cũ.
- Nghiệm thu: chữ từng trang giống hệt bản Python trên toàn bộ PDF thật tìm được trên máy; đo trước và sau.

### Việc 2. HaTangBIM: gom lệnh, bớt số lần AI gọi công cụ
- Thêm vào skill `hatangbim-cau-duong`: nhiều lệnh liên tiếp thì gửi MỘT lần bằng công cụ `script`, không gọi `execute` từng lệnh.
  HaTangBIM chạy mỗi lệnh vài mili giây, còn mỗi lần AI gọi công cụ mất vài giây.

## 3. Ngoài phạm vi
Viết lại OCR, `tinh_python`, lõi phân lớp đắp, plugin AutoCAD/Revit, Office. Lý do ở bảng mục 1.

## 4. Kết quả (01/01/2027)

### Việc 1
So bản trước (commit 18f2417) với bản này, cùng máy, chạy xen kẽ, lấy lần nhanh nhất trong 3 lần:

| Bộ PDF | Mở lần đầu: trước | sau | Mở lại cùng tệp: trước | sau |
|---|---|---|---|---|
| 83 trang (hạng mục cầu) | 2,79 giây | 1,95 giây | 2,25 giây | 0,03 giây |
| 126 trang (HVAC) | 4,65 | 4,58 | 2,53 | 0,03 |
| 150 trang (sổ tay ván khuôn) | 2,58 | 2,56 | 1,42 | 0,02 |
| 120 trang (thuyết minh tính toán) | 1,18 | 1,13 | 0,82 | 0,04 |

- Nói thẳng: **mở lần đầu chỉ nhanh hơn ở bộ nhiều chữ** (83 trang: bớt 30%). Ở các bộ còn lại phần lâu nhất là xuất ảnh trang
  (đã là Rust từ specs/020), bản cũ trích chữ song song với nó nên tổng thời gian gần như không đổi.
- **Mở lại cùng tệp** (phiên mới, câu hỏi mới): trước phải trích lại 0,8 - 2,5 giây, nay gần như tức thì.
- **Sửa một lỗi thật tìm ra khi so:** PDF có ký tự ngoài bảng mã cơ bản (ví dụ 👉, một số ký hiệu toán) làm bản cũ báo lỗi khi ghi
  `chu.txt`, cả tệp không mở được. Gặp ở 35 trang của bộ PDF thật. Nay cả đường Rust lẫn đường lui Python đều đọc được.
- Độ đúng: so chữ từng trang của 1.087 PDF thật trên máy (21.040 trang, 20,6 triệu ký tự, 210 trang có font TCVN3, 35 trang có
  ký tự ngoài bảng mã cơ bản): **0 trang khác**, 0 trang Rust không ghi được, 0 tệp không mở được.
- Riêng khâu trích chữ trên cả 21.040 trang đó: Python 217 giây, Rust 118 giây (đã tính cả 1.087 lần bật tiến trình).
- Test: `test_trich_chu_bang_rust`, `test_xuat_anh_bang_rust` (tests/test_core.py), `chu_trang_thanh_json` (Rust).

### Việc 2
Đã thêm một gạch đầu dòng vào `goi/hatangbim/hatangbim-cau-duong/SKILL.md`. Chưa đo bằng lượt AI thật (tốn token của anh Phát);
số "nhanh hơn khoảng 10 lần khi gom 10 lệnh" là suy từ: HaTangBIM chạy mỗi lệnh 1 - 12 ms, mỗi lần AI gọi công cụ mất vài giây.

### Không làm, và vì sao
Như bảng mục 1. Riêng OCR (chỗ chờ lâu nhất khi đọc số trên bản vẽ, khoảng 7 giây cho nửa trang A3): 91% thời gian nằm trong
onnxruntime (C++), Rust không rút được. Muốn nhanh hơn phải dùng card đồ hoạ hoặc mô hình nhỏ hơn, cả hai đều có thể đổi chữ đọc ra,
nên cần anh Phát quyết riêng.
