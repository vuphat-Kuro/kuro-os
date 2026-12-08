# Danh sách việc: 013 agent Construction

- [x] T001 `kho/nguon.json`: thêm nguồn `construction` (url, commit 4a50172, CC BY 4.0, chọn `skills`, LICENSE, NOTICE.md); chạy `tools/dong_bo_kho.py`
- [x] T002 `kho/da-duyet.json`: duyệt 3 gói mã (bid-go-no-go, pay-application-check, unit-rate-sanity-check)
- [x] T003 Thay 4 skill bản cũ trong `skills/` bằng bản mới của repo
- [x] T004 `engine.agent_prompt_block`: nạp sẵn SKILL.md theo `skills:` (skills/ trước, kho sau), trần 40k ký tự
- [x] T005 9 tệp `agents/*.md` nhóm "Construction quốc tế" (skills + goi_y + thân tiếng Việt quy đổi VN)
- [x] T006 `/api/agents` trả `goi_y`; `app.js` ưu tiên `goi_y` của agent cho nút gợi ý
- [x] T007 Test: kho tìm thấy, chay_ma_kho chạy check_rates.py, prompt block có skill, agent không skill như cũ
- [x] T008 Chạy thử chat thật với Claude và Codex; chạy toàn bộ test
