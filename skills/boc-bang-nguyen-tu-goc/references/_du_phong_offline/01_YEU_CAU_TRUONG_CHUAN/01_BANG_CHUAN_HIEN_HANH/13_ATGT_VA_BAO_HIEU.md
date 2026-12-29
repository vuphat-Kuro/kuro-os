# Yêu cầu trường nguyên tử - Nhóm 13: AN TOÀN GIAO THÔNG VÀ BÁO HIỆU (`AT`)

> **Phiên bản:** `v0.3` (17/12/2026) - Kế thừa bắt buộc `01_CHUNG`.
> **Nguồn hợp nhất:** `02_DE_XUAT_TU_CAC_MAY\DA_TONG_HOP\DXT_20261217_1015__<MaMay>__<NguoiDung>__AT_ATGT_Va_BaoHieu.md` (phát sinh tại dự án `<MaDuAn>`, duyệt ngày 17/12/2026).
> **Cấu trúc bảng khuyến nghị:** Bảng hạng mục an toàn giao thông và báo hiệu (`at_an_toan_giao_thong`).

| Mã | Tên cột chuẩn | Mô tả trường | Kiểu | Đơn vị | B/K | Việc dùng | Nguồn bản vẽ & Quy tắc bóc |
|---|---|---|---|---|---|---|---|
| `AT-01` | `ma_hang_muc_atgt` | Mã định danh duy nhất cấu kiện/hạng mục ATGT theo tuyến và nhóm (vd `<MaDuAn>_AT_DPC_BTCT`) | `TEXT` | `-` | `B` | `TẤT CẢ` | Tổng hợp bản vẽ ATGT & bình đồ tuyến |
| `AT-02` | `nhom_atgt` | Phân nhóm hạng mục ATGT (`COC_KM_H_TIEU`, `VACH_SON`, `BIEN_BAO`, `COT_BIEN_BAO`, `GIA_LONG_MON`, `DAI_PHAN_CACH`, `LUOI_CHONG_CHOI`, `TIEU_PHAN_QUANG`, `TON_LUON_SONG`, `HANG_RAO`, `TUONG_CHONG_ON`) | `TEXT` | `-` | `B` | `BC, DC, TQT, KH, TD` | Bảng tổng hợp ATGT / Phụ lục khối lượng bản vẽ |
| `AT-03` | `ten_cau_kien_atgt` | Tên chuẩn cấu kiện ATGT theo bản vẽ điển hình (vd `Tôn lượn sóng loại A`, `Hàng rào B40`) | `TEXT` | `-` | `B` | `BC, DC, TQT, VT, CL` | Bản vẽ điển hình ATGT & bảng tổng hợp |
| `AT-04a` | `ly_trinh_dau_m` | Lý trình đầu đoạn lắp đặt hoặc lý trình điểm đặt (đổi sang mét) | `REAL` | `m` | `B` | `TD, KH, BC, DC, TQT` | Bình đồ bố trí ATGT (chuẩn hóa từ `ly_trinh_doan` để tránh chuỗi đa trị) |
| `AT-04b` | `ly_trinh_cuoi_m` | Lý trình cuối đoạn lắp đặt (để trống nếu là cấu kiện điểm như biển báo/cọc tiêu) | `REAL` | `m` | `K` | `TD, KH, BC, DC, TQT` | Bình đồ bố trí ATGT (kiểm `chieu_dai_m <= ly_trinh_cuoi_m - ly_trinh_dau_m` cho 1 phía) |
| `AT-04c` | `mo_ta_ly_trinh_doan` | Chuỗi mô tả khoảng lý trình/phạm vi trên bản vẽ khi hồ sơ chỉ ghi theo đoạn hoặc địa giới (vd `Km10+000 - Km12+500`) | `TEXT` | `-` | `K` | `BC, DC` | Bình đồ ATGT / Thuyết minh tổng hợp |
| `AT-05` | `vi_tri_phia_tuyen` | Vị trí lắp đặt trên mặt cắt ngang (`TIM_TUYEN`, `BEN_TRAI`, `BEN_PHAI`, `HAI_BEN`, `NUT_GIAO`, `TREN_CAU_HCDS`) | `TEXT` | `-` | `B` | `TD, KH, BP, CL, DC` | Mặt cắt ngang điển hình & bình đồ ATGT |
| `AT-06a` | `ma_quy_cach_bv` | Ký hiệu quy cách / mẫu điển hình trên bản vẽ (vd `Loại A`, `I.443a`, `Hàng rào B40`) | `TEXT` | `-` | `K` | `BC, DC, VT, CL` | Bản vẽ điển hình ATGT (DWG/PDF) |
| `AT-06b` | `chieu_rong_hoac_dk_mm` | Bề rộng tấm/vạch sơn/biển hoặc đường kính biển tròn/cột (đổi thống nhất `mm`) | `REAL` | `mm` | `K` | `DC, VT, BP, CL` | Bản vẽ điển hình ATGT (tách từ `quy_cach_kich_thuoc` để tính kiểm bằng SQL) |
| `AT-06c` | `chieu_cao_mm` | Chiều cao cấu kiện / biển báo / cột / dải phân cách / hàng rào (`mm`) | `REAL` | `mm` | `K` | `DC, VT, BP, CL` | Bản vẽ điển hình ATGT |
| `AT-06d` | `chieu_day_mm` | Chiều dày tấm tôn sóng, vạch sơn, tường chống ồn, bản biển (`mm`) | `REAL` | `mm` | `K` | `DC, VT, CL` | Bản vẽ điển hình ATGT |
| `AT-06e` | `buoc_cot_hoac_dot_m` | Bước cột hộ lan / hàng rào hoặc chiều dài 1 đốt dải phân cách (`m`) | `REAL` | `m` | `K` | `DC, VT, BP` | Bản vẽ điển hình ATGT |
| `AT-07` | `vat_lieu_cau_tao` | Chủng loại và mác vật liệu chính (mác BT, thép mạ kẽm, màng phản quang, sơn nhiệt dẻo 2mm...) | `TEXT` | `-` | `K` | `VT, CL, DC, TQT` | Bản vẽ điển hình ATGT & chỉ dẫn kỹ thuật |
| `AT-08` | `chieu_dai_m` | Chiều dài lắp đặt (dải phân cách, hộ lan tôn sóng, hàng rào, lưới chống chói, tường chống ồn) | `REAL` | `m` | `K` | `BC, DC, TQT, VT, TD` | Bảng tổng hợp ATGT & bình đồ bố trí |
| `AT-09` | `dien_tich_m2` | Diện tích vạch sơn kẻ đường, sơn dải phân cách, màng phản quang, ván khuôn | `REAL` | `m2` | `K` | `BC, DC, TQT, VT` | Bảng tổng hợp ATGT & bản vẽ chi tiết |
| `AT-10` | `so_luong_cai` | Số lượng cấu kiện rời rạc (biển báo, cột, cọc Km/H/tiêu, tiêu/đinh phản quang, đầu hộ lan) | `REAL` | `cai` | `K` | `BC, DC, TQT, VT, TD` | Bảng tổng hợp ATGT & bản vẽ chi tiết |
| `AT-11` | `the_tich_be_tong_m3` | Thể tích bê tông móng cột, đốt dải phân cách, chân cọc tiêu/hàng rào | `REAL` | `m3` | `K` | `BC, DC, TQT, VT` | Bảng tổng hợp ATGT & BVĐH (chuẩn hóa tên cột `*_m3` từ `khoi_luong_be_tong_m3`) |
| `AT-12` | `khoi_luong_thep_kg` | Khối lượng cốt thép, thép hình, tấm tôn, bulông quy đổi theo BVĐH | `REAL` | `kg` | `K` | `BC, DC, TQT, VT` | Bảng tổng hợp ATGT & BVĐH |
| `AT-13` | `cap_pham_vi_du_lieu` | Cấp phạm vi xác định của số liệu gốc (`CAP_GOI_THAU_HOAC_LY_TRINH`, `CAP_HUYEN_CHUA_TACH_GOI`, `CAP_DU_AN_TONG_THE`) | `TEXT` | `-` | `B` | `BC, DC, TQT` | Bảng tổng hợp ATGT trong hồ sơ (chuẩn hóa liên dự án từ `pham_vi_xac_dinh_o_bc_nckt`) |

## Ghi chú chuẩn hóa và đồng bộ khi nhập chính thức

1. **Mã `AT-14` (`nguon_tai_lieu` trong đề xuất gốc):** Không đưa vào bảng chuẩn và **không tái sử dụng mã `AT-14`**, vì thông tin truy vết nguồn tài liệu đã có sẵn và bắt buộc kế thừa từ `01_CHUNG_DINH_DANH_VA_TRUC_VI_TRI.md` (`ten_tep_pdf`, `ky_hieu_to`, `trang_pdf`).
2. **Bảng ánh xạ đồng bộ tên cột tạm của lô `<MaDuAn>` (Đợt 4) khi nhập vào `03_DU_LIEU_CHINH_THUC\`:**

| Cột tạm trong lô `<MaDuAn>` | Cột chuẩn `v0.3` (`13_ATGT_VA_BAO_HIEU.md` / `01_CHUNG`) | Quy tắc chuyển đổi khi nhập DB chính thức |
|---|---|---|
| `ly_trinh_doan` | `ly_trinh_dau_m`, `ly_trinh_cuoi_m`, `mo_ta_ly_trinh_doan` | Tách số lý trình đầu/cuối sang mét (`AT-04a`, `AT-04b`); giữ chuỗi mô tả ở `AT-04c` |
| `quy_cach_kich_thuoc` | `ma_quy_cach_bv`, `chieu_rong_hoac_dk_mm`, `chieu_cao_mm`, `chieu_day_mm`, `buoc_cot_hoac_dot_m` | Tách mã quy cách (`AT-06a`) và từng kích thước số nguyên tử (`AT-06b..06e`) từ BVĐH |
| `khoi_luong_be_tong_m3` | `the_tich_be_tong_m3` (`AT-11`) | Đổi tên cột cho khớp hậu tố `*_m3` |
| `pham_vi_xac_dinh_o_bc_nckt` | `cap_pham_vi_du_lieu` (`AT-13`) | Đổi tên cột chuẩn hóa liên dự án |
| `nguon_tai_lieu` | `ten_tep_pdf`, `ky_hieu_to`, `trang_pdf` (`01_CHUNG`) | Tách đúng về các cột truy vết kế thừa của `01_CHUNG` |
