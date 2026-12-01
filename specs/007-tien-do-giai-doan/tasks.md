# Danh sách việc: Kuro tự chia giai đoạn và hiện tiến trình

Thứ tự theo phụ thuộc. [P] = làm song song được.

## Giai đoạn 1: Máy chủ

- [x] T001 `server/tien_do.py`: `MO_TA` (mô tả công cụ), `chuan_hoa(buoc) -> list | None` theo FR-003
- [x] T002 [P] `server/store.py`: cột `meta` (ALTER TABLE), `add(..., meta=None)`, `messages()` trả `meta` dạng dict
- [x] T003 `server/calc.py`: công cụ `tien_do` + thêm vào `KHO_TOOLS`, `SERVER`
- [x] T004 `server/kuro_mcp.py` + `server/cli_engines.py`: công cụ `tien_do` cho Codex, `KURO_MCP_TOOLS` cùng thứ tự
- [x] T005 `server/engine.py`: `run_turn` đổi lời gọi `mcp__kuro__tien_do` thành sự kiện `tien_do`; `chat()` lưu `meta`
  (`tien_do`, `giay`); một dòng hướng dẫn trong `system_append`
- [x] T006 `server/cli_engines.py`: `_codex_event` bắt `mcp_tool_call` `tien_do`

## Giai đoạn 2: Giao diện

- [x] T007 `dashboard/app.js`: `veTienDo(sessData)` vẽ/cập nhật khung trước bot message; xử lý `m.type === "tien_do"`
- [x] T008 `dashboard/app.js`: đồng hồ chung (cập nhật mỗi 15 s); thu gọn khi `turn_complete`, ghi "Đã dừng"/"Lỗi"
  khi `turn_stopped`/`turn_error`; lượt >= 60 s không có kế hoạch vẫn có dòng `Đã làm X phút`
- [x] T009 `dashboard/app.js`: mở phiên cũ vẽ dòng thu gọn từ `m.meta`; phiên đang chạy vẽ lại khung
- [x] T010 [P] `dashboard/index.html`: CSS khung (sáng/tối), tăng `?v=` của app.js

## Giai đoạn 3: Kiểm tra

- [x] T011 Test trong `tests/test_core.py`: `chuan_hoa`, `store meta`, `_codex_event`, `KURO_MCP_TOOLS == kuro_mcp.TOOLS`
- [x] T012 Chạy thật một lượt Claude + một lượt Codex, chụp màn hình khung tiến trình
