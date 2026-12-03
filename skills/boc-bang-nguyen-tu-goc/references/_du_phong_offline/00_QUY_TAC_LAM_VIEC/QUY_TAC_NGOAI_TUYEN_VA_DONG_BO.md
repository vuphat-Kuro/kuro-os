# QUY TẮC LÀM VIỆC NGOẠI TUYẾN VÀ ĐỒNG BỘ VỀ `05_DU_LIEU_SO_NGUYEN_TU`

> Áp dụng duy nhất khi máy tính nhân viên mất kết nối mạng nội bộ / VPN và không truy cập được cả đường dẫn UNC `\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\NGHIA\05_DU_LIEU_SO_NGUYEN_TU` lẫn ổ map tương ứng (Điều 3 của `00_DOC_TRUOC_QUY_TAC_CHUNG.md`).

---

## 1. Khi bắt đầu làm việc trong trạng thái mất kết nối
1. Agent phải thông báo rõ ở dòng đầu tiên:
   `[CHẾ ĐỘ: NGOẠI TUYẾN - KHÔNG KẾT NỐI ĐƯỢC 05_DU_LIEU_SO_NGUYEN_TU | MÃ MÁY: <COMPUTERNAME>]`
2. Agent **không tự ý chọn thư mục lưu**, mà hỏi người dùng chỉ định thư mục làm việc tạm trên máy cục bộ (ví dụ `D:\Tam_Boc_Nguyen_Tu`).
3. Agent dùng bản sao dự phòng ngoại tuyến trong gói skill (`references/_du_phong_offline/`) để tra cứu tạm quy tắc và bảng trường, đồng thời ghi rõ vào `PHIEU_NOP_LO_BOC.md` phiên bản bản sao ngoại tuyến đã dùng.
4. Bên trong thư mục người dùng chỉ định, Agent tạo đúng cây thư mục con tương thích 1-1 với vùng tạm trên ổ chung:
   ```text
   <ThuMucTamCucBo>\DONG_BO_05_DU_LIEU_SO_NGUYEN_TU\
   ├── 01_DE_XUAT_TRUONG_CHO_DAY\
   │   └── DXT_<YYYYMMDD_HHMM>__<MaMay>__<NguoiDung>__<MaNhom>.md   (nếu có)
   └── 02_LO_BOC_CHO_DAY\
       └── <MaDuAn>_<TenDuAn>\
           └── <YYYYMMDD_HHMM>__<MaMay>__<NguoiDung>__<HangMuc>\
               ├── PHIEU_NOP_LO_BOC.md
               ├── BAO_CAO_7_BUOC.md
               ├── du_lieu_lo.db
               ├── EXCEL\
               ├── scripts\
               └── trung_gian\
   ```

## 2. Khi kết nối lại được với `05_DU_LIEU_SO_NGUYEN_TU`
1. Đọc lại `01_YEU_CAU_TRUONG_CHUAN\01_BANG_CHUAN_HIEN_HANH\` và `CHO_TONG_HOP\` trên ổ chung xem trong thời gian máy ngoại tuyến có trường mới nào vừa được ban hành hoặc đề xuất trùng với hạng mục vừa bóc không; nếu có khác tên cột tạm thì ghi chú rõ vào `PHIEU_NOP_LO_BOC.md`.
2. Lập danh sách tệp sẽ đồng bộ và hỏi người dùng xác nhận trước khi chép lên ổ chung:
   - Chép tệp `DXT_*.md` (nếu có) vào `01_YEU_CAU_TRUONG_CHUAN\02_DE_XUAT_TU_CAC_MAY\CHO_TONG_HOP\`.
   - Chép thư mục lô `<YYYYMMDD_HHMM>__<MaMay>__...\` vào `02_VUNG_TAM_CHO_DUYET\CHO_DUYET\<MaDuAn>_<TenDuAn>\`.
3. **Cấm tuyệt đối** đồng bộ thẳng từ máy ngoại tuyến vào `03_DU_LIEU_CHINH_THUC\` hoặc ghi đè bất kỳ tệp nào đã có trên ổ chung.
