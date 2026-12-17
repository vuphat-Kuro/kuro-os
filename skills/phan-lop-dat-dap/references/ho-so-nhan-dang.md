# Hồ sơ nhận dạng bản vẽ (`cau_hinh/ho_so_nhan_dang/*.json`)

Hồ sơ nói cho lõi biết bản vẽ của một phần mềm thiết kế, một TVTK vẽ thế nào: layer nào là gì, tỉ lệ, cách tìm tim, cao độ gốc, cửa sổ gom đối tượng quanh mỗi trắc ngang. **Thêm bộ bản vẽ mới = thêm hồ sơ, không sửa lõi.**

## Khi `khao-sat` báo không nhận được
1. Đọc danh sách layer, loại đối tượng, số lượng trong `khao_sat_*.json` (mục `layer`).
2. So với hai kiểu có sẵn:
   - Vùng vật liệu là vòng kín riêng trên layer riêng thì dùng `vung_ve_san`.
   - Vật liệu chỉ có dạng ô kết cấu vẽ bằng đường nét, tim là CIRCLE, cao độ theo MSS thì dùng `ket_cau_nen`.
   - Không giống kiểu nào: **dừng, báo người dùng**. Cần thêm kiểu đọc mới trong lõi, việc này do người bảo trì skill làm.
3. Chép hồ sơ gần nhất thành tệp mới (mã mới), sửa tên layer, mẫu chữ, tỉ lệ. Lưu tệp trong thư mục dự án và trỏ `ho_so_nhan_dang` tới đường dẫn đó. Chỉ đưa vào thư mục skill khi người bảo trì đồng ý.
4. Chạy lại `khao-sat --ho-so <đường dẫn>` tới khi khớp. Kiểm `so_tn` đúng với số trắc ngang người dùng biết. Với `ket_cau_nen`, kiểm thêm `cd_tim_lech_nhan_qua_3cm` rỗng và `so_tn_co_vat_lieu` hợp lý.
5. Chạy `--mau` trên 1 cọc. Mở PDF hoặc DWG mẫu xem vùng vật liệu có đúng không trước khi giao.

## Khóa của kiểu `vung_ve_san`
| Khóa | Ý nghĩa |
|---|---|
| `dau_hieu_layer` | Các layer bắt buộc có (dùng để nhận hồ sơ) |
| `layer.nhan_tn`, `dien_tich`, `bang_tn`, `gia_tri_bang` | Layer chữ tên cọc + lý trình; nhãn diện tích; tiêu đề và đường trục tim của bảng cao độ; giá trị trong bảng |
| `duong.khuon`, `mat`, `tu_nhien` | Đường khuôn đường, mặt đường, đường tự nhiên |
| `vat_lieu.<MA>` | `layer` vùng vật liệu, `dien_tich_min` (bỏ mảnh vụn), `nhan` (tên nhãn diện tích thiết kế để đối chiếu) |
| `mau_chu` | Biểu thức chính quy: tên cọc (phần khớp sẽ bị bỏ khỏi tên), lý trình (2 nhóm: km, m), nhãn cao độ đầu đề |
| `cua_so` | Đối tượng thuộc nhãn cọc nằm ngay phía trên nó: `rong_x` (nửa bề rộng), `tren`, `duoi` (m), `o_luoi`, `so_o_tren`, `du_duoi`, `gop_hang`; vị trí lý trình, cao độ đầu đề so với nhãn cọc |
| `tim` | Đường trục tim gần `x nhãn + lech_x_tu_nhan` trong `pham_vi_tim`; chữ bảng lệch `lech_chu_bang` sang phải; tên hàng cao độ tự nhiên và thiết kế |
| `nhom_hang_y` | Bước hàng (m) để gom TN thành nhánh |

## Khóa của kiểu `ket_cau_nen`
| Khóa | Ý nghĩa |
|---|---|
| `don_vi_ve_tren_m`, `mss` | Số đơn vị bản vẽ trên 1 m; cao độ của đường mức so sánh trong bảng |
| `layer.*` | `ly_trinh`, `chu_tn` (chữ "Cọc ..."), `tim` (CIRCLE), `bang` (đường ngang của bảng, lấy đường cao nhất dưới tim làm MSS), `cao_do_tim` (MTEXT), `khoi_luong` (nhãn khối lượng), `tu_nhien`, `ket_cau` (danh sách layer ô kết cấu), `mat` (mặt đường, lề, taluy), `vung_le`, `vung_ho`, `vung_coc_van`, `khac` (đọc kèm để vẽ PDF) |
| `cua_so` | `mss_dx`, `mss_dy` [min, max] (đơn vị bản vẽ) tìm đường MSS dưới tim; `cd_tim_dx/dy`; `so_huu_dx`, `so_huu_dy` (gom đối tượng về nhãn lý trình) |
| `thu_tu_sau_cung_ly_trinh` | Cọc trùng lý trình chứa các chuỗi này đứng sau |
| `phan_loai_o_ket_cau` | `{MA: [min, max]}` bề dày trung bình ô (m). Dự án có bề dày kết cấu khác thì sửa ở đây. Phải hỏi người dùng hoặc đọc BVTC, không đoán |
| `vat_lieu_ghep` | Mã vùng = lề + hố đắp (hoặc dải cọc ván kéo lên tới mặt) dưới mặt thiết kế |
| `ve_pdf` | Layer dùng vẽ nền trong PDF: `bien` (tính khung), `gioi_han_x`, `ket_cau`, `mat`, `chi_tiet` |
