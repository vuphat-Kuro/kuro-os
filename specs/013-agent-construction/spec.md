# Đặc tả + kế hoạch: Cài bộ skill Construction và đội agent tự chạy

**Ngày**: 2026-12-08 | **Trạng thái**: đã làm, đã chạy thử Claude + Codex
**Đầu vào**: "cài repo https://github.com/constructelligence-lab/construction-agent-skills cho Kuro-os và đưa vào những agent luôn sao cho khi chọn các agent sẽ tự chạy"

## 1. Repo nguồn (đã kiểm)
- 46 skill, 13 mảng (dự thầu, dự toán, hợp đồng, hiện trường, tiến độ, chất lượng, an toàn, thiết kế, diễn hoạ, BIM...), commit `4a50172` (07/12/2026).
- Giấy phép **CC BY 4.0**: dùng tự do, phải ghi nguồn (giữ LICENSE, NOTICE.md).
- Mã: 3 script Python (`score.py`, `check_pay_app.py`, `check_rates.py`), chỉ đọc CSV, chỉ dùng thư viện chuẩn, không mạng, không xoá tệp: duyệt được.
- Viết bằng tiếng Anh, theo thông lệ Anh/Mỹ (JCT, NEC, FIDIC, AIA).
- 4 skill bản cũ của repo này đã có sẵn trong `skills/` (constructability-risk-review, load-path-sanity-check, lookahead-constraint-sweep, productivity-assumption-stress-test).

## 2. Người dùng muốn gì
1. Kuro có đủ 46 skill, **mọi bộ não** dùng được (Claude, Codex, agy, OpenRouter...).
2. Có **đội agent** dựng từ các skill này, hiện trong danh sách agent.
3. **Chọn agent là chạy luôn**: không phải gõ `/skill`, không phải nhắc "dùng skill X". Agent đã thuộc quy trình của skill ngay từ câu đầu, và có sẵn 3 nút gợi ý bấm một lần là chạy.

## 3. Cách làm

### 3.1 Cài skill vào KHO, không vào `skills/`
- Thêm nguồn `construction` vào `kho/nguon.json`, chạy `tools/dong_bo_kho.py` -> `kho/construction/skills/<tên>/`.
- Lý do: mỗi skill trong `skills/` cộng mô tả vào lời nhắc **mọi lượt** (46 skill ~ 5k token/lượt). Trong kho thì 0 token, AI tự tìm bằng `tim_skill` (Claude + Codex qua MCP Kuro).
- Ghi 3 gói mã vào sổ duyệt `kho/da-duyet.json` để `chay_ma_kho` chạy được.
- 4 skill bản cũ trong `skills/`: thay bằng bản mới từ repo (cùng tên, cùng nguồn).

### 3.2 Đội 9 agent mới, nhóm "Construction quốc tế"
| Agent | Skill nạp sẵn |
|---|---|
| Kỹ sư dự thầu & tiền thi công | bid-go-no-go, proposal-tailoring, case-study-from-facts, constructability-risk-review, programme-and-sequencing-options |
| Kỹ sư dự toán & kiểm soát chi phí | takeoff-review-checklist, unit-rate-sanity-check, productivity-assumption-stress-test, value-engineering-options, cost-to-complete-forecast, job-cost-analysis-in-python |
| Kỹ sư hợp đồng & thanh toán | contract-risk-review, notice-letter-draft, change-order-pricing-narrative, pay-application-check, subcontract-scope-gap-check, subcontractor-prequalification |
| Chỉ huy trưởng hiện trường | daily-report-from-notes, meeting-minutes-and-action-log, punch-list-from-photos, rfi-drafting, weekly-progress-report |
| Kỹ sư tiến độ & trễ hạn | lookahead-constraint-sweep, delay-time-impact-narrative, schedule-narrative-for-owner |
| Kỹ sư chất lượng, hồ sơ & bàn giao | inspection-and-test-plan, submittal-review, spec-to-submittal-register, drawing-revision-check, closeout-and-om-checklist, defect-and-warranty-claim-response |
| Kỹ sư an toàn HSE | jsha-from-task-description, method-statement-draft, site-safety-inspection-report, toolbox-talk-from-near-miss |
| Kiến trúc sư & điều phối thiết kế | design-brief-from-conversation, design-review-agenda, code-and-accessibility-checklist, specification-section-draft, load-path-sanity-check, mep-coordination-clash-triage |
| Chuyên viên diễn hoạ & dữ liệu BIM | photorealistic-exterior-render, interior-render-iteration, render-critique-before-client, ifc-data-extraction-script |

`construction-skill-finder` không gắn agent nào: Kuro Core tìm trong kho khi cần.
14 agent cũ (ky-su-qs, ky-su-an-toan...) **giữ nguyên**.

Mỗi agent là một tệp `agents/<slug>.md` (định dạng sẵn có), thêm 2 trường:
- `skills:` danh sách skill trên.
- `goi_y:` 3 câu gợi ý tiếng Việt, hiện thành nút khi mở agent.

Phần thân agent dặn rõ: **trả lời tiếng Việt**, đổi thuật ngữ sang cách gọi VN (RFI = phiếu yêu cầu làm rõ, punch list = danh sách tồn tại...), hợp đồng ở VN thì áp Luật Xây dựng/Nghị định VN thay JCT/NEC/AIA, giữ luật số liệu của Kuro (không bịa đơn giá, điều khoản).

### 3.3 "Chọn agent là chạy"
- **Nạp sẵn skill vào vai trò** (`engine.agent_prompt_block`): với mỗi skill trong `skills:` của agent đang chọn, Kuro chèn nguyên nội dung SKILL.md (tìm ở `skills/` trước, rồi kho) vào phần vai trò. Đường này dùng chung cho Claude lẫn CLI (Codex, agy), nên **mọi bộ não** đều chạy được.
  - Trần 40.000 ký tự/agent (~10k token). Skill vượt trần thì chỉ ghi tên + cách mở (`doc_skill`), không cắt dở.
  - Nằm trong system prompt cố định theo agent: prompt cache giữ được, lượt sau chỉ tốn 10%.
  - Áp dụng cho cả agent cũ có `skills:` (ky-su-qs, ky-su-bien-phap...): agent cũ cũng tự chạy skill của mình.
- **Nút gợi ý theo agent**: API `/api/agents` trả thêm `goi_y`; giao diện ưu tiên `goi_y` của agent, không có thì dùng `AGENT_PROMPTS` cũ. Bấm nút = gửi luôn.

### 3.4 Không làm
- Không dịch 46 skill sang tiếng Việt (AI đọc tiếng Anh tốt; đầu ra vẫn tiếng Việt). Dịch thì tốn công, và mỗi lần repo cập nhật lại phải dịch lại.
- Không cài plugin `construction` vào Claude Code của từng máy (không đi theo repo Kuro).
- Không tự gửi câu chào khi chọn agent: tốn token mỗi lần bấm, dù người dùng chưa hỏi gì.

## 4. Kiểm tra (định nghĩa xong)
1. `tim_skill("rfi drafting")` ra `construction/.../rfi-drafting`; `chay_ma_kho` chạy được `check_rates.py` với CSV mẫu.
2. `agent_prompt_block("chi-huy-truong-hien-truong")` chứa nội dung SKILL.md của rfi-drafting; agent không có skill thì như cũ.
3. Chat thật: chọn "Chỉ huy trưởng hiện trường", dán ghi chép công trường -> ra nhật ký công trường tiếng Việt đúng khung skill, **không cần nhắc tên skill**. Chạy với Claude và Codex.
4. Danh sách agent hiện nhóm "Construction quốc tế" với 9 agent, mỗi agent 3 nút gợi ý.
5. `tests/test_core.py` thêm test, chạy đạt toàn bộ.

## 5. Rủi ro
- Agent 6 skill ~ 7k token thêm vào lời nhắc mỗi phiên (cache rẻ sau lượt đầu). Chấp nhận được, có trần 40k ký tự.
- Skill theo thông lệ nước ngoài: phần thân agent buộc quy đổi sang khung pháp lý VN, và hỏi mốc ký hợp đồng (luật đổi từ 01/7/2026).
