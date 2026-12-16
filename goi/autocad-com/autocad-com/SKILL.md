---
name: autocad-com
description: "CHỈ dùng khi điều khiển AutoCAD đang mở trên Windows qua Python COM (acadcom): dựng bản vẽ, đọc/thống kê, bóc/soát bảng kê vật tư. Không dùng cho chuẩn PT-CAD/LISP (pkttc-cad), đổi chữ TCVN3/VNI (texthub-cad), hoặc tệp DXF/DWG khi không mở AutoCAD."
---

# AutoCAD qua COM (`acadcom`)

Nguồn: `github.com/andyluu98/autocad-com-claude` (giấy phép MIT, xem tệp `LICENSE`). Thư viện `acadcom/`, các ví dụ `examples/`, `benchmark/`, script `scripts/` và tài liệu chi tiết `references/` nằm ngay trong cùng thư mục với tệp `SKILL.md` này.

## Phạm vi và ranh giới với gói khác

- **Dùng `autocad-com` khi:** dựng bản vẽ nhiều đối tượng (mặt bằng, chi tiết lặp) trong tài liệu mới, đọc/thống kê cả bộ bản vẽ đang mở (`AcDbText`, `AcDbMText`, `AcDbBlockReference`, `AcDbTable`), bóc và soát khối lượng bảng kê vật tư. Một script Python chạy một lần nhanh hơn nhiều so với gọi MCP từng lệnh.
- **Không thay thế các gói sau:**
  - Chuẩn PT-CAD STANDARD, layer/dim/viewport chuẩn Phòng KT-TC, 83 AutoLISP, `PKCAD_*`: dùng skill `pkttc-cad`.
  - Đổi chữ TCVN3/VNI sang Unicode trong bản vẽ DWG đang mở: dùng skill `texthub-cad`.
  - Xem/đổi file DXF/DWG khi không mở AutoCAD: dùng `cadcraft-dxf` hoặc `librecad-cad`.
  - Thao tác lẻ một vài đối tượng hoặc cần chụp ảnh màn hình trong AutoCAD nếu đã bật MCP AutoCAD: có thể kết hợp MCP AutoCAD cùng COM.
- **Điều kiện chạy:** Windows 10/11, AutoCAD bản đầy đủ (không hỗ trợ AutoCAD LT vì không mở ActiveX ngoài), Python có `pywin32`, `openpyxl`, `shapely`.

## Bước 0 - Kiểm tra kết nối COM (chỉ đọc)

Trước khi viết hoặc chạy script thao tác AutoCAD, chạy lệnh kiểm tra (không khởi chạy AutoCAD, không sửa bản vẽ):

```powershell
python -X utf8 "<thu-muc-skill>/scripts/kiem_tra_com.py"
```

Đọc JSON trả về và xử lý theo trạng thái:

- `ok: true` và có `ban_ve_hien_hanh`: sẵn sàng đọc hoặc dựng mới.
- `ok: true` nhưng `ban_ve_dang_mo` rỗng (AutoCAD đang ở màn hình Start): dùng `cad.new_drawing()` nếu vẽ mới, hoặc nhờ người dùng mở đúng bản vẽ nếu cần đọc.
- `autocad_dang_chay: true` nhưng `ket_noi_com: false`: thường do Python và AutoCAD chạy khác quyền (một bên "Run as administrator") hoặc AutoCAD đang mở hộp thoại chờ lệnh. Nhắc người dùng đóng hộp thoại hoặc mở cùng quyền.
- `autocad_da_cai` chỉ có bản `ho_tro_com: false` (AutoCAD LT): báo rõ AutoCAD LT không hỗ trợ COM ngoài.
- `autocad_dang_chay: false`: nhờ người dùng mở AutoCAD bản đầy đủ trước.

## Các bước làm việc

1. **Kết nối và chọn bản vẽ (viết 1 script cho cả việc, tránh chạy rời từng lệnh):**
   ```python
   import sys
   from pathlib import Path

   SKILL_DIR = Path(r"<thu-muc-skill>")
   if str(SKILL_DIR) not in sys.path:
       sys.path.insert(0, str(SKILL_DIR))

   from acadcom import Acad, retry, vec, objs, read, bom

   cad = Acad()
   print(cad.drawings())            # danh sach ban ve dang mo
   doc = cad.find("ten")            # hoac cad.active, hoac cad.new_drawing()
   ```

2. **Đọc trước khi làm (chỉ đọc):**
   - `read.survey(doc)`: thống kê số đối tượng theo loại, lớp, block và mẫu chữ.
   - `read.tables(doc)`: đọc toàn bộ `AcDbTable` (trả về `handle`, tọa độ `x, y`, nội dung từng ô đã bỏ mã MText).
   - `read.title_blocks(doc, ("TEN-BLOCK",))`: đọc khung tên dạng block có thuộc tính (`bbox`, `attrs`).
   - Với bản vẽ lớn (trên 10.000 đối tượng): đọc một lần, lưu kết quả JSON vào **thư mục dự án hiện hành trên máy cục bộ**, rồi xử lý tiếp từ JSON đó để tránh quét COM lặp lại.

3. **Bóc và soát khối lượng bảng kê:**
   - Gọi `bom.check_table(rows)` cho từng bảng; gán bảng vào tờ bản vẽ bằng `read.frame_of(x, y, frames)`; nhân số bộ theo ghi chú dưới bảng (thiếu thông tin thì đánh dấu "Cần xác nhận lại", không tự đoán).
   - Mọi số liệu báo cáo phải ghi rõ nguồn: `handle` bảng, số dòng, tờ bản vẽ (mã trong khung tên). Số tự tính ghi rõ công thức hoặc kiểm tra qua `tinh_python`.
   - Nếu chữ đọc ra từ bản vẽ là font TCVN3 cũ bị lỗi mã (`VËn tèc`, `Tæng`...), cần chuyển mã sang Unicode khi tổng hợp hoặc dùng `texthub-cad` đổi chữ trước theo yêu cầu người dùng.
   - Xuất Excel vào thư mục dự án hiện hành trên máy cục bộ (tham khảo mẫu `examples/04_boc-khoi-luong-bang-ke.py`).

4. **Dựng bản vẽ mới:**
   - Luôn mở tài liệu mới bằng `cad.new_drawing()`, thiết lập chữ Unicode TrueType bằng `cad.text_font("Arial")` (không dùng font SHX cho chữ tiếng Việt; không chèn nhãn kiểm tra hoặc ghi chú nội bộ lên bản vẽ in ấn).
   - Tạo lớp bằng `cad.layer(...)` rồi gọi `cad.line`, `cad.pline`, `cad.rect`, `cad.arc`, `cad.circle`, `cad.text`, `cad.dim`, `cad.solid_hatch`. Dùng `cad.ox`, `cad.oy` để dịch gốc khi vẽ nhiều mặt bằng cạnh nhau.
   - Tường có lỗ cửa: hợp nhất các hình chữ nhật bằng `shapely` rồi trừ lỗ cửa trước khi tạo `solid_hatch` (tham khảo `examples/02_dung-mat-bang-nha.py`).

5. **Kiểm tra sau khi chạy:**
   - In `cad.count`, thời gian chạy, đối chiếu lại bằng `retry(lambda: doc.ModelSpace.Count)` hoặc đọc lại giá trị bảng vừa ghi để xác nhận không rớt đối tượng.

## Lưu ý kỹ thuật

- Mọi lời gọi COM đặt trong `retry(lambda: ...)` để tự thử lại khi AutoCAD đang bận (tối đa ~10 giây); nhắc người dùng để AutoCAD ở trạng thái chờ lệnh (không mở hộp thoại).
- Tọa độ, vectơ truyền qua `vec(x, y, 0)`; mảng đối tượng cho hatch truyền qua `objs([...])`.
- Góc trong `arc` và thuộc tính `Rotation` tính bằng radian.
- Căn giữa chữ: đặt `Alignment = 10` rồi gán `TextAlignmentPoint`.
- Kích thước theo tỷ lệ 1/100: đặt `DIMSCALE = 100`, `DIMBLK = "ARCHTICK"`.
- `AcDbTable`: `GetText(hang, cot)` để đọc, `SetText(hang, cot, gia_tri)` để ghi; nội dung MText làm sạch bằng `read.clean_mtext`.
- Khung tên thường là block có thuộc tính: `GetAttributes()` trả về cặp `TagString` và `TextString`.
- Tra cứu thêm khi gặp sự cố hoặc muốn xem số đo so sánh COM và MCP: đọc các tệp trong `references/` (`01_so-sanh-com-mcp.md`, `02_cai-dat.md`, `03_ra-lenh-cho-claude.md`, `04_loi-thuong-gap.md`).

## Luật an toàn bắt buộc

- **Chỉ đọc là mặc định.** Với bản vẽ có sẵn, chỉ đọc. Chỉ sửa khi người dùng yêu cầu rõ, và phải lưu bản sao (`doc.SaveAs` sang tệp mới có hậu tố ngày giờ trong thư mục dự án cục bộ) hoặc nhắc người dùng tự lưu trước khi chạy.
- **Vẽ mới luôn trong tài liệu mới.** Dùng `cad.new_drawing()`, tuyệt đối không vẽ chồng lên bản vẽ người dùng đang làm.
- **Không tự lưu, không ghi đè tệp DWG** khi chưa được yêu cầu.
- **Vị trí lưu kết quả:** mọi tệp `.json`, `.xlsx`, script kết quả phải lưu vào thư mục dự án hiện hành trên máy cục bộ; KHÔNG ghi vào thư mục skill này và KHÔNG tự ghi/xóa trên kho mạng công ty (trừ thư mục ngoại lệ được phép).
- **Không đưa bản vẽ hay số liệu dự án/khách hàng** vào mã nguồn hoặc kho công khai.
