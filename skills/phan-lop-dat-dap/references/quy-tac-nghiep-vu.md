# Quy tắc nghiệp vụ đã được người dùng chốt khi xây chương trình (12/2026)

Đây là các quy tắc đã dùng cho hồ sơ được duyệt. Dự án mới có quy tắc khác thì người dùng quyết, AI ghi vào cấu hình. Không tự áp quy tắc dưới đây nếu chưa hỏi.

| Nội dung | Quy tắc đã dùng | Nằm ở đâu trong cấu hình |
|---|---|---|
| Chiều dày | Do người dùng chọn trước khi chạy, theo thi công thử hoặc BPTC đã duyệt; đo theo phương đứng | `quy_tac.day`, `hang_muc.*.day/d_le/d_nen` |
| Đánh số | Từ trên xuống, lớp 1 là lớp trên cùng | Cố định trong lõi |
| Đường công vụ (cát + đất bao) | Mặt chuẩn = đáy khuôn đường dốc 3%; lề trên mặt chuẩn dốc 6%, lề dày khoảng 30 cm để 1 lớp (lớp lề cuối chưa đầy gộp lên); nền dốc 3% dưới mặt chuẩn kéo hết vùng đắp. Không chia lớp nằm ngang | `doc_mat`, `doc_le`, `co_le` |
| Hai vật liệu | Đánh số riêng; phân biệt bằng layer và màu, không thêm tiền tố chữ trước số lớp | `vat_lieu.*.layer_cad` |
| Lớp 1 của vật liệu không có lề | Mặt trên là đường gấp khúc theo mặt thực; ghi đủ 2 điểm biên và mọi điểm đổi dốc | Lõi `dcv.py` |
| Gốc tọa độ | KC = 0 tại tim; cao độ gốc = cao độ tự nhiên tại tim (bảng cao độ tại tim, không dùng nhãn đầu đề vì có thể chưa cập nhật) | Hồ sơ `tim` |
| Đường đầu cầu | K95*: 25 cm, lề trên đáy K98* theo dốc lề 6%, nền dưới đáy K98* theo dốc đáy (4%/2%). K95: 40 cm dưới K98* chia 25 + 15. K98*: 2 x 15 cm. CPDD: 5 x 16 cm. Tách 4 hồ sơ độc lập, tách Trái/Phải | `hang_muc` |
| Gộp lớp mỏng | Lớp đáy mỏng dưới 5 cm gộp vào lớp trên | `t_min` |
| Vệt khe hở | Vệt dưới 3 cm dọc vách khuôn không phải lớp đắp, bỏ khỏi bảng (tránh dòng 0,00 m2) và ghi vào tổng bỏ | Lõi `tdtn.py` |
| Cao độ thực tế | Để trống, chỉ nhập từ số đo hiện trường; không dùng số ngẫu nhiên như một số mẫu Excel thị trường | Excel |
| Bản vẽ | Chỉ thêm số lớp, Arial TrueType; không nhãn kiểm, không chữ ghi chú nội bộ | Lõi `cad.py`, `nap_ket_qua.lsp` |

## Căn cứ tiêu chuẩn (cần xác minh với bản đang dùng)
- TCVN 9436:2012 Nền đường ô tô - Thi công và nghiệm thu: Điều 7.3.3 (chiều dày lớp xác định qua đoạn thi công thử), Điều 7.3.1 (lớp trên cùng sau lu không nhỏ hơn 10 cm), Điều 7.3.10 (mỗi lớp kiểm độ chặt ít nhất 2 vị trí trên 1000 m2). Ngưỡng `lop1_min = 0.10` dựa trên Điều 7.3.1.
- Khi trích dẫn cho người dùng, tra kho tiêu chuẩn của công ty trước; không trích số điều từ trí nhớ.

## Bộ kiểm trong lõi
| Mã | Kiểm | Khi không đạt |
|---|---|---|
| K2 | Tổng diện tích các lớp = diện tích vùng (cộng phần vệt bỏ, nếu có) | Dừng (assert) |
| K9 | Mọi điểm KC-CĐ xuất bảng nằm trên biên đa giác lớp: ≤ 1 mm (`vung_ve_san`), ≤ 1,5 mm (`ket_cau_nen`) | Dừng |
| Khối lượng | Tổng KL các lớp = KL vùng theo trung bình mặt cắt (≤ 0,001 m3) | Dừng |
| Đọc ngược DWG | Số đối tượng trên từng layer kết quả = số đã ghi; chữ chỉ là số; style Arial | Dừng |
| Nhãn, cao độ, dốc | So nhãn diện tích thiết kế, cao độ tim, dốc mặt, dốc lề | Ghi sheet bất thường, không dừng |
