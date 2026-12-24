# Phương pháp tính của chương trình (tóm tắt, nguồn: `khung_phuong_phap/`)

Căn cứ: TCVN 11815:2017 mục 7.3 (vòng vây cọc ván thép), TCVN 10400:2015, TCVN 5575:2024 (thanh chống thép), TCVN 10304:2014 Phụ lục A (gối đàn hồi), TCVN 7571-16 (thép H). Khung v1.2 duyệt 06/11/2026; bổ sung v1.3 và v1.4 duyệt 11/11/2026; bổ sung v1.5 duyệt 15/12/2026 (chương trình v2.1); bổ sung v1.6 ngày 16/12/2026 (chương trình v2.2, hố 2 hàng cừ). Nội dung đầy đủ ở năm tệp trong `khung_phuong_phap/`; đây chỉ là bản đồ để đọc kết quả.

## Quyết định của anh Kiều Linh Nghĩa ngày 15/12/2026
- Đây là chương trình kiểm toán: tính đúng theo thông số đầu vào và tiêu chuẩn Việt Nam, đạt hay không đạt đều báo thật; không yêu cầu kết quả phải đạt. Người dùng căn cứ kết quả để điều chỉnh đầu vào.
- Nền yếu của Điều 7.3.2.9 (hệ số giảm W_x: 0,7; 0,8; 1,0) xét theo lớp đất tại đáy đào cuối cùng.
- Khung v1.5, đã cài ở chương trình v2.1:
  - **V5-1:** Sơ đồ 2 của Điều 7.3.2.6 dùng **dung trọng tự nhiên** cho lớp không thấm (nhãn γ ở Hình 7.11b, tr. 54), thay quyết định D1 cũ (γ_đn). Cột nước phía trên làm phụ tải.
  - **V5-2:** áp lực bị động đất dính **giảm lực dính trong 1 m lớp mặt** dưới đáy đào, bậc nhất từ đầy đủ về 0 (Phụ lục D mục 13, tr. 151).
  - **V5-3:** tầng chống, tầng neo, gối chèn bệ là **gối tì một chiều**. Gối có phản lực kéo (trên 0,01 T/m) bị loại rồi giải lại dầm cừ; gối đã loại có R = 0 ở giai đoạn đó.
  - **V5-4:** ví dụ D7 khung v1.3 thay bằng số mới (T11 giai đoạn 1: M = 39,61 T.m, tỷ số 0,651).
- Hai điểm anh đã đồng ý nhưng **chưa cài, chờ xác nhận lại** (khung v1.5 Phần B): chỉ kiểm Sơ đồ 1 ở giai đoạn nước cân bằng; không cộng hiệu nước âm vào vế giữ. Lý do: sau V5-1 tải đảo chiều ở T11 tự hết; nếu cài thêm thì giai đoạn 1 mất tải thật (M từ 39,61 còn 0,04 T.m; tỷ số lật từ 0,976 còn 0,000), hoặc tính như hố đã hút cạn (tỷ số lật 1,811).

## Khung v1.6 (16/12/2026): hố dài 2 hàng cừ song song, `plan_shape = "strip"`
Anh Nghĩa yêu cầu bổ sung cho hố móng đốt hầm (mỗi đốt chỉ có 2 hàng cừ hai bên) và đồng ý 5 điểm đề xuất. Vòng vây chữ nhật, tròn không đổi.
- **Phạm vi:** TCVN 11815 là tiêu chuẩn công trình phụ trợ thi công cầu (Điều 1, tr. 9); dùng mục 7.3 cho hố hầm, cống là áp dụng tương tự, phải ghi trong hồ sơ. Chỉ dùng trên cạn, hai đầu đốt hở.
- **Bỏ ưu đãi của vòng vây khép kín:** không giảm t 10% hoặc 15% (7.3.4.1 tr. 55, 7.3.5.2 tr. 58); m độ bền cừ = 1,0 (7.3.2.10 tr. 52-53).
- **Khung chống:** hai vành đai dọc cạnh b chịu q = 1,1·R, thanh chống một phương, hai đầu vành đai hẫng tự do; lực thanh chống vẫn theo (7-15). Thanh chống nối khớp thì hệ biến hình dọc tuyến: chương trình ghim thêm một chuyển vị để giải và ghi rõ; ổn định dọc tuyến chưa tính (C16).
- **Hai vách:** vách A là số liệu chính; vách B lấy phụ tải có `side` là `B` hoặc bỏ trống và mặt đất `side_b.el_ground` (địa tầng vách A cắt hoặc kéo đỉnh lớp trên cùng). Tính riêng từng vách; thanh chống, neo, vành đai, mối hàn kiểm theo phản lực lớn hơn. Vách tải nhỏ bị ép ngược về phía đất: chưa tính (C17).
- **Tháo chống:** gối chèn và mặt đắp trả (cao độ do người dùng khai) là gối tì một chiều và là điểm tựa khi kiểm lật; có gối chèn thì không áp (7-14); gối dưới vẫn theo t/2. Tháo từ dưới lên, kể cả tầng trên cùng (7.3.2.1 tr. 50 yêu cầu kiểm lúc đắp đất lại và tháo giằng).
- **Đáy hố, bịt đáy:** đẩy trồi lấy B = a; ma sát cừ với bịt đáy lấy C = 2b; đẩy nổi toàn khối không áp dụng.
- **Đã chốt 16/12/2026 chiều:** B₁ của (I4) TCVN 10400 = min(B/√2; T) theo Hình I1, I2 (mọi dạng hố; bản gốc chữ ghi (B/2)^0,5 nhưng hình ghi B/√2, nên lấy theo hình); giữ (7-14) ở giai đoạn chèn bệ của vòng vây.
- **Đất phía trong hố đã xử lý (CDM quy đổi):** lớp đất khai `in_phi`, `in_c`, `in_gamma`, `in_gamma_dn` thì áp lực bị động và ứng suất đứng phía trong hố dùng các số này (phía ngoài giữ số lớp). Số quy đổi do người dùng khai; chương trình không tự quy đổi và không kiểm thân cọc CDM (C9). Hố 2 hàng cừ nay cho khai văng dọc và cột chống tạm.

## Cấu trúc: bốn trục điều kiện, sáu module
Trục: 1 Thủy văn (mực nước thi công, nước trong hố), 2 Địa chất (lớp đất đáy móng), 3 Kết cấu (số tầng chống), 4 Thi công (biện pháp, bịt đáy).
- M1 Áp lực đất, nước (chủ động, bị động, nước ngoài và trong theo các sơ đồ Điều 7.3.2.6).
- M2 Đáy hố: bùng cát, trồi đất (tính một lần cho cả hố).
- M6 Bịt đáy: đẩy nổi, uốn bản (tính một lần cho cả hố).
- M3 Ngàm: chiều sâu đóng cọc t, ổn định lật (7.3.5.3, t tính trước rồi đặt gối tại t/2 dưới đáy đào).
- M4 Độ bền cừ: dầm FEM một chiều, σ = M/W_eff với W_eff = η_w · k_hm · W_x.
- M5 Khung chống: thanh chống, khung mặt bằng FEM, cột chống tạm, mối hàn, neo.

## Hai sơ đồ áp lực trong đất không thấm (Điều 7.3.2.6), kiểm cả hai ở mọi giai đoạn
- **Sơ đồ 1:** dưới mặt lớp không thấm chỉ có áp lực nước thấm vào khe giữa tường và đất, đến độ sâu h_B; không có áp lực đất.
- **Sơ đồ 2:** không có nước trong khe; lớp không thấm gây áp lực ngang tính với γ tự nhiên, cột nước phía trên làm phụ tải. Phía trong hố: nước trong hố tác dụng đến đáy đào; áp lực bị động tính với γ tự nhiên, cột nước trong hố làm phụ tải.
- Kết luận lấy sơ đồ bất lợi. Dầm cừ bao cả hai sơ đồ, mỗi sơ đồ dùng gối t/2 theo t của chính nó.
- Kiểm lật: hiệu áp lực nước ngoài trừ trong (Hình 7.13); hiệu mômen dương vào vế lật, âm vào vế giữ (nhân m). Ở Sơ đồ 2 hiệu âm là áp lực nước thật trong hố.

## Sơ đồ gối của cừ
- Giai đoạn không có tầng chống: công xôn ngàm tại t0 (7.3.3.2).
- Có tầng chống, chưa bịt đáy: gối chốt tại t/2 dưới đáy đào (dầm liên tục, 7.3.4.3 và 7.3.5.3), một tầng thì tổ hợp (7-14).
- Có bịt đáy: gối 0,5 m dưới mặt bê tông bịt đáy (anh chốt).
- **Gối tì một chiều (V5-3):** tầng chống, tầng neo, gối chèn bệ chỉ đỡ cừ dịch vào phía hố. Không loại gối dưới cùng. Khi gối dưới là khớp mà chỉ còn một gối trung gian thì không loại được (hệ biến hình): chương trình giữ nguyên, ghi chú, trình chạy cảnh báo `phan_luc_doi_dau`.
- **Tùy chọn gối đàn hồi** (TCVN 10304 Phụ lục A): lò xo cách nhau s (mặc định 0,4 m) từ đáy hố đến mũi cừ, C_z = k·z/γc, tải = p_a + p_w (bỏ p_p), lò xo chỉ chịu nén, hội tụ theo s/2 ngưỡng 1%, chuyển vị cừ ≤ L/400, áp lực nền (A.7). Cần hệ số k của lớp đất (Bảng A.1); thiếu thì giai đoạn đó dùng gối cố định và ghi "Chưa có căn cứ".

## Đọc bảng kết quả: 4 loại dòng
| Loại | Ý nghĩa | Cách báo |
|---|---|---|
| Kiểm (ĐẠT, KHÔNG ĐẠT) | Có tính, có tỷ số; không đạt khi tỷ số trên 1,000 | Tính vào kết luận |
| Chưa kiểm vì thiếu số liệu | Thiếu ô nhập (f_u thép mối hàn, sức kháng neo, hệ số k) | Không coi là đạt; nêu số liệu còn thiếu |
| Không áp dụng | Điều kiện của phép kiểm không xảy ra (ví dụ đất chồi khi có bịt đáy) | Không tính vào kết luận |
| Tham khảo, khuyến nghị | Ví dụ đẩy trồi (I4) khi đất có φ và đã kết luận theo (I8) | Nêu số, không tính vào kết luận |

Trường hợp riêng (khung v1.3 D14): đẩy trồi đáy không đạt nhưng hố có bịt đáy thì chương trình coi bịt đáy là biện pháp gia cường; dòng ma trận vẫn in tỷ số thật, báo cáo phải nêu cả hai ý.

## Cảnh báo của trình chạy
| Nhãn | Khi nào | Cách báo |
|---|---|---|
| `goi_da_loai` | Một gối bị loại vì phản lực kéo (T11: T1 ở giai đoạn 4, T2 ở giai đoạn 5) | Nêu trong báo cáo: M cừ và phản lực của giai đoạn đó là số sau khi loại; tầng bị loại kiểm với q = 0 ở giai đoạn đó |
| `phan_luc_doi_dau` | Gối kéo nhưng không loại được: gối trung gian cuối cùng, hoặc gối dưới cùng (T11 giai đoạn 2: T1 kéo 0,53 T/m ở Sơ đồ 2) | Nêu trong báo cáo, đề nghị kỹ sư xem sơ đồ gối; chương trình kiểm theo trị tuyệt đối |
| `tai_dao_chieu` | Sơ đồ chi phối có hợp lực tải hướng ra phía đất. Từ v2.1 chỉ còn xảy ra khi đất sét cứng (áp lực chủ động bằng 0) mà trong hố còn nước | Giữ nguyên số, chép cảnh báo, nêu M của sơ đồ còn lại, đề nghị kỹ sư xem trước khi coi là không đạt thật. Không tự loại khỏi kết luận |
| `vo_cung`, `goi_dan_hoi` | Tỷ số vô cùng; lò xo không ổn định, chưa hội tụ, thiếu k | Chép nguyên văn |
| `hai_vach_lech_tai` | Hố 2 hàng cừ, phản lực một tầng chống ở hai vách khác nhau | Nêu hai trị và phần chênh; thanh chống, vành đai đã kiểm theo trị lớn; nhắc C17 (vách tải nhỏ bị ép ngược về phía đất chưa tính) |

## Nhãn nguồn số liệu
`[ĐÃ XÁC MINH]` có văn bản gốc; `[NGƯỜI DÙNG KHAI]` anh chốt hoặc cung cấp; `[GIẢ THIẾT]` em đặt, chờ duyệt; `[CẦN KIỂM TRA]` chưa chắc; "Chưa có căn cứ" khi tiêu chuẩn hay hồ sơ không có số.

## Giới hạn đã biết
- Dầm cừ không có tải dọc trục (N = 0).
- Khung chống mặt bằng giải đàn hồi, chưa nhân hệ số ổn định φ trong biểu đồ σ; kiểm nén uốn (η, φ) tách riêng.
- Vòng vây: giai đoạn đắp đất lại và tháo tầng chống trên cùng chưa mô hình hóa (Trục 4); cần kiểm riêng. Hố 2 hàng cừ: đã tính tháo đến hết tầng chống với gối chèn do người dùng khai; trình tự đổ tường từng đợt khai bằng giai đoạn sửa tay.
- Hố 2 hàng cừ: sơ đồ, biểu đồ, thuyết minh Excel và MCT dầm cừ chỉ của vách A; số vách B ở bảng tỷ số và `tong_hop.json`. Chưa tính tường chắn đầu, mái đất đầu hố (C15).
- Biến dạng cắt của thanh không xét (dầm Euler); Midas mặc định có xét nên phải đặt `bSD = NO`.
- Mỗi giai đoạn giải độc lập trên cừ chưa biến dạng (không cộng dồn nội lực giữa các giai đoạn). Gối tì một chiều cũng xét riêng từng giai đoạn: không xét khe hở còn lại từ giai đoạn trước.
- Độ bền cấu kiện khung theo (104) lấy n = 1, c = 1 (Bảng E.1 chưa số hóa), thiên an toàn.
- Bảng Excel "theo mẫu T11-T12" (nút "Xuất file Excel Master" trong chương trình, không phải `thuyet_minh.xlsx` của trình chạy) có lỗi sẵn từ v2.0, chưa sửa: bảng thanh chống dùng công thức gộp cũ nên ô kết luận tính lại có thể khác chương trình; ô FS của Sơ đồ 1 chia cho 0 khi M1 = 0; hai ô bịt đáy lệch 1,1%. Hồ sơ dùng `thuyet_minh.xlsx`.

## Kiểm độc lập ca hố 2 hàng cừ (16/12/2026, chương trình v2.2, số giả định)
- T11 trên v2.2 trùng v2.1: 5 mốc hồi quy, toàn bộ `tong_hop.json`, 10 tệp MCT.
- Dầm cừ: 5 giai đoạn x 2 sơ đồ x 2 vách = 20 trường hợp khớp, lệch M không quá 0,06% (có phụ tải băng, địa tầng vách B, gối chèn); có bịt đáy 24 trên 24.
- Khung: mômen mút hẫng vành đai trùng q·c²/2; tổng phản lực gối bằng 0; lực thanh chống FEM so với dầm liên tục hẫng lệch dưới 1% khi đặt đều.
- 4 phép kiểm thanh chống, 68 cấu kiện khung, 40 mối hàn khớp trong 0,2%; MCT khung lệch dưới 1·10⁻⁹; Excel 152 công thức 0 lệch.

## Kiểm độc lập đã làm (15/12/2026, chương trình v2.1, bộ T11 và hai ca gối đàn hồi)
- Áp lực và dầm cừ: 7 giai đoạn x 2 sơ đồ, giải bằng phương pháp lực có gối tì một chiều, lệch M dưới 0,06%, cùng danh sách gối bị loại (`kiem/kiem_doc_lap_dam_cu.py`).
- Kiểm lật giai đoạn 1: tính lại bằng hai cách tích phân ra M1 = 1669,86 T.m, Mg = 1801,62 T.m, FS = 1,0250, trùng chương trình.
- Thép: Bảng D.3 TCVN 5575:2024 khớp bản PDF 416 trên 416 ô; 11 phép kiểm thanh chống, 718 phép kiểm cấu kiện khung, 252 mối hàn, 12 đoạn cột chống tạm khớp trong 0,2% (`kiem/kiem_doc_lap_khung_han.py`). Chưa tự lập φ_b (Phụ lục F) và c_max (D.6): 416 trên 718 phép kiểm khung có dùng tới, lấy số của chương trình; các mục cấu kiện khung không đạt của T11 đều do (104) chi phối nên không phụ thuộc hai hệ số này.
- Gối đàn hồi: 12 trường hợp (8 trường hợp có loại gối kéo) khớp trong 1%; bộ giải kiểm tự so với nghiệm giải tích dầm trên nền Winkler (`kiem/kiem_doc_lap_goi_dan_hoi.py`).
- Tệp MCT: dầm cừ 7 tệp giải lại từ nội dung tệp, lệch M chi phối dưới 1·10⁻³ (`kiem/kiem_mct_cu.py`); khung chống 3 tệp, lệch dưới 1·10⁻⁸ (`kiem/kiem_mct.py`).
- Excel thuyết minh: Excel thật tính lại 294 công thức, 0 lỗi, 0 lệch (`kiem/kiem_excel_com.py`).
