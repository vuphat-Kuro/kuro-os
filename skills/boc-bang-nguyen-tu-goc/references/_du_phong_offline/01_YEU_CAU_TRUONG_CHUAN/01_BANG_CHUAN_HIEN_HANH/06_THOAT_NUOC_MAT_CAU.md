# Yêu cầu trường nguyên tử - Nhóm 06: THOÁT NƯỚC MẶT CẦU (`TN`)

> **Phiên bản:** `v0.2` (02/12/2026) - Kế thừa bắt buộc `01_CHUNG` và **đã hợp nhất 8 đề xuất trường thực tế (`TN-A..TN-H`) rút ra từ đợt bóc & chạy thử độc lập dự án XL01**.
> **Cấu trúc bảng khuyến nghị:** Bảng ánh xạ loại bảng khối lượng sang từng nhịp áp dụng (`tn_bang_nhip_ap_dung`) + Bảng dòng chi tiết vật tư thoát nước (`tn_chi_tiet_nguyen_tu`).

| Mã | Tên cột chuẩn | Mô tả trường | Kiểu | Đơn vị | B/K | Việc dùng | Nguồn bản vẽ & Quy tắc bóc |
|---|---|---|---|---|---|---|---|
| `TN-01a` | `ma_bang_ban_ve` | Mã định danh bảng khối lượng trên tờ bản vẽ (khi 1 bảng dùng chung cho nhiều nhịp/đơn nguyên cùng sơ đồ) | `TEXT` | `-` | `B` | `DC, CL` | Tiêu đề bảng khối lượng thoát nước |
| `TN-01b` | `ma_nhip_ap_dung` | Mã nhịp chuẩn áp dụng (khớp khóa `NH-01` bảng kết cấu nhịp, tách 1 dòng mỗi nhịp trong bảng ánh xạ để cộng theo đoạn/mũi) | `TEXT` | `-` | `B` | `TD, BC, DC, TQT` | Tiêu đề tờ bản vẽ & tiêu đề bảng (đề xuất `TN-A`) |
| `TN-01c` | `so_don_nguyen_ap_dung` | Số đơn nguyên (số nhịp đơn) mà bảng khối lượng đó nhân lên | `INTEGER` | `-` | `B` | `DC, TQT` | Tiêu đề bảng khối lượng (kiểm khớp tổng số nhịp liệt kê) |
| `TN-02a` | `phia_cau` | Phía đơn nguyên cầu (`P` phải tuyến, `T` trái tuyến, `CHUNG`) | `TEXT` | `-` | `B` | `TD, BC, TQT` | Hậu tố mã trụ trên tiêu đề bảng |
| `TN-02b` | `pham_vi_goi_thau` | Cờ thuộc phạm vi Phương Thành thi công (`TRONG_PHAM_VI_PT`, `NGOAI_PHAM_VI`) - bắt buộc tách khi bản vẽ in chung cả cầu trái và cầu phải | `TEXT` | `-` | `B` | `TẤT CẢ` | Đối chiếu hợp đồng (kế thừa `CH-04c` & đề xuất `TN-H`) |
| `TN-03a` | `giai_doan_lap_dat` | Phân nhóm giai đoạn trên bản vẽ (`GD1`, `GD2`, `TOAN_BO`) | `TEXT` | `-` | `K` | `BC, TD, DC` | Cột giai đoạn trong bảng khối lượng bản vẽ |
| `TN-03b` | `tinh_chat_cong_tac` | Bản chất công tác (`LAP_MOI`, `THAO_DO_TAN_DUNG`, `THAO_DO_BO`) | `TEXT` | `-` | `B` | `VT, TQT, BP` | Ghi chú kỹ thuật tờ bản vẽ thoát nước (đề xuất `TN-G`) |
| `TN-04a` | `nhom_chi_tiet` | Nhóm cấu kiện thoát nước (`ONG_THOAT`, `PHEU_THU`, `CUT_NOI`, `KEP_TREO_ONG`, `KHOP_NOI_MEM_CO_GIAN`, `MAT_BICH_BU_LONG`) | `TEXT` | `-` | `B` | `VT, DC, TQT` | Bảng khối lượng chi tiết (dùng để kiểm đủ nhóm bắt buộc khi OCR) |
| `TN-04b` | `ky_hieu_chi_tiet` | Ký hiệu chi tiết trên bản vẽ (`N1`, `N2-1`, `E3`, `KEP_A`, `PHEU_P1`...) | `TEXT` | `-` | `B` | `VT, DC, BP` | Cột ký hiệu bảng khối lượng & tờ cấu tạo chi tiết (`TN-F`) |
| `TN-04c` | `vat_lieu_quy_cach` | Vật liệu và lớp mạ/bảo vệ (`THEP_MA_KEM_NHUNG_NONG`, `GANG_CAU`, `PVC_U`, `INOX_304`, `CAO_SU_EPDM`...) | `TEXT` | `-` | `B` | `VT, CL, TQT` | Ghi chú vật liệu tờ bản vẽ (`TN-C`, `TN-F`) |
| `TN-04d` | `duong_kinh_danh_dinh_mm` | Đường kính danh định `DN` hoặc đường kính ngoài của ống/phụ kiện | `REAL` | `mm` | `K` | `VT, DC, TQT` | Ghi chú bản vẽ / bảng chi tiết (`TN-C`) |
| `TN-04e` | `chieu_day_thanh_ong_mm` | Chiều dày thành ống thép / PVC | `REAL` | `mm` | `K` | `VT, DC, TQT` | Ghi chú bản vẽ (cần để tính kiểm khối lượng ống theo mét dài `TN-C`) |
| `TN-04f` | `chieu_dai_1_thanh_mm` | Chiều dài thiết kế của 1 đoạn ống (với nhóm ống cắt theo kích thước `N1`, `N2`...) | `REAL` | `mm` | `K` | `VT, DC, BP` | Cột kích thước trong bảng khối lượng |
| `TN-04g` | `don_vi_tinh_ban_ve` | Đơn vị gốc ghi trên bảng khối lượng (`m`, `bo`, `cai`, `kg`) | `TEXT` | `-` | `B` | `DC, TQT` | Bảng khối lượng (dùng kèm dò khoảng cách `y` để không sót dòng đơn vị `bo`) |
| `TN-04h` | `so_luong_1_don_nguyen` | Khối lượng / số lượng cho 1 đơn nguyên nhịp | `REAL` | `-` | `B` | `DC, VT, BP` | Bảng khối lượng trên bản vẽ |
| `TN-04i` | `tong_khoi_luong_theo_bang` | Tổng khối lượng của dòng trên toàn bộ các đơn nguyên của bảng (`= so_luong_1_don_nguyen * so_don_nguyen_ap_dung`) | `REAL` | `-` | `B` | `BC, DC, TQT` | Bảng khối lượng (kiểm toán nhân ngang & cộng dọc) |
| `TN-04j` | `khoi_luong_don_vi_kg` | Khối lượng riêng đơn vị (`kg/m` đối với ống, `kg/bo` hoặc `kg/cai` đối với phễu thu, kẹp treo, cút nối) | `REAL` | `kg` | `B` | `DC, TQT, VT` | Tờ chi tiết cấu tạo phụ kiện (cần để quy đổi sang `tấn` khi đối chiếu Bill hợp đồng, `TN-B`) |
| `TN-05` | `ma_tru_ong_dung` | Mã trụ gắn với đoạn ống thoát đứng dọc thân trụ (`N1`, `N2`, `N3`) | `TEXT` | `-` | `K` | `BP, DC, CL` | Mặt đứng bố trí ống thoát nước tại trụ (để kiểm chiều dài ống đứng khớp chiều cao trụ `H`, `TN-E`) |
| `TN-06a` | `buoc_pheu_thu_doc_nhip_m` | Khoảng cách bố trí phễu thu nước dọc theo nhịp | `REAL` | `m` | `K` | `BP, TD, CL` | Tờ trắc dọc thoát nước mặt cầu (`TN-D`) |
| `TN-06b` | `do_doc_ong_ngang_doc_phan_tram` | Độ dốc thiết kế của tuyến ống gom nước dưới bản mặt cầu | `REAL` | `phan_tram` | `K` | `BP, CL` | Tờ trắc dọc / mặt cắt ngang thoát nước (`TN-D`) |
