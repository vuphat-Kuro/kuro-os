---
type: wiki
status: active
tags: [wiki, qlda, kcpt, vong-vay-coc-van]
created: 2026-12-15
version: v1.5 (bản bổ sung; Phần A ĐÃ DUYỆT 15/12/2026, Phần B CHỜ XÁC NHẬN LẠI)
bo_sung_cho: 20261106_..._v1.2.md, 20261111_..._v1.3_BoSung.md, 20261111_..._v1.4_BoSung_GoiDanHoi.md (đã duyệt, giữ nguyên văn, chỉ thêm ghi chú thay thế)
ap_dung_cho: chuong_trinh/20261215_KiemToanVongVay_CVT_v2.1.html
approved: 2026-12-15
approved_by: Kiều Linh Nghĩa - Phó phòng KT-TC
---

> **Trạng thái.** Ngày 15/12/2026 em trình 6 điểm sau đợt kiểm độc lập chương trình v2.0, anh Kiều Linh Nghĩa trả lời "Đồng ý các đề xuất của em".
> - **Phần A (điểm 2, 4, 5, 6): đã cài vào chương trình v2.1.**
> - **Phần B (điểm 1, 3): anh đã đồng ý nhưng em CHƯA cài**, vì khi cài điểm 2 thì hiện tượng mà điểm 1 và 3 nhằm xử lý tự hết, còn nếu cài thêm thì giai đoạn 1 của T11 mất một trường hợp tải có thật. Số liệu ở Phần B. Chờ anh xác nhận lại.
> Bản này không đổi khung bốn trục và sáu module. Nhãn như các bản trước: `[ĐÃ XÁC MINH]`, `[NGƯỜI DÙNG KHAI]`, `[GIẢ THIẾT]`.

## KẾT LUẬN 10 GIÂY

- Sơ đồ 2 của Điều 7.3.2.6 nay dùng **dung trọng tự nhiên** cho lớp không thấm, đúng nhãn γ ở Hình 7.11b. Quyết định D1 của khung v1.2 (dùng γ_đn) hết áp dụng.
- Áp lực bị động của đất dính **giảm lực dính trong 1 m lớp mặt** dưới đáy đào theo Phụ lục D mục 13.
- Tầng chống, tầng neo, gối chèn bệ là **gối tì một chiều**: gối có phản lực kéo bị loại rồi giải lại dầm cừ.
- Vẫn **kiểm cả hai sơ đồ ở mọi giai đoạn** (D6 khung v1.2 giữ nguyên); hiệu áp lực nước vẫn hạch toán theo Q1 (Hình 7.13).
- T11: mục kiểm không đạt từ 11 xuống 6 trên 55; không còn tải đảo chiều; ví dụ D7 của khung v1.3 được thay số mới.

---

## PHẦN A. THAY ĐỔI PHƯƠNG PHÁP ĐÃ CÀI (chương trình v2.1)

| Mã | Nội dung | Thay cho | Căn cứ |
|---|---|---|---|
| **V5-1** (điểm 2) | **Sơ đồ 2, Điều 7.3.2.6:** trong lớp không thấm nằm dưới mực nước, ứng suất đứng tính bằng **γ tự nhiên** cho cả phía ngoài (chủ động) và phía trong hố (bị động); cột nước phía trên mặt lớp không thấm làm phụ tải; lớp thấm nằm trên lớp không thấm vẫn dùng γ_đn dưới mực nước. Bỏ phương án "γ tự nhiên chỉ để đối chứng". | D1 khung v1.2 (γ_đn) | TCVN 11815:2017 Điều 7.3.2.6 (PDF tr. 51-52), Hình 7.11b (tr. 54) ghi γ cho đất sét, Hình 7.11a ghi γ đẩy nổi cho cát; Phụ lục D mục 4 (tr. 145) chỉ cho "thủy tĩnh cộng đất đẩy nổi" với cát, á cát. [ĐÃ XÁC MINH trên PDF 15/12/2026] |
| **V5-2** (điểm 4) | **Áp lực bị động đất dính:** thành phần lực dính 2C√λn nhân hệ số min(1; z / 1 m), z là độ sâu dưới đáy đào của giai đoạn. Áp dụng cho mọi lớp đất dính trong 1 m đầu dưới đáy đào. Không áp dụng cho áp lực chủ động và cho P'n của (7-11). | Module 1.1 khung v1.2 (chưa giảm) | TCVN 11815:2017 Phụ lục D mục 13 (PDF tr. 151): "giảm dần lực dính kết C theo luật bậc nhất từ giá trị nguyên của nó ở độ sâu 1 m đến số 0 ở trên mặt đất". [ĐÃ XÁC MINH] |
| **V5-3** (điểm 5) | **Gối tì một chiều.** Tầng chống, tầng neo và gối chèn bệ chỉ đỡ cừ dịch vào phía hố. Sau khi giải dầm cừ: loại gối đang làm việc có phản lực kéo lớn nhất (ngưỡng 0,01 T/m) rồi giải lại; gối đã loại mà cừ lại dịch vào phía hố tại đó thì cho làm việc lại; lặp đến khi ổn định. Không loại gối dưới cùng (gối t/2, gối 0,5 m dưới mặt bịt đáy, ngàm t0). Khi gối dưới là khớp, không loại gối trung gian cuối cùng (hệ sẽ biến hình): giữ nguyên, ghi chú và cảnh báo. Gối đã loại có R = 0 ở giai đoạn đó: thanh chống, khung mặt bằng, mối hàn của tầng ấy kiểm với q = 0. Áp dụng cho từng sơ đồ áp lực và cả phương án gối đàn hồi (khung v1.4). Tổ hợp (7-14) và chiều cao thấm h_B vẫn lấy theo số tầng chống của giai đoạn, không đổi theo số gối còn lại. | CT-B11 khung v1.3 (phản lực từng gối lấy trị tuyệt đối lớn nhất, kể cả gối kéo) | TCVN 11815 không nêu cách xử lý phản lực gối đổi dấu. [GIẢ THIẾT, anh duyệt 15/12/2026] |
| **V5-4** (điểm 6) | **Ví dụ D7 của khung v1.3** (T11 giai đoạn 1: M = 48,33 T.m, σ = 2129 kg/cm², tỷ số 0,794) thay bằng số của chương trình v2.1: t ổn định 2,24 m, t cấu tạo 1,00 m nên t = 2,24 m, gối tại -13,22 m, Sơ đồ 2 chi phối, **M = 39,61 T.m, σ = 1745 kg/cm², tỷ số 0,651, đạt**. | Ví dụ ở D7 khung v1.3 | Số chương trình v2.1, đã tính lại độc lập (Phần D) |

Ghi chú thực hiện:
- V5-1 và V5-2 nằm trong hàm áp lực dùng chung, nên áp cho cả kiểm lật, dầm cừ, đối chứng Blum, bảng thuyết minh và hai tệp Excel.
- V5-3 nằm trong bộ giải dầm cừ theo giai đoạn. Tệp MCT dầm cừ xuất ra chỉ còn các gối đang làm việc, có dòng chú thích gối đã loại.
- Giữ nguyên: D6 khung v1.2 (bắt buộc kiểm cả hai sơ đồ, kết luận theo sơ đồ bất lợi), Q1 (hiệu nước ngoài trừ trong; hiệu mômen dương vào vế lật, âm vào vế giữ có nhân m), CT-B6, CT-B7, D7 (gối dưới), toàn bộ khung v1.4.

---

## PHẦN B. HAI ĐIỂM ANH ĐÃ ĐỒNG Ý NHƯNG EM CHƯA CÀI, CHỜ XÁC NHẬN LẠI

| Điểm | Đề xuất ngày 15/12/2026 | Vì sao chưa cài |
|---|---|---|
| 1 | Giai đoạn nước trong hố cân bằng với ngoài: chỉ kiểm Sơ đồ 1 | Tải đảo chiều ở T11 là do Sơ đồ 2 dùng γ_đn. Sau V5-1 tải của Sơ đồ 2 ở giai đoạn 1 hướng vào hố (hợp lực +2,37 T/m) và là trường hợp tải có thật của sét bão hòa: M = 39,61 T.m, tỷ số lật 0,976. Bỏ Sơ đồ 2 ở giai đoạn này thì còn M = 0,04 T.m và tỷ số lật 0,000, thiếu an toàn và trái D6. |
| 3 | Kiểm lật: không cộng hiệu nước âm vào vế giữ | Sau V5-1, hiệu nước âm của Sơ đồ 2 chính là áp lực nước thật trong hố (830,8 T.m, 46% vế giữ ở giai đoạn 1), đối trọng với áp lực đất toàn phần phía ngoài (đã gồm trọng lượng nước). Bỏ đi là tính như hố đã hút cạn: tỷ số lật giai đoạn 1 thành 1,811 (không đạt giả). |

Số so sánh trên T11, giai đoạn 1 và 2 (hai giai đoạn nước cân bằng):

| Phương án | GĐ1: M cừ (tỷ số) | GĐ1: tỷ số lật | GĐ2: M cừ (tỷ số) |
|---|---|---|---|
| Chương trình v2.0 (γ_đn) | 73,41 T.m (1,206), tải đảo chiều | 0,619 | 29,24 T.m (0,480), tải đảo chiều |
| **v2.1: V5-1 và V5-2, giữ hai sơ đồ (đang dùng)** | **39,61 T.m (0,651)** | **0,976** | **18,48 T.m (0,304)** |
| Thêm điểm 3 | 41,92 T.m (0,689) | 1,811 | 18,48 T.m (0,304) |
| Thêm điểm 3 và điểm 1 | 0,04 T.m (0,001) | 0,000 | 1,33 T.m (0,022) |

Em đề xuất rút điểm 1 và điểm 3. Nếu anh vẫn muốn áp dụng thì đó là hai chỗ sửa nhỏ trong `v11PressureSchemes` và `v11OverturnAt`.

Trường hợp còn lại của tải đảo chiều: đất sét cứng (lực dính lớn, áp lực chủ động bằng 0) mà trong hố còn nước thì Sơ đồ 2 vẫn cho tải hướng ra phía đất. Trình chạy vẫn gắn cảnh báo `[TẢI ĐẢO CHIỀU]` cho trường hợp này.

---

## PHẦN C. GIẢ THIẾT MỚI IN VÀO HỒ SƠ

| Nội dung | Căn cứ | Nhãn |
|---|---|---|
| Sơ đồ 2 của Điều 7.3.2.6: lớp không thấm dùng dung trọng tự nhiên; vẫn kiểm cả hai sơ đồ ở mọi giai đoạn | TCVN 11815 Hình 7.11b | [ĐÃ XÁC MINH], anh duyệt 15/12/2026 |
| Áp lực bị động đất dính: lực dính giảm bậc nhất trong 1 m lớp mặt dưới đáy đào | TCVN 11815 Phụ lục D mục 13 | [ĐÃ XÁC MINH], anh duyệt 15/12/2026 |
| Tầng chống, tầng neo, gối chèn bệ là gối tì một chiều | TCVN 11815 không quy định | [GIẢ THIẾT, anh duyệt 15/12/2026] |

Phạm vi chưa tính C1 đến C14 của khung v1.3 giữ nguyên.

---

## PHẦN D. SỐ T11 TRƯỚC VÀ SAU (bộ mặc định, 7 giai đoạn)

| Giai đoạn | M cừ v2.0 (tỷ số) | M cừ v2.1 (tỷ số) | Ghi chú v2.1 |
|---|---|---|---|
| 1 | 73,41 (1,206) | 39,61 (0,651) | Sơ đồ 2; lật 0,619 thành 0,976 |
| 2 | 29,24 (0,480) | 18,48 (0,304) | T1 kéo 0,53 T/m ở Sơ đồ 2, là gối trung gian duy nhất nên không loại, có cảnh báo |
| 3 | 52,16 (0,857) | 52,16 (0,857) | Sơ đồ 1 |
| 4 | 39,85 (0,655) | 53,13 (0,873) | Loại T1 (kéo 12,09 T/m); T2 từ 42,37 còn 26,06 T/m |
| 5 | 23,63 (0,388) | 24,37 (0,400) | Loại T2 (kéo 1,16 T/m) |
| 6 | 20,19 (0,332) | 20,95 (0,344) | Sơ đồ 2 |
| 7 | 21,99 (0,361) | 21,99 (0,361) | Sơ đồ 1 |

Tổng 55 mục kiểm: không đạt từ 11 xuống 6. Năm mục đổi từ không đạt sang đạt: độ bền cừ giai đoạn 1 (1,206 thành 0,651); thanh chống T2 giai đoạn 4 (1,288 thành 0,908); vành đai T2 (1,209 thành 0,745); văng ngang T2 (1,320 thành 0,819); mối hàn văng ngang T2 (1,065 thành 0,655). Sáu mục còn không đạt đều ở tầng T3 giai đoạn 5 và văng dọc T2 giai đoạn 4 (1,187).

## PHẦN E. KIỂM CHỨNG (15/12/2026)

- Áp lực và dầm cừ: 7 giai đoạn x 2 sơ đồ, giải lại bằng phương pháp lực có gối tì một chiều (điều kiện làm việc lại xét theo phản lực khi đặt lại gối, khác cách xét chuyển vị của chương trình): 14 trên 14 khớp, lệch M dưới 0,06%, cùng danh sách gối bị loại (`kiem/kiem_doc_lap_dam_cu.py`).
- Ổn định lật giai đoạn 1: tính lại bằng hai cách tích phân, M1 = 1669,86 T.m, Mg = 1801,62 T.m, FS = 1,0250, trùng chương trình; bảng thuyết minh (hình thang từng đoạn) trùng lõi tính (tích phân số 1 cm).
- Gối đàn hồi: 12 trường hợp (hai bộ thử), trong đó 8 trường hợp có loại gối kéo, khớp trong 1% (`kiem/kiem_doc_lap_goi_dan_hoi.py`).
- Thanh chống, cấu kiện khung, mối hàn, cột chống tạm: 11; 718; 252; 12 phép kiểm khớp trong 0,2% (`kiem/kiem_doc_lap_khung_han.py`).
- Tệp MCT: dầm cừ 7 tệp, giải lại từ nội dung tệp, lệch M chi phối dưới 1·10⁻³; khung chống 3 tệp, lệch dưới 1·10⁻⁸.
- Excel thuyết minh: Excel thật tính lại 294 công thức, 0 lỗi, 0 lệch.
- Hồi quy: 5 mốc mới của v2.1 ghi trong `chay_kiem_toan.py`.

## PHẦN F. GHI CHÚ THAY THẾ TRONG VĂN BẢN CŨ

- Khung v1.2, Module 1.2, mục [D1]: thêm ghi chú "Thay thế ngày 15/12/2026 bằng V5-1 khung v1.5".
- Khung v1.3, CT-B11 và ví dụ ở D7: thêm ghi chú dẫn sang V5-3, V5-4.
