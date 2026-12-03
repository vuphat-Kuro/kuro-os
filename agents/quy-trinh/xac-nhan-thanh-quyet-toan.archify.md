# XNKL thanh, quyết toán - Giới thiệu & Quy trình làm việc {#xnkl-guide}

Agent soát và lập hồ sơ xác nhận khối lượng thanh toán, quyết toán cho thầu phụ và đội thi công. Quy trình bám chuẩn gói `AGENT_XNKL_THANH_QUYET_TOAN`.

- Đối chiếu độc lập bản scan BĐH với hợp đồng, phiếu Phòng đã ký kỳ trước và bảng dữ liệu nguyên tử `BVTC`.
- Xuất đúng bộ phiếu Excel từ mẫu `MAU_XNKL_KTTC.xlsx`, gắn công thức động `KL_NGUYEN_TU` và `TINH_BO_SUNG_VTC` khi quyết toán.
- Kế thừa số lũy kế từ `xnkl_thanh_quyet_toan.db` và mở tiếp tệp Excel đợt trước đã duyệt từ đợt 2 trở đi.

@answer scope="Nhóm Việc thường xuyên PKTTC · Công ty Phương Thành"
@meta locale=vi style=clean

## Quy trình làm việc của Agent hoạt động thế nào? {#quy-trinh}

@workflow id=wf-xnkl title="Quy trình làm việc - XNKL thanh, quyết toán"
| role external | Đầu vào và hỏi soát |
| role backend | Đối chiếu và dựng nháp |
| role security | Kiểm soát và kiểm định |
| role database | Kho nguyên tử và .db |
| role frontend | Hồ sơ giao soát |
| lane khoi_dong | 1. Khởi động |
| lane doi_chieu | 2. Đối chiếu |
| lane dung_nhap | 3. Dựng và kiểm |
| lane ban_giao | 4. Duyệt và lưu |
| cong_mo | Đọc GOI và hỏi ký | backend | khoi_dong |
| tra_hd_ky_truoc | Tra HĐ và .db kỳ trước | database | khoi_dong |
| doc_scan_bdh | Đọc scan BĐH | external | doi_chieu |
| lay_bvtc | Lấy BVTC nguyên tử | database | doi_chieu |
| du_can_cu | Đủ căn cứ? | security | doi_chieu |
| ghi_cau_hoi | Ghi cau-hoi.md | external | doi_chieu |
| dung_nhap_xlsx | Dựng nháp Excel | backend | dung_nhap |
| kiem_3_lop | Kiểm 3 lớp + ảnh | security | dung_nhap |
| giao_nhap | Giao 99_TEMP soát | frontend | ban_giao |
| luu_duyet_xnkl | Đưa 04_KHO và chốt .db | database | ban_giao |
| cong_mo > tra_hd_ky_truoc | | |
| tra_hd_ky_truoc > doc_scan_bdh | Đợt 2 dùng .db | |
| doc_scan_bdh > lay_bvtc | | |
| lay_bvtc > du_can_cu | Kiểm 2 cách | |
| du_can_cu > ghi_cau_hoi | Thiếu | security |
| du_can_cu > dung_nhap_xlsx | Đủ | emphasis |
| dung_nhap_xlsx > kiem_3_lop | | |
| kiem_3_lop > dung_nhap_xlsx | Lỗi | dashed |
| kiem_3_lop > giao_nhap | Đạt | emphasis |
| giao_nhap > luu_duyet_xnkl | Chốt duyệt | emphasis |

@steps id=steps-xnkl
| s_xn_1 | Đọc GOI và hỏi ký | Dò `<NGHIA>` và `<GOI>`, đọc `cau-hinh.json`, in dòng xác nhận phiên bản và hỏi rõ người lập, người kiểm tra, người duyệt. | wf-xnkl | cong_mo |
| s_xn_2 | Tra HĐ và .db kỳ trước | Đọc hợp đồng của đúng đội đang soát; từ đợt 2 trở đi lấy lũy kế từ `xnkl_thanh_quyet_toan.db` và mở tiếp Excel đã duyệt. | wf-xnkl | tra_hd_ky_truoc |
| s_xn_3 | Đọc scan BĐH | Render PDF scan sang PNG (130 dpi), chép bảng theo từng trang nguồn và kiểm cộng dọc các cột khối lượng. | wf-xnkl | doc_scan_bdh |
| s_xn_4 | Lấy BVTC nguyên tử | Chỉ lấy khối lượng thiết kế từ `MUC_LUC_CHINH_THUC.json` và DB chính thức, kèm truy vết nguồn và kiểm chéo 2 cách. | wf-xnkl | lay_bvtc |
| s_xn_5 | Ghi cau-hoi.md | Thiếu BVTC, thiếu phiếu kỳ trước, lệch BĐH hoặc thiếu biên bản định mức đổ bê tông thì dừng hỏi anh trước khi lập nháp. | wf-xnkl | ghi_cau_hoi |
| s_xn_6 | Dựng nháp Excel | Copy `MAU_XNKL_KTTC.xlsx`, điền `TTC`, `1.XNKL`, `4.DGTD`; quyết toán thêm `2.VTC (QT)`, `KL_NGUYEN_TU`, `TINH_BO_SUNG_VTC` và `3.VTLC (QT)`. | wf-xnkl | dung_nhap_xlsx |
| s_xn_7 | Kiểm 3 lớp + ảnh | Chạy `kiem_tra_bo_cuc.py`, `kiem_tra_san_pham.py`, `tinh_lai_excel.py` qua Excel COM rồi xuất ảnh PNG kiểm tra cắt chữ và chữ ký. | wf-xnkl | kiem_3_lop |
| s_xn_8 | Đưa 04_KHO và chốt .db | Nháp đạt lưu ở `99_TEMP\<COMPUTERNAME>\XNKL_THANH_QUYET_TOAN\`; khi anh chốt mới chuyển `04_KHO_DU_AN` và cập nhật `xnkl_thanh_quyet_toan.db`. | wf-xnkl | luu_duyet_xnkl |

## Cần chuẩn bị gì và nhận về sản phẩm nào? {#dau-vao-ra}

| Giai đoạn | Nội dung / Hồ sơ | Vị trí lưu trữ |
| --- | --- | --- |
| Đầu vào bắt buộc | `ma_du_an`, `ten_doi`, `loai` (`dot`/`qt`), `so_dot`, tệp scan đối chiếu BĐH | Kèm hồ sơ BĐH và DB nguyên tử chính thức của dự án |
| Nháp giao người soát | `NHAP_*.xlsx`, `ket-qua.json` (`status: dat`), ảnh in thử PNG, `cau-hoi.md` | `<NGHIA>\99_TEMP\<COMPUTERNAME>\XNKL_THANH_QUYET_TOAN\<MaDuAn>\<doi>\<dot>\` |
| Hồ sơ đã chốt duyệt | Bản Excel gốc dùng tiếp cho các đợt sau {good:Mở tiếp từ đợt trước} | `<NGHIA>\04_KHO_DU_AN\<MaDuAn>\11_THAU_PHU_VA_DOI_GIAO_KHOAN\03_...` hoặc `04_...` |
| CSDL kế thừa đợt sau | Khối lượng lũy kế, tiến độ và vật tư đã chốt duyệt | `<NGHIA>\05_DU_LIEU_SO_NGUYEN_TU\03_DU_LIEU_CHINH_THUC\<MaDuAn>\DB\xnkl_thanh_quyet_toan.db` |

## Ranh giới quyền hạn và nguyên tắc bắt buộc {#ranh-gioi}

@callout id=co-xn-warning level=warning title="Ranh giới QĐ 78 và điều cấm"
Phòng KT-TC chỉ xác nhận khối lượng, tiến độ và vật tư theo hợp đồng và BVTC; không tính giá trị tiền, đơn giá hay trừ cấp vật tư (thuộc Phòng KT-KH).
Không tự bóc BVTC thay cho bảng nguyên tử, không lấy số BĐH đề nghị làm chuẩn và không tự điền cột `Ghi chú` trên phiếu in.
Không ghi sửa xóa trên `05_DU_LIEU_SO_NGUYEN_TU`, `<GOI>` hay kho mạng công ty; không tự ký hoặc phát hành hồ sơ.

@facts id=facts-xnkl
| Nhóm nghiệp vụ | Việc thường xuyên PKTTC |
| Gói cấu hình | `AGENT_XNKL_THANH_QUYET_TOAN` (`config/`, `templates/`, `tools/`) |
| Phiếu thanh toán đợt | `1.XNKL` và `4.DGTD` (ẩn `2.VTC (QT)` và `3.VTLC (QT)`) |
| Phiếu quyết toán | `1.XNKL`, `2.VTC (QT)`, `3.VTLC (QT)` (nếu có vật tư luân chuyển), `4.DGTD` |

## Checklist nhanh trước khi giao việc cho Agent {#checklist}

- [ ] Cung cấp đúng `ma_du_an`, `ten_doi`, loại hồ sơ (`dot` hoặc `qt`) và số đợt.
- [ ] Đính kèm tệp scan đối chiếu khối lượng của BĐH (và biên bản định mức đổ bê tông nếu là quyết toán).
- [ ] Xác nhận họ tên người lập, người kiểm tra và người duyệt ngay ở đầu phiên.
- [ ] Kiểm tra danh sách mục lệch hoặc thiếu căn cứ ở sheet `GHI_CHU` trước khi chốt duyệt.
