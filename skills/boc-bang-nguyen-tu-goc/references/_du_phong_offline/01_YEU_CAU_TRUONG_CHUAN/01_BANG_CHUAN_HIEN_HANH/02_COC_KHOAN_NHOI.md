# Yêu cầu trường nguyên tử - Nhóm 02: CỌC KHOAN NHỒI (`CK`)

> **Phiên bản:** `v0.2` (02/12/2026) - Kế thừa bắt buộc các trường định danh & truy vết của `01_CHUNG`.
> **Cấu trúc bảng khuyến nghị:** Tách bảng cấp nhóm cọc theo trụ/mố (`ckn_nhom_theo_tru`), bảng từng cọc đơn (`ckn_coc_don`), và bảng thống kê cốt thép cọc (`ckn_bbs_thep`).

| Mã | Tên cột chuẩn | Mô tả trường | Kiểu | Đơn vị | B/K | Việc dùng | Nguồn bản vẽ & Quy tắc bóc |
|---|---|---|---|---|---|---|---|
| `CK-01` | `ma_tru_mo` | Mã mố/trụ chứa cọc (khóa ngoại khớp bảng mố/trụ KCPD) | `TEXT` | `-` | `B` | `TẤT CẢ` | Bố trí chung cọc, bảng thông số trụ |
| `CK-02` | `so_luong_coc` | Tổng số cọc khoan nhồi thuộc bệ mố/trụ đó | `INTEGER` | `cai` | `B` | `BC, DC, TQT, TD` | Mặt bằng bố trí cọc, bảng tổng hợp cọc |
| `CK-03` | `duong_kinh_coc_mm` | Đường kính danh định cọc khoan nhồi | `INTEGER` | `mm` | `B` | `BC, DC, VT, BP` | Bản vẽ cấu tạo cọc |
| `CK-04a` | `chieu_dai_coc_duoi_be_m` | Chiều dài cọc tính từ đáy bệ xuống mũi cọc | `REAL` | `m` | `B` | `BC, DC, TQT, KH` | Bảng thông số cọc, trắc dọc cầu |
| `CK-04b` | `chieu_dai_ngam_be_mm` | Chiều dài đầu cọc ngàm vào trong bệ (sau khi đập đầu cọc) | `REAL` | `mm` | `B` | `DC, TQT, VT` | Chi tiết liên kết đầu cọc - bệ (để phân định thể tích BT cọc và BT bệ) |
| `CK-05a` | `cao_do_day_be_m` | Cao độ đáy bệ mố/trụ | `REAL` | `m` | `B` | `BP, KH, CL` | Bảng thông số cọc + đối chiếu chéo trắc dọc cầu (tránh lệch cột OCR) |
| `CK-05b` | `cao_do_cat_dau_coc_m` | Cao độ cắt đầu cọc (= đáy bệ + đoạn ngàm bệ) | `REAL` | `m` | `B` | `BP, CL` | Bảng thông số cọc |
| `CK-05c` | `cao_do_do_be_tong_m` | Cao độ đỉnh bê tông cọc đổ dư trước khi đập đầu cọc | `REAL` | `m` | `K` | `BP, VT, CL` | Bảng thông số cọc |
| `CK-05d` | `cao_do_mui_coc_m` | Cao độ thiết kế mũi cọc | `REAL` | `m` | `B` | `BP, KH, CL, TQT` | Bảng thông số cọc, trắc dọc cầu |
| `CK-05e` | `cao_do_mat_dat_tu_nhien_m` | Cao độ mặt đất tự nhiên / đáy sông tại vị trí trụ trên bản vẽ | `REAL` | `m` | `K` | `BP, TQT` | Trắc dọc cầu / bảng thông số cọc |
| `CK-05f` | `cao_do_dinh_ong_vach_m` | Cao độ đỉnh ống vách / mặt bằng thi công thiết kế (nếu bản vẽ quy định) | `REAL` | `m` | `K` | `BP, TQT` | Bảng thông số cọc |
| `CK-06a` | `ma_loai_long_thep` | Mã phân loại lồng cốt thép cọc (để tra sang bảng BBS chi tiết) | `TEXT` | `-` | `B` | `VT, DC, TQT` | Bản vẽ cốt thép cọc |
| `CK-06b` | `tong_khoi_luong_thep_1_coc_kg` | Tổng khối lượng cốt thép của 1 cọc theo bảng thống kê thép bản vẽ | `REAL` | `kg` | `B` | `VT, DC, TQT` | Bảng thống kê cốt thép cọc (kèm bảng chi tiết từng thanh `ky_hieu_thanh`, `duong_kinh_thep_mm`, `chieu_dai_thanh_mm`, `so_thanh`, `khoi_luong_kg`) |
| `CK-07a` | `mac_be_tong` | Cấp độ bền / mác bê tông cọc (vd `C30`, `B30`) | `TEXT` | `-` | `B` | `CL, VT` | Thuyết minh / ghi chú chung bản vẽ cọc |
| `CK-07b` | `mac_thep_chu` | Mác thép chủ và thép đai (vd `CB400-V`, `CB240-T`) | `TEXT` | `-` | `B` | `CL, VT` | Ghi chú bản vẽ cốt thép cọc |
| `CK-07c` | `chieu_day_lop_bao_ve_mm` | Chiều dày lớp bê tông bảo vệ cốt thép cọc | `REAL` | `mm` | `B` | `CL, BP, VT` | Mặt cắt ngang cọc |
| `CK-08` | `moi_truong_thi_cong` | Điều kiện thi công trên bản vẽ (`TREN_CAN`, `DUOI_NUOC`) | `TEXT` | `-` | `B` | `BP, TQT` | Trắc dọc cầu, bản vẽ BPTC thiết kế |
| `CK-09` | `loai_thi_nghiem_coc` | Thí nghiệm kiểm tra chất lượng gắn với cọc (`SIU_AM`, `NEN_TINH`, `PDA`, `KHOAN_LOI`) | `TEXT` | `-` | `B` | `CL, TQT` | Bản vẽ bố trí cọc thí nghiệm, chỉ dẫn kỹ thuật |
| `CK-10a` | `the_tich_be_tong_1_coc_m3` | Thể tích bê tông lý thuyết 1 cọc theo bản vẽ | `REAL` | `m3` | `B` | `BC, DC, TQT, VT` | Bảng khối lượng cọc (kiểm chéo với `pi*D^2/4 * L`) |
| `CK-10b` | `so_ong_sieu_am_1_coc` | Số lượng ống thép siêu âm đặt sẵn trong 1 cọc | `INTEGER` | `cai` | `B` | `VT, CL, TQT` | Mặt cắt cọc, bảng khối lượng phụ kiện cọc |
| `CK-10c` | `chieu_dai_ong_sieu_am_1_coc_m` | Tổng chiều dài ống siêu âm của 1 cọc | `REAL` | `m` | `B` | `VT, DC, TQT` | Bảng khối lượng cọc |
| `CK-10d` | `chieu_dai_ong_vach_1_coc_m` | Chiều dài ống vách thép (casing) trên 1 cọc theo thiết kế | `REAL` | `m` | `K` | `BP, TQT` | Bảng khối lượng cọc |
| `CK-11` | `chieu_dai_khoan_theo_dia_chat_json` | Phân tách chiều dài khoan qua từng lớp địa chất/cấp đất đá (hoặc tách bảng con `ckn_khoan_dia_chat`) | `JSON` | `m` | `K` | `BP, CL, TQT` | Trắc dọc địa chất công trình + bảng khối lượng khoan |
| `CK-12` | `ma_coc_don` | Mã định danh từng cọc đơn trong bệ (vd `T12P-C1`..`T12P-C4`) | `TEXT` | `-` | `B` | `CL, BC, TD` | Mặt bằng đánh số cọc và bảng tọa độ cọc |
| `CK-13a` | `so_hang_coc_doc_cau` | Số hàng cọc theo phương dọc cầu trong bệ | `INTEGER` | `-` | `K` | `BP, TD` | Mặt bằng bệ - cọc |
| `CK-13b` | `so_cot_coc_ngang_cau` | Số cột cọc theo phương ngang cầu trong bệ | `INTEGER` | `-` | `K` | `BP, TD` | Mặt bằng bệ - cọc |
| `CK-13c` | `khoang_cach_tim_coc_mm` | Bước tim - tim giữa các cọc liền kề (dọc x ngang) | `REAL` | `mm` | `K` | `BP, CL` | Mặt bằng bệ - cọc |
| `CK-14a` | `toa_do_coc_x_m` | Tọa độ X (VN-2000) của từng tim cọc đơn | `REAL` | `m` | `K` | `CL, BP` | Bảng tọa độ các điểm khống chế bệ - cọc |
| `CK-14b` | `toa_do_coc_y_m` | Tọa độ Y (VN-2000) của từng tim cọc đơn | `REAL` | `m` | `K` | `CL, BP` | Bảng tọa độ các điểm khống chế bệ - cọc |
