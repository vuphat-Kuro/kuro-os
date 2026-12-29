# Bóc bảng dữ liệu nguyên tử - Giới thiệu & Quy trình làm việc {#boc-nguyen-tu-guide}

Agent bóc hồ sơ thiết kế (`TKKT`, `BVTC`) thành bảng dữ liệu nguyên tử gốc trên kho `05_DU_LIEU_SO_NGUYEN_TU`. Dữ liệu được quản lý theo mã máy.

- Đọc trực tiếp quy tắc sống trên ổ chung để mọi máy bóc đúng một chuẩn trường.
- Tách riêng lô chờ duyệt theo từng mã máy với cơ sở dữ liệu chính thức đã duyệt.
- Ghi rõ nguồn tệp, tờ và trang PDF cho từng con số, không tính nhẩm.

@answer scope="Nhóm Việc thường xuyên PKTTC · Công ty Phương Thành"
@meta locale=vi style=clean

## Quy trình làm việc của Agent hoạt động thế nào? {#quy-trinh}

@workflow id=wf-nguyen-tu title="Quy trình làm việc - Bóc bảng dữ liệu nguyên tử"
| role external | Đầu vào và người dùng |
| role backend | Bước xử lý của Agent |
| role security | Cổng kiểm soát và duyệt |
| role database | Kho dữ liệu và .db |
| role frontend | Sản phẩm bàn giao |
| lane khoi_dong | 1. Cổng khởi động |
| lane buoc_boc | 2. Bóc bản vẽ |
| lane mo_rong | 3. Đề xuất & nộp lô |
| lane nop_lo | 4. Kiểm duyệt DB |
| do_goc | Dò gốc và quy tắc sống | backend | khoi_dong |
| mang_ok | Kết nối ổ chung? | security | khoi_dong |
| du_phong | Dùng bản ngoại tuyến | external | khoi_dong |
| buoc_0 | Chốt phạm vi Bước 0 | external | buoc_boc |
| boc_7 | Chạy 7 bước bóc | backend | buoc_boc |
| thieu_truong | Thiếu trường chuẩn? | security | buoc_boc |
| tao_dxt | Lập DXT theo mã máy | backend | mo_rong |
| nop_tam | Nộp lô vào vùng tạm | database | mo_rong |
| duyet_chinh | Quản lý duyệt DB gốc | database | nop_lo |
| bao_cao_7 | Xuất báo cáo 7 bước | frontend | nop_lo |
| do_goc > mang_ok | | |
| mang_ok > du_phong | Mất mạng | security |
| mang_ok > buoc_0 | Trực tuyến | emphasis |
| buoc_0 > boc_7 | | |
| boc_7 > thieu_truong | | |
| thieu_truong > tao_dxt | Thiếu | security |
| thieu_truong > nop_tam | Đủ | |
| tao_dxt > nop_tam | | |
| nop_tam > duyet_chinh | Chốt duyệt | emphasis |
| duyet_chinh > bao_cao_7 | | |

@steps id=steps-nguyen-tu
| s_nt_1 | Dò gốc và quy tắc sống | Agent dò biến `PT_NGUYEN_TU_ROOT` hoặc `<NGHIA>`, đọc quy tắc chung, bảng trường chuẩn và kế thừa `DXT_*` đang chờ tổng hợp. | wf-nguyen-tu | do_goc |
| s_nt_2 | Kết nối ổ chung? | In dòng xác nhận phiên bản quy tắc và mã máy. Khi mất mạng, chuyển sang dùng bản dự phòng ngoại tuyến trong skill. | wf-nguyen-tu | mang_ok |
| s_nt_3 | Dùng bản ngoại tuyến | Hỏi anh chỉ định thư mục tạm cục bộ, chạy theo `QUY_TAC_NGOAI_TUYEN_VA_DONG_BO.md` và đồng bộ lại khi có mạng. | wf-nguyen-tu | du_phong |
| s_nt_4 | Chốt phạm vi Bước 0 | Không mặc định `BVTC` đè `TKKT`. Agent hỏi rõ hạng mục, đợt bản vẽ, chế độ A/B/C và mốc so sánh trước khi bóc. | wf-nguyen-tu | buoc_0 |
| s_nt_5 | Chạy 7 bước bóc | Lấy số liệu gốc từ bản vẽ bằng `quet_ho_so.py`, `ocr_trang_pdf.py`, `so_hai_pdf.py`; bill chỉ dùng đối chiếu. Ghi số quyết định, ngày, cơ quan và người ký duyệt của từng đợt; hồ sơ không có thì để trống. | wf-nguyen-tu | boc_7 |
| s_nt_6 | Lập DXT theo mã máy | Khi gặp hạng mục mới hoặc thiếu trường, trình anh xác nhận rồi tạo tệp riêng `DXT_*` theo mã máy trong `CHO_TONG_HOP`. | wf-nguyen-tu | tao_dxt |
| s_nt_7 | Nộp lô vào vùng tạm | Lưu kết quả vào `02_VUNG_TAM_CHO_DUYET\CHO_DUYET\` gồm `du_lieu_lo.db`, Excel, script và `PHIEU_NOP_LO_BOC.md`. | wf-nguyen-tu | nop_tam |
| s_nt_8 | Quản lý duyệt DB gốc | Chỉ người quản lý mới sao lưu DB cũ vào `_lich_su_db` và ghi dữ liệu lô đạt chuẩn vào `03_DU_LIEU_CHINH_THUC`. Bản vẽ gốc của lô chép vào `04_KHO_DU_AN` theo mã đợt; thiếu thì để trống, không chặn nhập kho. | wf-nguyen-tu | duyet_chinh |
| s_nt_9 | Xuất báo cáo 7 bước | Trả kết quả đánh giá `ĐẠT`, `MỘT PHẦN` hoặc `CHƯA LÀM`, phân tách rõ `[XÁC NHẬN]`, `[NHẬN ĐỊNH]`, `[ĐỀ XUẤT]`. | wf-nguyen-tu | bao_cao_7 |

## Cần chuẩn bị gì và nhận về sản phẩm nào? {#dau-vao-ra}

| Giai đoạn | Nội dung / Hồ sơ | Vị trí lưu trữ |
| --- | --- | --- |
| Đầu vào chuẩn bị | Hồ sơ thiết kế `TKKT`/`BVTC`, bill đối chiếu, phạm vi Phương Thành | Kho dự án hoặc thư mục anh chỉ định {good:Chỉ đọc} |
| Lô bóc chờ duyệt | `PHIEU_NOP_LO_BOC.md`, `BAO_CAO_7_BUOC.md`, `du_lieu_lo.db`, `EXCEL` | `02_VUNG_TAM_CHO_DUYET\CHO_DUYET\<MaDuAn>\<LoTheoMaMay>\` |
| Đề xuất mở rộng trường | Tệp đề xuất trường mới theo mã máy không ghi đè máy khác | `01_YEU_CAU_TRUONG_CHUAN\02_DE_XUAT_TU_CAC_MAY\CHO_TONG_HOP\DXT_*.md` |
| Nháp cục bộ khác | Tệp trung gian, bản tính thử khi chưa chốt duyệt | `<NGHIA>\99_TEMP\<Ten_Kuro>\<ten_nghiep_vu>\<MaDuAn>\` |
| Dữ liệu chính thức | CSDL nguyên tử theo dự án để các agent khác truy xuất {good:Đã kiểm duyệt} | `05_DU_LIEU_SO_NGUYEN_TU\03_DU_LIEU_CHINH_THUC\<MaDuAn>\DB\` |

## Ranh giới quyền hạn và nguyên tắc bắt buộc {#ranh-gioi}

@callout id=co-nt-warning level=warning title="Điều cấm tuyệt đối"
Không tự ghi vào `03_DU_LIEU_CHINH_THUC`, không sửa `00_QUY_TAC_LAM_VIEC`, `01_BANG_CHUAN_HIEN_HANH` hay tệp `DXT_*` của máy khác.
Kho `12.KỸ THUẬT THI CÔNG`, kho Hợp đồng và kho BCSL là chỉ đọc tuyệt đối; cấm xóa trên các kho này. Trong `<NGHIA>` (gồm `05_DU_LIEU_SO_NGUYEN_TU`) chỉ xóa khi người dùng yêu cầu, đúng danh sách đã duyệt; vẫn không xóa dữ liệu chính thức, tệp quy tắc và tệp của máy khác.
Không tự tính nhẩm và không áp đặt `BVTC` ưu tiên hơn `TKKT` khi hai bản vẽ có sai khác chưa được xác nhận.

@facts id=facts-nguyen-tu
| Nhóm nghiệp vụ | Việc thường xuyên PKTTC |
| Skill đi kèm | `boc-bang-nguyen-tu-goc` |
| Công cụ chính | `quet_ho_so.py`, `ocr_trang_pdf.py`, `so_hai_pdf.py` |
| Kế thừa dữ liệu | Đọc DB chính thức ở chế độ `mode=ro&immutable=1` và nhắc rõ nguồn cho anh |

## Checklist nhanh trước khi giao việc cho Agent {#checklist}

- [ ] Xác định rõ mã dự án, hạng mục và phạm vi thi công của Phương Thành.
- [ ] Chuẩn bị đường dẫn thư mục bản vẽ `TKKT` hoặc `BVTC` (và bill đối chiếu nếu có).
- [ ] Kiểm tra kết nối mạng tới kho chung `<NGHIA>` (hoặc chọn thư mục tạm nếu làm ngoại tuyến).
- [ ] Chốt mốc so sánh và chế độ bóc `A/B/C` ngay khi Agent hỏi ở Bước 0.
