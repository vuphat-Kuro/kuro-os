# Đặc tả + kế hoạch: Bộ não định tuyến - xử lý trước khi gửi AI để bớt token

**Nhánh**: `011-dinh-tuyen` (trên `main`) | **Ngày**: 2026-12-04 | **Trạng thái**: đã làm, đã chạy thử
**Đầu vào** (anh Nghĩa, 03/12): "mỗi lượt chat Kuro đóng gói nội dung chuyển qua các model thế nào, có tối ưu gì chưa...
khá tốn token... có bộ não riêng thì cho bộ não xử lý trước khi chuyển cho các model là hợp lý".
**Đã làm rõ (04/12/2026)**: cắt công cụ theo câu hỏi + GỢI Ý model rẻ (không tự đổi model).

## Hiện trạng (đo 04/12/2026 trên lịch sử chat máy Phát)

Token mỗi lượt (kể cả đọc cache): Claude trung vị ~46k (30k-104k), Codex ~146k (27k-154k). Phần cố định mỗi lần gọi
~25-30k: lời dặn Claude Code/Codex + mô tả vài chục công cụ (Read/Write/Edit/Web*, ~14 công cụ Kuro, context-mode,
MCP) + luật Kuro + danh sách skill; vòng lặp công cụ gửi lại khối đó mỗi bước.

## Ý tưởng

Kuro (chạy trên chính máy người dùng, không cần máy chủ) phân loại câu hỏi bằng quy tắc + từ khoá - KHÔNG gọi AI, không
tốn token - rồi chỉ gửi những công cụ câu đó cần. Bài toán cache: đổi bộ công cụ giữa chừng làm vỡ prompt cache (mất lợi
10% giá). Nên: **chốt bộ công cụ ở lượt đầu phiên, các lượt sau chỉ THÊM khi cần (không bớt)** -> cache vỡ tối đa vài
lần mỗi phiên.

## Yêu cầu

- **FR-001 Nhóm công cụ** (`server/dinh_tuyen.py`):
  - `nen` (luôn có): Read, Glob, Grep, tra_nao, ghi_nho, tien_do, tinh_python, doc_skill_nganh.
  - `ghi_tep`: Write, Edit, phong_to_pdf, luu_khoi_luong, context-mode - khi nhắc tệp/xuất/lưu/Excel/Word/PDF/bảng/bóc
    khối lượng/đường dẫn ổ đĩa, hoặc có tệp đính kèm.
  - `web`: WebSearch, WebFetch - khi nhắc tra mạng/web/link/tin tức/giá thị trường.
  - `lich`: hen_nhac - khi nhắc nhắc/hẹn/lịch.
  - `kho_skill`: tim_skill, doc_skill, chay_ma_kho, dien_hoa, goi_tien_ich - khi nhắc skill/repo/diễn hoạ/hình minh hoạ.
  - `giao_viec` (specs/010) - khi nhắc chuyển/giao/gửi kiểm/hộp việc.
  - Bash: giữ theo KURO_ALLOWED_TOOLS (không đổi luật quyền).
  - MCP ngoài (Revit, AutoCAD...): giữ cơ chế nạp-khi-cần sẵn có.
- **FR-002 Phiên**: lượt đầu chọn nhóm theo câu hỏi; lượt sau = hợp nhóm cũ + nhóm mới (chỉ thêm). Lưu trong
  `sessions.meta`/tệp state theo mã phiên. Không chắc (câu dài > 600 ký tự, có tệp lạ) -> bật đủ như hiện nay.
- **FR-003 Mọi bộ não**: Claude (`tools`, `allowed_tools`, MCP kuro tạo theo nhóm), Codex (`enabled_tools` của kuro_mcp
  + bỏ context-mode khi không cần). agy: chỉ phần lời dặn (agy không nhận danh sách công cụ của Kuro).
- **FR-004 Gợi ý model**: câu "dễ" (ngắn < 160 ký tự, chỉ nhóm `nen`, không tệp, không "kiểm toán/tính/biện pháp/thiết
  kế") khi phiên đang dùng model đắt (opus, sonnet, gpt đầy đủ) -> dưới câu trả lời hiện chip "💡 Câu kiểu này dùng
  Haiku rẻ hơn ~5 lần - [Đổi cho phiên này]". Bấm mới đổi (dùng chọn model sẵn có). Tắt: `KURO_GOI_Y_MODEL=0`.
- **FR-005 Đo**: bảng phiên (Ponytail band) thêm số "công cụ gửi: n"; nhật ký `state/dinh-tuyen.jsonl` (nhóm, số công
  cụ, token lượt) để so trước/sau.
- **FR-006** Tắt toàn bộ: `KURO_DINH_TUYEN=0` (gửi đủ như cũ).

## Cách làm

| Việc | Tệp |
|---|---|
| Phân loại câu hỏi -> nhóm; hợp nhóm theo phiên; câu dễ | `server/dinh_tuyen.py` (mới) |
| Claude: tools/allowed_tools/MCP kuro theo nhóm | `server/engine.py` (`options`), `server/calc.py` (tạo server theo nhóm) |
| Codex: enabled_tools theo nhóm | `server/cli_engines.py` |
| Sự kiện gợi ý model + chip; số công cụ trên bảng phiên | `server/engine.py`, `dashboard/app.js` |
| Biến môi trường | `env.example` |

## Kiểm tra

- Test: phân loại 20 câu mẫu ngành (hỏi đáp, bóc khối lượng PDF, tra web, hẹn nhắc, Revit, chuyển việc); hợp nhóm chỉ
  thêm; câu dài -> đủ; KURO_DINH_TUYEN=0 -> đủ; Codex enabled_tools khớp nhóm.
- Chạy thật Claude + Codex: cùng 3 câu (hỏi đáp / đọc PDF / tra web), so token lượt trước và sau; trả lời vẫn đúng.
