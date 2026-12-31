# Đặc tả 020: Đọc bản vẽ PDF nhanh hơn

Ngày: 31/12/2026. Người yêu cầu: anh Phát ("Xem có thể dùng rust để đọc bản vẽ PDF ok ko", rồi "Làm cả hai").

## Làm gì
1. Mở PDF: xuất ảnh các trang bằng Rust, nhiều trang cùng lúc. Lệnh `kuro-vo.exe ve-pdf`, mã ở `vo/src/ve_pdf.rs`.
2. Đọc số trên ảnh (OCR): vẫn bằng Python, sửa bước cắt ô chữ (`_cat_o_chu_nhanh` trong `server/doc_pdf.py`).

## Quy tắc
- Ảnh và chữ phải giống hệt bản cũ. Đây là việc làm nhanh hơn, không làm đọc đúng hơn.
- Rust dùng chính `pdfium.dll` có sẵn trong Kuro (đi kèm pypdfium2). Không máy nào phải cài thêm.
- Rust bị chặn hoặc bỏ sót trang nào thì Python vẽ trang đó. Trang trên 40 triệu điểm ảnh luôn để Python vẽ lần lượt, đỡ tốn RAM.
- pdfium không chạy đa luồng được nên chia trang cho tối đa 8 tiến trình (nửa số luồng của máy).
- Máy bật plugin PdfCraft: giữ nguyên đường PdfCraft, không đổi.

## Vì sao không chuyển OCR sang Rust
Phần nặng của OCR là thư viện onnxruntime, vốn đã là C++. Chỗ phí là RapidOCR nắn từng ô chữ từ cả trang ảnh
(746 ô mất 9,3 trên 22,7 giây). Cắt sẵn vùng quanh ô rồi mới nắn thì hết phí, chữ đọc ra y hệt.

## Kết quả đo (máy 20 luồng, 31/12/2026)

| Việc | Cũ | Mới |
|---|---|---|
| Mở 33 trang A2 | 7,6 giây | 1,1 giây |
| Mở 31 trang A3 | 4,3 giây | 0,7 giây |
| Mở 12 trang A2 | 3,8 giây | 0,65 giây |
| Mở 6 trang A3 | 1,2 giây | 0,5 giây |
| OCR 9 vùng, cộng lại | 97,3 giây | 70,3 giây |

- 283 tệp PDF thật (1.541 trang, tệp lớn nhất 302 MB): ảnh giống hệt từng điểm ở mọi trang.
- OCR 9 vùng: chữ, vị trí và dấu ? giống hệt.
- Ảnh PNG lưu tạm to hơn khoảng 1,5 lần, vì nén nhanh.

## Kiểm thử
`test_xuat_anh_bang_rust`, `test_ocr_that_va_phong_to` (tests/test_core.py), `png_bo_byte_thua_cuoi_dong` (Rust).
