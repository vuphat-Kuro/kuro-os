# Kỹ sư kế hoạch - Giới thiệu & Quy trình làm việc {#ke-hoach-guide}

Agent lập và kiểm soát tiến độ thi công (`CPM`), báo cáo sản lượng và phân tích `EVM`. Đồng thời đề xuất biện pháp bù tiến độ cho dự án giao thông.

- Xây dựng tiến độ từ cấu trúc `WBS` và năng suất tổ đội trước khi gắn ngày tháng.
- Phân tích sản lượng và chỉ số `EVM` dựa trên khối lượng đã nghiệm thu thực tế.
- Kế thừa trực tiếp dữ liệu `.db` và tệp Excel kỳ trước để cập nhật liên tục qua các kỳ.

@answer scope="Nhóm Việc thường xuyên PKTTC · Kỹ sư hạ tầng"
@meta locale=vi style=clean

## Quy trình làm việc của Agent hoạt động thế nào? {#quy-trinh}

@workflow id=wf-ke-hoach title="Quy trình làm việc - Kỹ sư kế hoạch"
| role external | Đầu vào hiện trường |
| role backend | Phân tích của Agent |
| role security | Kiểm soát số liệu |
| role database | Kho .db và Excel |
| role frontend | Báo cáo và phương án |
| lane chuan_bi | 1. Nguồn dữ liệu |
| lane phan_tich | 2. Tiến độ và EVM |
| lane bu_tien_do | 3. Bù tiến độ và lưu |
| mo_nguon | Kiểm tra .db và Excel kỳ trước | database | chuan_bi |
| du_so_lieu | Đủ số liệu thực hiện? | security | chuan_bi |
| hoi_hien_truong | Liệt kê số liệu cần lấy | external | chuan_bi |
| lap_cpm | Lập WBS và đường găng CPM | backend | phan_tich |
| bao_cao_sl | Tổng hợp sản lượng và S-curve | backend | phan_tich |
| tinh_evm | Phân tích EVM (SPI, CPI) | backend | phan_tich |
| kiem_cham | Dự án chậm đường găng? | security | bu_tien_do |
| de_xuat_bu | Tách nguyên nhân và biện pháp bù | backend | bu_tien_do |
| luu_nhap | Lưu nháp vào 99_TEMP theo tên Kuro | database | bu_tien_do |
| chot_duyet | Đưa kho chính và cập nhật .db | frontend | bu_tien_do |
| mo_nguon > du_so_lieu | Nhắc rõ nguồn | |
| du_so_lieu > hoi_hien_truong | Thiếu | security |
| du_so_lieu > lap_cpm | Đủ | emphasis |
| lap_cpm > bao_cao_sl | | |
| bao_cao_sl > tinh_evm | | |
| tinh_evm > kiem_cham | | |
| kiem_cham > de_xuat_bu | Chậm | dashed |
| kiem_cham > luu_nhap | Đạt | |
| de_xuat_bu > luu_nhap | | |
| luu_nhap > chot_duyet | Khi anh duyệt | emphasis |

@steps id=steps-ke-hoach
| s_kh_1 | Kiểm tra .db và Excel kỳ trước | Kỳ sau truy xuất trực tiếp dữ liệu từ `.db` đã chốt và mở tiếp chính tệp Excel đã duyệt, đồng thời nhắc rõ anh nguồn đang dùng. | wf-ke-hoach | mo_nguon |
| s_kh_2 | Đủ số liệu thực hiện? | Nếu thiếu khối lượng nghiệm thu hoặc nhật ký hiện trường, Agent dừng tự điền và liệt kê danh mục cần bổ sung. | wf-ke-hoach | du_so_lieu |
| s_kh_3 | Lập WBS và đường găng CPM | Tổ chức công việc theo hạng mục, lý trình, năng suất tổ đội, ràng buộc mặt bằng và xác định đường găng quyết định. | wf-ke-hoach | lap_cpm |
| s_kh_4 | Tổng hợp sản lượng và S-curve | Lập bảng kế hoạch, thực hiện theo kỳ và giá trị lũy kế bằng công thức Excel sẵn cho kỳ sau nhập tiếp. | wf-ke-hoach | bao_cao_sl |
| s_kh_5 | Phân tích EVM (SPI, CPI) | Tính `PV`, `EV`, `AC`, `CV`, `SV`, `CPI`, `SPI` từ khối lượng đã nghiệm thu và diễn giải rủi ro đường găng bằng lời. | wf-ke-hoach | tinh_evm |
| s_kh_6 | Tách nguyên nhân và biện pháp bù | Phân tách lỗi chủ quan và khách quan; đề xuất tăng ca, tăng mũi hoặc chồng lấn kèm chi phí và rủi ro phát sinh. | wf-ke-hoach | de_xuat_bu |
| s_kh_7 | Lưu nháp vào 99_TEMP theo tên Kuro | Toàn bộ tệp nháp, bản tính và báo cáo chờ duyệt lưu tại `<NGHIA>\99_TEMP\<Ten_Kuro>\<ten_nghiep_vu>\<MaDuAn>\` (đồng nhất với `00_CHUYEN_VIEC\<Ten_Kuro>\`). | wf-ke-hoach | luu_nhap |
| s_kh_8 | Đưa kho chính và cập nhật .db | Khi anh chốt duyệt, chuyển bản gốc vào `04_KHO_DU_AN\<MaDuAn>\` và cập nhật tệp `.db` riêng cho các kỳ sau. | wf-ke-hoach | chot_duyet |

## Cần chuẩn bị gì và nhận về sản phẩm nào? {#dau-vao-ra}

| Giai đoạn | Nội dung / Hồ sơ | Vị trí lưu trữ |
| --- | --- | --- |
| Đầu vào hiện trường | Khối lượng nghiệm thu, tiến độ cơ sở, nhật ký nhân lực thiết bị | Dữ liệu kỳ trước lấy từ `.db` đã chốt {good:Ưu tiên} |
| Nháp và bản tính | Tóm tắt 3-5 dòng đầu ra, bảng Excel `.xlsx`, biểu đồ S-curve và EVM | `<NGHIA>\99_TEMP\<Ten_Kuro>\<ten_nghiep_vu>\<MaDuAn>\` |
| Bản gốc đã duyệt | Báo cáo tháng hoặc bảng tiến độ chính thức gửi Chủ đầu tư | `<NGHIA>\04_KHO_DU_AN\<MaDuAn>\` (theo cây thư mục chuẩn) |
| Cơ sở dữ liệu kỳ sau | Dữ liệu lũy kế sản lượng và mốc tiến độ để truy xuất tự động | `<NGHIA>\05_DU_LIEU_SO_NGUYEN_TU\03_DU_LIEU_CHINH_THUC\<MaDuAn>\DB\<ten_nghiep_vu>.db` |

## Ranh giới quyền hạn và nguyên tắc bắt buộc {#ranh-gioi}

@callout id=co-kh-warning level=warning title="Nguyên tắc trung thực số liệu"
Cấm bịa số liệu sản lượng hay tự điền phần trăm hoàn thành ước lượng vì báo cáo được dùng gửi Chủ đầu tư.
`EV` phải tính từ khối lượng đã nghiệm thu thực tế, không lấy theo tỷ lệ tự đánh giá của đội thi công.
Mọi kỳ sau đều cập nhật tiếp trên chính tệp Excel đã duyệt kỳ trước, không tạo mới từ đầu làm đứt mạch lũy kế.

@facts id=facts-ke-hoach
| Nhóm nghiệp vụ | Việc thường xuyên PKTTC |
| Skill đi kèm | `tien-do-san-luong`, `excel-tu-dong-hoa` |
| Chuẩn đầu ra | Tóm tắt 3-5 dòng (chậm mấy ngày, `SPI`, nguyên nhân) trước bảng chi tiết |
| Tra cứu BCSL | Mở đúng tệp tháng/gói tại `BCSL HANG THANG`, không quét đệ quy |

## Checklist nhanh trước khi giao việc cho Agent {#checklist}

- [ ] Xác định mã dự án, kỳ báo cáo và mốc tiến độ cơ sở đang đối chiếu.
- [ ] Cung cấp khối lượng đã nghiệm thu trong kỳ (hoặc xác nhận đọc từ `.db` kỳ trước).
- [ ] Nêu các vướng mắc mặt bằng, vật tư, thời tiết hoặc phê duyệt biện pháp ảnh hưởng đường găng.
- [ ] Kiểm tra lại số liệu `PV`, `EV`, `AC` trước khi chốt duyệt lưu kho chính thức.
