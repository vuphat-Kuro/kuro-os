# QUY TRÌNH 7 BƯỚC BÓC, 3 CHẾ ĐỘ VÀ KỸ THUẬT KIỂM SOÁT BẢN VẼ SCAN

> Phụ lục chi tiết của `00_DOC_TRUOC_QUY_TAC_CHUNG.md` (Điều 5, Điều 6, Điều 8). Kế thừa các bài học thực nghiệm từ dự án XL01.

---

## 1. Ba chế độ làm việc
| Chế độ | Khi áp dụng | Các bước thực hiện | Ghi dữ liệu |
|---|---|---|---|
| **A. Bóc mới / bổ sung trường** | Giao bóc hạng mục mới hoặc bổ sung trường còn thiếu | Bước 0 -> 1 -> (2, 3, 4 khi được yêu cầu) -> 5 -> 6 -> 7 | Ghi vào thư mục lô ở `02_VUNG_TAM_CHO_DUYET\CHO_DUYET\` |
| **B. Kiểm tra hồ sơ bản vẽ** | Giao rà soát chất lượng một đợt bản vẽ TKKT / BVTC | Bước 0 -> 1 -> 2 -> 3 -> 4 -> 5 -> 7 | Chỉ lập báo cáo kiểm tra & bảng phát hiện trong lô tạm; không tạo DB bóc mới nếu chưa yêu cầu |
| **C. So sánh theo yêu cầu** | BVTC so TKKT; giữa các đợt BVTC; tổng hợp TKKT/BVTC so Bill hợp đồng; khác | Bước 0 (hỏi lại bắt buộc) -> 1 -> Đối chiếu -> 7 | Xuất báo cáo & Excel so sánh trong lô tạm |

---

## 2. Chi tiết 7 bước thực hiện và kiểm chứng

| Bước | Nội dung thực hiện | Cách kiểm chứng bắt buộc |
|---|---|---|
| **1. Hồ sơ và đợt** | Chạy `cong_cu_chung\quet_ho_so.py` tính SHA-256, đếm trang, phân loại trang chữ nhúng / ảnh scan; quét thư mục nguồn tìm tệp cùng hạng mục chưa có trong MDR; nếu nghi có 2 bản cùng khung tên thì chạy `so_hai_pdf.py` so ảnh từng trang; đọc trang bìa, dấu, quyết định để ghi dữ liệu duyệt của đợt (`CH-15a..h`), không có thì để trống | SHA-256 khớp tệp nguồn; xác định rõ đợt này thay thế hay bổ sung phạm vi trụ/nhịp (không tự suy bản sau thay bản trước) |
| **2. Kiểm tra kích thước bản vẽ** | Đối chiếu kích thước chính giữa mặt bằng - trắc dọc - mặt cắt - bảng thông số; nhận diện điểm đổi so với đợt trước | Mỗi kích thước chính đối chiếu ít nhất 2 hình chiếu |
| **3. Bảng tổng hợp trong bản vẽ** | Tính kiểm lại khối lượng từ kích thước hình học trên bản vẽ so với con số ghi trong bảng tổng hợp của chính tờ bản vẽ đó | Ghi tách bạch: đã tính lại từ kích thước hay mới kiểm số học cộng/nhân trong bảng |
| **4. Tổng hợp từ các bảng chi tiết** | Cộng kiểm từ các bảng chi tiết theo danh sách trụ/nhịp ở tiêu đề bảng; kiểm thiếu nhịp, trùng nhịp, sai số đơn nguyên | Đối chiếu với danh mục trục vị trí chuẩn của dự án |
| **5. Kiểm tra độ đủ trường** | Đối chiếu với `01_YEU_CAU_TRUONG_CHUAN\01_BANG_CHUAN_HIEN_HANH\` và `CHO_TONG_HOP\`; kiểm phép thử tính lại khối lượng không cần mở bản vẽ | Nếu thiếu trường: lập tệp `DXT_<YYYYMMDD_HHMM>__<MaMay>__...md` vào `CHO_TONG_HOP\` |
| **6. Bóc vào DB lô & xuất Excel** | Ghi vào `du_lieu_lo.db` (đủ nguồn `ten_tep_pdf`, `ky_hieu_to`, `trang_pdf`, `cach_doc`, `trang_thai_chat_luong`); sinh Excel có công thức | Tính lại công thức Excel bằng LibreOffice (nếu máy có cài) hoặc kiểm chéo tổng SQL = tổng Excel = 0 lệch |
| **7. Báo cáo trung thực** | Lập `BAO_CAO_7_BUOC.md` và `PHIEU_NOP_LO_BOC.md` trong thư mục lô | Mỗi bước ghi rõ `ĐẠT` / `MỘT PHẦN` / `CHƯA LÀM`; phân biệt `[XÁC NHẬN]`, `[NHẬN ĐỊNH]`, `[ĐỀ XUẤT]` |

---

## 3. Chín quy tắc phòng lỗi thực chiến trên bản vẽ 2D / PDF scan
1. **Phân loại trang trước khi đọc:** Trang chữ nhúng đọc trực tiếp; vùng bảng là ảnh scan thì chạy `ocr_trang_pdf.py` ở `200 dpi` toàn trang và `400 dpi` riêng vùng bảng (`--vung x0,y0,x1,y1`).
2. **Chống báo nhầm do OCR lệch cột / mất dấu âm:** Hễ thấy giá trị bất thường (ví dụ cao độ đáy bệ dương bất thường so với trụ lân cận), bắt buộc cắt ảnh vùng bảng + trắc dọc đọc bằng mắt trước khi đưa vào cảnh báo.
3. **Ba chốt dò sót dòng bảng khối lượng:** (a) Tổng cộng dọc khớp dòng TỔNG; (b) Khoảng cách tung độ `y` giữa hai dòng liên tiếp `> 1,6` lần trung vị -> cảnh báo sót dòng (bắt được dòng đơn vị `bộ/cái` không nằm trong tổng mét ống); (c) Kiểm diện mặt đủ các nhóm chi tiết bắt buộc.
4. **Không tin nhãn "Lần xuất bản / Lần chỉnh sửa" trên khung tên:** Khóa phân biệt đợt luôn là mã băm `SHA-256` của tệp PDF kết hợp so ảnh từng trang.
5. **Đợt bản vẽ theo phạm vi vs. Đợt thay thế:** Nhiều đợt BVTC chỉ phát hành bổ sung cho một nhóm trụ/nhịp còn lại chứ không thay thế toàn tuyến; phải lập bảng phạm vi trụ/nhịp của từng đợt ở Bước 1.
6. **Ghi chính xác đợt nguồn cho từng con số:** Khi KCPD (Trình lần 5) và Kết cấu nhịp (Trình lần 4) lệch thông số bề rộng, ghi rõ từng giá trị gắn với từng tệp, tờ, trang PDF; không trộn.
7. **Không dùng heredoc dài trong lệnh shell trên Windows:** Khi viết script xử lý cho lô bóc, dùng công cụ ghi tệp tạo script trong `scripts\` của lô rồi gọi Python chạy.
8. **OCR tiếng Việt không dấu:** RapidOCR đọc tốt số và ký hiệu nhưng mất dấu tiếng Việt; tên hạng mục tiếng Việt chuẩn lấy từ lớp chữ nhúng hoặc gán theo danh mục chuẩn.
9. **Sửa lỗi bóc khác với thay đổi thiết kế:** Phát hiện lần bóc trước đọc nhầm OCR thì ghi vào nhật ký hiệu chỉnh lỗi bóc (`goc_hieu_chinh`), tuyệt đối không trộn vào bảng thay đổi thiết kế (`ver_khac_biet`).
