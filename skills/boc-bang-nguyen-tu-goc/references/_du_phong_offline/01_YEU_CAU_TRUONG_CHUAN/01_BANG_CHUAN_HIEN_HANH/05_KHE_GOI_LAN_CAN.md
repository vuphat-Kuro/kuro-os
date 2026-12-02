# Yêu cầu trường nguyên tử - Nhóm 05: KHE CO GIÃN, GỐI CẦU, LAN CAN, GỜ CHẮN (`KG`)

> **Phiên bản:** `v0.2` (02/12/2026) - Kế thừa bắt buộc `01_CHUNG`.
> *(Lưu ý: phần ATGT trên tuyến tách riêng sang tệp `13_ATGT_VA_BAO_HIEU.md` khi phát sinh; nhóm `05` tập trung phụ kiện kết cấu cầu.)*

| Mã | Tên cột chuẩn | Mô tả trường | Kiểu | Đơn vị | B/K | Việc dùng | Nguồn bản vẽ & Quy tắc bóc |
|---|---|---|---|---|---|---|---|
| `KG-01` | `ma_vi_tri_tru_mo` | Mã mố/trụ đặt khe co giãn hoặc gối cầu | `TEXT` | `-` | `B` | `TD, BC, KH, CL` | Sơ đồ bố trí gối & khe co giãn |
| `KG-02a` | `loai_khe_co_gian` | Chủng loại khe co giãn (`RANG_LUOC_THEP`, `CAO_SU_BAN_THEP`, `MODULAR`, `NHUA_DUONG_DAN_HOI`...) | `TEXT` | `-` | `B` | `VT, TQT, CL` | Bản vẽ cấu tạo khe co giãn (tách riêng loại, không gộp độ dịch chuyển vào chuỗi) |
| `KG-02b` | `luong_chuyen_vi_khe_mm` | Lượng chuyển vị thiết kế của khe co giãn (vd `50`, `100`, `160`) | `REAL` | `mm` | `B` | `VT, TQT, CL` | Bản vẽ khe co giãn, bảng tổng hợp khe |
| `KG-03a` | `chieu_dai_khe_m` | Chiều dài lắp đặt khe co giãn tại vị trí mố/trụ | `REAL` | `m` | `B` | `BC, DC, TQT, VT` | Bản vẽ khe co giãn (kiểm khớp bề rộng mặt cầu + gờ lan can) |
| `KG-03b` | `the_tich_bt_ban_dau_khe_m3` | Thể tích bê tông không co ngót / bê tông chèn khe tại hai bên khe co giãn | `REAL` | `m3` | `B` | `BC, DC, TQT, VT` | Bản vẽ chi tiết khe co giãn |
| `KG-04a` | `ma_loai_goi` | Ký hiệu / mã loại gối cầu (`GOI_CHAU_CO_DINH`, `GOI_CHAU_DI_DONG_1P`, `GOI_CAO_SU_BAN_THEP_A1`...) | `TEXT` | `-` | `B` | `VT, BC, TQT, CL` | Bản vẽ bố trí gối cầu |
| `KG-04b` | `kich_thuoc_bao_goi_mm` | Kích thước hình học gối cầu (dài x rộng x cao hoặc đường kính x cao; tách 3 cột số nếu cần kiểm cao độ kê gối) | `TEXT` | `mm` | `B` | `VT, BP, CL` | Bảng thông số kỹ thuật gối cầu |
| `KG-04c` | `so_bo_goi_tai_tru` | Số lượng bộ gối cùng loại đặt trên mố/trụ đó | `INTEGER` | `bo` | `B` | `VT, BC, DC, TQT` | Mặt bằng bố trí gối & bảng thống kê gối |
| `KG-05a` | `ma_tru_dau_dai_lan_can` | Mã mố/trụ bắt đầu đoạn/liên lan can hoặc dải phân cách cầu | `TEXT` | `-` | `B` | `BC, TD, DC` | Mặt bằng bố trí lan can trên cầu |
| `KG-05b` | `ma_tru_cuoi_dai_lan_can` | Mã mố/trụ kết thúc đoạn/liên lan can | `TEXT` | `-` | `B` | `BC, TD, DC` | Mặt bằng bố trí lan can trên cầu |
| `KG-05c` | `vi_tri_ngang_lan_can` | Vị trí bố trí trên mặt cắt ngang (`ME_TRAI`, `ME_PHAI`, `DAI_PHAN_CACH_GIUA`) | `TEXT` | `-` | `B` | `BC, TD, BP` | Mặt cắt ngang cầu |
| `KG-06a` | `chieu_dai_go_bt_lan_can_m` | Chiều dài gờ bê tông cốt thép lan can / dải phân cách cứng | `REAL` | `m` | `B` | `BC, DC, TQT` | Bản vẽ lan can (đối chiếu tổng chiều dài liên nhịp trừ khe hở) |
| `KG-06b` | `the_tich_bt_lan_can_m3` | Thể tích bê tông gờ lan can | `REAL` | `m3` | `B` | `BC, DC, TQT, VT` | Bản vẽ lan can (tính kiểm từ diện tích mặt cắt x chiều dài) |
| `KG-06c` | `khoi_luong_thep_btct_lan_can_kg` | Khối lượng cốt thép trong gờ BTCT lan can | `REAL` | `kg` | `B` | `VT, DC, TQT` | Bảng thống kê cốt thép lan can |
| `KG-06d` | `khoi_luong_tay_vin_thep_ma_kem_kg` | Khối lượng phần tay vịn, trụ đỡ thép hình/ống mạ kẽm nhúng nóng phía trên gờ lan can | `REAL` | `kg` | `K` | `VT, DC, TQT` | Bản vẽ chi tiết tay vịn thép lan can |
| `KG-07a` | `chieu_cao_go_bt_lan_can_mm` | Chiều cao gờ bê tông lan can | `REAL` | `mm` | `K` | `BP, VT` | Mặt cắt ngang gờ lan can (phục vụ thiết kế ván khuôn thép định hình) |
| `KG-07b` | `be_rong_day_go_lan_can_mm` | Bề rộng chân gờ bê tông lan can | `REAL` | `mm` | `K` | `BP, VT` | Mặt cắt ngang gờ lan can |
