# 08 - Mô tả tổng quát kết cấu phần dưới (bệ, thân, xà mũ, cọc, chi tiết phụ)

Trạng thái: [ĐỀ XUẤT] chờ anh chốt. Ví dụ minh họa dùng T19P (BVTC KCPD cầu phải, Trình lần 5, pdf 181-182).

## 1. Mục tiêu và tiêu chí "đủ trường"

Bảng gốc phải đủ để một chương trình dựng hình 3D và tính khối lượng mà KHÔNG mở lại bản vẽ. Tiêu chí kiểm tra tự động:
1. Dựng được 3D từ bảng, đo thể tích từng cấu kiện.
2. Cao độ suy ra từ bảng (do độ dốc) khớp cao độ ghi trên bản vẽ (lưu riêng làm số kiểm tra), sai lệch tối đa 2 mm.
3. Thể tích khớp bảng thống kê khối lượng trong bản vẽ/hợp đồng (nếu có), lệch quá 0,5% thì tự sinh cảnh báo.
4. T19P là mẫu thử: nạp xong phải ra 418,51 m3 như đã dựng tay.

## 2. Nguyên tắc thiết kế

- Không dùng một bảng phẳng nhiều cột cho mọi loại trụ. Dùng 6 bảng nhỏ: cấu kiện, mặt cắt (đỉnh), độ dốc, cọc, gối, bảng tổng.
- Hình dạng lưu bằng ĐỈNH MẶT CẮT (đa giác 2D) + chiều đùn + vị trí. Cách này mô tả được mọi dạng: xà mũ chữ T, có cánh, bậc kê gối, trụ tròn, trụ chữ nhật bo góc, trụ đặc có rãnh, xà mũ dầm I, dầm hộp, bản.
- Độ dốc lưu theo ĐOẠN, nên một mái, hai mái, dốc ngang, dốc dọc, siêu cao đều là các dòng khác nhau của cùng một bảng.
- Cấu kiện nhỏ (tường tai, gờ chắn, bệ kê gối, vát, rãnh, lỗ ống) là cấu kiện như các cấu kiện khác, có dấu CỘNG hoặc TRỪ.
- Mỗi giá trị ghi nguồn (tệp, tờ, pdf). Giá trị bản vẽ ghi sẵn (cao độ đầu, tổng chiều dài, diện tích) lưu thêm làm số kiểm tra.

## 3. Quy ước đọc (phải thống nhất cho mọi trụ)

| Mục | Quy ước đề xuất |
|---|---|
| Đơn vị | Chiều dài mm (hậu tố `_mm`). Cao độ m, 3 số lẻ (hậu tố `_m`), chép đúng như bản vẽ. Độ dốc %, góc độ |
| Gốc O | Giao tim ngang và tim dọc của TRỤ, trên mặt phẳng ngang. Không phải tim xà mũ, không phải tim bệ |
| Trục X | Ngang cầu, dương về phía PHẢI TUYẾN (theo hình "Mặt chính": trái tuyến bên trái) |
| Trục Y | Dọc cầu, dương theo chiều tăng lý trình (cần anh xác nhận: về phía Dầu Giây) |
| Trục Z | Cao độ tuyệt đối |
| Trụ xiên | X, Y quay theo tim trụ. Góc xiên `goc_xien_deg` (dương: ngược chiều kim đồng hồ nhìn từ trên) ghi ở bảng tổng |
| Mặt cắt | `MC_NGANG`: u = X, v = Z. `MC_DOC`: u = Y, v = Z. `MC_BANG`: u = X, v = Y. u, v tính từ GỐC CẤU KIỆN, không phải O |
| Gốc cấu kiện | Điểm (`o_x_mm`, `o_y_mm`, `z_chuan_m`) so với O. Ví dụ xà mũ lệch tâm: ghi lệch vào đây, không sửa đỉnh |
| Thứ tự đỉnh | Ngược chiều kim đồng hồ khi nhìn từ phía dương của trục đùn. Vòng ngoài trước, vòng lỗ sau (`vong` = 0 ngoài, 1, 2 ... lỗ) |
| Bo góc | Cột `ban_kinh_bo_mm` tại đỉnh: cung tiếp tuyến với hai cạnh kề, 0 nếu góc nhọn. Không lưu tâm cung |
| Vát, mái dốc 1:n | Lưu thành đỉnh. Tỉ lệ ghi trên bản vẽ (1:10) lưu ở cột kiểm tra `ti_le_ban_ve` của cạnh đó |
| Dấu độ dốc | Dốc i = dz/du, dương khi cao độ tăng theo chiều dương của trục u. Ghi %, 3 số lẻ |
| Phép cộng trừ | `CONG` cấu kiện thêm vào, `TRU` cấu kiện khoét đi (ống PVC, rãnh, lỗ) |

## 4. Bảng đề xuất

### 4.1 `goc_tru_tong` (1 dòng mỗi trụ)
`ma_vi_tri`, `goc_xien_deg`, `kieu_dam_tren` (SUPER_T / I / HOP / BAN / KHAC), `so_goi_tren_tru`, `cd_dinh_xa_mu_tai_tim_m` (kiểm tra), `cd_day_xa_mu_tai_tim_m` (kiểm tra), `quy_tac_tinh_coc` (xem 4.5), nguồn.

### 4.2 `goc_tru_cau_kien` (nhiều dòng mỗi trụ)
`ma_vi_tri`, `ma_ck` (BE-1, THAN-1, THAN-2, XM-1, TT-1 ...), `loai_ck` (BE, THAN, XA_MU, TUONG_TAI, GO_CHAN, BE_KE_GOI, VUA_KE_GOI, BT_LOT, DA_DAM, VAT, KHOET), `phep` (CONG/TRU), `so_luong`, `mat_cat` (MC_NGANG/MC_DOC/MC_BANG), `huong_dun` (X/Y/Z), `dun_tu_mm`, `dun_den_mm` (từ-đến theo trục đùn, tính từ gốc cấu kiện), `o_x_mm`, `o_y_mm`, `z_chuan_m`, `kieu_nghieng` (KHONG / XOAY / CAT_DUNG), `mac_be_tong`, `lam_tron_kl`, nguồn.

- `XOAY`: cả khối quay quanh trục theo độ dốc (như xà mũ T19P, hai đầu vuông góc mặt dốc, chiều dài ghi dọc theo mặt dốc).
- `CAT_DUNG`: chiều dày đứng không đổi, mặt trên/dưới cắt theo độ dốc (thường dùng khi chỉ mặt trên dốc).

### 4.3 `goc_tru_mat_cat` (đỉnh)
`ma_vi_tri`, `ma_ck`, `vong`, `stt`, `u_mm`, `v_mm`, `ban_kinh_bo_mm`, `ti_le_ban_ve` (nếu có), nguồn.

### 4.4 `goc_tru_doc` (độ dốc theo đoạn)
`ma_vi_tri`, `ma_ck`, `mat` (DINH / DAY), `phuong` (NGANG / DOC), `stt_doan`, `u_dau_mm`, `u_cuoi_mm`, `i_phan_tram`, `cd_tai_u_dau_m`, `cd_kiem_tra_cuoi_m` (cao độ bản vẽ ghi ở đầu cuối đoạn), nguồn.
Một mái = 1 đoạn. Hai mái (đỉnh ở giữa hoặc lõm) = 2 đoạn. Dốc cả hai phương = thêm dòng phương còn lại. Siêu cao = 1 đoạn với i bằng siêu cao.

### 4.5 `goc_tru_coc` (1 dòng mỗi cọc)
`ma_coc`, `ma_vi_tri`, `x_mm`, `y_mm`, `duong_kinh_mm`, `loai_coc` (CKN / CDL / ĐÓNG ...), `dai_duoi_day_be_mm` (từ đáy bệ xuống mũi cọc), `ngam_vao_be_mm`, `xien_coc` (1:n và hướng, mặc định thẳng đứng), `cd_mui_coc_kiem_tra_m`, nguồn.
Quy tắc tính khối lượng cọc (`quy_tac_tinh_coc`): (A) chỉ phần dưới đáy bệ, phần ngàm tính vào bệ; (B) cộng cả phần ngàm. Hai quy tắc lệch 150 mm mỗi cọc (0,170 m3/cọc D1200). Cần anh chốt quy tắc.

### 4.6 `goc_tru_goi` (1 dòng mỗi gối)
`ma_goi`, `ma_vi_tri`, `x_mm`, `y_mm` (so với O), `loai_goi`, `kich_thuoc_mm` (dài x rộng x cao), `cd_mat_goi_m` (bảng cao độ đặt gối), nguồn.

## 5. Các trường hợp phải bao phủ

| Trường hợp | Cách mô tả |
|---|---|
| Xà mũ chữ T có cánh (Super-T) | 1 mặt cắt đa giác (MC_DOC), đùn ngang cầu |
| Xà mũ có bậc kê gối từng gối | Thêm cấu kiện BE_KE_GOI (CONG) theo vị trí từng gối |
| Xà mũ dầm I / dầm hộp | Mặt cắt khác, cùng khung bảng |
| Xà mũ lệch tâm so với thân (T19P) | `o_x_mm` của XM khác 0 |
| Dốc một mái, hai mái, siêu cao | Dòng độ dốc theo đoạn (4.4) |
| Dốc ngang và dốc dọc cùng lúc | Hai dòng 4.4 khác `phuong` |
| Mặt trên dốc, đáy ngang (hoặc ngược lại) | `kieu_nghieng` = CAT_DUNG, chỉ khai `mat` có dốc |
| Trụ hai thân, trụ tròn, trụ vách | Nhiều cấu kiện THAN, mặt cắt có bo/cung |
| Tường tai, gờ chắn, vát 1:10 | Cấu kiện riêng hoặc đỉnh trong mặt cắt |
| Trụ xiên | `goc_xien_deg` ở 4.1 |
| Cọc xiên, cọc khác đường kính trong cùng bệ | Mỗi cọc một dòng |
| Bệ bậc, bệ nhiều tầng | Nhiều cấu kiện BE |

## 6. Ví dụ T19P (rút gọn)

| Mục | Giá trị | Nguồn |
|---|---|---|
| BE-1 | MC_BANG hình chữ nhật 6000 x 6000, đùn Z, z_chuan -0,600, cao 1800 | pdf 181 |
| BT_LOT | dày 100 (anh xác nhận), đá dăm đệm 100 (cần xác nhận) | pdf 181 |
| THAN-1 | MC_BANG đa giác 12 đỉnh 2800 x 1500, 4 góc R150, hai rãnh 50 (đáy 800, miệng 900), z từ 1,200 đến 7,581 | pdf 181, MC 2-2 |
| XM-1 | MC_DOC 10 đỉnh (giữa 6500 x 1650, cánh 850 x 800, vát 100), đùn X dài 8008, `o_x_mm` = lệch tâm, XOAY | pdf 181-182 |
| Dốc XM | NGANG, i = -2,000% (trái tuyến cao, phải tuyến thấp), cao độ 9,231 tại tim trụ, kiểm tra 7,668 trái và 7,507 phải | pdf 181 |
| COC x4 | (±1800, ±1800), D1200, dài 51000 từ đáy bệ, ngàm 150 | anh xác nhận |

Lệch tâm xà mũ T19P: từ mép trái xà mũ đến mép thân là 2931, thân 2800, mép thân đến mép phải 2277 (tổng 8008). Nghĩa là tim thân cách đầu trái 4331, xà mũ lệch về phía trái tuyến 327 so với đối xứng. Bản dựng 3D hiện tại vẽ đối xứng nên vị trí xà mũ sai 327 mm (thể tích không đổi).

## 7. Cách triển khai và rủi ro

- Nạp theo từng loại: T19P trước (kiểm tra bằng 418,51 m3), rồi nhóm xà mũ loại 13, rồi các loại còn lại. Mỗi loại xà mũ chỉ nhập một lần, các trụ cùng loại tham chiếu `loai_xa_mu` + tham số riêng (cao thân, lệch tâm, cao độ).
- Nhập tay từ OCR hình vẽ dễ sai đỉnh. Đề xuất cho mỗi mặt cắt có tờ "kích thước chung" riêng: đọc bằng mắt, người duyệt xác nhận bằng ảnh dựng lại chồng lên bản vẽ.
- Việc cần anh quyết: (1) trục X, Y đề xuất ở mục 3; (2) quy tắc tính cọc A hay B; (3) đá dăm đệm 100; (4) tờ có chi tiết tường tai, vát 1:10, độ dốc dọc (nếu có).

## 8. Cập nhật 28/11/2026 (anh đã chốt, đã triển khai)

[XÁC NHẬN] Trục X, Y như mục 3. Đá dăm đệm dày 200, bê tông lót dày 100. Cọc dài 51 m (T19P), 45 m (T12P) tính từ đáy bệ; ngàm 150 vào bệ. Bê tông cọc gồm cả phần ngàm (đổ cùng cọc); bê tông bệ trừ phần cọc chiếm chỗ 150.
[XÁC NHẬN] Chi tiết A: tam giác 1:10 là độ vát mặt đầu xà mũ (ngang cầu), 2% là độ dốc ngang. Tường tai dày 150, đỉnh thấp hơn đỉnh xà mũ 120 (T19P) hoặc 200 (T12P).
[ĐỀ XUẤT, đã làm] Quy tắc tổng quát bổ sung: `phep` có thêm GIAO (giao hai khối đùn, dùng cho xà mũ có độ vát đầu và đáy dốc); `kieu_nghieng` = XOAY với `doc_truc_phan_tram` (khối xoay theo mặt dốc, mặt cắt vuông góc trục). Bảng đã tạo trong `c5_xl01_goc.db`: `goc_kc_tong`, `goc_kc_ck`, `goc_kc_mc`, `goc_kc_doc`, `goc_kc_coc`, `goc_kc_goi` (chưa nạp gối). Script `scripts/buoc32a_nap_kc_phan_duoi_tong_quat.py` (nạp T19P, T12P), `scripts/buoc32b_dung_3d_tu_bang.py` (dựng 3D từ bảng, tính thể tích giải tích, kiểm cao độ).
