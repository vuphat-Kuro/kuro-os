"""Lõi phân lớp đắp nền đường trên trắc ngang thiết kế (skill phan-lop-dat-dap, Kuro).

Một lõi, hai kiểu bản vẽ đã kiểm trên dự án thật:
  - vung_ve_san  (module dcv):  vùng vật liệu vẽ sẵn thành đa giác theo layer, phân lớp theo độ dốc mặt (lề + nền).
  - ket_cau_nen  (module tdtn): vùng vật liệu ghép từ đường kết cấu nền, nhận theo layer và bề dày; phân lớp song song
                                mặt trên hoặc lề + nền dưới một lớp tham chiếu.
Mọi tên layer, tỉ lệ, cửa sổ gom, quy tắc chiều dày, thông tin pháp lý nằm trong tệp cấu hình JSON, không ghi cứng trong mã.
"""
PHIEN_BAN = '1.1.0'   # 1.1.0: đọc tệp đối tượng plugin (nguon_txt), chế độ --ve/--khung/--khong-xuat, dạy nhận dạng
