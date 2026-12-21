---
name: Kiểm toán hố móng CVT
description: "Kiểm toán vòng vây cọc ván thép và hố 2 hàng cừ (đốt hầm, cống) bằng chương trình HTML: chạy, đọc đạt/không đạt, xuất MCT Midas, đối soát."
group: Vận hành
---

# Kiểm toán hố móng, vòng vây cọc ván thép (bộ CVT)

Chương trình `NHAP_kiem_toan_vong_vay` (HTML một tệp, chạy offline) tính vòng vây cọc ván thép theo TCVN 11815:2017 mục 7.3, khung phương pháp v1.2 cộng bổ sung v1.3, v1.4 (duyệt 11/11/2026), v1.5 (duyệt 15/12/2026) và v1.6 (16/12/2026: thêm dạng hố dài 2 hàng cừ song song cho đốt hầm, cống hộp). Skill này dạy chạy chương trình, đọc kết quả đúng, hỗ trợ vòng điều chỉnh thông số, xuất mô hình sang Midas và đối soát. **Chương trình tính, AI không tự tính tay.**

**Nguyên tắc (anh Kiều Linh Nghĩa chốt 15/12/2026):** đây là chương trình kiểm toán. Tính đúng theo thông số đầu vào và tiêu chuẩn Việt Nam, đạt hay không đạt đều báo thật; không có yêu cầu kết quả phải đạt. Người dùng căn cứ kết quả để tự điều chỉnh đầu vào rồi chạy lại.

## Khi nào dùng
- "Kiểm toán vòng vây trụ T11", "chạy lại bộ số này", "đạt hay không đạt giai đoạn 3".
- "Đổi cừ sang FSP-VL rồi chạy lại", "hạ tầng chống T2 xuống 1 m thì sao", "chỉnh gì thì thanh chống đạt".
- "Xuất MCT sang Midas", "đối chiếu bảng Beam Force, Beam Stress với chương trình".
- "Thêm gối đàn hồi theo TCVN 10304", "so sánh gối cố định và gối đàn hồi".
- "Kiểm toán hố móng đốt hầm chỉ có 2 hàng cừ hai bên", "hố cống hộp 2 hàng cừ", "tháo tầng chống sau khi đổ bản đáy".
- Không dùng cho: bóc khối lượng, lập BPTC, bản vẽ CAD (dùng skill khác).

## Chuẩn bị
- Gói chạy: `tools/KiemToanHoMongCVT/` (README ở đó). Chương trình: `chuong_trinh/20261216_KiemToanVongVay_CVT_v2.2.html`; khung phương pháp: `khung_phuong_phap/`.
- Cần Python 3 với `playwright`, `numpy` và Chromium hoặc Edge. Không cần mạng, không cần Midas.
- Số liệu vào: tệp JSON xuất từ chương trình (menu Công cụ, "Xuất JSON"), hoặc bộ mặc định T11 Ninh Cơ. Dự án mới: người dùng nhập ở tab Đầu vào rồi xuất JSON; AI không tự điền địa chất, cao độ, tải.

## Cách chạy
```bash
python tools/KiemToanHoMongCVT/chay_kiem_toan.py --config <du_an>.json --out <kq_v1>
python tools/KiemToanHoMongCVT/chay_kiem_toan.py --config <du_an_v2>.json --out <kq_v2> --so-voi <kq_v1>   # chạy lại sau khi chỉnh
python tools/KiemToanHoMongCVT/kiem/quet_thong_so.py --config <du_an>.json --out <thu_muc>                   # đo độ nhạy từng thông số
python tools/KiemToanHoMongCVT/chay_kiem_toan.py --hoi-quy        # sau mọi thay đổi chương trình: 5 mốc phải KHỚP
```
Mã thoát: 0 chạy xong; 1 hồi quy lệch; **2 DỪNG vì tệp vào khác số liệu chương trình thực dùng** (xem `doi_chieu_dau_vao.md`).
Đầu ra: `tong_hop.md` (kết luận, hệ số thực dùng, bảng tách 4 loại dòng, cảnh báo hợp lý, phạm vi chưa tính, giả thiết), `tong_hop.json` (số từng giai đoạn, từng sơ đồ áp lực), `so_lieu_thuc_dung.json` (bộ số chương trình thực dùng), `doi_chieu_dau_vao.md`, `so_sanh.md` (khi có `--so-voi`), `mct/*.mct`, `thuyet_minh.xlsx`, `ghi_chu.txt`. Chi tiết tham số xem README của gói.

## Quy trình
1. Đọc JSON đầu vào, liệt kê ô thiếu (hệ số k của lớp đất khi dùng gối đàn hồi, tải băng, cột chống tạm, f_u thép mối hàn). Thiếu thì hỏi hoặc ghi "Chưa có căn cứ"; không tự đặt số.
2. Chạy `chay_kiem_toan.py`. Bị DỪNG (mã 2): đọc `doi_chieu_dau_vao.md`, báo người dùng từng chỗ chương trình tự ghi đè hay tự bù, để người dùng chọn sửa tệp vào, dùng `so_lieu_thuc_dung.json`, hay chấp nhận (`--chap-nhan-khac`). `ghi_chu.txt` phải trống lỗi.
3. Đọc `tong_hop.md`: Kết luận, Hệ số thực dùng, Mục kiểm KHÔNG ĐẠT, Chưa kiểm vì thiếu số liệu, Cảnh báo hợp lý.
4. Kiểm hợp lý: phân biệt 4 loại dòng (kiểm; chưa kiểm vì thiếu số liệu; không áp dụng; tham khảo, khuyến nghị); đọc cảnh báo gối tì một chiều đã loại, phản lực gối đổi dấu còn lại, tải đảo chiều, tỷ số vô cùng; chuyển vị cừ ≤ L/400 khi dùng gối đàn hồi. Tỷ số > 1 là không đạt, 0,9 đến 1 là sát.
5. Báo cáo theo khuôn ở mục Định dạng đầu ra của agent `ky-su-kiem-toan-ho-mong-cvt`: kết luận trước, số liệu đã dùng, bảng mục không đạt, mục chưa kiểm, cảnh báo, giả thiết (giữ nhãn `[GIẢ THIẾT]`, `[NGƯỜI DÙNG KHAI]`, `[ĐÃ XÁC MINH]`), **chép đủ mục Phạm vi chưa tính**, việc cần kỹ sư phụ trách quyết định.
6. Cần Midas: dùng `mct/`, xem `references/midas.md` (cách nhập, bẫy biến dạng cắt, cách đối soát).
7. Lưu tệp mới có số phiên bản vào thư mục dự án đang mở (workspace); chưa rõ cấu trúc lưu thì hỏi người dùng. Trước khi sửa hay ghi đè tệp đã có thì sao lưu vào `_backup/YYYYMMDD/` và ghi `_backup/_log.md`.

## Vòng điều chỉnh thông số
1. Chỉ sửa thông số người dùng nêu rõ. Mỗi lần chỉnh là một tệp vào mới (`<du_an>_v2.json`), sao từ `so_lieu_thuc_dung.json` của lần trước.
2. Tra `references/thong-so.md`: thông số nào chỉnh được, thông số nào chương trình tự tra (sửa trực tiếp sẽ bị ghi đè), ảnh hưởng nhóm kiểm nào.
3. Chạy lại toàn bộ với `--so-voi`; báo `so_sanh.md` (mục đổi trạng thái, mục đổi tỷ số). Ví dụ đo trên T11: hạ T2 từ -1,0 xuống -2,0 làm cừ giai đoạn 4 giảm 0,655 xuống 0,508 nhưng cừ giai đoạn 3 từ 0,857 thành 1,068.
4. Người dùng hỏi "chỉnh gì thì đạt": chạy `kiem/quet_thong_so.py` trên bộ số dự án, đưa bảng 2 của `quet_thong_so.md` (với từng mục không đạt: thông số nào kéo tỷ số xuống nhiều nhất). Đó là số đo, không phải khuyến nghị; người dùng chọn.

## Hố dài 2 hàng cừ song song (khung v1.6, chương trình v2.2)
- Chọn "Hình dạng vòng vây trên mặt bằng" = "Hố dài 2 hàng cừ song song" (`geometry.plan_shape = "strip"`). `pit_a` là khoảng cách tim hai hàng cừ, `pit_b` là chiều dài đốt; hai đầu hở. Chỉ dùng trên cạn.
- Khác vòng vây: không giảm t, m độ bền cừ 1,0, khung chống là hai vành đai dọc và thanh chống một phương (hai đầu vành đai hẫng), C = 2b, B đẩy trồi = a.
- Hai vách: phụ tải khai theo vách (`surcharges[].side` = `A`, `B`, bỏ trống là cả hai), mặt đất vách B ở `side_b.el_ground`. Có khác nhau thì bảng có dòng "vách A", "vách B", thanh chống và vành đai kiểm theo phản lực lớn hơn, cảnh báo `hai_vach_lech_tai`.
- Tháo chống: `footing.el_top` là đỉnh bản đáy (gối chèn thấp nhất), `footing.wedge_els` là các cao độ chèn hoặc đắp trả phía trên (ví dụ "-1,5; 0,8"). Tự sinh giai đoạn tháo từ dưới lên, chỉ tháo tầng đã có gối chèn bên dưới.
- Số liệu mẫu: `mau/20261216_Thu_chuc_nang_ho_2_hang_cu.json` là SỐ GIẢ ĐỊNH để thử chức năng, không dùng cho hồ sơ. Ca hầm kín HK1 (số liệu dự án thật) chỉ lưu trên máy người kiểm (`mau/20261216_HK1_giap_HK2A_ho_2_hang_cu.json`, không phát hành qua GitHub).
- Đất phía trong hố đã xử lý (CDM quy đổi): khai `in_phi`, `in_c`, `in_gamma`, `in_gamma_dn` ở lớp đất; số quy đổi do người dùng khai, chương trình không tự quy đổi.
- B₁ của (I4) lấy theo Hình I1: min(B/√2; T) (anh chốt 16/12/2026).
- Báo cáo phải chép đủ C15 đến C18 và nêu rõ: sơ đồ, biểu đồ, thuyết minh Excel, MCT dầm cừ chỉ của vách A.

## Bẫy
- **Chương trình tự ghi đè và tự bù số liệu vào.** W_x, I_x theo loại cừ; R theo mác; k, m, η_w tự tra theo điều kiện; tên loại cừ sai bị xóa rỗng; tệp thiếu trường được bù bộ mặc định (lớp đất thiếu số lấy γ 1,85; φ 25°; c 1,0). Trình chạy dừng và liệt kê; đừng bỏ qua.
- **Số liệu trong HTML tự lưu trong trình duyệt**, còn `chay_kiem_toan.py` luôn nạp sạch: kết quả hai nơi chỉ khớp khi cùng một JSON.
- **Sơ đồ 2 dùng γ tự nhiên** cho lớp không thấm và **áp lực bị động giảm lực dính trong 1 m lớp mặt** (khung v1.5). Kết quả chạy bằng chương trình v2.0 không so thẳng được với v2.1.
- **Tải đảo chiều**: từ v2.1 chỉ còn khi đất sét cứng (áp lực chủ động bằng 0) mà trong hố còn nước. Trình chạy gắn nhãn `[TẢI ĐẢO CHIỀU]`; xem `references/phuong-phap.md`.
- **Gối tì một chiều**: tầng chống có phản lực kéo bị loại rồi giải lại (cảnh báo `goi_da_loai`); tầng đó có R = 0 ở giai đoạn ấy, M cừ thường tăng. Gối kéo mà là gối trung gian cuối cùng thì không loại được (cảnh báo `phan_luc_doi_dau`). Nêu cả hai loại trong báo cáo.
- **Nền yếu (η_w, Điều 7.3.2.9) chỉ xét lớp đất tại đáy đào cuối cùng** (anh Nghĩa chốt 15/12/2026). Đánh dấu nền yếu ở lớp khác không đổi kết quả.
- **Gối đàn hồi chỉ dùng cho giai đoạn không có bịt đáy**; giai đoạn có bịt đáy luôn gối cố định 0,5 m dưới mặt bê tông. Thiếu k thì giai đoạn đó tự rơi về gối cố định và ghi "Chưa có căn cứ".
- **Giai đoạn một tầng chống dùng tổ hợp (7-14)** M = M_B + 0,75·M_m, nên M_max của chương trình khác M tổng tải.
- **Midas mặc định có biến dạng cắt**, chương trình thì không: tệp MCT đã đặt `bSD = NO`; mô hình cũ nhập từ trước sẽ lệch vài phần trăm.
- **Tiết diện dầm cừ trong MCT là hình vuông tương đương**: M, V, chuyển vị đúng, σ trên Midas KHÔNG dùng được (W khác cừ thật).
- Phản lực gối khung chống trên Midas gần 0 vì khung tự cân bằng; xem lực dọc thanh và mômen.
- Tệp mẫu cũ `mau/Mau_KiemToan_NinhCo_T11_T12.json` có trường chương trình đã bỏ (q_tc rải đều): chỉ chạy được với `--chap-nhan-khac`.
- Không dùng em dash (U+2014) trong mọi văn bản.

## Kiểm chứng
- Bộ mặc định T11: `python chay_kiem_toan.py --hoi-quy` in `KHỚP 5 mốc` (chương trình v2.1: tong_hop cbede7aa, chi_tiet 2a1117c8, khung_mat_bang c8e4a9f2, thuyet_minh_cu 7ad96c86, ty_so_40 db8ca97a); 60 dòng gồm 55 mục kiểm (49 đạt, 6 không đạt), 1 chưa kiểm vì thiếu f_u, 2 không áp dụng, 1 tham khảo, 1 khuyến nghị; 3 cảnh báo hợp lý.
- Bộ T11 trên v2.2 trùng v2.1 (5 mốc, toàn bộ `tong_hop.json`, 10 tệp MCT). Ca thử hố 2 hàng cừ: dầm cừ 20 trên 20 trường hợp khớp (hai vách), khung và mối hàn khớp trong 0,2%, Excel 152 công thức 0 lệch.
- Tính lại độc lập (15/12/2026, mở rộng 16/12/2026 cho phụ tải băng, vách B, gối chèn), chạy được trên mọi thư mục kết quả:
  - `kiem/kiem_doc_lap_dam_cu.py <kq>`: áp lực và dầm cừ mọi giai đoạn, mọi sơ đồ bằng phương pháp lực; T11 khớp 14 trên 14 trường hợp.
  - `kiem/kiem_doc_lap_khung_han.py <kq>` (chạy trước với `--chi-tiet`): Bảng D.3 TCVN 5575:2024 so với bản PDF, thanh chống, cấu kiện khung, mối hàn, cột chống tạm; T11 khớp toàn bộ.
  - `kiem/kiem_doc_lap_goi_dan_hoi.py <kq>`: gối đàn hồi, có tự kiểm bộ giải với nghiệm giải tích.
- MCT: `kiem/kiem_mct.py`, `kiem/kiem_mct_cu.py` giải lại độc lập từ nội dung tệp, lệch ≤ 1e-3 với chương trình.
- Excel: `kiem/kiem_excel_com.py` (cần Excel thật) tính lại công thức, 0 lệch, 0 lỗi.
