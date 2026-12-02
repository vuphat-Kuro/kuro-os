# Yêu cầu trường nguyên tử - Nhóm 07: TUYẾN (Nền, Mặt đường) VÀ XỬ LÝ ĐẤT YẾU (`TU`)

> **Phiên bản:** `v0.2` (02/12/2026) - Kế thừa bắt buộc `01_CHUNG`.
> **Cấu trúc bảng khuyến nghị:** Bảng cọc mặt cắt ngang (`tu_coc_mat_cat`), Bảng khối lượng đoạn giữa hai cọc (`tu_doan_khoi_luong`), Bảng cấu tạo lớp kết cấu áo đường (`tu_ket_cau_ao_duong`), và Bảng đoạn xử lý đất yếu (`tu_xu_ly_dat_yeu`).

| Mã | Tên cột chuẩn | Mô tả trường | Kiểu | Đơn vị | B/K | Việc dùng | Nguồn bản vẽ & Quy tắc bóc |
|---|---|---|---|---|---|---|---|
| `TU-01a` | `ma_doan_tuyen` | Mã đoạn tính khối lượng giữa hai cọc mặt cắt liên tiếp | `TEXT` | `-` | `B` | `TD, KH, BC, TQT` | Bảng tổng hợp khối lượng nền mặt đường / trắc dọc |
| `TU-01b` | `ly_trinh_dau_m` | Lý trình cọc đầu đoạn | `REAL` | `m` | `B` | `TD, KH, BC, TQT` | Trắc dọc, trắc ngang chi tiết |
| `TU-01c` | `ly_trinh_cuoi_m` | Lý trình cọc cuối đoạn | `REAL` | `m` | `B` | `TD, KH, BC, TQT` | Trắc dọc, trắc ngang chi tiết |
| `TU-01d` | `chieu_dai_doan_m` | Chiều dài đoạn tính toán (`= ly_trinh_cuoi_m - ly_trinh_dau_m`, kiểm khớp bản vẽ) | `REAL` | `m` | `B` | `BC, DC, TQT` | Bảng khối lượng nền đường |
| `TU-02a` | `ten_coc_mat_cat` | Tên hiệu cọc trắc ngang trên bản vẽ (`H1`, `KM4+000`, `ND1`...) | `TEXT` | `-` | `B` | `BC, DC, CL` | Trắc ngang chi tiết |
| `TU-02b` | `cao_do_tu_nhien_tim_m` | Cao độ tự nhiên tại tim tuyến trên cọc trắc ngang | `REAL` | `m` | `K` | `BP, CL, DC` | Trắc dọc / trắc ngang chi tiết |
| `TU-02c` | `cao_do_thiet_ke_tim_m` | Cao độ thiết kế hoàn thiện tại tim tuyến trên cọc trắc ngang | `REAL` | `m` | `B` | `BP, CL, DC` | Trắc dọc / trắc ngang chi tiết |
| `TU-03a` | `ma_chi_tieu_mat_cat` | Mã công tác trên trắc ngang (`DAO_DAT_KHONG_THICH_HOP`, `DAP_CAT_K95`, `DAP_DAT_K98`, `DAP_BAO_TALUY`...) | `TEXT` | `-` | `B` | `BC, DC, TQT` | Bảng diện tích trên từng tờ trắc ngang |
| `TU-03b` | `dien_tich_mat_cat_m2` | Diện tích mặt cắt ngang của chỉ tiêu tại cọc đó | `REAL` | `m2` | `B` | `DC, TQT` | Trắc ngang chi tiết |
| `TU-04` | `khoi_luong_doan` | Khối lượng của chỉ tiêu trên đoạn giữa hai cọc (kèm cột `don_vi` là `m3` hoặc `m2`; kiểm công thức trung bình diện tích x chiều dài đoạn) | `REAL` | `m3` | `B` | `BC, DC, TQT, VT` | Bảng khối lượng trắc ngang |
| `TU-05a` | `thu_tu_lop_kcad` | Thứ tự lớp kết cấu áo đường từ trên mặt xuống đáy móng | `INTEGER` | `-` | `B` | `VT, CL, TD` | Mặt cắt ngang điển hình đường |
| `TU-05b` | `ten_vat_lieu_lop_kcad` | Vật liệu lớp kết cấu áo đường (`BTN_C12.5_POLYME`, `BTN_C19`, `CPDD_LOAI_1`, `CPDD_GIA_CO_XM`...) | `TEXT` | `-` | `B` | `VT, DC, CL, TQT` | Mặt cắt ngang điển hình |
| `TU-05c` | `chieu_day_lop_kcad_mm` | Chiều dày thiết kế sau lu lèn của lớp áo đường (đổi thống nhất ra `mm`) | `REAL` | `mm` | `B` | `VT, DC, CL` | Mặt cắt ngang điển hình |
| `TU-06` | `phan_doan_nha_thau` | Đơn vị thi công đoạn tuyến theo phân chia liên danh / hợp đồng | `TEXT` | `-` | `B` | `TQT, BC` | Phụ lục phân chia phạm vi liên danh (kế thừa `CH-04c`) |
| `TU-07` | `be_rong_nen_duong_m` | Tổng bề rộng nền đường thiết kế của đoạn / nhánh | `REAL` | `m` | `K` | `TD, KH, BP` | Mặt cắt ngang điển hình |
| `TU-08a` | `giai_phap_xl_dat_yeu` | Giải pháp xử lý nền đất yếu (`BAC_THAM_PVD`, `GIENG_CAT`, `COC_XI_MANG_DAT_CDM`, `DAO_THAY_DAT`, `VAI_DIA_KY_THUAT`, `LUOI_DIA_KY_THUAT`) | `TEXT` | `-` | `B` | `BC, DC, TQT, BP` | Mặt bằng & trắc dọc xử lý đất yếu |
| `TU-08b` | `duong_kinh_coc_xldy_mm` | Đường kính cọc XMĐ / giếng cát (hoặc bề rộng bản bấc thấm) | `REAL` | `mm` | `K` | `BP, VT, DC` | Bản vẽ xử lý đất yếu |
| `TU-08c` | `buoc_bo_tri_xldy_m` | Khoảng cách tim - tim mạng lưới cọc XMĐ / bấc thấm + sơ đồ (`VUONG` / `HOA_MAI`) | `REAL` | `m` | `K` | `BP, DC, CL` | Mặt bằng mạng lưới xử lý đất yếu |
| `TU-08d` | `chieu_dai_trung_binh_1_tim_m` | Chiều dài thiết kế 1 tim cọc XMĐ / bấc thấm trong đoạn | `REAL` | `m` | `B` | `BC, DC, TQT, BP` | Bảng thống kê xử lý đất yếu |
| `TU-08e` | `tong_so_tim_xldy` | Tổng số tim cọc XMĐ / bấc thấm trong đoạn | `INTEGER` | `cai` | `B` | `BC, DC, TQT, TD` | Bảng thống kê xử lý đất yếu |
| `TU-08f` | `tong_chieu_dai_xldy_m` | Tổng mét dài cọc XMĐ / bấc thấm hoặc tổng `m2` vải/lưới địa kỹ thuật | `REAL` | `m` | `B` | `BC, DC, TQT, VT` | Bảng thống kê xử lý đất yếu |
| `TU-09` | `ma_lo_khoan_dia_chat` | Mã hố khoan địa chất gần nhất và chiều sâu đáy tầng đất yếu | `TEXT` | `-` | `K` | `BP, CL` | Trắc dọc địa chất công trình |
| `TU-10` | `ma_mo_cau_tiep_giap` | Mã mố cầu nối tiếp với đoạn đường đầu cầu (để khép kín ranh giới Cầu - Đường không trùng/sót KL đào đắp) | `TEXT` | `-` | `B` | `TD, BC, DC` | Mặt bằng bố trí chung cầu & bình đồ tuyến |
