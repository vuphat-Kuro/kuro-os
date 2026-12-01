# Đặc tả + kế hoạch: Kuro tự chia giai đoạn và hiện tiến trình

**Nhánh**: `007-tien-do-giai-doan` (trên `main`) | **Ngày**: 2026-12-01 | **Trạng thái**: đã làm, đã chạy thử Claude + Codex
**Đầu vào**: ảnh Antigravity ("Worked for 4m" + danh sách: ✓ Sao lưu 12 tệp, ⠿ Cập nhật Giai đoạn 3, ○ Tái tạo và kiểm
định Giai đoạn 4, ○ Kiểm tra chéo) + anh Nghĩa: "tự chia giai đoạn và tiến trình hoàn thành các giai đoạn ... xem cập
nhật kuro theo nhỉ".

## Vì sao

Việc dài (bóc khối lượng nhiều bảng, soát cả bộ hồ sơ, vẽ vào AutoCAD/Revit) chạy vài phút mà khung chat chỉ có
"Đang sử dụng công cụ: ..." -> người dùng không biết AI đang ở đâu, còn bao nhiêu, có bị treo không.

## Kịch bản

1. Bạn gõ "soát 12 tờ giai đoạn 3 và 4 rồi xuất báo cáo". AI chia 4 giai đoạn. Ngay đầu câu trả lời hiện khung:
   `Đang làm 2 phút · 1/4 giai đoạn` và danh sách: ✓ xong (mờ), ◌ đang làm (đậm, chấm xoay), ○ chưa làm.
2. Mỗi giai đoạn xong, khung cập nhật ngay; thời gian tự tăng mỗi phút.
3. Xong lượt: khung thu gọn thành một dòng `Đã làm 4 phút · 4/4 giai đoạn ›`; bấm để mở lại danh sách.
4. Mở lại phiên cũ (hoặc máy khác, điện thoại): dòng thu gọn vẫn còn trên câu trả lời đó.
5. Việc ngắn (hỏi đáp, 1-2 bước): không có khung. Lượt chạy từ 1 phút trở lên vẫn có dòng `Đã làm X phút`.

## Yêu cầu

- **FR-001**: Kuro có công cụ `tien_do(buoc)`, `buoc` = cả danh sách `[{ten, trang_thai}]`, `trang_thai` là
  `xong | dang_lam | chua`. AI gọi ở đầu việc dài (từ 3 giai đoạn) và mỗi lần xong một giai đoạn, luôn gửi cả danh
  sách. Tên giai đoạn tiếng Việt, ngắn (dưới ~60 ký tự).
- **FR-002**: Dùng được với Claude và Codex (cùng một công cụ, cùng một kiểu sự kiện). Antigravity (agy): không có
  công cụ Kuro, không có khung (ghi rõ, không làm).
- **FR-003**: Kuro kiểm dữ liệu AI gửi: tối đa 12 giai đoạn, tên cắt 120 ký tự, trạng thái lạ coi là `chua`; nhận
  cả `completed / in_progress / pending`. Dữ liệu hỏng thì bỏ qua lần gọi đó, không làm hỏng lượt chat.
- **FR-004**: Khung tiến trình nằm ngay trên câu trả lời đang viết, chữ đang stream không xoá khung.
- **FR-005**: Lưu danh sách giai đoạn cuối cùng + số giây của lượt cùng câu trả lời (cột `meta` của bảng messages),
  để mở lại phiên vẫn thấy.
- **FR-006**: Lượt bị dừng hoặc lỗi: khung giữ trạng thái cuối, ghi "Đã dừng" / "Lỗi", không quay mãi.
- **FR-007**: Sub-agent chạy bên trong (Agent) không vẽ khung riêng: chỉ khung của lượt chính.

## Ngoài phạm vi

- Pet báo từng giai đoạn (có thể làm sau: bong bóng "Xong giai đoạn 2/4").
- Telegram: vẫn chỉ nhận câu trả lời cuối.

## Cách làm

| Việc | Tệp |
|---|---|
| `chuan_hoa(buoc)` kiểm dữ liệu (FR-003), mô tả công cụ dùng chung | `server/tien_do.py` (mới) |
| Công cụ `tien_do` cho Claude (in-process) | `server/calc.py` (+ `KHO_TOOLS`) |
| Công cụ `tien_do` cho Codex (stdio) | `server/kuro_mcp.py`, `server/cli_engines.py` (`KURO_MCP_TOOLS`) |
| Claude: `ToolUseBlock` `mcp__kuro__tien_do` -> sự kiện `{"type": "tien_do", "buoc": [...]}` thay cho chip công cụ | `server/engine.py` (`run_turn`) |
| Codex: `item.started` `mcp_tool_call` tool `tien_do` -> cùng sự kiện | `server/cli_engines.py` (`_codex_event`) |
| `chat()` giữ danh sách cuối + giờ bắt đầu, lưu `meta` | `server/engine.py`, `server/store.py` (cột `meta`, `add(meta=)`, `messages` trả `meta`) |
| Khung tiến trình: vẽ khi có sự kiện, đồng hồ, thu gọn khi xong, vẽ lại từ `meta` khi mở phiên | `dashboard/app.js`, `dashboard/index.html` (CSS) |
| Một dòng hướng dẫn trong lời dặn hệ thống: việc từ 3 giai đoạn thì gọi `tien_do` | `server/engine.py` (`system_append`) |

Đã thử 01/12/2026: Claude Code 2.1.316 bỏ TodoWrite, có TaskCreate/TaskUpdate (chạy tốt nhưng số việc tăng dồn qua
các lượt, phải đọc kết quả công cụ); Codex 0.156 chạy `exec` không có công cụ lập kế hoạch. Vì vậy dùng một công cụ
của Kuro cho cả hai: gửi cả danh sách mỗi lần, không phải ghép số.

## Kiểm tra

- Test: `chuan_hoa` (trạng thái lạ, quá 12 mục, dữ liệu hỏng); `store.add(meta)` đọc lại đúng; `_codex_event` với
  `mcp_tool_call` sinh sự kiện `tien_do`.
- Chạy thật: một lượt Claude và một lượt Codex với việc 3 giai đoạn -> khung hiện, cập nhật, thu gọn; tải lại trang
  vẫn còn dòng thu gọn.
