# MẪU TỆP ĐỀ XUẤT BỔ SUNG TRƯỜNG / HẠNG MỤC MỚI (TẠO RIÊNG THEO MÃ MÁY)

> **Quy tắc đặt tên tệp:** `DXT_<YYYYMMDD_HHMM>__<MaMay>__<NguoiDung>__<MaNhom_HangMuc>.md`
> **Nơi lưu:** `01_YEU_CAU_TRUONG_CHUAN\02_DE_XUAT_TU_CAC_MAY\CHO_TONG_HOP\`
> **Nguyên tắc:** Mỗi máy tạo tệp riêng của mình, tuyệt đối không sửa tệp `DXT_*` của máy khác và không sửa trực tiếp `01_BANG_CHUAN_HIEN_HANH\`.

---

## 1. Thông tin định danh đề xuất
- **Mã máy (`COMPUTERNAME`):** `<ví dụ: PC-KTTC-03>`
- **Người thực hiện:** `<tên kỹ sư>`
- **Thời gian tạo:** `<YYYY-MM-DD HH:MM>`
- **Dự án & Lô bóc phát sinh:** `<ví dụ: XL01_MR_HCMC_LT / 20261203_0915__PC-KTTC-03__Minh__CongHop>`
- **Loại đề xuất:** `[ ] Bổ sung trường vào bảng đã có (<tên tệp>)` / `[ ] Tạo bảng hạng mục mới (<số dự kiến + mã tiền tố>)`
- **Đã kiểm tra `CHO_TONG_HOP\` trước khi tạo:** `[ ] Chưa có máy nào đề xuất` / `[ ] Kế thừa đề xuất <tên tệp DXT của máy trước> và bổ sung thêm`

## 2. Lý do nghiệp vụ & Minh chứng từ bản vẽ gốc
- **Tệp bản vẽ minh chứng (đường dẫn tương đối/UNC, ký hiệu tờ, trang PDF):** `<ghi cụ thể>`
- **Công việc cần dùng trường này (`>= 2` việc hoặc cần để tính kiểm hình học):** `<ví dụ: tính kiểm thể tích bê tông thân cống hộp từ kích thước vát góc nách cống + lập BPTC ván khuôn trong>`

## 3. Bảng trường đề xuất chi tiết (đúng khuôn 8 cột chuẩn)

| Mã đề xuất | Tên cột chuẩn (`snake_case`) | Mô tả trường (đơn trị) | Kiểu | Đơn vị | B/K | Việc dùng | Nguồn bản vẽ & Quy tắc bóc |
|---|---|---|---|---|---|---|---|
| `CO-01` | `so_ngan_cong` | Số ngăn của cống hộp hoặc số cửa cống tròn | `INTEGER` | `-` | `B` | `TẤT CẢ` | Bố trí chung cống / Mặt cắt ngang cống |
| `CO-02` | `khau_do_rong_1_ngan_mm` | Khẩu độ thông thủy bề rộng 1 ngăn cống | `REAL` | `mm` | `B` | `DC, TQT, BP, VT` | Mặt cắt ngang cống |

## 4. Áp dụng tạm trong lô bóc hiện tại
- **Tên bảng chứa cột tạm trong `du_lieu_lo.db`:** `<ghi tên bảng>`
- **Ghi chú xử lý nếu có trường chỉ có ở một số tờ bản vẽ:** `<ghi rõ>`

---
## 5. Phần dành cho Người quản lý khi tổng hợp định kỳ (máy đề xuất để trống)
- **Ngày rà soát:**
- **Kết quả:** `[ ] Duyệt giữ nguyên` / `[ ] Duyệt có chuẩn hóa tên cột` / `[ ] Không đưa vào gốc (chuyển Tầng Vận hành)`
- **Chi tiết điều chỉnh (nếu có) & Phiên bản bộ trường đã gộp:**
