# MẪU PHIẾU NỘP LÔ BÓC TẠI VÙNG TẠM CHỜ DUYỆT (`PHIEU_NOP_LO_BOC.md`)

> Đặt tại gốc thư mục lô: `02_VUNG_TAM_CHO_DUYET\CHO_DUYET\<MaDuAn>\<YYYYMMDD_HHMM>__<MaMay>__<NguoiDung>__<HangMuc>\PHIEU_NOP_LO_BOC.md`

---

## 1. Định danh lô công việc
- **Mã lô:** `<YYYYMMDD_HHMM>__<MaMay>__<NguoiDung>__<HangMuc>`
- **Dự án:** `<MaDuAn>_<TenDuAn>`
- **Máy thực hiện (`COMPUTERNAME`) / Người thực hiện:** `<MaMay>` / `<NguoiDung>`
- **Phiên bản Quy tắc chung & Bộ trường đã nạp ở đầu phiên:** `Quy tắc v... | Bộ trường v...`
- **Chế độ thực hiện:** `A - Bóc mới / bổ sung` | `B - Kiểm tra hồ sơ` | `C - So sánh theo yêu cầu`
- **Phạm vi thực hiện (đã xác nhận thuộc phạm vi Phương Thành):** `<ghi rõ trụ/nhịp/đoạn tuyến>`

## 2. Nguồn bản vẽ đã dùng
| Mã đợt tạm | Tên tệp PDF / CAD | Đường dẫn nguồn | Số trang | SHA-256 | Trạng thái MDR |
|---|---|---|---|---|---|
| `...` | `...` | `...` | `...` | `...` | `...` |

**Dữ liệu duyệt của từng đợt** (`CH-15a..i`; hồ sơ không có thì để trống, ghi căn cứ là trang bìa hoặc trang PDF nào):

| Mã đợt | Số quyết định | Ngày duyệt | Cơ quan duyệt | Người ký duyệt | Thẩm tra | Thẩm định | Trạng thái hồ sơ | Đợt thay thế | Đường dẫn trong kho | Căn cứ |
|---|---|---|---|---|---|---|---|---|---|---|
| `...` | | | | | | | | | | |

## 3. Trạng thái trung thực 7 bước (`Đạt` / `Một phần` / `Chưa làm`)
| Bước | Trạng thái | Tóm tắt kết quả & Số liệu chính |
|---|---|---|
| 1. Hồ sơ và đợt | `...` | `...` |
| 2. Kiểm tra kích thước bản vẽ | `...` | `...` |
| 3. Bảng tổng hợp trong bản vẽ so kích thước | `...` | `...` |
| 4. Tổng hợp từ các bảng chi tiết | `...` | `...` |
| 5. Kiểm tra độ đủ trường | `...` | `...` |
| 6. Bóc vào `du_lieu_lo.db` & xuất Excel | `...` | `...` |
| 7. Báo cáo & tồn đọng | `...` | Xem chi tiết tại `BAO_CAO_7_BUOC.md` |

## 4. Tệp bàn giao trong lô & Đề xuất trường đi kèm
- **Tệp DB lô:** `du_lieu_lo.db` (SHA-256: `<...>`, số bảng: `<...>`, tổng số dòng nguyên tử: `<...>`)
- **Tệp Excel kiểm tra (đã tính lại công thức 0 lỗi):** `EXCEL\<...>.xlsx`
- **Tệp đề xuất bổ sung trường liên quan (nếu có):** `01_YEU_CAU_TRUONG_CHUAN\02_DE_XUAT_TU_CAC_MAY\CHO_TONG_HOP\<DXT_...md>` (`Không có` nếu dùng 100% trường chuẩn hiện hành)

## 5. Điểm cảnh báo / Chênh lệch cần Người quản lý quyết định trước khi nhập kho chính thức
1. `[XÁC NHẬN / NHẬN ĐỊNH]` `<Mô tả ngắn kèm tên tệp PDF, ký hiệu tờ, số trang PDF của hai nguồn>`
