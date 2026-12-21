---
type: wiki
status: active
tags: [wiki, qlda, kcpt, vong-vay-coc-van, ho-2-hang-cu]
created: 2026-12-16
version: v1.6 (bản bổ sung; Phần A ĐÃ CÀI theo 5 điểm anh đồng ý 16/12/2026 và 3 chỉ đạo chiều 16/12/2026)
bo_sung_cho: 20261106_..._v1.2.md, 20261111_..._v1.3_BoSung.md, 20261111_..._v1.4_BoSung_GoiDanHoi.md, 20261215_..._v1.5_BoSung.md (giữ nguyên văn)
ap_dung_cho: chuong_trinh/20261216_KiemToanVongVay_CVT_v2.2.html
approved: 2026-12-16 (5 điểm đề xuất; văn bản này chờ anh đọc lại)
approved_by: Kiều Linh Nghĩa - Phó phòng KT-TC
---

> **Trạng thái.** Ngày 16/12/2026 anh Kiều Linh Nghĩa yêu cầu bổ sung trường hợp kiểm toán hố móng khi thi công hầm dài nhiều đốt (một đốt chỉ có 2 hàng cọc ván thép hai bên). Em trình phương án và 5 điểm cần chốt, anh trả lời "Đồng ý các đề xuất của em".
> - **Phần A: đã cài vào chương trình v2.2** dưới dạng mặt bằng thứ ba `plan_shape = "strip"` ("Hố dài 2 hàng cừ song song").
> - **Phần B: các điểm đã chốt chiều 16/12/2026** (B-1 theo hình, B-3 giữ nguyên) và việc còn mở (B-2: bộ số thật mới có một ca, đọc từ bảng tính HK2A).
> Bản này không đổi khung bốn trục và sáu module. Vòng vây chữ nhật, tròn tính y như v2.1 (T11 khớp 5 mốc hồi quy, toàn bộ `tong_hop.json` và 10 tệp MCT trùng từng số). Nhãn như các bản trước: `[ĐÃ XÁC MINH]`, `[NGƯỜI DÙNG KHAI]`, `[GIẢ THIẾT]`.

## KẾT LUẬN 10 GIÂY

- Thêm dạng mặt bằng **hố dài 2 hàng cừ song song, hai đầu hở**: `pit_a` là khoảng cách tim hai hàng cừ, `pit_b` là chiều dài đốt.
- Tường cừ vẫn tính theo 1 m dài như vòng vây (áp lực, lật, ngàm, dầm cừ, gối tì một chiều, gối đàn hồi dùng lại nguyên).
- Bỏ các ưu đãi của vòng vây khép kín: **không giảm t 10% hoặc 15%**, **m độ bền cừ = 1,0**.
- Khung chống: **hai vành đai dọc, thanh chống một phương, hai đầu vành đai hẫng tự do**; không có cọc góc, thanh chéo góc, văng dọc.
- **Hai vách khác tải hoặc khác mặt đất: tính riêng từng vách**, thanh chống và vành đai kiểm theo phản lực lớn hơn.
- **Tháo tầng chống đến hết (kể cả tầng trên cùng)** với gối chèn hoặc mặt đắp trả do người dùng khai cao độ.
- Chỉ dùng **trên cạn**; tường chắn đầu, mái đất đầu hố, ổn định dọc tuyến của hệ chống: chưa tính, in vào Phạm vi chưa tính.

---

## PHẦN A. NỘI DUNG ĐÃ CÀI (chương trình v2.2)

### A1. Phạm vi áp dụng và căn cứ

| Mã | Nội dung | Căn cứ |
|---|---|---|
| **V6-0** | TCVN 11815:2017 có phạm vi là công trình phụ trợ thi công cầu; mục 7.3 viết cho vòng vây hố móng. Dùng cho hố móng đốt hầm, cống hộp là **áp dụng tương tự**: hồ sơ phải ghi rõ (Phạm vi chưa tính C18). | TCVN 11815:2017 Điều 1 (PDF tr. 9) [ĐÃ XÁC MINH 16/12/2026] |
| **V6-1** | Dạng `strip` chỉ dùng trên cạn (khô hoặc có nước ngầm). MNTC cao hơn mặt đất thì Bước 0 báo KHÔNG ĐẠT "ngoài phạm vi áp dụng": hai đầu đốt hở không ngăn được nước mặt. | [GIẢ THIẾT, anh đồng ý 16/12/2026 (điểm 1)] |

### A2. Những chỗ khác vòng vây khép kín

| Mã | Nội dung | Vòng vây (giữ nguyên) | Hố 2 hàng cừ | Căn cứ |
|---|---|---|---|---|
| **V6-2** | Giảm chiều sâu ngàm t | Tròn R < 5 m giảm 15%; chữ nhật cạnh lớn nhất < 5 m giảm 10% | Không giảm | Điều 7.3.4.1 (tr. 55), 7.3.5.2 (tr. 58): chỉ cho "vòng vây khép kín theo mặt bằng" [ĐÃ XÁC MINH] |
| **V6-3** | Hệ số m khi kiểm độ bền cừ | 1,15 tròn; 1,10 chữ nhật khép kín cạnh < 5 m có tầng chống | 1,0 | Điều 7.3.2.10 (tr. 52-53) [ĐÃ XÁC MINH]; anh đồng ý 16/12/2026 (điểm 3) |
| **V6-4** | Khung chống mặt bằng | 4 vành đai khép kín, tải 4 cạnh, có thể có văng dọc, thanh chéo góc | 2 vành đai dọc cạnh b, tải q = 1,1·R trên hai vành đai, thanh chống ngang; hai đầu vành đai hẫng tự do; không có thanh chéo góc; văng dọc và cột chống tạm khai được (hầm thật có dầm dọc nối các thanh chống và cột chống tạm, bản 16/12/2026 chiều) | Lực thanh chống theo (7-15): P = 1,1·q·(l₁ + lₙ)/2 (tr. 57, đọc trên ảnh) [ĐÃ XÁC MINH]; sơ đồ vành đai hẫng là [GIẢ THIẾT] |
| **V6-5** | Số tấm cừ, cọc góc | Theo chu vi hoặc theo số tấm và cọc góc | 2 × ⌈b / bề rộng tấm⌉, không có cọc góc; a và b nhập trực tiếp | Cấu tạo |
| **V6-6** | Ma sát cừ với bê tông bịt đáy, (I13) | C = 2(a + b) | C = 2b | TCVN 10400:2015 (I13), trang PDF 62: C là chu vi khung vây theo tim cừ [ĐÃ XÁC MINH]; lấy 2b là [GIẢ THIẾT] |
| **V6-7** | Đẩy trồi đáy (I4), (I8): bề rộng B | min(a, b) | a (khoảng cách hai hàng cừ) | TCVN 10400:2015 Phụ lục I |
| **V6-8** | Đẩy nổi toàn khối vòng vây (C7) | Chưa tính | Không áp dụng | Điều 7.3.6.2 (tr. 60): chỉ cho vòng vây khép kín [ĐÃ XÁC MINH] |
| **V6-9** | Kiểm cấu tạo khe hở hố với kết cấu | Cả hai phương a, b | Chỉ theo bề rộng a | Điều 7.3.1 mục 1 |

Ghi chú khung chống (V6-4):
- Mô hình khung phẳng: hai vành đai và các thanh chống, tải bằng nhau ngược chiều trên hai vành đai, hệ tự cân bằng nên chỉ khử 3 bậc chuyển vị cứng (tổng phản lực gối bằng 0).
- Thanh chống nối **khớp** với vành đai thì hệ là hình bình hành biến hình theo phương dọc tuyến. Chương trình ghim thêm một chuyển vị để giải được và ghi rõ ở mô tả điều kiện biên. Đây chính là vấn đề ổn định dọc tuyến (Phạm vi chưa tính C16): phải có giằng dọc giữa các thanh chống và ke đỡ vành đai.
- Đối chứng giải tích của vành đai: dầm liên tục gối tại các thanh chống, hai mút hẫng, phương trình ba mômen với mômen hai gối biên bằng -q·c²/2.

### A3. Hai vách không đối xứng (V6-10)

- Vách A là bộ số chính (địa tầng, phụ tải như trước). Vách B khác vách A ở: phụ tải (mỗi dòng phụ tải có cột **Vách**: cả hai, A, B) và **cao độ mặt đất vách B** (`side_b.el_ground`, bỏ trống là như vách A).
- Địa tầng vách B: cắt địa tầng vách A tại mặt đất vách B; mặt đất B cao hơn thì kéo đỉnh lớp trên cùng lên. [GIẢ THIẾT: phần cao hơn có chỉ tiêu của lớp trên cùng]
- Có khác nhau thì chương trình tính **cả hai vách** cho mọi giai đoạn: kiểm lật, độ bền cừ, đáy hố. Bảng tỷ số có dòng "vách A", "vách B".
- **Thanh chống, neo, vành đai, mối hàn kiểm theo phản lực lớn hơn của hai vách** tại từng tầng. Phần chênh in ở nhóm "Hai vách lệch tải" (dòng tham khảo) và ở cảnh báo `hai_vach_lech_tai`.
- Vách tải nhỏ bị ép ngược về phía đất bằng phần chênh: **chương trình không mô hình hóa** (Phạm vi chưa tính C17). Tiêu chuẩn không nêu trường hợp này. [GIẢ THIẾT, anh đồng ý 16/12/2026 (điểm 2)]
- Hai vách giống nhau thì chỉ tính một lần, tên dòng như vòng vây.

### A4. Trình tự hầm: tháo tầng chống với gối chèn hoặc mặt đắp trả (V6-11)

- TCVN 11815 Điều 7.3.2.1 (tr. 50) yêu cầu kiểm cả "trong quá trình đắp đất lại và tháo hệ giằng chống" nhưng không cho sơ đồ tính. [ĐÃ XÁC MINH]
- Người dùng khai: đỉnh bản đáy (ô "Cao độ đỉnh bệ", gối chèn thấp nhất) và danh sách **cao độ các gối chèn hoặc mặt đắp trả phía trên** (`footing.wedge_els`, ví dụ "-1,5; 0,8").
- Chế độ tự sinh: sau giai đoạn đào cuối, tháo từng tầng chống **từ dưới lên, kể cả tầng trên cùng**. Chỉ tháo tầng nào đã có gối chèn nằm dưới nó; gặp tầng không có gối chèn bên dưới thì dừng.
- Gối chèn và mặt đắp trả: gối tì một chiều (như "gối chèn bệ" của khung v1.5), đặt tại cao độ khai. [GIẢ THIẾT: đất đắp trả hoặc vật chèn giữa kết cấu và cừ đủ cứng để làm gối]
- Giai đoạn có gối chèn:
  - **Có kiểm lật**, gối chèn là điểm tựa như tầng chống (trục quay tại điểm tựa thấp nhất). Vòng vây trụ cầu ở bản cũ bỏ qua kiểm lật khi đã chèn bệ; với hố hầm không có bịt đáy thì em không bỏ.
  - Gối dưới của dầm cừ vẫn theo quy tắc t/2 (7.3.4.3, 7.3.5.3), kể cả khi đã tháo hết tầng chống.
  - Đã có gối chèn thì dầm là nhiều nhịp: **không áp (7-14)**.
  - Chiều cao thấm h_B của Sơ đồ 1 lấy theo tổng số điểm tựa (tầng chống cộng gối chèn).
- Chế độ sửa tay: ô "Gối chèn bệ" của giai đoạn lấy mọi gối chèn nằm dưới tầng chống cao nhất đã tháo ở giai đoạn đó.

### A5. Phạm vi chưa tính của dạng hố 2 hàng cừ

Giữ C1 đến C14, đổi C7 thành "không áp dụng", đổi lời C8, thêm:

| Mã | Hạng mục | Lý do |
|---|---|---|
| C15 | Tường cừ chắn đầu đốt, mái đất đầu hố | Coi hai đầu hở; phải kiểm riêng |
| C16 | Ổn định dọc tuyến của hệ chống | Chỉ cảnh báo cấu tạo, không tính |
| C17 | Vách tải nhỏ bị ép ngược về phía đất | Không mô hình hai tường nối qua thanh chống với lò xo đất |
| C18 | Áp dụng mục 7.3 cho hố không phải trụ cầu | Áp dụng tương tự, hồ sơ phải ghi rõ |

Vẫn chưa tính (C5, có sẵn từ khung v1.3, đặc biệt đáng chú ý với hầm cạnh đường đang khai thác): Điều 7.3.6.2 (tr. 59-60) quy định khi gần nhà và công trình không cho phép lún nền thì áp lực đất lấy như **áp lực ở trạng thái tĩnh** và thanh chống phải nén trước bằng lực tính toán. Chương trình tính áp lực chủ động. [ĐÃ XÁC MINH điều khoản]

### A5b. Quyết định chiều 16/12/2026

- **V6-12 (B-1, áp mọi dạng hố):** B₁ trong (I4) TCVN 10400 = min(B/√2; T) theo Hình I1, I2; không theo chữ (B/2)^0,5 của phần lời. B là bề rộng hố (dạng chữ nhật: cạnh ngắn; hố 2 hàng cừ: khoảng cách hai hàng). Bộ T11 không đổi vì T (bề dày lớp sét dưới đáy hố) chi phối. [NGƯỜI DÙNG KHAI, anh chốt 16/12/2026]
- **V6-13 (B-3):** giữ nguyên: vòng vây ở giai đoạn chèn bệ còn một tầng chống vẫn áp (7-14). [anh chốt 16/12/2026]
- **V6-14 (đất phía trong hố đã xử lý, áp mọi dạng hố):** lớp đất khai thêm `in_phi`, `in_c`, `in_gamma`, `in_gamma_dn` (cột "φ trong, c trong, γ trong, γ_đn trong" ở bảng lớp đất; bỏ trống là như phía ngoài). Chương trình dùng các số này cho **áp lực bị động và ứng suất đứng phía trong hố** (mọi cao độ dưới đáy đào của từng giai đoạn thuộc lớp đó); áp lực chủ động phía ngoài giữ số liệu lớp. Số quy đổi do người dùng khai (ví dụ cọc CDM quy đổi theo tỷ lệ diện tích a = A_c/A_n: φ, c, γ lấy trung bình trọng số). TCVN 11815 không có quy đổi này; chương trình không tự quy đổi, không kiểm cường độ thân cọc, cắt trượt, chiều dài và vị trí vùng xử lý (Phạm vi chưa tính C9). Bảng thuyết minh và Excel thêm một dòng lớp "đã xử lý, phía trong hố" cho lớp đó. [NGƯỜI DÙNG KHAI] và [GIẢ THIẾT]. Đã giải lại độc lập (`kiem_doc_lap_dam_cu.py`).

### A6. Giới hạn của bản cài này

- Sơ đồ, biểu đồ, bảng chi tiết, thuyết minh Excel và tệp MCT dầm cừ là của **vách A**. Số vách B có trong bảng tỷ số và `tong_hop.json` (`vach_B`).
- Kịch bản thi công tự sinh dùng lại ba kịch bản của vòng vây. Trình tự riêng của hầm (đổ tường từng đợt, tháo chống xen kẽ) khai bằng chế độ sửa tay.
- Các nhãn "bệ trụ" ở màn nhập giữ nguyên chữ; với hố hầm: cạnh a của bệ là bề rộng ngoài kết cấu, đỉnh bệ là đỉnh bản đáy.

---

## PHẦN B. CHỜ ANH QUYẾT

| # | Việc | Hiện trạng trong v2.2 | Em đề xuất |
|---|---|---|---|
| B-1 (ĐÃ CHỐT 16/12/2026 chiều: theo hình, V6-12; dòng 2.3h bỏ) | **B₁ trong (I4), TCVN 10400:2015 Phụ lục I.** Phần chữ (số in tr. 57, trang PDF 58): "Chọn giá trị nhỏ trong (B/2)^0,5 và T". Hình I1 cùng trang ghi B/√2 ở 3 chỗ; Hình I2 (trang PDF 59) cũng B/√2. Em đã phóng ảnh 290 dpi ngày 16/12/2026: bản gốc tự lệch. | Kết luận theo **chữ** (như các bản trước, T11 không đổi). Riêng dạng `strip` có thêm dòng tham khảo "2.3h" tính theo hình. | Theo **hình** (B/√2): (B/2)^0,5 không có thứ nguyên chiều dài, B/√2 khớp sơ đồ Terzaghi mà tiêu chuẩn dẫn, và là phía an toàn. Nếu anh chọn theo hình thì áp cho mọi dạng hố; T11 sẽ đổi mốc hồi quy ở dòng 2.3. |
| B-2 (MỘT PHẦN: ca HK1 thật, mục D2) | **Bộ số thật.** Ca thử hiện tại là số giả định để thử chức năng, không phải số dự án. | `mau/20261216_Thu_chuc_nang_ho_2_hang_cu.json` | Anh cho em một hồ sơ đốt hầm hoặc cống hộp thật (bản vẽ biện pháp, địa chất) để làm ca mốc hồi quy. |
| B-3 (ĐÃ CHỐT 16/12/2026 chiều: giữ nguyên, V6-13) | **(7-14) ở giai đoạn chèn bệ của vòng vây (bản cũ).** Giai đoạn "đổ bệ, chèn khe, tháo tầng chống" mà còn đúng một tầng chống thì chương trình vẫn áp M = M_B + 0,75·M_m, dù dầm đã có thêm gối chèn (nhiều nhịp). Với dạng `strip` em đã không áp. | Vòng vây: giữ như cũ để T11 không đổi. | Anh quyết có bỏ (7-14) ở giai đoạn này của vòng vây không. Bỏ thì thiên an toàn hơn và mốc hồi quy T11 có thể đổi. |

Chỗ lệch khác trong bản gốc TCVN 10400 Phụ lục I (đã ghi vào trang kho, không ảnh hưởng chương trình): mẫu số (I4) in thiếu H₁ so với (I5); (I1) lệch (I5).

---

## PHẦN C. GIẢ THIẾT MỚI IN VÀO HỒ SƠ (chỉ khi chọn dạng hố 2 hàng cừ)

| Nội dung | Căn cứ | Nhãn |
|---|---|---|
| Tường cừ tính theo 1 m dài như vòng vây; không giảm t; m độ bền cừ = 1,0; C = 2b | TCVN 11815 7.3.4.1, 7.3.5.2, 7.3.2.10; TCVN 10400 (I13) | [ĐÃ XÁC MINH] điều khoản; áp dụng tương tự là [NGƯỜI DÙNG KHAI] |
| Hai vành đai dọc, thanh chống một phương, hai đầu vành đai hẫng tự do; lực thanh chống theo (7-15) | (7-15); sơ đồ hẫng của khung v1.6 | [GIẢ THIẾT, anh đồng ý 16/12/2026] |
| Hai vách khác nhau: tính riêng, hệ chống kiểm theo phản lực lớn hơn | Tiêu chuẩn không nêu | [GIẢ THIẾT, anh đồng ý 16/12/2026] |
| Gối chèn hoặc mặt đắp trả là gối tì một chiều, là điểm tựa khi kiểm lật; có gối chèn thì không áp (7-14) | 7.3.2.1 yêu cầu kiểm, không cho sơ đồ | [GIẢ THIẾT, anh đồng ý 16/12/2026] |
| B₁ trong (I4) = min(B/√2; T) theo hình | TCVN 10400 Phụ lục I, chữ và hình lệch nhau | [NGƯỜI DÙNG KHAI] anh chốt 16/12/2026 |
| Đất phía trong hố đã xử lý (quy đổi CDM) dùng cho áp lực bị động và ứng suất đứng phía trong | Số quy đổi do người dùng khai; TCVN 11815 không có quy đổi CDM | [NGƯỜI DÙNG KHAI] và [GIẢ THIẾT] |

---

## PHẦN D. KIỂM CHỨNG (16/12/2026)

Ca thử: `mau/20261216_Thu_chuc_nang_ho_2_hang_cu.json` (số giả định): hố 8 × 20 m, 2 tầng chống, 5 thanh chống mỗi tầng, hai vách lệch tải và lệch mặt đất 0,5 m, gối chèn tại -4,50 và -1,50 m, 5 giai đoạn.

- **Không làm lệch vòng vây:** T11 khớp 5 mốc hồi quy của v2.1; toàn bộ `tong_hop.json` (60 dòng, 7 giai đoạn) và 10 tệp MCT của v2.2 trùng v2.1.
- **Áp lực và dầm cừ:** 5 giai đoạn × 2 sơ đồ × 2 vách = 20 trường hợp, giải lại bằng phương pháp lực (có phụ tải băng Phụ lục D, địa tầng vách B, gối chèn, gối tì một chiều): 20 trên 20 khớp, lệch M không quá 0,06% (`kiem/kiem_doc_lap_dam_cu.py`, đã mở rộng). Biến thể có bịt đáy: 24 trên 24.
- **Khung chống:** mômen mút hẫng vành đai trùng q·c²/2 (T2: q = 16,74 T/m, c = 2 m, M = 33,48 T.m); tổng lực thanh chống bằng q·b; tổng phản lực gối bằng 0 kể cả khi thanh chống đặt lệch. FEM so với dầm liên tục hẫng: mômen vành đai trùng, lực thanh chống lệch dưới 1% (đặt đều), dưới 10% ở thanh lực nhỏ khi đặt lệch và nối cứng.
- **Thanh chống, cấu kiện khung, mối hàn:** 4; 68; 40 phép kiểm khớp trong 0,2% (`kiem/kiem_doc_lap_khung_han.py`).
- **Tệp MCT:** khung chống 2 tệp, lệch dưới 1·10⁻⁹; dầm cừ 5 tệp, lệch M dưới 1·10⁻³.
- **Excel thuyết minh:** Excel thật tính lại 152 công thức (190 khi có bịt đáy), 0 lỗi, 0 lệch.
- **Các nhánh đã thử trong chương trình, không lỗi:** hai vách giống nhau; thanh chống đặt lệch; thanh chống nối khớp; đáy hố là sét (I4, I8, dòng 2.3h); MNTC cao hơn mặt đất (Bước 0 không đạt); có bịt đáy (C = 2b = 40 m); giai đoạn sửa tay có gối chèn; một tầng chống; đổi dạng hố trên màn nhập.

Chưa kiểm: so với Midas thật.

### D2. Ca hố hầm thật: HK1 giáp HK2A (16/12/2026 chiều)

Nguồn: bảng tính `Bang tinh ho mong HK2A.xlsx` (11/11/2026) trong thư mục `07. Bang tinh` của hồ sơ BPTC hầm kín HK1-HK3B (nút giao Bùi Viện - Lê Hồng Phong). Bộ số (số liệu dự án thật) chỉ lưu trên máy người kiểm, không phát hành qua GitHub: `mau/20261216_HK1_giap_HK2A_ho_2_hang_cu.json`. Gồm 3 tầng chống, cọc CDM quy đổi ở đáy hố, 4 giai đoạn (đào 3 bước, đổ bê tông đáy). Một số số liệu **đọc từ ảnh**, không có ở ô bảng tính: bề rộng hố, vị trí thanh chống dọc đốt (ảnh Midas, sai số ±0,3 m), cột chống tạm.

Kết quả chính: các thư mục `kq_hk1_*` trong `_script_tam\cvt\hk\` của dự án Phương Thành (tệp `tong_hop.md`). Bộ kiểm độc lập: dầm cừ 8 trên 8 (4 trên 4 khi không nước), Excel 304 công thức 0 lệch (biến thể gối đàn hồi 456), gối đàn hồi M, chuyển vị, lực lò xo khớp (kiểm (A.7) không bật), MCT khung và dầm cừ khớp.

Khác biệt phương pháp với bảng tính (không phải lỗi chương trình, người dùng cần biết khi so số): bảng tính (a) không đưa nước ngầm vào áp lực; (b) dùng gối tại điểm cách đáy đào 3,2 m và 8 lò xo chỉ trong 3,2 m đầu, tải cừ cắt ở -12,09; (c) kiểm lật bằng tổng mômen có dấu quanh tầng chống, chương trình theo (7-16), (7-17); (d) chương trình mặc định gối cố định tại t/2 (7.3.5.3) không dùng lò xo.
