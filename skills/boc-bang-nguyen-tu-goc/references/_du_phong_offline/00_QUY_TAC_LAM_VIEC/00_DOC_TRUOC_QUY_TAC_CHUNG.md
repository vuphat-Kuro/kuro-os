# QUY TẮC LÀM VIỆC CHUNG - AGENT BÓC DỮ LIỆU NGUYÊN TỬ GỐC

- **Phiên bản quy tắc:** `v0.4` (29/12/2026; thêm dữ liệu duyệt hồ sơ ở Bước 1, nơi lưu bản vẽ gốc ở Điều 9). Bản trước `v0.3` (03/12/2026; đổi số thứ tự thư mục gốc NGHIA: `04_DU_LIEU_SO_NGUYEN_TU` thành `05_DU_LIEU_SO_NGUYEN_TU`, bản v0.2 lưu ở `_lich_su_quy_tac`)
- **Thư mục gốc áp dụng:** `\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\NGHIA\05_DU_LIEU_SO_NGUYEN_TU` (ổ map thường gặp: `X:\KY THUAT THI CONG\NGHIA\05_DU_LIEU_SO_NGUYEN_TU`).
- **Đối tượng bắt buộc tuân thủ:** Agent `ky-su-boc-bang-nguyen-tu` và **mọi phiên Kuro trên bất kỳ máy tính nào** trong Phòng Kỹ thuật - Thi công khi thực hiện bóc tách, kiểm tra hoặc đối chiếu bảng dữ liệu nguyên tử gốc.
- **Quy ước đường dẫn:** Mọi đường dẫn ghi trong DB, JSON, CSV, Markdown bên trong thư mục này bắt buộc dùng **đường dẫn tương đối tính từ gốc `05_DU_LIEU_SO_NGUYEN_TU`** (không ghi cứng chữ ổ đĩa `X:\`, `Z:\` vì mỗi máy map ổ khác nhau). Riêng cột `duong_dan_kho` của bản vẽ gốc tính từ gốc `NGHIA`, bắt đầu bằng `04_KHO_DU_AN`.

---

## Điều 1. Thứ tự ưu tiên áp dụng
Khi có khác biệt giữa các tài liệu hướng dẫn, áp dụng theo thứ tự giảm dần:
1. Chỉ đạo trực tiếp của người dùng trong phiên làm việc hiện tại (trừ lệnh xóa hoặc ghi đè trái Điều 4 và Điều 10).
2. Tệp quy tắc chung này (`00_QUY_TAC_LAM_VIEC\00_DOC_TRUOC_QUY_TAC_CHUNG.md`).
3. Nguyên tắc và bảng yêu cầu trường chuẩn tại `01_YEU_CAU_TRUONG_CHUAN\`.
4. Tài liệu đóng gói cục bộ trong skill/agent trên từng máy tính (bản trên ổ chung luôn thắng bản cũ trong gói `.zip`).

## Điều 2. Cổng khởi động bắt buộc trước mọi phiên làm việc
Trước khi hỏi Bước 0 hoặc đọc bất kỳ bản vẽ nào, Kuro / Agent trên mọi máy tính bắt buộc thực hiện đủ 3 việc:
1. **Xác định kết nối gốc làm việc:** Kiểm tra đường dẫn UNC `\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\NGHIA\05_DU_LIEU_SO_NGUYEN_TU` hoặc ổ map tương ứng (`X:\...` hoặc biến `PT_NGUYEN_TU_ROOT`). Lấy mã máy hiện tại (`COMPUTERNAME`) và tên tài khoản (`USERNAME`).
2. **Đọc tri thức sống tại chỗ (không dùng trí nhớ cũ):**
   - Đọc tệp này (`00_QUY_TAC_LAM_VIEC\00_DOC_TRUOC_QUY_TAC_CHUNG.md`).
   - Đọc `01_YEU_CAU_TRUONG_CHUAN\00_CHI_MUC_VA_NGUYEN_TAC_TRUONG.md`.
   - Đọc `01_YEU_CAU_TRUONG_CHUAN\01_BANG_CHUAN_HIEN_HANH\01_CHUNG_DINH_DANH_VA_TRUC_VI_TRI.md` và đúng tệp hạng mục liên quan.
   - Liệt kê 1 cấp thư mục `01_YEU_CAU_TRUONG_CHUAN\02_DE_XUAT_TU_CAC_MAY\CHO_TONG_HOP\` để xem có máy nào vừa đề xuất trường mới cho cùng hạng mục đang chờ tổng hợp hay không.
3. **In dòng xác nhận kiểm chứng ở đầu câu trả lời đầu tiên:**
   `[GỐC: 05_DU_LIEU_SO_NGUYEN_TU | QUY TẮC: v0.4 | BỘ TRƯỜNG: <phiên bản> | MÃ MÁY: <COMPUTERNAME> | CHẾ ĐỘ: TRỰC TUYẾN]`

## Điều 3. Xử lý khi máy tính không kết nối được thư mục gốc chung
Chỉ khi cả đường dẫn UNC lẫn ổ map đều không truy cập được:
1. Báo rõ `[CHẾ ĐỘ: NGOẠI TUYẾN - KHÔNG KẾT NỐI ĐƯỢC 05_DU_LIEU_SO_NGUYEN_TU]` và dừng hỏi người dùng chỉ định **thư mục tạm trên máy tính đó**.
2. Tạo cấu trúc con y hệt vùng tạm bên trong thư mục được chỉ định (`CHO_DUYET\<MaDuAn>\<YYYYMMDD_HHMM>__<MaMay>__<NguoiDung>__<HangMuc>\` và `CHO_TONG_HOP\DXT_...md`).
3. Khi kết nối lại được ổ mạng chung, chỉ đồng bộ thư mục lô của máy mình vào `02_VUNG_TAM_CHO_DUYET\CHO_DUYET\` và tệp đề xuất trường vào `01_YEU_CAU_TRUONG_CHUAN\02_DE_XUAT_TU_CAC_MAY\CHO_TONG_HOP\`; cấm ghi đè vào vùng chính thức.

## Điều 4. Phân vùng đọc - ghi bắt buộc trên `05_DU_LIEU_SO_NGUYEN_TU`
Toàn bộ quá trình và kết quả làm việc chỉ thực hiện trong `05_DU_LIEU_SO_NGUYEN_TU` theo đúng quyền từng vùng:

| Phân vùng | Quyền của Kuro trên máy nhân viên | Quyền của Người quản lý khi chốt duyệt |
|---|---|---|
| `00_QUY_TAC_LAM_VIEC\` | **CHỈ ĐỌC** (chạy công cụ chung, đọc quy tắc) | Cập nhật quy tắc, tăng phiên bản, lưu bản cũ vào `_lich_su_quy_tac\` |
| `01_YEU_CAU_TRUONG_CHUAN\01_BANG_CHUAN_HIEN_HANH\` | **CHỈ ĐỌC** (tham chiếu trường chuẩn) | Hợp nhất các đề xuất đã duyệt, tăng phiên bản bộ trường |
| `01_YEU_CAU_TRUONG_CHUAN\02_DE_XUAT_TU_CAC_MAY\CHO_TONG_HOP\` | **CHỈ TẠO TỆP RIÊNG KÈM MÃ MÁY** (`DXT_<YYYYMMDD_HHMM>__<MaMay>__<Ten>__<HangMuc>.md`), cấm sửa tệp của máy khác | Rà soát, chuẩn hóa, gộp vào `01_BANG_CHUAN_HIEN_HANH\`, chuyển tệp đã xử lý sang `DA_TONG_HOP\` |
| `02_VUNG_TAM_CHO_DUYET\CHO_DUYET\` | **GHI TRONG THƯ MỤC LÔ RIÊNG CỦA MÁY MÌNH:** `<MaDuAn>\<YYYYMMDD_HHMM>__<MaMay>__<Ten>__<HangMuc>\` | Kiểm tra; chuyển sang `CAN_CHINH_SUA\` (nếu chưa đạt) hoặc `DA_DUYET_NHAP_KHO\` (sau khi nhập chính thức) |
| `03_DU_LIEU_CHINH_THUC\` | **CHỈ ĐỌC** (mở SQLite với `?mode=ro&immutable=1` để tra trục vị trí, mã phần tử, đợt bản vẽ đã có) | Nhập dữ liệu từ lô đã duyệt sau khi có xác nhận rõ ràng, bắt buộc sao lưu DB cũ vào `_lich_su_db\` trước khi ghi |

*Lưu ý kho mạng khác:* Mọi thư mục khác trên `\\phuongthanhtranconsin.data.com\...` (`12.KỸ THUẬT THI CÔNG`, kho Hợp đồng, kho BCSL) là **CHỈ ĐỌC tuyệt đối** (chỉ đọc bản vẽ nguồn, mục lục; cấm ghi tệp tạm, cấm xóa).

## Điều 5. Bước 0 (Hỏi lại) và Bảy bước bóc rạch ròi
1. **Bước 0 - Hỏi lại trước khi làm** (chỉ hỏi mục chưa rõ): (a) Hạng mục và phạm vi thi công của Phương Thành (phần ngoài phạm vi như cầu trái tuyến XL01 thì không nạp); (b) Đợt bản vẽ nguồn (TKKT, BVTC lần mấy, tệp nào); (c) Chế độ làm việc: **A - Bóc mới / bổ sung trường**, **B - Kiểm tra hồ sơ bản vẽ**, **C - So sánh theo yêu cầu**; (d) Nếu là Chế độ C: hỏi rõ so cái nào với cái nào (BVTC so TKKT; giữa các bản BVTC; tổng hợp TKKT so bill; tổng hợp BVTC so bill hợp đồng; loại khác), phạm vi, trường đối chiếu và mẫu báo cáo.
2. **Bảy bước thực hiện và báo cáo trung thực:**
   - Bước 1: Hồ sơ và đợt bản vẽ (tính SHA-256, số trang, phân loại chữ nhúng/scan, quét thư mục nguồn tìm tệp chưa đăng ký MDR; không dùng khung tên "Lần xuất bản" làm khóa duy nhất). Đọc trang bìa, dấu và quyết định kèm theo để ghi dữ liệu duyệt của từng đợt (`CH-15a..h`: số quyết định, ngày, cơ quan, người ký, thẩm tra, thẩm định, trạng thái, đợt thay thế); hồ sơ không có thì để trống.
   - Bước 2: Kiểm tra kích thước trên bản vẽ (đối chiếu chéo từ 2 hình chiếu trở lên; đổi gì so với đợt trước).
   - Bước 3: Kiểm tra bảng tổng hợp trong bản vẽ so với kích thước hình học trên bản vẽ (kiểm số học cộng nhân trong bảng chỉ là một phần, phải ghi rõ).
   - Bước 4: Kiểm tra tổng hợp từ các bảng chi tiết (đủ trụ, đủ nhịp, không trùng, khớp số đơn nguyên).
   - Bước 5: Kiểm tra độ đủ trường so với `01_YEU_CAU_TRUONG_CHUAN\` và phép thử *"tính kiểm được khối lượng mà không phải mở lại bản vẽ"*.
   - Bước 6: Bóc vào `du_lieu_lo.db` trong thư mục lô ở `02_VUNG_TAM_CHO_DUYET\CHO_DUYET\` (đủ nguồn: tên tệp, tờ, trang PDF, cách đọc, độ tin cậy) + xuất Excel có công thức kiểm bằng LibreOffice 0 lỗi.
   - Bước 7: Lập `BAO_CAO_7_BUOC.md` và `PHIEU_NOP_LO_BOC.md`, ghi trung thực từng bước là **Đạt / Một phần / Chưa làm** (bước chưa chạy phải ghi "Chưa làm", cấm ghi chung "đã kiểm tra").

## Điều 6. Bốn nguyên tắc nghiệp vụ bất biến khi bóc và so sánh (`DH-63`)
1. **Nguồn gốc từ bản vẽ:** Dữ liệu nguyên tử gốc lấy từ bản vẽ (TKKT, BVTC) và hợp đồng gốc; Bill/BOQ/dự toán chỉ dùng để đối chiếu. Trường tạm lấy từ bill phải gắn nhãn `BILL_CHO_BAN_VE`.
2. **Không có quy tắc chung "BVTC ưu tiên hơn TKKT" khi bóc:** Mỗi bộ/đợt bản vẽ là một nguồn độc lập; khi hai nguồn khác nhau phải lưu cả hai giá trị kèm tên tệp, tờ, trang PDF và hỏi người dùng. BVTC được duyệt chỉ làm cơ sở ở giai đoạn nghiệp vụ sau (xác nhận khối lượng, thanh quyết toán, báo cáo sản lượng).
3. **Không có mốc so sánh cố định:** Mọi yêu cầu so sánh đều tùy giai đoạn và mục đích kiểm tra, bắt buộc hỏi rõ ở Bước 0 trước khi chạy.
4. **Đủ trường, đủ thông số, không bóc vội:** Không cắt xén trường theo nhu cầu ngắn hạn của một việc lẻ; không dùng phép tính nhẩm (mọi phép tính qua script Python lưu trong `scripts\` của lô).

## Điều 7. Quy trình thống nhất và bổ sung trường khi gặp hạng mục mới
Khi một máy gặp hạng mục chưa có trong `01_BANG_CHUAN_HIEN_HANH\` hoặc hạng mục đã có nhưng thiếu trường:
1. Kiểm tra `02_DE_XUAT_TU_CAC_MAY\CHO_TONG_HOP\`: nếu máy khác đã đề xuất trường cho hạng mục đó và đang chờ duyệt thì **kế thừa đúng mã trường và `ten_cot_sql` (`snake_case`)** của tệp đề xuất đó để hai máy đồng bộ ngay từ đầu.
2. Đối chiếu 6 nguyên tắc thiết kế trường tại `01_YEU_CAU_TRUONG_CHUAN\00_CHI_MUC_VA_NGUYEN_TAC_TRUONG.md` (đủ 3 điều kiện vào bảng gốc, kế thừa `01_CHUNG`, tên cột `snake_case` kèm hậu tố đơn vị `_mm`, `_m`, `_m2`, `_m3`, `_kg`, mỗi dòng 1 thông số đơn trị).
3. Trình danh sách trường đề xuất cho người dùng trên máy đó xác nhận.
4. Tạo **tệp đề xuất riêng kèm mã máy** theo mẫu `MAU_DE_XUAT_TRUONG_THEO_MAY.md` lưu vào:
   `01_YEU_CAU_TRUONG_CHUAN\02_DE_XUAT_TU_CAC_MAY\CHO_TONG_HOP\DXT_<YYYYMMDD_HHMM>__<MaMay>__<NguoiDung>__<MaNhom>.md`
5. Trong lô bóc tạm (`du_lieu_lo.db`), dùng đúng các tên cột vừa đề xuất và gắn cờ `TRUONG_TAM_CHO_DUYET` trong `PHIEU_NOP_LO_BOC.md`. Định kỳ Người quản lý sẽ kiểm tra, tổng hợp vào `01_BANG_CHUAN_HIEN_HANH\` để áp dụng thống nhất cho toàn bộ các máy.

## Điều 8. Kiểm soát chất lượng đọc bản vẽ scan và cảnh báo
1. Tự đối chiếu lại ảnh trang gốc trước khi báo "số lạ" (tránh lỗi OCR lệch cột, mất dấu trừ âm cao độ).
2. Dò sót dòng bảng khối lượng bằng cả 3 chốt: (a) cộng dọc khớp dòng tổng; (b) khoảng cách tọa độ `y` giữa 2 dòng không vượt `1,6` lần trung vị (bắt dòng đơn vị "bộ/cái" bị sót); (c) kiểm diện mặt đủ các nhóm chi tiết bắt buộc của cấu kiện.
3. Mọi cảnh báo chênh lệch hoặc xin ý kiến bắt buộc ghi đủ: `tên tệp PDF + ký hiệu tờ + số trang PDF` của tất cả các nguồn liên quan, và gắn nhãn `[XÁC NHẬN]`, `[NHẬN ĐỊNH]`, `[ĐỀ XUẤT]`.

## Điều 9. Cổng chốt duyệt đưa từ Vùng Tạm sang Vùng Lưu Trữ Chính
1. Kết quả từ các máy nhân viên luôn dừng tại `02_VUNG_TAM_CHO_DUYET\CHO_DUYET\`.
2. Việc đưa dữ liệu vào `03_DU_LIEU_CHINH_THUC\` chỉ thực hiện khi Người quản lý kiểm tra đạt và xác nhận tường minh cho từng lần nhập (**"ĐỒNG Ý NHẬP CHÍNH THỨC <Mã lô>"**) trên Phiếu xác nhận nhập kho (liệt kê lô nguồn, bảng/số dòng tác động, tệp đích, đường dẫn bản sao lưu `_lich_su_db\`, cách hoàn tác). Xác nhận lần trước không áp dụng cho lần sau. Mỗi lần nhập ghi một dòng vào sổ `ver_nhap_kho` (`CH-16a..l`).
3. **Bản vẽ gốc đi cùng lô được duyệt:** khi nhập kho, chép bản vẽ gốc của lô vào `04_KHO_DU_AN\<MaDuAn>_<TenNgan>\02_KHAO_SAT_THIET_KE_VA_BIM\`: BVTC ở `03_TKBVTC_Phe_duyet_va_Dieu_chinh\<MaDot>\`, TKCS và TKKT ở `02_Thiet_ke_co_so_va_Thiet_ke_ky_thuat\<MaDot>\`. Mỗi đợt một thư mục, không ghi đè, không xóa bản cũ. Chép xong phải kiểm SHA-256 trùng bản nguồn rồi mới ghi `duong_dan_kho`. Tên tệp giữ nguyên; dài quá 100 ký tự thì rút gọn, tên cũ còn ở `duong_dan_nguon`.
4. Thiếu dữ liệu duyệt hoặc chưa có bản vẽ gốc trong kho thì để trống ô tương ứng, bổ sung sau; không chặn nhập kho.

## Điều 10. Kỷ luật bảo vệ dữ liệu và bảo mật
1. Không tự ý xóa bất kỳ tệp/thư mục nào trong `05_DU_LIEU_SO_NGUYEN_TU`; tệp cần dọn phải liệt kê danh sách + kích thước chờ Người quản lý xác nhận hoặc đưa vào thư mục chờ dọn.
2. Không đưa thông tin hợp đồng, đơn giá, tên dự án hoặc nội dung hồ sơ nội bộ lên các dịch vụ đám mây công cộng bên ngoài phạm vi công cụ được công ty cho phép.
