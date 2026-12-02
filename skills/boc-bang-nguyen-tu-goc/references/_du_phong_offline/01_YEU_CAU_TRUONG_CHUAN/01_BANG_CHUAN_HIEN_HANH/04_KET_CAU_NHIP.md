# Yêu cầu trường nguyên tử - Nhóm 04: KẾT CẤU NHỊP (`NH`)

> **Phiên bản:** `v0.2` (02/12/2026) - Kế thừa bắt buộc `01_CHUNG` (dầm Super-T/I/bản/hộp, dầm ngang, bản mặt cầu, bản liên tục nhiệt).

| Mã | Tên cột chuẩn | Mô tả trường | Kiểu | Đơn vị | B/K | Việc dùng | Nguồn bản vẽ & Quy tắc bóc |
|---|---|---|---|---|---|---|---|
| `NH-01a` | `ma_tru_dau` | Mã mố/trụ đầu nhịp (theo chiều tăng lý trình) | `TEXT` | `-` | `B` | `TD, KH, BC` | Mặt bằng bố trí chung kết cấu nhịp |
| `NH-01b` | `ma_tru_cuoi` | Mã mố/trụ cuối nhịp (theo chiều tăng lý trình) | `TEXT` | `-` | `B` | `TD, KH, BC` | Mặt bằng bố trí chung kết cấu nhịp |
| `NH-02a` | `khoang_cach_ly_trinh_tru_m` | Hiệu lý trình giữa hai tim trụ đầu - cuối trên tim tuyến thiết kế | `REAL` | `m` | `B` | `TD, KH, DC` | Trắc dọc cầu (hiệu lý trình tim mố/trụ) |
| `NH-02b` | `chieu_dai_nhip_tim_cau_mm` | Chiều dài nhịp thực tế đo theo tim cầu của đơn nguyên đang xét (khác hiệu lý trình trên đoạn cong) | `REAL` | `mm` | `B` | `BP, DC, TQT` | Bản vẽ bố trí chung kết cấu nhịp từng liên |
| `NH-03a` | `loai_ket_cau_dam` | Loại dầm chủ (`SUPER_T`, `DAM_I_DUST`, `DAM_BAN`, `DAM_HOP_DUC_HANG`, `DAM_HOP_DA_GIAO`) | `TEXT` | `-` | `B` | `VT, BP, TD, TQT` | Mặt cắt ngang kết cấu nhịp |
| `NH-03b` | `ma_loai_dam_chi_tiet` | Ký hiệu phân loại phiến dầm trên bản vẽ (vd `D1`, `D2`, `ST-38.3`...) | `TEXT` | `-` | `B` | `VT, BP, TQT` | Bảng thống kê loại dầm (nếu 1 nhịp có nhiều chiều dài dầm thì tách bảng con từng phiến `nh_phien_dam`) |
| `NH-03c` | `chieu_dai_phien_dam_mm` | Chiều dài thiết kế của phiến dầm đúc sẵn | `REAL` | `mm` | `B` | `VT, BP, TD, TQT` | Bảng thống kê loại dầm & bản vẽ cấu tạo dầm |
| `NH-04` | `so_phien_dam` | Số lượng phiến dầm chủ trong nhịp (thuộc phạm vi đơn nguyên đang xét) | `INTEGER` | `cai` | `B` | `BC, DC, TQT, TD` | Mặt cắt ngang nhịp & bảng thống kê dầm |
| `NH-05a` | `ma_lien_nhiet` | Mã liên kết cấu nhịp liên tục nhiệt (vd `LIEN_1`, `LIEN_2` giữa hai khe co giãn) | `TEXT` | `-` | `B` | `TD, BP, CL` | Sơ đồ bố trí chung cầu |
| `NH-05b` | `so_don_nguyen_ngang` | Số đơn nguyên kết cấu nhịp độc lập theo phương ngang | `INTEGER` | `-` | `B` | `TD, BP, DC` | Mặt cắt ngang điển hình cầu |
| `NH-06a` | `be_rong_mat_cat_nhanh_mm` | Tổng bề rộng mặt cắt ngang phần cầu đang thi công | `REAL` | `mm` | `B` | `TD, VT, DC` | Mặt cắt ngang kết cấu nhịp (lưu ý kiểm chéo giữa tập KCPD và tập KCN) |
| `NH-06b` | `chieu_day_bmc_toi_thieu_mm` | Chiều dày tối thiểu bản mặt cầu bê tông cốt thép đổ tại chỗ | `REAL` | `mm` | `B` | `VT, DC, CL` | Mặt cắt ngang bản mặt cầu |
| `NH-07` | `so_khoang_dam_ngang` | Số dải/khoang dầm ngang đổ tại chỗ trong nhịp | `INTEGER` | `cai` | `K` | `TD, BP, DC` | Mặt bằng bố trí dầm ngang |
| `NH-08a` | `the_tich_bt_dam_chu_1_phien_m3` | Thể tích bê tông 1 phiến dầm chủ | `REAL` | `m3` | `B` | `BC, DC, TQT, VT` | Bản vẽ dầm chủ (kèm KL thép thường kg, cáp DƯL kg ở bảng chi tiết dầm) |
| `NH-08b` | `the_tich_bt_dam_ngang_m3` | Tổng thể tích bê tông dầm ngang của nhịp | `REAL` | `m3` | `B` | `BC, DC, TQT, VT` | Bản vẽ dầm ngang |
| `NH-08c` | `the_tich_bt_ban_mat_cau_m3` | Thể tích bê tông bản mặt cầu của nhịp | `REAL` | `m3` | `B` | `BC, DC, TQT, VT` | Bản vẽ bản mặt cầu |
| `NH-08d` | `khoi_luong_thep_bmc_dam_ngang_kg` | Tổng khối lượng cốt thép bản mặt cầu và dầm ngang của nhịp | `REAL` | `kg` | `B` | `VT, DC, TQT` | Bảng thống kê thép BMC & dầm ngang |
| `NH-08e` | `dien_tich_tam_van_khuon_btct_m2` | Diện tích tấm ván khuôn BTCT đúc sẵn lắp ghép đáy bản mặt cầu | `REAL` | `m2` | `K` | `VT, BC, TQT` | Bản vẽ tấm ván khuôn đúc sẵn |
| `NH-08f` | `dien_tich_phong_nuoc_mat_cau_m2` | Diện tích lớp phòng nước mặt cầu | `REAL` | `m2` | `B` | `BC, DC, TQT, VT` | Bản vẽ mặt cầu & hoàn thiện |
| `NH-09` | `the_tich_bt_ban_lien_tuc_nhiet_m3` | Thể tích bê tông bản liên tục nhiệt tại đầu dầm trên trụ | `REAL` | `m3` | `K` | `BC, DC, TQT` | Bản vẽ bản liên tục nhiệt |
| `NH-10` | `the_tich_bt_bmc_gd1_m3` | Phần thể tích BT bản mặt cầu đổ đợt 1 (khi bản vẽ thiết kế tách đợt đổ GĐ1/GĐ2 nối cầu cũ) | `REAL` | `m3` | `K` | `BC, TD, DC` | Bản vẽ trình tự hợp long / mối nối bản mặt cầu |
| `NH-11` | `the_tich_bt_moi_noi_uot_m3` | Thể tích bê tông không co ngót / mối nối dọc nối với bản mặt cầu hiện hữu | `REAL` | `m3` | `K` | `BC, DC, VT` | Bản vẽ mối nối dọc cầu mở rộng |
| `NH-12` | `tinh_chat_nhip` | Tính chất phạm vi nhịp (`XAY_MOI`, `MO_RONG_NOI_CAU_CU`, `HIEN_HUU_GIU_NGUYEN`) | `TEXT` | `-` | `B` | `TD, DC` | Mặt bằng bố trí chung |
| `NH-13a` | `cao_do_tk_mat_cau_dau_nhip_m` | Cao độ thiết kế mặt cầu hoàn thiện tại tim trụ đầu nhịp | `REAL` | `m` | `K` | `BP, KH, CL` | Trắc dọc cầu |
| `NH-13b` | `do_doc_doc_nhip_phan_tram` | Độ dốc dọc thiết kế mặt cầu trên phạm vi nhịp | `REAL` | `phan_tram` | `K` | `BP, CL` | Trắc dọc cầu |
| `NH-13c` | `do_doc_ngang_mat_cau_phan_tram` | Độ dốc ngang / siêu cao mặt cầu | `REAL` | `phan_tram` | `K` | `BP, CL` | Mặt cắt ngang kết cấu nhịp |
