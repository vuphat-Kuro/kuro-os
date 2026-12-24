# Thông số đầu vào: chỉnh được hay chương trình tự tra, ảnh hưởng mục kiểm nào

Số đo thật bằng `kiem/quet_thong_so.py` trên bộ mặc định T11 (chương trình v2.1, 15/12/2026): 253 thông số (tính riêng từng lớp đất, từng tầng chống), mỗi lần đổi một thông số (số tăng 10%, cao độ nâng 0,5 m, ô chọn đổi lựa chọn), các lần thử độc lập. Kết quả: 115 chỉnh được và có ảnh hưởng, 62 chỉnh được nhưng không đổi kết quả trên T11, 34 bị chương trình ghi đè, 42 không quét (ô chữ, bố trí).

**Cột "ảnh hưởng" chỉ đúng với T11.** Với dự án khác, chạy lại `quet_thong_so.py --config <du_an>.json` để có bảng của chính bộ số đó (bộ T11 mất khoảng 1 phút). Bảng 2 của kết quả quét cho biết, với từng mục không đạt, thông số nào kéo tỷ số xuống nhiều nhất.

Ký hiệu nhóm kiểm: B0 bước 0 cấu tạo; BD bê tông bịt đáy; DH đáy hố móng; LAT ổn định lật; CU độ bền cọc ván; TC thanh chống (7-15); KH khung chống mặt bằng; HAN mối hàn đầu thanh; KP cột chống tạm.

## 1. Thông số chỉnh được (đường dẫn trong tệp JSON)

| Thông số | Ý nghĩa | Ảnh hưởng trên T11 (mạnh trước) |
|---|---|---|
| `hydrology.mntc` | Mực nước thi công phía ngoài (m) | B0, KH, CU, HAN, TC, DH, LAT, BD |
| `hydrology.mnn` | Mực nước ngầm (m), dùng cho kiểm cấu tạo đỉnh cừ | B0 |
| `hydrology.gamma_w` | Dung trọng nước (T/m³) | KH, CU, HAN, TC, BD, DH, LAT |
| `hydrology.beta` | Hệ số triết giảm áp lực thấm, TCVN 10400 Bảng I1 | BD |
| `geometry.el_top`, `geometry.el_toe` | Cao độ đỉnh cừ, mũi cừ (m) | đỉnh cừ: B0, CU, KH; mũi cừ: B0, DH, LAT |
| `footing.el_top`, `footing.height` | Cao độ đỉnh bệ, chiều cao bệ: quyết định cao độ bịt đáy và đáy đào | DH, KH, CU, TC, HAN, B0, BD, KP, LAT |
| `geometry.seal_thick` | Chiều dày bê tông bịt đáy (m) | CU, DH, BD, B0, TC, KP, LAT |
| `geometry.seal_cover` | Lớp lót giữa đáy bệ và mặt bịt đáy (m) | mọi nhóm, mức nhỏ |
| `geometry.gamma_bt`, `f1_bored`, `f2_sheet`, `K_dn`, `R_bt`, `gamma_seal_underwater` | Bê tông bịt đáy: dung trọng, ma sát cọc, ma sát cừ, hệ số K đẩy nổi, R_bt, hệ số đổ dưới nước | BD |
| `geometry.alpha_I` | Hệ số α của (I3) đẩy trồi đáy | DH |
| `geometry.footing_a`, `footing_b` | Kích thước bệ trên mặt bằng (m): kéo theo số tấm cừ và kích thước hố | BD, B0 |
| `geometry.pit_ext`, `n_sheet_b`, `corner_leg_a`, `corner_leg_b` | Mở rộng hố so với bệ, số tấm cừ cạnh dài, cạnh cọc góc | B0, BD |
| `geometry.frame_a`, `frame_b` | Chiều dài dầm biên khung chống hai phương (m) | KH, HAN, TC, KP |
| `geometry.plan_shape` | Dạng mặt bằng: `rect`, `circle` (m = 1,15 theo Điều 7.3.2.10) hoặc `strip` (hố dài 2 hàng cừ song song, khung v1.6: không giảm t, m = 1,0, hai vành đai dọc, C = 2b) | CU; với `strip`: LAT, KH, TC, HAN, BD, DH, B0 |
| `geometry.pit_a`, `pit_b` khi `strip` | Nhập trực tiếp: khoảng cách tim hai hàng cừ và chiều dài đốt (không dẫn xuất từ số tấm, cọc góc) | KH, TC, DH, BD |
| `side_b.el_ground` | Chỉ với `strip`: cao độ mặt đất vách B (bỏ trống là như vách A) | LAT, CU, DH của vách B; TC, KH qua phản lực lớn hơn |
| `soils.N.in_phi`, `in_c`, `in_gamma`, `in_gamma_dn` | Đất phía TRONG hố đã xử lý (CDM quy đổi): φ, c, γ, γ_đn. Bỏ trống là như phía ngoài. Chỉ vào áp lực bị động và ứng suất đứng phía trong hố | LAT, CU, TC, KH |
| `footing.wedge_els` | Chỉ với `strip`: các cao độ gối chèn hoặc mặt đắp trả phía trên đỉnh bản đáy, cách nhau bằng dấu chấm phẩy | sinh giai đoạn tháo chống: LAT, CU, TC, KH |
| `sheet_pile.type` | Loại cừ: `FSP_IA`, `Larsen_SP_II`, `Larsen_SP_III`, `Larsen_IV`, `FSP_VL`, `FSP_VIL`, `NSP_IIW`, `NSP_IIIW`, `NSP_IVW`; để rỗng thì nhập tay `Wx`, `Ix` | CU, B0, BD |
| `sheet_pile.steel_grade` | Mác thép cừ: `SY295`, `SY390` | CU |
| `sheet_pile.gamma_M` | Hệ số độ tin cậy vật liệu thép (cừ và khung) | KH, CU, TC, KP |
| `sheet_pile.strut_grade`, `sheet_pile.strut_fy` | Thép khung chống: có khóa `strut_grade: "SS400"` thì f_y tra theo chiều dày (245, 235 MPa); không có khóa thì dùng `strut_fy` (kg/cm²) | TC, KH, KP (đã thử 15/12/2026) |
| `sheet_pile.wear` | Hệ số hao mòn cừ k_hm, lớn hơn 0 đến 1 (không có trong tệp thì 1,0) | CU |
| `struts.N.el` | Cao độ tầng chống thứ N (m) | CU, KH, HAN, TC, KP, LAT |
| `struts.N.profile`, `struts.N.spacing_l` | Tiết diện và bước thanh chống cho phép kiểm (7-15) | TC |
| `struts.N.plan_config.strut_x_profile`, `strut_y_profile`, `waler_profile`, `knee_brace_profile` | Tiết diện văng ngang, văng dọc, vành đai, chống khuỷu của khung mặt bằng | KH, HAN, KP |
| `struts.N.plan_config.*_orient` | Hướng đặt thanh: `dung` (bụng đứng) hoặc `nam` | KH, HAN; `strut_x_orient` đổi cả TC |
| `struts.N.plan_config.has_strut_y`, `has_knee_braces`, `knee_brace_lx`, `knee_brace_ly` | Có văng dọc, có chống khuỷu, kích thước khuỷu | KH, HAN, TC, KP |
| `struts.N.plan_config.corner_connection`, `waler_connection`, `intersection_connection`, `brace_strut_connection`, `brace_waler_connection` | Liên kết `rigid` hoặc `hinged` giữa các cấu kiện khung | KH, HAN (rất nhạy) |
| `struts.N.plan_config.bracket_spacing` | Bước gối kê (bracket) đỡ vành đai (m) | KH, mức rất nhỏ (dưới 0,1% tỷ số trên T11) |
| `struts.N.plan_config.strut_x_custom`, `strut_y_custom`, `knee_x_at`, `knee_y_at` | Bố trí khoảng cách văng, vị trí khuỷu (chuỗi số) | không quét tự động, đổi là đổi KH, HAN |
| `soils.N.top`, `soils.N.bot` | Cao độ mặt và đáy lớp đất (m); mặt lớp trên cùng là mặt đất | CU, DH, TC, LAT, B0 |
| `soils.N.gamma`, `phi`, `c` | Dung trọng tự nhiên, góc ma sát, lực dính | DH, CU, LAT, TC |
| `soils.N.gamma_dn` | Dung trọng đẩy nổi: dùng cho lớp thấm dưới mực nước và cho Sơ đồ 1; lớp không thấm ở Sơ đồ 2 dùng γ tự nhiên (khung v1.5) | T11 không đổi (mọi lớp là đất không thấm dưới mực nước); bộ có lớp thấm thì đổi CU, LAT, TC |
| `soils.N.type_group` | `cohesive` (không thấm, kiểm hai sơ đồ 7.3.2.6) hoặc `cohesionless` (thấm) | LAT, CU, KH, HAN, TC |
| `soils.N.is_weak` | Ô nền yếu. **Chỉ có tác dụng ở lớp đất tại đáy đào cuối cùng** (anh Nghĩa chốt 15/12/2026): bật thì η_w = 0,8 (có vành đai) hoặc 0,7 và bật kiểm (7-18) | CU, DH (lớp tại đáy đào); lớp khác không đổi gì |
| `soils.N.sand_class`, `t_min_2m` | Nhóm cát cho m1 của (7-5); ô t ≥ 2 m | chỉ khi đất tại đáy đào là đất rời, hoặc hố không bịt đáy; T11 không đổi |
| `soils.N.k_val` | Hệ số tỷ lệ k (kN/m⁴, TCVN 10304 Bảng A.1) | chỉ khi bật gối đàn hồi |
| `load_factors.na`, `nb`, `nw`, `ng` | Hệ số vượt tải: chủ động, bị động, nước, bản thân khung | CU, LAT, TC, KH, HAN, BD, KP |
| `king_post.profile` | Tiết diện cột chống tạm | KP |
| `weld.hf_mm`, `weld.electrode`, `weld.beta_f`, `weld.beta_s`, `weld.fu_MPa`, `weld.N_through_weld` | Mối hàn góc đầu thanh; thiếu `fu_MPa` thì mục kim loại biên ở trạng thái chưa kiểm | HAN |
| `sheet_pile.gdh` (`on`, `s`, `gc`, `b`, `a7`) | Bật gối đàn hồi, bước lò xo, γc, bề rộng, bật kiểm (A.7) | CU ở giai đoạn không bịt đáy |
| `surcharges[]` | Phụ tải băng theo Phụ lục D. Với `strip` mỗi dòng có thêm `side`: `A`, `B`, bỏ trống hoặc `AB` là cả hai vách | CU, LAT, TC, KH |

## 2. Thông số chương trình tự tra hoặc dẫn xuất (sửa trực tiếp sẽ bị ghi đè, trình chạy sẽ DỪNG và báo)

| Thông số trong tệp | Chương trình lấy từ đâu | Muốn đổi thì sửa |
|---|---|---|
| `sheet_pile.Wx`, `Ix`; `geometry.sheet_width` | Danh mục cừ theo `sheet_pile.type` | Đổi `type`; muốn nhập tay thì để `type` rỗng |
| `sheet_pile.R` | Mác thép `steel_grade` (SY295: 2950; SY390: 3900 kg/cm²) | Đổi `steel_grade` |
| `sheet_pile.k` | TCVN 11815 Điều 7.3.2.8: 1,1 khi mực nước thi công cao hơn mặt đất, còn lại 1,0 | Không nhập được |
| `sheet_pile.m_work` | Điều 7.3.4.2, 7.3.5.2 (đất dính 0,95; đất rời tra Hình 7.14, 7.15, 7.17) | Không nhập được |
| `sheet_pile.eta_w` | Trường không dùng. Hệ số thật tra theo Điều 7.3.2.9 từ `is_weak` của lớp đất tại đáy đào | Đổi `soils.N.is_weak` của đúng lớp đó |
| `sheet_pile.strut_grade` khác `SS400` | Chỉ nhận `"SS400"` (f_y tra theo chiều dày). Chế độ nhập tay f_y là KHÔNG có khóa này; ghi giá trị khác thì chương trình bỏ khóa | Muốn nhập tay: xóa khóa `strut_grade`, đặt `sheet_pile.strut_fy` (kg/cm²) |
| `geometry.el_seal_top`, `el_seal_bot` | Đỉnh bịt đáy = đáy bệ trừ `seal_cover`; đáy = đỉnh trừ `seal_thick` | Đổi `footing.el_top`, `footing.height`, `seal_cover`, `seal_thick` |
| `footing.el_bot`, `footing.a`, `footing.b` | `footing.el_top` trừ `height`; `geometry.footing_a`, `footing_b` | Đổi các trường gốc đó |
| `geometry.pit_a`, `pit_b`, `n_sheet`, `n_sheet_a` | Số tấm cừ và bề rộng tấm, tính từ kích thước bệ và `pit_ext` | Đổi `footing_a`, `footing_b`, `pit_ext`, `n_sheet_b` |
| `geometry.el_ground` | Mặt lớp đất trên cùng | Đổi `soils.0.top` |
| `geometry.n_bored`, `d_bored`, `seal_L_edge`, `seal_L_mid` | Lưới cọc khoan nhồi `piles[]` | Đổi danh sách `piles[]` |
| `struts.N.unbraced_L0`, `L0` | Khoảng cách giữa các gối đứng (cột chống tạm) của khung | Đổi bố trí cột chống tạm |
| `struts.N.plan_config.joint_v1`, `bc_v14` | Cờ phiên bản nội bộ | Không đổi |

## 3. Có trong tệp nhưng không vào phép tính trên T11

| Thông số | Lý do |
|---|---|
| `hydrology.mn_max` | Mực nước cao nhất: chưa phép tính nào dùng (phạm vi chưa tính C7) |
| `hydrology.mn_gd1` | Không dùng ở chế độ giai đoạn tự động |
| `sheet_pile.weight_m` | Khối lượng cừ: giữ số nhập, không vào mục kiểm nào trên T11 |
| `struts.N.plan_config.king_post_profile` | Không vào phép kiểm; cột chống tạm kiểm theo `king_post.profile` |
| `sheet_pile.strut_fy` | Chỉ dùng khi mác thép khung là nhập tay; SS400 thì tra theo chiều dày (245, 235 MPa) |
| `load_factors.nd` | Chưa phép tính nào dùng (khung v1.3 D9) |
| `geometry.el_pit_bottom`, `closed`, `stock_length` | Không đổi kết quả trên T11 |
| `pile_grid.*` | Chỉ để sinh `piles[]`; khi `piles[]` đã có thì không dùng |
| `struts.N.plan_config.corner_brace_*`, `strut_x_spacing`, `strut_y_spacing`, `*_num_intervals`, `*_s_end` | Chỉ dùng khi bật chống chéo góc hoặc chế độ bước đều; T11 dùng bước tùy chỉnh và không có chống chéo góc |
| `soils.N.is_weak` ở lớp không nằm tại đáy đào; `sand_class`, `t_min_2m` khi có bịt đáy và đất tại đáy đào là đất dính | Xem bảng 1 |

## 4. Chưa quét tự động
Ô chữ và bố trí: `bptc_mode`, `stages_mode`, `analysis_mode`, tên lớp đất, tên tầng chống, `geometry.el_scour`, `king_post.el_toe`, `pile_grid.el_top`, các chuỗi bố trí khung (`strut_x_custom`, `strut_y_custom`, `knee_x_at`, `knee_y_at`) và các ô chế độ của khung (`primary_axis`, `single_kp_mode`, `corner_support_type`, `corner_brace_mode`, `strut_x_spacing_mode`, `strut_y_spacing_mode`). Đổi các ô này phải chạy lại và so bằng `--so-voi`.

## 5. Tên khóa gõ sai
Chương trình không báo lỗi khi tệp có khóa lạ. Trình chạy liệt kê các tên khóa mà mã chương trình không hề nhắc tới ("có thể gõ sai tên") trong `doi_chieu_dau_vao.md`; giá trị của chúng không vào phép tính.
