# Yêu cầu trường nguyên tử - Nhóm 01: CHUNG (Định danh, Trục vị trí, Phạm vi, Truy vết nguồn)

> **Phiên bản:** `v0.3` (29/12/2026) - Thêm dữ liệu duyệt, nơi lưu bản vẽ gốc (`CH-15`) và sổ nhập kho (`CH-16`). Bản `v0.2` (02/12/2026) chuẩn hóa 8 cột liên dự án.
> **Tính chất:** **Bắt buộc kế thừa cho MỌI hạng mục công trình** (cầu, đường, cống, tường chắn, hầm, ATGT, hạ tầng kỹ thuật...). Các bảng hạng mục không tự đặt tên cột khác cho các trường chung dưới đây.

| Mã | Tên cột chuẩn | Mô tả trường | Kiểu | Đơn vị | B/K | Việc dùng | Nguồn bản vẽ & Quy tắc bóc |
|---|---|---|---|---|---|---|---|
| `CH-01` | `ma_phan_tu` | Khóa định danh duy nhất, ổn định của phần tử trong dự án (không đổi khi đổi mũi hay công tác) | `TEXT` | `-` | `B` | `TẤT CẢ` | Đặt theo quy tắc mã dự án (vd: `T12P`, `T12P-C1`, `T12P-T13P`) |
| `CH-02` | `loai_phan_tu` | Phân loại phần tử chuẩn (`MO`, `TRU`, `COC_DON`, `NHIP`, `DOAN_TUYEN`, `CONG`, `TUONG_CHAN`...) | `TEXT` | `-` | `B` | `TẤT CẢ` | Theo danh mục loại kết cấu trên bản vẽ bố trí chung |
| `CH-03` | `cau_tuyen` | Nhánh / đơn nguyên / phía công trình (`CAU_PHAI`, `CAU_TRAI`, `TUYEN_CHINH`, `NHANH_A`...) | `TEXT` | `-` | `B` | `TẤT CẢ` | Mặt bằng tổng thể, bố trí chung |
| `CH-04a` | `ma_du_an` | Mã dự án thống nhất với thư mục dự án trên kho chung | `TEXT` | `-` | `B` | `TẤT CẢ` | Hợp đồng / Thẻ dự án |
| `CH-04b` | `ma_goi_thau` | Mã gói thầu xây lắp theo hợp đồng A-B | `TEXT` | `-` | `B` | `TẤT CẢ` | Hợp đồng A-B |
| `CH-04c` | `pham_vi_goi_thau` | Phân định phạm vi thi công của Phương Thành (`TRONG_PHAM_VI_PT`, `NGOAI_PHAM_VI_LIEN_DANH`, `NGOAI_HIEN_HUU`) | `TEXT` | `-` | `B` | `TẤT CẢ` | Hợp đồng / Phân chia liên danh (phần ngoài phạm vi PT không nạp KL gốc) |
| `CH-05` | `ma_dong_boq` | Mã hiệu dòng mời thầu / BOQ hợp đồng tương ứng (dùng để đối chiếu, không lấy KL từ BOQ làm gốc) | `TEXT` | `-` | `K` | `TQT, DC, BC` | Phụ lục BOQ hợp đồng |
| `CH-06` | `thu_tu_truc` | Số thứ tự sắp xếp dọc tuyến tăng dần theo chiều lý trình | `INTEGER` | `-` | `B` | `TD, KH, BC` | Bố trí chung, trắc dọc |
| `CH-07` | `ly_trinh_tim_m` | Lý trình tại tim phần tử (quy đổi ra mét thực, vd Km4+222,94 -> `4222.94`) | `REAL` | `m` | `B` | `TD, KH, BP, TQT` | Trắc dọc, mặt bằng bố trí chung |
| `CH-08a` | `toa_do_x_m` | Tọa độ X (hệ VN-2000 dự án) tại tim phần tử | `REAL` | `m` | `K` | `BP, CL` | Bảng tọa độ điểm khống chế / bình đồ |
| `CH-08b` | `toa_do_y_m` | Tọa độ Y (hệ VN-2000 dự án) tại tim phần tử | `REAL` | `m` | `K` | `BP, CL` | Bảng tọa độ điểm khống chế / bình đồ |
| `CH-09a` | `ma_dot_nguon` | Mã đợt phát hành bản vẽ nguồn (khớp bảng `ver_dot_phat_hanh` và SHA-256 tệp) | `TEXT` | `-` | `B` | `TẤT CẢ` | Đăng ký ở Bước 1 (không tin riêng nhãn lần xuất bản trên khung tên) |
| `CH-09b` | `ten_tep_pdf` | Đường dẫn tương đối / tên tệp bản vẽ nguồn chứa số liệu | `TEXT` | `-` | `B` | `TẤT CẢ` | Tệp bản vẽ gốc |
| `CH-09c` | `ky_hieu_to` | Ký hiệu tờ bản vẽ hoặc tên bản vẽ trên khung tên | `TEXT` | `-` | `B` | `TẤT CẢ` | Khung tên tờ bản vẽ |
| `CH-09d` | `trang_pdf` | Số trang trong tệp PDF (đếm từ 1) nơi đọc giá trị | `INTEGER` | `-` | `B` | `TẤT CẢ` | Tệp PDF nguồn |
| `CH-09e` | `vung_toa_do_nguon` | Tọa độ vùng đọc `bbox` trên trang PDF / handle CAD / ô bảng gốc (nếu có) | `JSON` | `-` | `K` | `CL, DC` | Script OCR có tọa độ hoặc đọc CAD |
| `CH-10a` | `cach_doc` | Phương pháp trích xuất (`TEXT_NHUNG`, `OCR_200`, `OCR_400`, `DOC_TAY_ANH`, `CAD_TRUC_TIEP`, `BILL_CHO_BAN_VE`) | `TEXT` | `-` | `B` | `CL, DC` | Ghi trung thực theo cách đọc thực tế |
| `CH-10b` | `trang_thai_chat_luong` | Trạng thái kiểm chứng bản ghi (`DA_DOI_CHIEU_BAN_VE`, `OCR_DA_KIEM_TONG`, `CHUA_SOAT_MAT`, `MAU_THUAN_CHO_HOI`) | `TEXT` | `-` | `B` | `TẤT CẢ` | Gắn sau Bước 2-6 |
| `CH-11` | `giai_doan_thiet_ke` | Giai đoạn hồ sơ của nguồn (`TKKT`, `BVTC`, `BVTC_DIEU_CHINH`, `PHAT_SINH_VO`) | `TEXT` | `-` | `B` | `DC, TQT` | Khung tên & hồ sơ trình duyệt (mỗi đợt là nguồn riêng theo `DH-63`) |
| `CH-12` | `ma_tuong_ung_hien_trang` | Mã phần tử công trình hiện hữu liền kề tương ứng (với dự án mở rộng/cải tạo) | `TEXT` | `-` | `K` | `TD, BP, DC` | Bản vẽ bố trí chung phần mở rộng (tách riêng, không nhét chung vào tên) |
| `CH-13` | `ghi_chu_nguon` | Lưu ý đặc biệt về phạm vi tờ bản vẽ hoặc hiệu chỉnh lỗi in ấn trên bản vẽ gốc | `TEXT` | `-` | `K` | `TẤT CẢ` | Đối chiếu bản vẽ |

---

## Dữ liệu duyệt và nơi lưu bản vẽ gốc (thêm ở `v0.3`, 29/12/2026)

Ghi **một lần cho mỗi đợt** trong bảng `ver_dot_phat_hanh` (khóa `ma_dot_nguon`, ở một số DB cũ là `ma_dot`), không lặp ở từng dòng số liệu. Hồ sơ chưa có thông tin nào thì **để trống ô đó**, không suy đoán; để trống không chặn việc bóc và nhập kho. Căn cứ (trang bìa, trang PDF, số văn bản) ghi ở `ghi_chu_nguon`.

| Mã | Tên cột chuẩn | Mô tả trường | Kiểu | Đơn vị | B/K | Việc dùng | Nguồn bản vẽ & Quy tắc bóc |
|---|---|---|---|---|---|---|---|
| `CH-15a` | `so_quyet_dinh` | Số quyết định phê duyệt hồ sơ thiết kế | `TEXT` | `-` | `B` | `CL, TQT, DC` | Trang bìa, dấu phê duyệt hoặc quyết định kèm theo |
| `CH-15b` | `ngay_phe_duyet` | Ngày của quyết định phê duyệt (`YYYY-MM-DD`) | `TEXT` | `-` | `B` | `CL, TQT, DC` | Như trên |
| `CH-15c` | `co_quan_phe_duyet` | Cơ quan phê duyệt | `TEXT` | `-` | `B` | `CL, TQT` | Như trên |
| `CH-15d` | `nguoi_ky_phe_duyet` | Họ tên người ký quyết định phê duyệt; không lấy tên người ký của tư vấn thiết kế hoặc tư vấn thẩm tra | `TEXT` | `-` | `B` | `CL, TQT` | Quyết định phê duyệt |
| `CH-15e` | `van_ban_tham_tra` | Đơn vị, số và ngày văn bản thẩm tra | `TEXT` | `-` | `B` | `CL, DC` | Dấu thẩm tra, báo cáo thẩm tra |
| `CH-15f` | `van_ban_tham_dinh` | Cơ quan, số và ngày văn bản thẩm định | `TEXT` | `-` | `B` | `CL, DC` | Trang bìa, thông báo kết quả thẩm định |
| `CH-15g` | `trang_thai_ho_so` | Trạng thái hồ sơ theo PDMS (`WIP`, `IN_REVIEW`, `APPROVED`, `REJECTED`, `SUPERSEDED`, `AS_BUILT`) | `TEXT` | `-` | `B` | `TẤT CẢ` | Chỉ ghi `APPROVED` khi có căn cứ phê duyệt; chưa rõ thì để trống |
| `CH-15h` | `ma_dot_thay_the` | Mã đợt đã thay thế đợt này | `TEXT` | `-` | `K` | `TẤT CẢ` | Chỉ ghi khi có căn cứ thay thế, không tự suy bản sau thay bản trước |
| `CH-15i` | `duong_dan_kho` | Đường dẫn bản vẽ gốc trong kho chung, tính từ gốc `NGHIA` (bắt đầu bằng `04_KHO_DU_AN`) | `TEXT` | `-` | `B` | `TẤT CẢ` | Ghi sau khi chép vào kho và kiểm SHA-256 trùng cột `sha256` |

## Sổ nhập kho chính thức `ver_nhap_kho` (thêm ở `v0.3`, 29/12/2026)

Mỗi lần nhập một lô vào `03_DU_LIEU_CHINH_THUC\` ghi một dòng, do script nhập kho ghi cùng giao dịch.

| Mã | Tên cột chuẩn | Mô tả trường | Kiểu | Đơn vị | B/K | Việc dùng | Nguồn bản vẽ & Quy tắc bóc |
|---|---|---|---|---|---|---|---|
| `CH-16a` | `ma_lo` | Mã lô được nhập (khóa chính) | `TEXT` | `-` | `B` | `TẤT CẢ` | Phiếu nộp lô |
| `CH-16b` | `thoi_diem` | Ngày giờ nhập kho | `TEXT` | `-` | `B` | `TẤT CẢ` | Giờ máy lúc nhập |
| `CH-16c` | `nguoi_xac_nhan` | Người quản lý xác nhận cho nhập | `TEXT` | `-` | `B` | `TẤT CẢ` | Phiếu xác nhận nhập kho |
| `CH-16d` | `cau_xac_nhan` | Nguyên văn câu xác nhận theo Điều 9 quy tắc chung | `TEXT` | `-` | `B` | `TẤT CẢ` | Phiếu xác nhận nhập kho |
| `CH-16e` | `ma_may` | Mã máy thực hiện nhập | `TEXT` | `-` | `B` | `TẤT CẢ` | `COMPUTERNAME` |
| `CH-16f` | `bang_them` | Danh sách bảng tác động | `TEXT` | `-` | `B` | `TẤT CẢ` | Script nhập |
| `CH-16g` | `so_dong_them` | Tổng số dòng tác động | `INTEGER` | `-` | `B` | `TẤT CẢ` | Script nhập |
| `CH-16h` | `sha_db_truoc` | SHA-256 của DB chính thức trước khi nhập | `TEXT` | `-` | `B` | `TẤT CẢ` | Script nhập |
| `CH-16i` | `sha_lo` | SHA-256 của `du_lieu_lo.db` | `TEXT` | `-` | `B` | `TẤT CẢ` | Phiếu nộp lô |
| `CH-16k` | `ban_sao_luu` | Đường dẫn bản sao lưu DB trước khi nhập | `TEXT` | `-` | `B` | `TẤT CẢ` | `_lich_su_db\` |
| `CH-16l` | `cach_hoan_tac` | Cách hoàn tác | `TEXT` | `-` | `B` | `TẤT CẢ` | Phiếu xác nhận nhập kho |
