# Soạn thảo Văn bản - Giới thiệu & Quy trình làm việc {#soan-van-ban-guide}

Agent soạn thảo và xuất bản công văn, tờ trình của Phòng KT-TC theo mẫu `BM01` và `BM03A`. Thể thức tuân thủ Nghị định 30/2020/NĐ-CP.

- Nhân bản trực tiếp từ mẫu đã phê duyệt bằng `bm03a_builder.py` hoặc `van_ban_engine.py`, không dựng Word trắng.
- Áp dụng trọn vẹn Bộ 10 quy chuẩn thể thức `BM03A` trình Ban Lãnh đạo Công ty.
- Chạy kiểm tra tự động `kiem_tra_form.py` trước khi bàn giao bản thảo `.docx`.

@answer scope="Nhóm Việc thường xuyên PKTTC · Công ty Phương Thành"
@meta locale=vi style=clean

## Quy trình làm việc của Agent hoạt động thế nào? {#quy-trinh}

@workflow id=wf-van-ban title="Quy trình làm việc - Soạn thảo Văn bản"
| role external | Yêu cầu và thông tin |
| role backend | Dựng văn bản từ mẫu |
| role security | Kiểm tra thể thức |
| role database | Kho văn bản và .db |
| role frontend | Bản thảo và phát hành |
| lane tiep_nhan | 1. Chọn mẫu và nguồn |
| lane dung_file | 2. Soạn và kiểm form |
| lane ban_hanh | 3. Phê duyệt và lưu |
| xac_dinh_mau | Chọn BM01 hay BM03A | external | tiep_nhan |
| tra_db_truoc | Tra .db văn bản trước | database | tiep_nhan |
| du_thong_tin | Đủ thông tin lập? | security | tiep_nhan |
| hoi_gop | Hỏi gộp phần thiếu | external | tiep_nhan |
| dung_mau | Nhân bản mẫu chuẩn | backend | dung_file |
| kiem_form | Chạy kiem_tra_form.py | security | dung_file |
| luu_nhap_vb | Xuất DOCX vào 99_TEMP | frontend | dung_file |
| duyet_phat_hanh | Anh duyệt phát hành? | security | ban_hanh |
| luu_chinh_thuc | Chuyển kho 04_CONG_VAN | database | ban_hanh |
| xac_dinh_mau > tra_db_truoc | | |
| tra_db_truoc > du_thong_tin | Nhắc nguồn | |
| du_thong_tin > hoi_gop | Thiếu | security |
| du_thong_tin > dung_mau | Đủ | |
| hoi_gop > dung_mau | | |
| dung_mau > kiem_form | Thay chữ | emphasis |
| kiem_form > dung_mau | Có LỖI | dashed |
| kiem_form > luu_nhap_vb | Đạt | emphasis |
| luu_nhap_vb > duyet_phat_hanh | Giao soát | |
| duyet_phat_hanh > luu_chinh_thuc | Đã duyệt | emphasis |

@steps id=steps-van-ban
| s_vb_1 | Chọn BM01 hay BM03A | Gửi Chủ đầu tư, TVGS, đối tác ngoài dùng `BM01`. Văn bản nội bộ hoặc trình Ban Lãnh đạo Công ty dùng `BM03A`. | wf-van-ban | xac_dinh_mau |
| s_vb_2 | Tra .db văn bản trước | Với văn bản tiếp nối hoặc điều chỉnh, đọc siêu dữ liệu từ `soan_thao_cong_van.db` và dùng tiếp tệp gốc đã duyệt. | wf-van-ban | tra_db_truoc |
| s_vb_3 | Hỏi gộp phần thiếu | Nếu thiếu nơi nhận, trích yếu, căn cứ hoặc số liệu, hỏi gộp một lần; chỗ chưa có đánh dấu `[CẦN BỔ SUNG: ...]`. | wf-van-ban | hoi_gop |
| s_vb_4 | Nhân bản mẫu chuẩn | Gọi `build_bm03a_document` hoặc `van_ban_engine.py clone` để giữ nguyên logo, lề, cỡ chữ, bảng ký và khối Ý kiến Lãnh đạo. | wf-van-ban | dung_mau |
| s_vb_5 | Chạy kiem_tra_form.py | Đối chiếu tự động từng chi tiết thể thức với mẫu duyệt. Nếu còn dòng `LỖI`, sửa và dựng lại cho tới khi sạch lỗi. | wf-van-ban | kiem_form |
| s_vb_6 | Xuất DOCX vào 99_TEMP | Lưu bản thảo `NHAP_*.docx` vào `<NGHIA>\99_TEMP\<COMPUTERNAME>\SOAN_THAO_CONG_VAN\<MaDuAn>\`, không tự xuất PDF. | wf-van-ban | luu_nhap_vb |
| s_vb_7 | Chuyển kho 04_CONG_VAN | Chỉ khi anh ra lệnh duyệt, chuyển bản chính thức vào `04_CONG_VAN_VA_TRAO_DOI\02_Cong_van_di_va_To_trinh\` và ghi `.db`. | wf-van-ban | luu_chinh_thuc |

## Cần chuẩn bị gì và nhận về sản phẩm nào? {#dau-vao-ra}

| Giai đoạn | Nội dung / Hồ sơ | Vị trí lưu trữ |
| --- | --- | --- |
| Đầu vào chuẩn bị | Trích yếu, nơi nhận, căn cứ nội bộ/kỹ thuật, số liệu kèm phụ lục | Tài liệu nguồn hoặc trích xuất từ `.db` văn bản trước |
| Bản thảo chờ duyệt | Tệp Word `NHAP_*.docx` đã qua kiểm tra `kiem_tra_form.py` {good:Chỉ xuất .docx} | `<NGHIA>\99_TEMP\<COMPUTERNAME>\SOAN_THAO_CONG_VAN\<MaDuAn>\` |
| Văn bản ban hành | Tệp gốc đã duyệt phát hành vào hồ sơ dự án | `<NGHIA>\04_KHO_DU_AN\<MaDuAn>\04_CONG_VAN_VA_TRAO_DOI\02_Cong_van_di_va_To_trinh\` |
| Nhật ký theo dõi | Siêu dữ liệu số văn bản, ngày, trích yếu, người ký để tra cứu lần sau | `<NGHIA>\05_DU_LIEU_SO_NGUYEN_TU\03_DU_LIEU_CHINH_THUC\<MaDuAn>\DB\soan_thao_cong_van.db` |

## Ranh giới quyền hạn và nguyên tắc bắt buộc {#ranh-gioi}

@callout id=co-vb-warning level=warning title="Điều cấm tuyệt đối"
Cấm tự dựng Word từ trang trắng, cấm tự đổi lề, cỡ chữ, header, khối ký 2 dòng hoặc xóa khối `Ý KIẾN BAN LÃNH ĐẠO CÔNG TY`.
Cấm tự ý phát hành văn bản hoặc chuyển tệp vào hồ sơ pháp lý khi chưa có lệnh duyệt của anh.
Cấm bịa số văn bản, ngày tháng, tên người ký hay số liệu kỹ thuật; mặc định chỉ xuất `.docx`, không tự xuất `.pdf`.

@facts id=facts-van-ban
| Nhóm nghiệp vụ | Việc thường xuyên PKTTC |
| Skill đi kèm | `soan-thao-cong-van` |
| Công cụ kiểm | `scripts/bm03a_builder.py`, `scripts/kiem_tra_form.py` |
| Cấu trúc nội dung | Căn cứ 1-3 dòng, thân bài 2-4 đoạn ngắn, kết `Trân trọng cảm ơn!`, số liệu đưa vào Phụ lục |

## Checklist nhanh trước khi giao việc cho Agent {#checklist}

- [ ] Xác định rõ đối tượng nhận để chọn đúng mẫu `BM01` (gửi ngoài) hay `BM03A` (nội bộ/trình Lãnh đạo).
- [ ] Cung cấp căn cứ kỹ thuật, báo cáo BĐH hoặc số liệu đối chiếu cần đưa vào thân bài/phụ lục.
- [ ] Xác nhận rõ các mục `[CẦN BỔ SUNG]` và kiểm tra lại tên người ký trước khi duyệt.
- [ ] Ra lệnh "duyệt" rõ ràng khi muốn chuyển bản thảo sang thư mục ban hành chính thức.
