# Bộ agent kiểm toán hố móng CVT, v1.3 (16/12/2026)

Gói tự chứa để kiểm toán **vòng vây cọc ván thép và hố móng** của công ty (PKTTC, Phương Thành): chương trình tính (HTML một tệp, chạy offline), khung phương pháp đã duyệt, trình chạy dòng lệnh cho agent, bộ kiểm chứng, số liệu mẫu và định nghĩa agent cùng skill. Mọi con số do chương trình tính; agent đọc, kiểm hợp lý và báo cáo.

**Nguyên tắc (anh Kiều Linh Nghĩa chốt 15/12/2026):** đây là chương trình kiểm toán. Tính đúng theo thông số đầu vào và tiêu chuẩn Việt Nam, đạt hay không đạt đều báo thật; không có yêu cầu kết quả phải đạt. Người dùng căn cứ kết quả để tự điều chỉnh đầu vào rồi chạy lại.

## Trong gói

| Thư mục, tệp | Nội dung |
|---|---|
| `chuong_trinh/20261216_KiemToanVongVay_CVT_v2.2.html` | Chương trình (mở bằng trình duyệt, không cần mạng). Tab Hướng dẫn, Đầu vào, Kết quả, Thuyết minh, Mô hình, 3D. Bản v2.2 = v2.1 (khung v1.5) cộng dạng mặt bằng "hố dài 2 hàng cừ song song" (khung v1.6). Vòng vây chữ nhật, tròn tính y như v2.1. |
| `chay_kiem_toan.py` | Chạy chương trình không cần mở tay: nạp JSON, so tệp vào với số liệu chương trình thực dùng, tính, ghi tổng hợp tách 4 loại dòng, cảnh báo hợp lý, so với lần chạy trước, MCT Midas, Excel thuyết minh, hồi quy. |
| `khung_phuong_phap/` | Khung phương pháp tính v1.2 (duyệt 06/11/2026), bổ sung v1.3 và v1.4 (duyệt 11/11/2026), bổ sung v1.5 (duyệt 15/12/2026), bổ sung v1.6 hố 2 hàng cừ (anh đồng ý 5 điểm đề xuất 16/12/2026; Phần B chờ anh quyết). |
| `kiem/` | Hồi quy: `hoi_quy_T11.js` (5 mốc). Tính lại độc lập: `kiem_doc_lap_dam_cu.py` (áp lực, dầm cừ, gối tì một chiều), `kiem_doc_lap_khung_han.py` (thanh chống, cấu kiện khung, mối hàn, cột chống tạm; dùng `bang_D3_tcvn5575_2024.json` đọc từ PDF tiêu chuẩn), `kiem_doc_lap_goi_dan_hoi.py` (gối đàn hồi). Độ nhạy: `quet_thong_so.py`. Midas và Excel: `kiem_mct.py`, `kiem_mct_cu.py`, `so_midas_khung.py`, `doi_soat_xlsx.py`, `kiem_excel_com.py`. |
| `mau/` | `20261215_T11_mac_dinh_v2.1.json` (bộ số mặc định T11, đọc lại được bằng `--config`), `20261216_Thu_chuc_nang_ho_2_hang_cu.json` (ca THỬ CHỨC NĂNG dạng hố 2 hàng cừ, SỐ GIẢ ĐỊNH, không phải số dự án, không dùng cho hồ sơ), `Mau_KiemToan_NinhCo_T11_T12.json` (mẫu cũ, có trường chương trình đã bỏ: chỉ chạy với `--chap-nhan-khac`), `20261215_ThuyetMinh_T11_Excel.xlsx`, `mct/` (10 tệp của v2.1 kèm `dump_dam_cu.json`, `dump_khung.json`; hai tệp `20261111_*_thu.mct` là mẫu định dạng lò xo và khớp góc từ v2.0, số liệu không còn là kết quả hiện hành). |
| `agent/` | Bản sao của agent `ky-su-kiem-toan-ho-mong-cvt.md` và skill `kiem-toan-ho-mong-cvt/` (kèm `references/phuong-phap.md`, `thong-so.md`, `midas.md`). Bản nguồn nằm ở `agents/` và `skills/` tại gốc Kuro; Kuro tự chép vào brain khi khởi động. |
| `_backup/` | Bản trước mỗi lần sửa và `_log.md` (chỉ có trên máy sửa, không đưa lên kho mã). |

## Chạy nhanh
Cần Python 3, `pip install playwright numpy`, Chromium hoặc Edge (`python -m playwright install chromium` nếu chưa có).
```bash
python chay_kiem_toan.py --out ket_qua                                   # bộ mặc định T11
python chay_kiem_toan.py --config du_an.json --out kq_v1                 # dự án khác (JSON xuất từ chương trình)
python chay_kiem_toan.py --config du_an_v2.json --out kq_v2 --so-voi kq_v1   # chạy lại sau khi chỉnh, có bảng trước và sau
python chay_kiem_toan.py --config du_an.json --out kq --chap-nhan-khac   # chấp nhận các chỗ chương trình tự bù, tự ghi đè
python chay_kiem_toan.py --hoi-quy                                       # 5 mốc hồi quy, thoát 1 nếu lệch
python chay_kiem_toan.py --config du_an.json --khung-json T2:4 --khong-excel --khong-mct --out kq   # số khung chống để so Midas
python kiem/quet_thong_so.py --config du_an.json --out quet              # đo độ nhạy từng thông số (T11: khoảng 1,5 phút)
```
Mã thoát của `chay_kiem_toan.py`: 0 chạy xong; 1 hồi quy lệch; 2 DỪNG vì tệp vào khác số liệu chương trình thực dùng.
Kết quả: `tong_hop.md`, `tong_hop.json`, `so_lieu_thuc_dung.json`, `doi_chieu_dau_vao.md`, `so_sanh.md` (khi có `--so-voi`), `mct/` (tệp MCT và hai tệp dump), `thuyet_minh.xlsx`, `ghi_chu.txt`. Dự án mới: mở HTML, nhập ở tab Đầu vào, menu Công cụ, "Xuất JSON", rồi dùng `--config`.

Tính lại độc lập trên một thư mục kết quả bất kỳ:
```bash
python kiem/kiem_doc_lap_dam_cu.py kq [--them clay2d] [--hai-chieu] [--chi-tiet]
python chay_kiem_toan.py --config du_an.json --out kq --chi-tiet && python kiem/kiem_doc_lap_khung_han.py kq
python kiem/kiem_doc_lap_goi_dan_hoi.py kq          # khi bộ số bật gối đàn hồi;  --tu-kiem để kiểm riêng bộ giải
python kiem/kiem_mct_cu.py kq/mct/<tệp DamCu_GD4>.mct 3     # giải lại tệp MCT dầm cừ giai đoạn 4 (chỉ số tính từ 0)
python kiem/kiem_mct.py kq/mct/<tệp KhungChong_T2>.mct T2   # giải lại tệp MCT khung chống tầng T2
python kiem/kiem_excel_com.py kq/thuyet_minh.xlsx           # Excel thật tính lại mọi công thức (cần Excel)
```

## Thay đổi ở v1.3 (16/12/2026): chương trình v2.2, khung v1.6 (hố dài 2 hàng cừ song song)
Anh Nghĩa yêu cầu bổ sung trường hợp hố móng khi thi công hầm dài nhiều đốt (một đốt chỉ có 2 hàng cừ hai bên) và đồng ý 5 điểm đề xuất ngày 16/12/2026. Chi tiết ở `khung_phuong_phap/20261216_..._v1.6_BoSung_Ho2HangCu.md`.
1. **Dạng mặt bằng thứ ba** `geometry.plan_shape = "strip"`: `pit_a` là khoảng cách tim hai hàng cừ, `pit_b` là chiều dài đốt, hai đầu hở. Chỉ dùng trên cạn (MNTC cao hơn mặt đất thì Bước 0 báo không đạt).
2. Bỏ ưu đãi của vòng vây khép kín: không giảm t 10% hoặc 15% (7.3.4.1, 7.3.5.2), m độ bền cừ = 1,0 (7.3.2.10); ma sát cừ với bịt đáy lấy C = 2b; đẩy trồi lấy B = a.
3. Khung chống: hai vành đai dọc, thanh chống một phương, hai đầu vành đai hẫng tự do; không có văng dọc, thanh chéo góc, cọc góc.
4. **Hai vách khác nhau** (cột "Vách" của từng phụ tải: `surcharges[].side` = `A`, `B` hoặc bỏ trống; `side_b.el_ground`): tính riêng từng vách, bảng tỷ số có dòng "vách A", "vách B"; thanh chống, vành đai kiểm theo phản lực lớn hơn; cảnh báo `hai_vach_lech_tai`.
5. **Tháo tầng chống đến hết** với gối chèn hoặc mặt đắp trả (`footing.el_top` là đỉnh bản đáy, `footing.wedge_els` là các cao độ phía trên): gối tì một chiều, có kiểm lật, không áp (7-14).
6. Phạm vi chưa tính của dạng này: C7 không áp dụng, thêm C15 (tường chắn đầu, mái đất đầu hố), C16 (ổn định dọc tuyến hệ chống), C17 (vách tải nhỏ bị ép ngược), C18 (áp dụng tương tự TCVN 11815 cho hố không phải trụ cầu).
7a. **Chiều 16/12/2026, anh chỉ đạo:** B₁ của (I4) theo Hình I1 (B/√2, áp mọi dạng hố; T11 không đổi); giữ (7-14) ở giai đoạn chèn bệ của vòng vây; lấy số liệu từ bảng tính hầm kín HK1-HK3B (tệp số liệu dự án thật chỉ lưu trên máy người kiểm, không phát hành qua GitHub).
7b. **Đất phía trong hố đã xử lý (CDM quy đổi):** lớp đất khai thêm `in_phi`, `in_c`, `in_gamma`, `in_gamma_dn`; dùng cho áp lực bị động và ứng suất đứng phía trong hố (cột "φ trong, c trong, γ trong, γ_đn trong"). Số quy đổi do người dùng khai.
7c. Dạng hố 2 hàng cừ nay cho khai văng dọc và cột chống tạm (hầm thật có dầm dọc DD-H300 và cột chống tạm).
7d. Sửa công thức Excel H0 (cột nước đến mặt bịt đáy) về không âm khi MNTC thấp hơn mặt bịt đáy, như hàm tính.
7. Trình chạy: `tong_hop.json` có `hai_vach`, `vach_B` từng giai đoạn, `phan_luc_chi_phoi`; `kiem/kiem_doc_lap_dam_cu.py` nay tính được phụ tải băng Phụ lục D (trừ loại `ray`), vách B và gối chèn.
8. Xác minh tiêu chuẩn 16/12/2026 và đã ghi vào kho chung: TCVN 11815 Điều 1, 7.3.2.1, 7.3.4.1, 7.3.5.2 đến 7.3.5.4, 7.3.6.1, 7.3.6.2, (7-14), (7-15); TCVN 10400 Phụ lục I (I1) đến (I5), (I10) đến (I15), Hình I1, I2.

## Thay đổi ở v1.2 (15/12/2026): chương trình v2.1, khung v1.5
Anh Nghĩa duyệt ngày 15/12/2026 ("Đồng ý các đề xuất của em"). Chi tiết và số so sánh ở `khung_phuong_phap/20261215_..._v1.5_BoSung.md`.
1. **Sơ đồ 2 của Điều 7.3.2.6 dùng γ tự nhiên** cho lớp không thấm (nhãn γ ở Hình 7.11b TCVN 11815:2017), thay quyết định D1 cũ (γ_đn).
2. **Áp lực bị động đất dính giảm lực dính trong 1 m lớp mặt** dưới đáy đào (Phụ lục D mục 13).
3. **Gối tì một chiều:** tầng chống, tầng neo, gối chèn bệ có phản lực kéo bị loại khỏi sơ đồ rồi giải lại dầm cừ; cảnh báo `goi_da_loai`. Gối kéo không loại được thì cảnh báo `phan_luc_doi_dau`.
4. Ví dụ D7 của khung v1.3 thay số mới (T11 giai đoạn 1: M = 39,61 T.m, tỷ số 0,651).
5. Trình chạy: ghi thêm `mct/dump_dam_cu.json`, `mct/dump_khung.json` để kiểm tệp MCT trên mọi bộ số; 5 mốc hồi quy mới.
6. **Chưa cài, chờ anh xác nhận lại** (khung v1.5 Phần B): chỉ kiểm Sơ đồ 1 ở giai đoạn nước cân bằng; không cộng hiệu nước âm vào vế giữ. Sau mục 1, tải đảo chiều ở T11 tự hết; cài thêm hai điểm này thì giai đoạn 1 mất tải thật (M từ 39,61 còn 0,04 T.m) hoặc tính như hố đã hút cạn (tỷ số lật 1,811).

Kết quả chạy bằng chương trình v2.0 không so thẳng được với v2.1: hồ sơ đang lập dở phải chạy lại.

## Thay đổi ở v1.1 (15/12/2026)
1. So tệp vào với số liệu chương trình thực dùng. Chương trình tự ghi đè (W_x, I_x, R, k, m, η_w, cao độ bịt đáy...) hoặc tự bù trường thiếu thì trình chạy liệt kê từng chỗ và DỪNG (mã 2), trừ khi có `--chap-nhan-khac`. Luôn ghi `so_lieu_thuc_dung.json` và mã SHA-256 của tệp vào, số liệu thực dùng, chương trình.
2. `tong_hop.md` tách 4 loại dòng (kiểm; chưa kiểm vì thiếu số liệu; không áp dụng; tham khảo, khuyến nghị), thêm cột giá trị tính và giới hạn, điều khoản, lý do, bảng hệ số thực dùng, bảng giai đoạn (sơ đồ, gối, phản lực, M từng sơ đồ).
3. `--so-voi`: bảng số liệu vào đã đổi, mục đổi trạng thái, mục đổi tỷ số.
4. Cảnh báo hợp lý: tải đảo chiều, phản lực gối đổi dấu, tỷ số vô cùng, gối đàn hồi không ổn định hoặc chưa hội tụ.
5. In danh mục phạm vi chưa tính (C1 đến C14) và giả thiết đang dùng, lấy thẳng từ chương trình.
6. Ba script tính lại độc lập và script quét độ nhạy thông số.
7. Agent và skill: nguyên tắc kiểm toán, vòng điều chỉnh thông số, khuôn báo cáo mới, bảng thông số.

## Phiên bản và kiểm
- Chương trình v2.2 = v2.1 cộng khung v1.6. Bộ T11 (vòng vây chữ nhật) của v2.2 trùng v2.1: 5 mốc hồi quy, toàn bộ `tong_hop.json` và 10 tệp MCT.
- Ca thử chức năng hố 2 hàng cừ (số giả định, 16/12/2026): dầm cừ 20 trên 20 trường hợp khớp (5 giai đoạn x 2 sơ đồ x 2 vách, lệch M không quá 0,06%); biến thể có bịt đáy 24 trên 24; mômen mút hẫng vành đai trùng q·c²/2, tổng phản lực gối khung bằng 0; 4 phép kiểm thanh chống, 68 cấu kiện khung, 40 mối hàn khớp trong 0,2%; MCT khung lệch dưới 1·10⁻⁹, MCT dầm cừ lệch M dưới 1·10⁻³; Excel thật tính lại 152 công thức (190 khi có bịt đáy), 0 lỗi, 0 lệch.
- Chương trình v2.1 = v2.0 (gối đàn hồi TCVN 10304 Phụ lục A, tab Hướng dẫn, xuất Midas, bộ biểu đồ dầm cừ, bảng nội lực CSV) cộng khung v1.5.
- Bộ mặc định T11: hồi quy `tong_hop cbede7aa`, `chi_tiet 2a1117c8`, `khung_mat_bang c8e4a9f2`, `thuyet_minh_cu 7ad96c86`, `ty_so_40 db8ca97a`; `chay_kiem_toan.py --hoi-quy` in `KHỚP 5 mốc`. 60 dòng: 55 mục kiểm (49 đạt, **6 không đạt**), 1 chưa kiểm vì thiếu f_u, 2 không áp dụng, 1 tham khảo, 1 khuyến nghị; 3 cảnh báo hợp lý. Các mục không đạt là kết quả đúng của bộ số mẫu, không phải lỗi. So với v2.0 (44 đạt, 11 không đạt): 5 mục đổi sang đạt, 24 mục đổi tỷ số.
- Tính lại độc lập 15/12/2026 trên v2.1: dầm cừ 14 trên 14 trường hợp khớp (lệch M dưới 0,06%, cùng gối bị loại); kiểm lật giai đoạn 1 tính lại bằng hai cách ra M1 = 1669,86 và Mg = 1801,62 T.m; Bảng D.3 TCVN 5575:2024 khớp bản PDF 416 trên 416 ô; 11 phép kiểm thanh chống, 718 cấu kiện khung, 252 mối hàn, 12 đoạn cột chống tạm khớp trong 0,2%; gối đàn hồi 12 trường hợp khớp trong 1%.
- Tệp MCT: giải lại độc lập từ nội dung tệp, khung chống lệch dưới 1·10⁻⁸, dầm cừ lệch M chi phối dưới 1·10⁻³. Tệp đặt `bSD = NO` (không biến dạng cắt) để Midas ra đúng số của chương trình.
- Excel thuyết minh T11: Excel thật tính lại 294 công thức, 0 lỗi, 0 lệch.

## Chưa kiểm hoặc cần anh quyết
1. Hai điểm ở mục 6 của "Thay đổi ở v1.2": chờ anh xác nhận rút hay vẫn cài.
2. Chưa tự lập độc lập: φ_b (TCVN 5575:2024 Phụ lục F) và c_max (D.6); bộ ca chuẩn có đáp số tính tay cho các nhánh khác T11 (đất rời, hố khô, không tầng chống). Khung v1.5 mới thử trên T11 (toàn đất không thấm) và hai bộ gối đàn hồi.
3. Trên Midas thật chưa thử: `*FRAME-RLS` (chiều nhả khớp), quy ước góc xoay ván nằm, ván đứng, tiết diện kép dạng hộp. Tiết diện dầm cừ trong MCT là hình vuông tương đương: M, V, chuyển vị đúng, **σ trên Midas không dùng được** (đề xuất đổi sang ống tròn để cả I và W đúng, chờ anh quyết).
4. Hệ số k của lớp đất (Bảng A.1) chưa có số thiết kế; tệp thử có lò xo dùng k giả 12.000, KHÔNG dùng cho hồ sơ.
5. Thuyết minh và Excel xuất ra là bản dự thảo chờ duyệt. Xuất MCT chưa có tầng neo, cột chống tạm, bệ chèn. Dầm cừ không có tải dọc trục (N = 0).
6. Tên khóa gõ sai trong tệp vào chỉ bị phát hiện khi tên đó không xuất hiện ở đâu trong mã chương trình.
7. Bảng Excel "theo mẫu T11-T12" (nút "Xuất file Excel Master" trong chương trình) có lỗi sẵn từ v2.0, chưa sửa: bảng thanh chống dùng công thức gộp cũ nên ô kết luận tính lại có thể khác chương trình; ô FS của Sơ đồ 1 chia cho 0 khi M1 = 0; hai ô bịt đáy lệch 1,1%. Hồ sơ dùng `thuyet_minh.xlsx` của trình chạy.
8. Gối tì một chiều xét riêng từng giai đoạn, không xét khe hở còn lại từ giai đoạn trước.
9. Đã chốt 16/12/2026 chiều: B₁ theo hình; giữ (7-14). Còn mở: ca HK1 mới có bố trí khung chống đọc từ ảnh Midas (vị trí thanh chống, thanh chéo, dầm dọc, cột chống tạm chưa có số chính xác, mô hình `.mcb` không đọc được ngoài Midas), nên số khung chống, mối hàn của ca HK1 chỉ để tham khảo; bảng tính ghi 4 tầng khung nhưng số liệu chỉ có 3 tầng.
10. Dạng hố 2 hàng cừ: sơ đồ, biểu đồ, thuyết minh Excel và MCT dầm cừ chỉ của vách A (số vách B ở bảng tỷ số và `tong_hop.json`); chưa so với Midas thật và chưa so với hồ sơ hố hầm đã duyệt; kịch bản thi công tự sinh dùng lại ba kịch bản của vòng vây, trình tự riêng của hầm khai bằng chế độ sửa tay.
11. Có sẵn từ trước, chưa sửa: cảnh báo hình học "Đỉnh bịt đáy ≤ Đáy bịt đáy" hiện cả khi hố không có bịt đáy; dòng trạng thái ở đầu tab Đầu vào phân loại trục thủy văn khác với lúc bấm Tính lại.

## Quy tắc
Kết luận trước, không bịa số (thiếu thì "Chưa có căn cứ"), sao lưu `_backup/YYYYMMDD/` và ghi `_backup/_log.md` trước khi sửa hoặc ghi đè, không em dash. Không sửa chương trình HTML và khung phương pháp khi anh Nghĩa chưa duyệt.
