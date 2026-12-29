---
name: "boc-bang-nguyen-tu-goc"
description: "Quy trình chuẩn toàn phòng bóc hồ sơ thiết kế (TKKT, BVTC) thành bảng dữ liệu nguyên tử gốc trên thư mục chung 05_DU_LIEU_SO_NGUYEN_TU: đọc quy tắc & bảng trường sống trên ổ chung, hỏi lại Bước 0, 7 bước bóc, lưu vùng tạm theo mã máy, đề xuất mở rộng trường không xung đột."
group: "Việc thường xuyên PKTTC"
---

# Bóc bảng dữ liệu nguyên tử gốc (v0.4 - Đa máy)

Skill dùng cho Agent `ky-su-boc-bang-nguyen-tu` và mọi phiên Kuro trong phòng khi làm việc với dữ liệu nguyên tử gốc.

## 1. Đọc nguồn quy tắc sống trên ổ chung trước khi làm (Bắt buộc)
1. Dò gốc chung: biến `PT_NGUYEN_TU_ROOT` -> `\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\NGHIA\05_DU_LIEU_SO_NGUYEN_TU` -> `X:\KY THUAT THI CONG\NGHIA\05_DU_LIEU_SO_NGUYEN_TU`.
2. Đọc trực tiếp từ gốc chung:
   - `00_QUY_TAC_LAM_VIEC\00_DOC_TRUOC_QUY_TAC_CHUNG.md` và `QUY_TRINH_7_BUOC_VA_3_CHE_DO.md`
   - `01_YEU_CAU_TRUONG_CHUAN\00_CHI_MUC_VA_NGUYEN_TAC_TRUONG.md`
   - `01_YEU_CAU_TRUONG_CHUAN\01_BANG_CHUAN_HIEN_HANH\01_CHUNG_DINH_DANH_VA_TRUC_VI_TRI.md` + tệp hạng mục cần bóc
   - Liệt kê 1 cấp `01_YEU_CAU_TRUONG_CHUAN\02_DE_XUAT_TU_CAC_MAY\CHO_TONG_HOP\`
3. In dòng xác nhận mở đầu: `[GỐC: 05_DU_LIEU_SO_NGUYEN_TU | QUY TẮC: <v...> | BỘ TRƯỜNG: <v...> | MÃ MÁY: <COMPUTERNAME> | CHẾ ĐỘ: TRỰC TUYẾN]`.
4. **Chỉ khi mất kết nối mạng hoàn toàn** mới đọc bản sao dự phòng trong `references/_du_phong_offline/` của skill này, hỏi người dùng thư mục tạm cục bộ và làm theo `QUY_TAC_NGOAI_TUYEN_VA_DONG_BO.md`.

## 2. Ba chế độ & Bảy bước rạch ròi
- **Bước 0:** Dùng `references/CAU_HOI_HOI_LAI.md` hỏi các mục chưa rõ (hạng mục, phạm vi Phương Thành, đợt bản vẽ, chế độ A/B/C, loại so sánh).
- **Bước 1..7:** Thực hiện đúng 7 bước theo `00_QUY_TAC_LAM_VIEC\QUY_TRINH_7_BUOC_VA_3_CHE_DO.md`. Dùng công cụ tại `00_QUY_TAC_LAM_VIEC\cong_cu_chung\` trên ổ chung (hoặc `scripts/` của skill khi ngoại tuyến): `quet_ho_so.py`, `ocr_trang_pdf.py`, `so_hai_pdf.py`.
- **Dữ liệu duyệt (Bước 1):** đọc trang bìa, dấu, quyết định rồi ghi `CH-15a..h` cho từng đợt vào `ver_dot_phat_hanh` và bảng cùng tên trong `PHIEU_NOP_LO_BOC.md`. Không có thì để trống.
- **Bản vẽ gốc (khi nhập kho đã được duyệt):** chép vào `04_KHO_DU_AN` theo mã đợt, kiểm SHA-256, ghi `duong_dan_kho`, theo Điều 9 của `00_DOC_TRUOC_QUY_TAC_CHUNG.md`. Thiếu thì để trống, không chặn nhập kho.
- **Nơi ghi duy nhất của máy nhân viên:**
  - Lô kết quả: `02_VUNG_TAM_CHO_DUYET\CHO_DUYET\<MaDuAn>\<YYYYMMDD_HHMM>__<MaMay>__<NguoiDung>__<HangMuc>\` (gồm `PHIEU_NOP_LO_BOC.md`, `BAO_CAO_7_BUOC.md`, `du_lieu_lo.db`, `EXCEL\`, `scripts\`, `trung_gian\`).
  - Đề xuất thêm trường / thêm hạng mục: `01_YEU_CAU_TRUONG_CHUAN\02_DE_XUAT_TU_CAC_MAY\CHO_TONG_HOP\DXT_<YYYYMMDD_HHMM>__<MaMay>__<NguoiDung>__<MaNhom>.md`.
  - Mở DB trong `03_DU_LIEU_CHINH_THUC\` bằng `sqlite3.connect("file:...?mode=ro&immutable=1", uri=True)`. Không ghi thẳng vào `03_DU_LIEU_CHINH_THUC\` và `01_BANG_CHUAN_HIEN_HANH\`.
