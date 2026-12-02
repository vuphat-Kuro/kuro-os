# Đặc tả + kế hoạch: Sổ tay kiểu Obsidian trong Kuro

**Nhánh**: `008-so-tay-kieu-obsidian` (trên `main`) | **Ngày**: 2026-12-02 | **Trạng thái**: đã làm, đã chạy thử
**Đầu vào**: "Obsidian có kết hợp với kuro được ko" -> "tôi muốn Kuro có thể hiển thị như obsidian".
**Đã làm rõ (02/12/2026)**: kho = não Kuro + thư mục dự án đang mở + kho Obsidian riêng; xem + sửa; bản đồ 2D.

## Vì sao

Não Kuro (`brains/<brain>`: ký ức, wiki, tài liệu gốc) là 222 tệp Markdown có `[[liên kết]]`, nhưng người dùng chỉ
thấy qua khung chat. Muốn nhìn, sửa, lần theo liên kết như Obsidian ngay trong Kuro, không cài thêm phần mềm.

## Kịch bản

1. Bấm nút **Sổ tay** trên thanh trên cùng -> màn hình 3 cột: trái cây ghi chú + ô tìm, giữa ghi chú đang mở, phải
   liên kết ngược / liên kết đi / bản đồ.
2. Chọn kho ở đầu cột trái: **Não Kuro**, **Dự án đang mở**, **Obsidian của tôi** (kho Obsidian chỉ hiện khi đã chỉ
   đường dẫn trong ⚙ Cài đặt).
3. Bấm `[[Thép CB400]]` trong ghi chú -> mở ghi chú đó; liên kết chưa có ghi chú hiện mờ, bấm -> tạo ghi chú mới.
4. Cột phải: "Được nhắc đến ở" (liên kết ngược, kèm dòng trích), "Liên kết đi"; tab **Bản đồ**: chấm = ghi chú,
   đường = liên kết, chấm đang mở tô sáng; kéo, phóng to; bấm chấm mở ghi chú; chọn "toàn kho" hoặc "quanh ghi chú này".
5. Bấm **Sửa** -> ô soạn Markdown, **Lưu** (Ctrl+S). Lượt chat sau AI nào cũng đọc bản mới (chỉ là tệp).
6. Bấm **Hỏi Kuro** -> khung chat điền sẵn đường dẫn ghi chú.

## Yêu cầu

- **FR-001**: 3 kho: não Kuro (`config.BRAIN`), dự án đang mở (`engine.active_workspace_dir()`), kho Obsidian riêng
  (`KURO_OBSIDIAN_VAULT`, ô nhập trong ⚙ Cài đặt). Chỉ tệp `.md`; bỏ `.obsidian/`, `.git/`, `.trash/`, `node_modules/`,
  thư mục bắt đầu bằng `.`.
- **FR-002**: Liên kết theo cách Obsidian: `[[tên]]`, `[[tên|chữ hiện]]`, `[[tên#mục]]`, `[link](đường/dẫn.md)`;
  `[[tên]]` khớp tên tệp không phân biệt hoa thường, trùng tên thì ưu tiên cùng thư mục rồi đường dẫn ngắn nhất.
  Thẻ `#tag` và frontmatter `tags:` hiện thành nhãn; tìm theo tên + nội dung.
- **FR-003**: Sửa: chỉ trong kho, chỉ `.md`, chống `..`/đường dẫn ra ngoài; tệp đã bị đổi từ lúc mở (AI vừa ghi ký ức)
  thì báo, không ghi đè. Kho mạng: theo `config.la_kho_mang` (chỉ đọc, trừ thư mục NGHIA được phép).
- **FR-004**: Dự án trên kho mạng hoặc quá lớn: KHÔNG quét đệ quy (luật CLAUDE.md); giới hạn 3000 ghi chú, độ sâu 8;
  vượt thì báo "kho lớn, chỉ hiện ... đầu tiên".
- **FR-005**: Bản đồ 2D (force-graph 1.52.0, MIT, jsDelivr ghim bản) vẽ trên canvas, chạy được máy yếu; sáng/tối theo
  giao diện Kuro.
- **FR-006**: Màn hình chạy trên điện thoại đã ghép (xếp dọc 1 cột) như các màn hình khác.

## Ngoài phạm vi

- Plugin Obsidian, canvas, embed `![[...]]` ảnh/PDF (hiện thành liên kết thường), đồng bộ Obsidian Sync.
- Nối MCP Obsidian cho AI (AI đã đọc được tệp .md bằng công cụ tệp sẵn có; làm sau nếu cần).

## Cách làm

| Việc | Tệp |
|---|---|
| Quét kho, tách liên kết/thẻ, phân giải `[[...]]`, đọc/ghi ghi chú an toàn | `server/so_tay.py` (mới) |
| API `GET /api/so-tay/kho`, `GET /api/so-tay/{kho}/chi-muc`, `GET/POST /api/so-tay/{kho}/ghi-chu` | `server/main.py` |
| `KURO_OBSIDIAN_VAULT` trong `config.SETTINGS` + `env.example` | `server/config.py`, `env.example` |
| Màn hình Sổ tay: cây, xem/sửa, liên kết ngược, bản đồ, Hỏi Kuro | `dashboard/so-tay.js` (mới), `dashboard/index.html` |
| Ô đường dẫn kho Obsidian trong ⚙ Cài đặt | `dashboard/index.html`, `dashboard/app.js` |

## Kiểm tra

- Test: phân giải `[[...]]` (hoa thường, `|`, `#`, trùng tên), liên kết ngược, chặn `..` và ghi ngoài kho, chặn ghi kho
  mạng, phát hiện tệp đổi khi đang sửa, giới hạn 3000 ghi chú.
- Chạy thật: mở não Kuro, bấm liên kết, sửa + lưu một ghi chú thử rồi trả lại, bản đồ hiện đủ chấm, điện thoại.
