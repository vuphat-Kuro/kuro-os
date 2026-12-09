# Đặc tả + kế hoạch: Chuyển việc giữa các máy Kuro qua ổ X

**Nhánh**: `010-chuyen-viec` (trên `main`) | **Ngày**: 2026-12-04 | **Trạng thái**: đã làm, đã chạy thử
**Đầu vào** (anh Kiều Linh Nghĩa, 03/12): "cu em làm xong XNKL chuyển sang anh kiểm tra... chỉ gói đường dẫn chuyển báo
cáo rồi bên anh kiểm tra lại, dùng chính con pet, nội dung có thể qua một thư mục trên ổ X".
**Đã làm rõ (04/12/2026)**: danh tính = tên tự khai trong Cài đặt; trạng thái Chờ kiểm -> Đang kiểm -> Duyệt / Trả lại.

## Ý tưởng

Không cần máy chủ: một thư mục trên ổ X làm "hộp thư" chung. Mỗi việc chuyển là MỘT **phiếu** (tệp `.md` nhỏ) chỉ chứa
đường dẫn tới tệp kết quả + tóm tắt + điểm cần kiểm + trạng thái + lịch sử. Kuro mỗi máy đọc hộp thư, pet báo. Chỉ
chuyển đường dẫn nên AI bên nhận chỉ mở đúng tệp cần kiểm (đỡ token), bộ não nào cũng dùng được (phiếu là chữ).

## Kịch bản

1. Phát (Cài đặt: "Tên của bạn" = Phát) gõ: "chuyển XNKL gói G4.8 tháng 11 cho anh Nghĩa kiểm". AI gọi công cụ
   `giao_viec` (gửi) với các tệp vừa làm. Kuro tạo `X:\KY THUAT THI CONG\NGHIA\GIAO_VIEC\2026-12-04-xnkl-g4-8-ab12.md`.
   Tệp nằm trên máy Phát (C:\, D:\) thì Kuro chép vào `GIAO_VIEC\ab12\` để anh Nghĩa mở được, báo rõ đã chép gì.
2. Máy anh Nghĩa (tên = Nghĩa): <= 30 s sau pet hiện "📨 Phát gửi: XNKL gói G4.8 T11 - cần kiểm". Bấm -> chat nhỏ điền
   sẵn "Kiểm tra phiếu ...". AI đọc phiếu, mở từng tệp theo đường dẫn, kiểm theo skill ngành (QS/QC), gọi `giao_viec`
   (cập nhật) -> "Đang kiểm", rồi "Duyệt" hoặc "Trả lại" kèm ghi chú.
3. Máy Phát: pet "✅ Anh Nghĩa đã duyệt: XNKL G4.8" hoặc "↩ Trả lại: ... (ghi chú)". Sửa xong nói "gửi lại phiếu ab12"
   -> cùng phiếu về "Chờ kiểm", lịch sử giữ nguyên.
4. "Hộp việc của tôi có gì?" -> AI gọi `giao_viec` (xem): phiếu gửi đến / đã gửi đi, trạng thái.

## Yêu cầu

- **FR-001** Cài đặt: `KURO_TEN` (tên của bạn), `KURO_GIAO_VIEC_DIR` (mặc định
  `\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\NGHIA\GIAO_VIEC` - thư mục ngoại lệ được ghi). So tên
  không phân biệt dấu/hoa thường, bỏ "anh/chị/em" ("anh Nghĩa" = "Nghĩa").
- **FR-002** Phiếu: frontmatter `id, tieu_de, nguoi_gui, nguoi_nhan, trang_thai (cho_kiem|dang_kiem|duyet|tra_lai),
  tao, cap_nhat`; thân: `## Tệp` (đường dẫn), `## Tóm tắt`, `## Cần kiểm`, `## Ghi chú kiểm`, `## Lịch sử` (mỗi
  thay đổi 1 dòng: giờ · ai · việc). Chỉ ghi trong `KURO_GIAO_VIEC_DIR`; KHÔNG BAO GIỜ xoá phiếu/tệp.
- **FR-003** Công cụ `giao_viec(hanh_dong, ...)` cho Claude + Codex: `gui` (tieu_de, nguoi_nhan, tep[], tom_tat,
  can_kiem), `xem` (hộp thư của tôi), `cap_nhat` (id, trang_thai, ghi_chu), `gui_lai` (id, ghi_chu). Chỉ người nhận
  đổi Đang kiểm/Duyệt/Trả lại; chỉ người gửi gửi lại.
- **FR-004** Tệp ngoài ổ mạng: chép vào `GIAO_VIEC\<id>\` (tối đa 200 MB/phiếu, quá thì từ chối, nói rõ); tệp đã trên
  ổ X/UNC thì giữ nguyên đường dẫn. Tệp không tồn tại -> từ chối gửi.
- **FR-005** Theo dõi: 30 s/lần (chỉ khi có cửa sổ Kuro mở, như pet_theo_doi), liệt kê 1 cấp `GIAO_VIEC\*.md`, đọc
  frontmatter; phiếu mới gửi đến tôi / phiếu tôi gửi đổi trạng thái -> sự kiện `giao_viec` -> pet bong bóng (bấm mở
  chat nhỏ điền sẵn). Đã báo thì nhớ (`state/giao-viec-da-bao.json`). Ổ X không vào được (ở nhà) -> bỏ qua êm, không
  treo (kiểm tồn tại trong luồng phụ, hạn 3 s).
- **FR-006** Chưa khai tên -> công cụ trả lời "vào ⚙ Cài đặt điền Tên của bạn", không gửi.

## Cách làm

| Việc | Tệp |
|---|---|
| Đọc/ghi phiếu, so tên, chép tệp, quét hộp thư | `server/giao_viec.py` (mới) |
| Công cụ `giao_viec` | `server/calc.py`, `server/kuro_mcp.py`, `server/cli_engines.py` |
| Vòng theo dõi 30 s + sự kiện | `server/main.py` |
| `KURO_TEN`, `KURO_GIAO_VIEC_DIR` (Cài đặt + env.example) | `server/config.py`, `dashboard/index.html`, `env.example` |
| Pet: bong bóng phiếu, bấm mở chat điền sẵn | `dashboard/app.js` |
| Lời dặn ngắn trong CLAUDE.md | `CLAUDE.md` |

## Kiểm tra

- Test (thư mục tạm thay ổ X): gửi -> phiếu đúng; chép tệp cục bộ; từ chối tệp thiếu/quá lớn; so tên "anh Nghĩa" =
  "nghia"; chỉ người nhận duyệt; gửi lại giữ lịch sử; quét báo đúng 1 lần; ổ không vào được không treo; không xoá gì.
- Chạy thật: 2 "người" trên 1 máy (đổi KURO_TEN) qua thư mục thật GIAO_VIEC trên ổ X nếu vào được mạng công ty.

## Điều chỉnh 07/12/2026 (anh Kiều Linh Nghĩa)

- Thư mục chung cố định `X:\KY THUAT THI CONG\NGHIA\99_TEMP\00_CHUYEN_VIEC`; bỏ ô "Thư mục chung" trong Cài đặt
  (`KURO_GIAO_VIEC_DIR` chỉ còn để test).
- Lưu "Tên của bạn" thì tạo thư mục con đúng tên, bỏ dấu (vd `Nghia Kieu`); ổ X kiểm 1 lần lúc
  mở Kuro và khi bấm nút "Kiểm tra kết nối" cạnh ô tên; chưa nối thì vòng 30 s KHÔNG quét (đi công tác không gõ ổ mạng).
- Phiếu nằm trong thư mục người nhận, tệp chép kèm ở `<người nhận>\<mã phiếu>\`. Người nhận phải có thư mục:
  "anh Nghĩa" khớp `Nghia Kieu`; không khớp ai hoặc khớp nhiều người thì từ chối, liệt kê tên đang có.
- `KURO_TEN` cũng là danh tính người dùng: Kuro gọi theo tên này (system prompt), trừ khi người dùng yêu cầu khác.

## Điều chỉnh 09/12/2026 (đồng nhất tên thư mục chuẩn có dấu `_` + danh bạ `DANH_BA.md`)

- Chuẩn đặt tên thư mục cho cả `99_TEMP\<Ten_Chuan>\` và `99_TEMP\00_CHUYEN_VIEC\<Ten_Chuan>\`: không dấu, nối từ bằng dấu gạch dưới `_` (vd `Nghia_Kieu`, `Hoang_Quoc_Viet`) để tránh lỗi khoảng trắng trên đường dẫn/Markdown và giữ tách từ khi khớp người nhận.
- Khi khai tên hoặc kiểm tra kết nối, Kuro tạo đồng thời `00_CHUYEN_VIEC\<Ten_Chuan>\`, `99_TEMP\<Ten_Chuan>\` và đồng bộ bảng danh bạ `00_CHUYEN_VIEC\DANH_BA.md` (giữ nguyên biệt danh và vai trò người dùng đã điền tay).
- Khớp người nhận đọc thêm tên trong Kuro, `Tên gọi khác` và `Mã máy` từ `DANH_BA.md`, đồng thời hiển thị kèm `Vai trò / Ghi chú` khi báo trùng tên hoặc liệt kê đồng nghiệp.
