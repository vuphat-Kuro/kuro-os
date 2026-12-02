# Yêu cầu trường nguyên tử - Nhóm 03: TRỤ, MỐ CẦU - BỆ, THÂN, XÀ MŨ (`TM`)

> **Phiên bản:** `v0.2` (02/12/2026) - Kế thừa bắt buộc `01_CHUNG`.
> **Nguyên tắc tầng gốc:** *Số đợt đổ bê tông thân trụ* thuộc biện pháp thi công nên **không** đưa vào bảng gốc; bảng gốc giữ chiều cao thiết kế `H` và hình học chi tiết (với trụ/xà mũ biến thiên phức tạp cần dựng 3D kiểm thể tích, áp dụng thêm mô hình đa giác đùn tại `08_KET_CAU_PHAN_DUOI_TONG_QUAT.md`).

| Mã | Tên cột chuẩn | Mô tả trường | Kiểu | Đơn vị | B/K | Việc dùng | Nguồn bản vẽ & Quy tắc bóc |
|---|---|---|---|---|---|---|---|
| `TM-01a` | `phan_loai_chuc_nang_tru` | Phân loại chức năng (`MO_CAU`, `TRU_LIEN_TUC_NHIET`, `TRU_KHE_CO_GIAN`, `TRU_CHUYEN_TIEP`) | `TEXT` | `-` | `B` | `TD, BP, TQT` | Bố trí chung kết cấu nhịp, sơ đồ gối - khe co giãn |
| `TM-01b` | `ma_loai_be` | Mã loại kết cấu bệ trụ/mố theo bảng phân loại của bản vẽ | `TEXT` | `-` | `B` | `DC, VT, BP` | Bảng thống kê phân loại trụ |
| `TM-01c` | `ma_loai_than` | Mã loại kết cấu thân trụ/mố | `TEXT` | `-` | `B` | `DC, VT, BP` | Bảng thống kê phân loại trụ |
| `TM-01d` | `ma_loai_xa_mu` | Mã loại kết cấu xà mũ trụ / tường đỉnh mố | `TEXT` | `-` | `B` | `DC, VT, BP` | Bảng thống kê phân loại trụ |
| `TM-02` | `chieu_cao_than_mm` | Chiều cao thiết kế thân trụ `H` (từ mặt đỉnh bệ đến đáy xà mũ) | `REAL` | `mm` | `B` | `TD, BP, DC, TQT` | Bảng thông số kích thước trụ, tờ kích thước chung trụ |
| `TM-03` | `so_luong_than_tru` | Số cột/thân đứng trên cùng 1 bệ trụ (1 thân đặc, 2 cột tròn...) | `INTEGER` | `cai` | `B` | `BP, VT, TD` | Mặt cắt ngang trụ |
| `TM-04a` | `the_tich_bt_lot_m3` | Thể tích bê tông đệm/lót đáy bệ | `REAL` | `m3` | `B` | `BC, DC, TQT, VT` | Bảng tổng hợp KL kết cấu phần dưới + kiểm từ kích thước |
| `TM-04b` | `the_tich_bt_be_m3` | Thể tích bê tông bệ mố/trụ (ghi rõ quy tắc đã trừ ngàm đầu cọc hay chưa) | `REAL` | `m3` | `B` | `BC, DC, TQT, VT` | Bảng KL bệ trụ |
| `TM-04c` | `the_tich_bt_than_m3` | Thể tích bê tông thân trụ / tường thân mố | `REAL` | `m3` | `B` | `BC, DC, TQT, VT` | Bảng KL thân trụ |
| `TM-04d` | `the_tich_bt_xa_mu_m3` | Thể tích bê tông xà mũ, tường tai, gờ chắn, đá kê gối | `REAL` | `m3` | `B` | `BC, DC, TQT, VT` | Bảng KL xà mũ (tách riêng đá kê gối nếu khác mác BT) |
| `TM-04e` | `khoi_luong_thep_be_kg` | Khối lượng cốt thép bệ mố/trụ | `REAL` | `kg` | `B` | `VT, DC, TQT` | Bảng thống kê cốt thép bệ |
| `TM-04f` | `khoi_luong_thep_than_kg` | Khối lượng cốt thép thân mố/trụ | `REAL` | `kg` | `B` | `VT, DC, TQT` | Bảng thống kê cốt thép thân |
| `TM-04g` | `khoi_luong_thep_xa_mu_kg` | Khối lượng cốt thép xà mũ / tường tai / đá kê gối | `REAL` | `kg` | `B` | `VT, DC, TQT` | Bảng thống kê cốt thép xà mũ |
| `TM-04h` | `dien_tich_van_khuon_be_m2` | Diện tích ván khuôn xung quanh bệ (tính từ chu vi x chiều cao bệ) | `REAL` | `m2` | `K` | `BP, VT, DC` | Tính kiểm từ kích thước hình học bệ |
| `TM-04i` | `dien_tich_van_khuon_than_m2` | Diện tích ván khuôn thân trụ | `REAL` | `m2` | `K` | `BP, VT, DC` | Tính kiểm từ chu vi mặt cắt thân x `H` |
| `TM-04j` | `dien_tich_van_khuon_xa_mu_m2` | Diện tích ván khuôn đáy và thành xà mũ | `REAL` | `m2` | `K` | `BP, VT, DC` | Tính kiểm từ hình học xà mũ (phục vụ lập BPTC đà giáo) |
| `TM-05` | `mac_be_tong_bo_phan` | Cấp độ bền / mác bê tông từng bộ phận (lót, bệ, thân, xà mũ, đá kê) | `TEXT` | `-` | `B` | `CL, VT` | Ghi chú kỹ thuật bản vẽ KCPD |
| `TM-06a` | `be_dai_ngang_cau_mm` | Kích thước bệ theo phương ngang cầu | `REAL` | `mm` | `B` | `TD, BP, VT, KH` | Kích thước chung trụ / mặt bằng bệ |
| `TM-06b` | `be_rong_doc_cau_mm` | Kích thước bệ theo phương dọc cầu | `REAL` | `mm` | `B` | `TD, BP, VT, KH` | Kích thước chung trụ / mặt bằng bệ |
| `TM-06c` | `be_cao_mm` | Chiều cao (chiều dày) bệ trụ/mố | `REAL` | `mm` | `B` | `TD, BP, VT, KH` | Mặt cắt đứng bệ trụ |
| `TM-07a` | `hinh_dang_mat_cat_than` | Dạng mặt cắt thân (`CHU_NHAT`, `CHU_NHAT_BO_GOC_RNHANH`, `TRON`, `BAU_DUC`, `TUONG_DAC`) | `TEXT` | `-` | `B` | `BP, VT` | Mặt cắt ngang thân trụ |
| `TM-07b` | `than_kich_thuoc_ngang_mm` | Kích thước bao thân trụ theo phương ngang cầu | `REAL` | `mm` | `B` | `BP, VT, DC` | Mặt cắt ngang thân trụ |
| `TM-07c` | `than_kich_thuoc_doc_mm` | Kích thước bao thân trụ theo phương dọc cầu | `REAL` | `mm` | `B` | `BP, VT, DC` | Mặt cắt ngang thân trụ |
| `TM-08a` | `xa_mu_dai_ngang_cau_mm` | Tổng chiều dài xà mũ theo phương ngang cầu | `REAL` | `mm` | `B` | `BP, VT, DC` | Kích thước chung xà mũ |
| `TM-08b` | `xa_mu_rong_doc_cau_mm` | Bề rộng xà mũ theo phương dọc cầu | `REAL` | `mm` | `B` | `BP, VT, DC` | Kích thước chung xà mũ |
| `TM-08c` | `xa_mu_cao_tai_tim_mm` | Chiều cao xà mũ tại tim thân trụ (gồm cả phần vát cánh nếu tách cột phụ) | `REAL` | `mm` | `B` | `BP, VT, DC` | Mặt chính kích thước chung trụ |
| `TM-08d` | `do_lech_tam_xa_mu_ngang_mm` | Độ lệch tâm ngang của xà mũ so với tim thân trụ (khác 0 với trụ lệch tâm) | `REAL` | `mm` | `K` | `BP, CL, DC` | Mặt chính kích thước chung trụ |
| `TM-09a` | `cao_do_day_be_m` | Cao độ đáy bệ mố/trụ | `REAL` | `m` | `B` | `BP, KH, CL` | Kích thước chung trụ + trắc dọc cầu |
| `TM-09b` | `cao_do_dinh_be_m` | Cao độ mặt đỉnh bệ (= đáy bệ + chiều cao bệ) | `REAL` | `m` | `B` | `BP, KH, CL` | Kích thước chung trụ |
| `TM-09c` | `cao_do_dinh_than_m` | Cao độ đỉnh thân trụ (đáy xà mũ tại tim) | `REAL` | `m` | `B` | `BP, KH, CL` | Kích thước chung trụ |
| `TM-09d` | `cao_do_dinh_xa_mu_tai_tim_m` | Cao độ đỉnh xà mũ tại tim trụ | `REAL` | `m` | `B` | `BP, KH, CL` | Kích thước chung trụ |
| `TM-10` | `thong_so_rieng_mo_json` | Kích thước tường thân, tường đỉnh, tường cánh, bệ kê bản quá độ (riêng cho mố cầu, hoặc tách bảng `goc_mo_chi_tiet`) | `JSON` | `mm` | `K` | `TD, BP, TQT` | Bản vẽ kích thước chung mố cầu |
| `TM-11` | `so_da_ke_goi_tren_tru` | Tổng số bệ/đá kê gối trên xà mũ trụ hoặc mố | `INTEGER` | `cai` | `B` | `VT, BP, CL` | Mặt bằng bố trí đá kê gối |
| `TM-12a` | `so_thanh_khoan_cay_hien_trang` | Số lượng lỗ/thanh thép khoan cấy liên kết vào mố/trụ cầu hiện hữu (dự án mở rộng) | `INTEGER` | `cai` | `K` | `BP, TQT, VT` | Bản vẽ khoan cấy thép liên kết cầu cũ - mới |
| `TM-12b` | `the_tich_pha_do_bt_hien_trang_m3` | Thể tích phá dỡ bê tông mố/trụ/tường cánh hiện hữu | `REAL` | `m3` | `K` | `BP, TQT` | Bản vẽ phá dỡ cải tạo kết cấu hiện trạng |
