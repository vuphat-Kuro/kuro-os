# CHỈ MỤC VÀ NGUYÊN TẮC THIẾT KẾ BẢNG YÊU CẦU TRƯỜNG NGUYÊN TỬ GỐC

- **Phiên bản bộ trường chuẩn:** `v0.4` (29/12/2026)
- **Vị trí trên ổ chung:** `01_YEU_CAU_TRUONG_CHUAN\00_CHI_MUC_VA_NGUYEN_TAC_TRUONG.md`
- **Nguyên tắc vận hành:** `01_BANG_CHUAN_HIEN_HANH\` là chuẩn thống nhất cho mọi máy tính trong phòng (chỉ đọc khi bóc). Cần bổ sung trường hoặc thêm hạng mục mới thì tạo tệp riêng kèm mã máy tại `02_DE_XUAT_TU_CAC_MAY\CHO_TONG_HOP\` theo mục 5 bên dưới.

---

## 1. Danh mục các bảng chuẩn và bảng mã tiền tố hạng mục

### 1.1. Các tệp chuẩn đã khởi tạo (tại `01_BANG_CHUAN_HIEN_HANH\`)
| Tệp | Mã tiền tố | Hạng mục áp dụng | Tính chất |
|---|---|---|---|
| `01_CHUNG_DINH_DANH_VA_TRUC_VI_TRI.md` | `CH` | Định danh phần tử, trục vị trí, phạm vi, truy vết nguồn gốc, dữ liệu duyệt hồ sơ, sổ nhập kho | **Bắt buộc kế thừa cho MỌI hạng mục** |
| `02_COC_KHOAN_NHOI.md` | `CK` | Cọc khoan nhồi, ống siêu âm, lồng thép cọc | Hạng mục cầu / nền móng |
| `03_TRU_MO_BE_THAN_XAMU.md` | `TM` | Mố, trụ cầu (bệ, thân, xà mũ, đá kê gối, tường đỉnh/cánh) | Hạng mục cầu |
| `04_KET_CAU_NHIP.md` | `NH` | Dầm (Super-T, I, bản, hộp), dầm ngang, bản mặt cầu | Hạng mục cầu |
| `05_KHE_GOI_LAN_CAN.md` | `KG` | Khe co giãn, gối cầu, lan can, gờ chắn bánh | Hoàn thiện cầu |
| `06_THOAT_NUOC_MAT_CAU.md` | `TN` | Ống thu/thoát nước mặt cầu, phễu thu, phụ kiện treo/nối | Hoàn thiện cầu |
| `07_TUYEN_VA_XU_LY_DAT_YEU.md` | `TU` | Trắc dọc - trắc ngang nền mặt đường, cọc XMĐ/bấc thấm/vải ĐKT | Hạng mục đường & nền |
| `13_ATGT_VA_BAO_HIEU.md` | `AT` | Hộ lan tôn sóng/BTCT, dải phân cách, biển báo, giá long môn, vạch sơn, hàng rào, đinh/tiêu phản quang | An toàn giao thông & báo hiệu |

### 1.2. Mã tiền tố cấp sẵn cho các hạng mục sẽ phát triển tiếp theo
Khi một máy gặp hạng mục chưa có tệp trong mục 1.1, bắt buộc dùng đúng số thứ tự và mã tiền tố dưới đây để hai máy khác nhau không tự đặt mã lệch nhau:

| Số tệp dự kiến | Mã tiền tố | Hạng mục |
|---|---|---|
| `08_CONG_NGANG_CONG_HOP.md` | `CO` | Cống tròn, cống hộp ngang đường, sân cống, tường đầu/tường cánh, hố thu |
| `09_BAN_QUA_DO_VA_DAU_CAU.md` | `BQ` | Bản quá độ, gối đỡ bản quá độ, gia cố tứ nón, đường đầu cầu |
| `10_TUONG_CHAN_VA_GIA_CO_MAI.md` | `TC` | Tường chắn BTCT/rọ đá, kè bảo vệ, khung dầm/ốp mái taluy |
| `11_HAM_CHUI_DAN_SINH.md` | `HM` | Hầm chui dân sinh, hầm giao thông, đốt hầm, đường dẫn hầm |
| `12_THOAT_NUOC_DOC_TUYEN.md` | `TD` | Rãnh dọc, cống dọc thoát nước mưa/thải, hố ga thăm/thu trên tuyến |
| `14_CHIEU_SANG_VA_HAO_KY_THUAT.md` | `CS` | Cột/đèn chiếu sáng, móng cột, hào kỹ thuật, ống luồn cáp, tủ điện |
| `15_DI_DOI_HA_TANG_HIEN_HUU.md` | `DT` | Bảo vệ/di dời điện, cấp nước, viễn thông, phá dỡ kết cấu hiện trạng |

*(Nếu gặp hạng mục hoàn toàn ngoài danh sách 01..15, máy đề xuất chọn số từ `16_` trở đi kèm mã 2 chữ cái viết hoa không trùng bảng trên.)*

---

## 2. Khuôn bảng 8 cột thống nhất liên dự án

Mọi tệp trong `01_BANG_CHUAN_HIEN_HANH\` và mọi tệp đề xuất `DXT_*.md` bắt buộc dùng đúng 8 cột sau (không gắn cột tên riêng của một dự án như `XL01` vào bảng chuẩn dùng chung):

| Cột | Quy định |
|---|---|
| `Mã` | `<MÃ_NHÓM>-<2 chữ số>` (ví dụ `CO-01`, `TN-07`), cấp tăng dần, không đổi và không tái sử dụng mã đã hủy |
| `Tên cột chuẩn` | Tên cột SQLite chuẩn dạng `snake_case` tiếng Việt không dấu, gắn hậu tố đơn vị (xem mục 3) |
| `Mô tả trường` | Giải thích ngắn, rõ nghĩa kỹ thuật; mỗi dòng chỉ biểu diễn **1 đại lượng nguyên tử đơn trị** |
| `Kiểu` | `TEXT`, `INTEGER`, `REAL` (số thực), hoặc `JSON` (chỉ dùng cho mảng tọa độ/chi tiết phụ khi đã tách đủ trường chính) |
| `Đơn vị` | `mm`, `m`, `m2`, `m3`, `kg`, `tan`, `cai`, `bo`, `phan_tram`, hoặc `-` (với mã/chữ/số đếm không thứ nguyên) |
| `B/K` | `B` = Bắt buộc nếu bản vẽ hạng mục có thông tin đó; `K` = Khuyến khích / có điều kiện theo loại kết cấu |
| `Việc dùng` | `BC` (sản lượng), `DC` (đối chiếu KL), `TQT` (thanh quyết toán), `KH` (kế hoạch), `TD` (tiến độ), `VT` (vật tư/hao hụt), `CL` (nghiệm thu), `BP` (BPTC), hoặc `TẤT CẢ` |
| `Nguồn bản vẽ & Quy tắc bóc` | Nêu rõ tờ bản vẽ thường chứa thông tin và quy tắc đọc/tính kiểm |

---

## 3. Quy ước đặt `Tên cột chuẩn` để các máy không lệch tên cột SQL

1. **Chữ thường không dấu, nối bằng gạch dưới (`snake_case`):** không viết hoa, không dấu cách, không ký tự đặc biệt.
2. **Hậu tố đơn vị bắt buộc ở cuối tên cột có thứ nguyên:**
   - Kích thước mặt cắt, đường kính cốt thép/ống, chiều dày bản/thành: `*_mm` (ví dụ: `khau_do_rong_mm`, `duong_kinh_ngoai_mm`, `chieu_day_thanh_mm`).
   - Chiều dài cấu kiện/nhịp/cọc/đoạn ống, cao độ, lý trình, tọa độ X/Y: `*_m` (ví dụ: `chieu_dai_m`, `cao_do_day_mong_m`, `ly_trinh_tim_m`, `toa_do_x_m`).
   - Diện tích: `*_m2` (ví dụ: `dien_tich_van_khuon_m2`).
   - Thể tích: `*_m3` (ví dụ: `the_tich_be_tong_m3`).
   - Khối lượng thép/gang/kim loại: `*_kg` (ví dụ: `khoi_luong_thep_kg`, `khoi_luong_don_vi_kg`).
   - Độ dốc: `*_phan_tram` (ví dụ: `do_doc_doc_phan_tram`).
3. **Cấm gộp chuỗi đa trị:** Không tạo 1 cột kiểu `kich_thuoc = "2000x2000x200"` hay `kl_chi_tiet = "Ống D200: 15m, Phễu: 2 bộ"`. Phải tách thành các cột số riêng hoặc tách dòng theo chi tiết cấu thành để SQL cộng và kiểm toán trực tiếp được.
4. **Không định nghĩa lại trường của `01_CHUNG`:** Các cột `ma_du_an`, `ma_phan_tu`, `loai_phan_tu`, `cau_tuyen`, `pham_vi_goi_thau`, `ly_trinh_tim_m`, `ma_dot_nguon`, `ten_tep_pdf`, `ky_hieu_to`, `trang_pdf`, `cach_doc`, `trang_thai_chat_luong` dùng nguyên tên của `01_CHUNG` trên mọi bảng hạng mục.

---

## 4. Tiêu chuẩn 3 điều kiện để một trường được đưa vào Bảng nguyên tử gốc

Một trường chỉ được đưa vào bảng chuẩn (hoặc đề xuất bổ sung) khi thỏa mãn đồng thời cả 3 điều kiện (`DH-60`):
1. **Có nguồn thiết kế/hợp đồng:** Thể hiện trên bản vẽ (TKKT, BVTC), chỉ dẫn kỹ thuật hoặc phụ lục hợp đồng. (Không lấy thông số tự giả định; không dùng quy tắc "BVTC ưu tiên hơn TKKT" khi bóc theo `DH-63`).
2. **Bất biến theo tiến độ thực hiện:** Chỉ thay đổi khi có bản vẽ điều chỉnh/phát sinh/đợt phát hành mới. Các thông tin thay đổi theo thi công (mũi thi công, số đợt đổ thân trụ theo BPTC, ngày đổ bê tông, mã công tác MS Project, sản lượng kỳ này) **tuyệt đối không đưa vào bảng gốc** mà để ở Tầng Vận hành.
3. **Dùng nhiều lần hoặc cần cho phép thử hình học:** Phục vụ từ 2 đầu việc trở lên, **hoặc** là kích thước hình học bắt buộc để máy tính kiểm lại được diện tích/thể tích/khối lượng trên bảng tổng hợp bản vẽ mà người sau không phải mở lại PDF bản vẽ.

---

## 5. Quy trình đề xuất bổ sung từ các máy và tổng hợp định kỳ

1. **Khi bóc trên máy nhân viên:**
   - Đọc `01_BANG_CHUAN_HIEN_HANH\` -> quét tiếp `02_DE_XUAT_TU_CAC_MAY\CHO_TONG_HOP\`.
   - Nếu thiếu trường (hoặc chưa có tệp hạng mục): lập tệp riêng theo mẫu `00_QUY_TAC_LAM_VIEC\MAU_DE_XUAT_TRUONG_THEO_MAY.md`, đặt tên:
     `DXT_<YYYYMMDD_HHMM>__<MaMay>__<NguoiDung>__<MaTienTo_TenNgan>.md`
     rồi lưu vào `02_DE_XUAT_TU_CAC_MAY\CHO_TONG_HOP\`.
   - Tuyệt đối không sửa trực tiếp các tệp trong `01_BANG_CHUAN_HIEN_HANH\` và `99_SO_BO_SUNG_CHUAN.md` để tránh xung đột khi nhiều máy cùng làm việc.
2. **Khi Người quản lý tổng hợp định kỳ:**
   - Duyệt toàn bộ tệp `DXT_*.md` trong `CHO_TONG_HOP\`.
   - Đối chiếu 3 điều kiện mục 4 và quy ước tên cột mục 3; thống nhất tên cột nếu hai máy đề xuất trường tương đương.
   - Ghi bổ sung vào tệp tương ứng trong `01_BANG_CHUAN_HIEN_HANH\`, tăng số phiên bản bộ trường ở đầu tệp này, ghi nhật ký vào `99_SO_BO_SUNG_CHUAN.md`, và chuyển các tệp `DXT_*.md` đã xử lý sang `02_DE_XUAT_TU_CAC_MAY\DA_TONG_HOP\` (ghi chú kết quả duyệt ở đầu tệp).
   - Trường hợp tên cột sau khi chuẩn hóa có điều chỉnh so với cột tạm trong lô bóc ở `02_VUNG_TAM_CHO_DUYET\`, đổi tên cột đồng bộ khi nhập lô vào `03_DU_LIEU_CHINH_THUC\`.
