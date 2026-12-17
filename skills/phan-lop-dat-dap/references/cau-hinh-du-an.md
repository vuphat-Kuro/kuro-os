# Tệp cấu hình dự án (`--cau-hinh`)

Mỗi bộ bản vẽ, mỗi lần giao việc có một tệp JSON đặt trong thư mục dự án đang mở. Chép từ `cau_hinh/mau_du_an_<kiểu>.json` rồi điền. Mọi giá trị phải lấy từ người dùng hoặc từ kết quả `khao-sat`, không tự giả định.

## Khóa chung
| Khóa | Ý nghĩa |
|---|---|
| `ma_du_an` | Mã ngắn, dùng đặt tên tệp (ví dụ `GOI_A`, `DCV_GOI_B`). Chỉ chữ, số, gạch dưới |
| `kieu_ban_ve` | `vung_ve_san` hoặc `ket_cau_nen`, phải trùng `kieu` của hồ sơ nhận dạng |
| `ho_so_nhan_dang` | Mã hồ sơ trong `cau_hinh/ho_so_nhan_dang/` hoặc đường dẫn tệp JSON hồ sơ riêng |
| `nguon` | Danh sách `{ma, dwg, dxf?}`. Có `dxf` hợp lệ thì dùng thẳng, không chuyển lại. `dwg` bắt buộc nếu muốn xuất DWG |
| `thu_muc_ra` | Thư mục gốc kết quả, nằm trong thư mục dự án đang mở. Đệm DXF ở `<thu_muc_ra>/_dem` |

## Kiểu `vung_ve_san`
| Khóa | Ý nghĩa |
|---|---|
| `ten_hang_muc`, `ten_tong` | Chữ in ở sheet THAM SO và dòng tổng (ví dụ "TỔNG PHƯƠNG THÀNH") |
| `pham_vi[]` | Mỗi nhánh: `nhanh` (tên), `nguon` (mã nguồn), `hang_y` (lấy từ `khao-sat`, mục `hang`), tùy chọn `tu_km`, `den_km`, `den_coc`, `kl_ho_so` `{mã vật liệu: m3}` để đối chiếu |
| `quy_tac.day` | Chiều dày: `"0.20"`, `"2@0.2,0.3"` (2 lớp 0,2 rồi 0,3 lặp mãi) |
| `quy_tac.t_min` | Lớp đáy mỏng hơn thì gộp vào lớp trên (m) |
| `quy_tac.doc_mat`, `doc_le` | Độ dốc mặt (dùng kiểm và ghi bảng), độ dốc lề (dùng dựng lớp lề) |
| `quy_tac.vat_lieu.<MA>` | `ten`, `co_le` (true: có phần lề trên mặt chuẩn), `layer_cad` [[viền], [đường chia], [số lớp]], mỗi layer `[tên, màu ACI, nét 1/100 mm, in 1/0]`. `<MA>` phải có trong `vat_lieu` của hồ sơ nhận dạng |
| `canh_bao` | Ngưỡng ghi sheet BAT THUONG: `dung_sai_nhan` (m2), `dung_sai_cd` (m), `lop1_min` (m), `lop_dinh_gap_khuc_max` (m), `dung_sai_doc_mat`, `dung_sai_doc_le` |
| `cao_chu_m` | Cao chữ số lớp trên DWG (m bản vẽ) |
| `ghi_chu_tham_so` | Các dòng thêm vào sheet THAM SO: `[["Nhãn", "Nội dung"]]` |

## Kiểu `ket_cau_nen`
| Khóa | Ý nghĩa |
|---|---|
| `pham_vi` | `{tu_km, den_km}` (m), `null` là lấy hết |
| `ky_hieu_coc_ngan` | Tên cọc hiển thị ngắn ở dòng lý trình, ví dụ `{"NOSE_1_AFTER": "N1A"}` |
| `thong_tin` | Chữ pháp lý trên bìa, đầu trang, khung tên: `lien_danh_ngan`, `ban_qlda`, `du_an`, `goi_thau`, `tvgs` (3 dòng), `nha_thau` (3 dòng), `dv_th`, `dv_th_thuong`, `dia_danh`, `khung_ten` {`cdt` 3 dòng, `tvgs`, `nha_thau`, `dv_th`, `du_an` 2 dòng, `goi_thau`, `nam`}. Để trống thì in trống. **Tên người ký luôn để trống** |
| `hang_muc.<MA>.vat_lieu` | Mã vùng trong hồ sơ nhận dạng (`phan_loai_o_ket_cau` hoặc `vat_lieu_ghep`) |
| `hang_muc.<MA>.kieu` | `song_song`: `day` là danh sách chiều dày từ trên xuống (tổng phải phủ hết bề dày vùng). Có thể thêm `nhom` (ghi đè nhóm), `ghi_day_thuc_lop_mong` (lớp cuối ghi bề dày thực). `le_nen`: `d_le`, `d_nen`, `doc_le`, `tham_chieu` (mã vùng làm đáy) |
| `t_min` | Gộp lớp đáy mỏng |
| `chi_lay_tn_co_khoi_luong` | true: hồ sơ chỉ gồm TN có vật liệu này (ví dụ K95 chỉ có ở một đoạn) |
| `phan_doan` | Chữ phân đoạn trên bìa, bảng. Bỏ trống thì tự ghi theo lý trình đầu-cuối |
| `tieu_de` | `thu_muc`, `code` (dùng đặt tên tệp), `code_hien` (in), `bia`, `hang_muc`, `bang_th`, `so_do`, `bang_cd_top`, `bang_cd_hdr`, `tong_dt`, `ten_bv`, `ghi_chu_sd`, `nhan_xet` |
| `layer_cad` | 3 layer [viền, đường chia, số lớp] |
| `mau_pdf` | Màu tô `to`, nét `net`, viền số `bien` (mã hex) |
| `doi_chieu` | Diện tích thiết kế lấy từ nhãn khối lượng ghi trên TN: `nhan` (danh sách nhãn cộng), `he_so`, `cong_them` {`khi_co_nhan`, `gia_tri`}, `ghi_chu` hoặc `ghi_gia_tri_nhan`. Tên nhãn lấy từ `khao-sat` (mục `nhan_khoi_luong`). Số "theo nhãn trên TN" có thể khác bảng THKL của TVTK (cách tính khác); khi báo phải nói rõ là so với nhãn |

## Thứ tự số lớp, Trái/Phải
- `vung_ve_san`: đánh số riêng từng vật liệu, từ trên xuống; lề trái và lề phải cùng bậc thì cùng số.
- `ket_cau_nen`: đánh số riêng Trái (KC < 0) và Phải (KC > 0), từ trên xuống; với `le_nen` lớp lề đánh trước rồi tới lớp nền.
