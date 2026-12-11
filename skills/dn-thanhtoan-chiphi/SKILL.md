---
name: dn-thanhtoan-chiphi
description: Lập hồ sơ đề nghị thanh toán chi phí theo biểu mẫu chung Phương Thành (Giấy đề nghị thanh toán, Bảng kê chứng từ, Báo cáo kết quả công tác) cho công tác phí, mua dịch vụ/phần mềm trả trực tuyến, chi hộ; tự đọc chứng từ, chốt số tiền, soát hóa đơn, xuất Word/Excel và gộp bộ PDF in trình ký.
group: Vận hành
---

# Đề nghị thanh toán chi phí (biểu mẫu chung Phương Thành)

Gọi bằng `/dn-thanhtoan-chiphi`. Thư mục skill = thư mục chứa file này (`<SKILL>`).

## 0. Nguyên tắc
1. **Giữ đúng mẫu, chỉ thay nội dung.** Mẫu trống nằm trong `<SKILL>/mau/`: `01_Giay_de_nghi_thanh_toan.docx`, `02_Bang_ke_chung_tu.xlsx`, `03_Bao_cao_ket_qua_cong_tac.docx`. Không dựng lại từ trang trắng.
2. **Số tiền là số VNĐ thực tế đã chi.** Khoản trả bằng ngoại tệ thì lấy đúng số VNĐ bị trừ trên tài khoản/thẻ (đã gồm thuế và phí chuyển đổi ngoại tệ), KHÔNG tự quy đổi theo tỷ giá. Thẻ tín dụng chỉ báo hạn mức khả dụng thì: số trừ = hạn mức trước giao dịch - hạn mức khả dụng còn lại (hỏi người dùng hạn mức trước giao dịch).
3. **Không bịa, không nhẩm.** Thiếu chứng từ, thiếu số tiền, thiếu tài khoản nhận thì HỎI. Mọi phép tính qua `tinh_python`.
4. **Excel chỉ dựng bằng chính Excel (COM)**, không dùng openpyxl để ghi (openpyxl làm hỏng tệp mẫu, mất độ rộng cột). Script đã làm sẵn.
5. **Không ghi cứng tên người.** Người đề nghị, chức vụ, bộ phận, tài khoản lấy từ người dùng đang làm việc hoặc hỏi.

## 1. Quy trình 8 bước

| Bước | Việc | Điểm dừng |
|---|---|---|
| 1 | Nhận chứng từ (PDF, ảnh): văn bản phê duyệt/chủ trương (nếu có), hóa đơn, chứng từ trừ tiền (sao kê, thông báo, vé, hóa đơn taxi...). Xác định loại: **công tác phí** (cần Báo cáo kết quả công tác) hay **chi phí khác**. | |
| 2 | Đọc từng chứng từ: mở ảnh/PDF (PdfCraft hoặc Read), ghi số hóa đơn, ngày, số tiền, người chi. | |
| 3 | Chốt số tiền từng khoản theo nguyên tắc 0.2, tính bằng `tinh_python`, kiểm ngược. Trình bảng: khoản - số tiền - căn cứ. | **Dừng 1**: người dùng xác nhận số tiền |
| 4 | Soát chứng từ: hóa đơn đứng tên Công ty (tên, **MST 0101511949**, địa chỉ trụ sở); số tiền khớp văn bản phê duyệt; ngày chi nằm trong thời gian được duyệt; còn khoản nào thiếu chứng từ. | **Dừng 2** nếu có chứng từ sai/thiếu: báo trước khi lập |
| 5 | Viết tệp cấu hình `cau_hinh.json` (mục 2) vào thư mục kết quả. | |
| 6 | Chạy script (mục 3): sinh Giấy đề nghị (Word), Bảng kê (Excel), Báo cáo công tác (Word, nếu có), xuất PDF bằng Word/Excel, sao chứng từ vào `_chung_tu\CTxx ...`, gộp `00 BO HO SO THANH TOAN - <ten>.pdf`. | |
| 7 | Soát bằng mắt các trang tự lập (render bằng PdfCraft `page_render`): chữ không tràn ô, không sót chữ mẫu, tổng và bằng chữ đúng, chênh lệch chứng từ hợp lý. Lỗi thì sửa cấu hình, chạy lại. | |
| 8 | Báo người dùng: tổng tiền, bảng từng khoản, đường dẫn các tệp, cảnh báo chứng từ còn tồn tại. | |

**Nơi lưu kết quả:** `<thư mục dự án đang mở>\Ho so thanh toan\<yyyy.mm.dd> <Ten ngan>\`. Không lưu lên kho mạng công ty.

**Thứ tự bộ hồ sơ PDF:** Giấy đề nghị, Bảng kê, Báo cáo công tác (nếu có), rồi chứng từ theo thứ tự trong cấu hình (nên xếp: văn bản phê duyệt, rồi từng cặp hóa đơn và chứng từ trừ tiền của mỗi người). Ảnh chứng từ được đặt lên trang A4.

## 2. Cấu hình `cau_hinh.json`
Mẫu đầy đủ: `<SKILL>/mau/cau_hinh_mau.json`. Các trường:

| Trường | Bắt buộc | Ý nghĩa |
|---|---|---|
| `ten_ho_so` | có | tên ngắn, dùng đặt tên tệp |
| `thu_muc_ra` | có | thư mục kết quả (mục 1) |
| `ngay_lap` | có | `dd/mm/yyyy` |
| `nguoi_de_nghi` | có | `ho_ten`, `chuc_vu`, `bo_phan`; `stk`, `ngan_hang` nếu tiền trả về chính người đề nghị |
| `noi_dung` | có | câu sau "Xin đề nghị thanh toán các khoản như sau:" (nêu căn cứ phê duyệt nếu có) |
| `nhom` | có | các mục La Mã của bảng kê: `ten`, `dien_giai` (dòng trên giấy đề nghị, tùy chọn), `khoan`: [`ngay`, `noi_dung`, `so_tien` (số nguyên VNĐ), `so_ct` (số chứng từ/hóa đơn, bỏ trống nếu không có), `gia_tri_ct` (mặc định = số tiền)] |
| `dong_de_nghi` | không | thay các dòng diễn giải trên giấy đề nghị: [`text`, `so_tien`]; tổng phải bằng tổng bảng kê |
| `nhan_tien` | không | nhiều người nhận: [`ten`, `stk`, `ngan_hang`, `so_tien`]; tổng phải bằng tổng bảng kê. Bỏ trống = trả hết cho người đề nghị |
| `ghi_chu_de_nghi` | không | thay dòng "(Chi phí chi tiết xem bảng kê kèm theo)." |
| `bao_cao_cong_tac` | công tác phí | `ngay`, `dong`: [`tu_ngay`, `den_ngay`, `dia_diem`, `noi_dung` (list), `ket_qua` (list), `ghi_chu`] |
| `chung_tu` | không | [`tep` (đường dẫn), `ten` (tên ngắn không dấu)] theo đúng thứ tự gộp |

Script tự chặn khi: thiếu trường, số tiền không phải số nguyên dương, tổng người nhận hoặc tổng dòng đề nghị lệch tổng bảng kê, tệp chứng từ không tồn tại, tổng Excel tính lại lệch tổng cấu hình.

## 3. Chạy script
Trong Kuro dùng tool `tinh_python` (môi trường có sẵn python-docx, pywin32, Pillow, pypdfium2; máy cần MS Word + Excel):
```python
import runpy, sys
sys.argv = ['x', r'<thư mục kết quả>\cau_hinh.json']
runpy.run_path(r'<SKILL>\scripts\lap_ho_so.py', run_name='__main__')
```
Kết quả in ra: tổng tiền, bằng chữ, từng người nhận, đường dẫn bộ PDF và số trang tự lập cần soát.

Tệp sinh ra: `01 Giay de nghi thanh toan - <ten>.docx`, `02 Bang ke chung tu - <ten>.xlsx`, `03 Bao cao ket qua cong tac - <ten>.docx` (nếu có), `00 BO HO SO THANH TOAN - <ten>.pdf`, `_pdf\`, `_chung_tu\`.

## 4. Lưu ý nghiệp vụ đã gặp
- Hóa đơn dịch vụ nước ngoài (Anthropic, Google...) phải khai đúng tên Công ty, MST 0101511949, địa chỉ trụ sở trong tài khoản trước kỳ thanh toán; sai thì cảnh báo người dùng trao đổi kế toán.
- Bảng kê: dòng mục La Mã tự cộng các khoản; dòng Tổng = tổng cột /2 (theo mẫu); "Giá trị chênh lệch chứng từ" = phần chi không có chứng từ (ăn uống, nước...), đúng là âm khi có khoản không hóa đơn.
- Ngày ghi dạng chữ `dd/mm/yyyy` (hoặc khoảng `15/7/2026 - 15/9/2026`) để Excel không đảo ngày tháng.
