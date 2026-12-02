# Đặc tả + kế hoạch: App "Bộ não" - phân tích liên kết, nạp ký ức theo câu hỏi, tự học

**Nhánh**: `009-bo-nao` (trên `main`) | **Ngày**: 2026-12-02 | **Nền**: specs/008 (Sổ tay) | **Trạng thái**: đã làm, đã chạy thử Claude + Codex
**Đầu vào**: "Bộ não có thể tự động học tự động ghi nhớ được không" -> "Kuro có 1 ứng dụng gọi là bộ não có thể phân tích
và xem được liên kết, mục tiêu sau này đỡ tốn token".
**Đã làm rõ (02/12/2026)**: Kuro tự phân tích (không tốn token); nâng Sổ tay thành Bộ não; làm kèm `ghi_nho` + tự học
cuối ngày.

## Hiện trạng (đo 02/12/2026)

- Ký ức mới nhất ngày 11/10/2026: gần 2 tháng không tự ghi. Lời dặn ghi ký ức nằm trong `brains/<brain>/CLAUDE.md`
  nhưng tệp này không được nạp vào prompt; Codex không ghi được não (sandbox chặn ngoài thư mục dự án).
- Mỗi lượt chat Kuro nạp NGUYÊN `memory/MEMORY.md` vào system prompt: ký ức càng nhiều càng tốn token mọi lượt.

## Giao diện (cập nhật 02/12/2026 theo 2 video người dùng gửi)

Mẫu: "OBSIDIAN / BRAIN KIT" (lõi kho phát tia liên kết, lưới ô số liệu) và "GROK BOT / KNOWLEDGE ENGINE" (mạng 3D
chấm phát sáng, quy trình READER -> LIBRARIAN -> CHECKER, 8 ô số liệu). Kuro làm theo phong cách HUD tối đó, MỌI SỐ LÀ
SỐ THẬT của não Kuro (không bịa số cho đẹp):

```
KURO / BỘ NÃO   [kho ▾]   GHI CHÚ 28 · LIÊN KẾT 41 · CỤM 5 · NHỚ HÔM NAY 3 · TIẾT KIỆM ~1.2k token/lượt     12:04
● ĐỌC (nguồn, chỉ đọc) ─── ● GHI NHỚ (ghi_nho) ─── ● TỰ HỌC 17:00          > ghi_nho memory/facts/bao-cao-tuan.md
┌──────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│        mạng 3D chấm phát sáng, màu theo cụm, ghi chú trung tâm to + có nhãn, liên kết ngầm nét mờ           │
│        rê chuột: thẻ [đường dẫn · cụm · nguồn · sửa lần cuối]; bấm: mở ghi chú (đọc/sửa như Sổ tay)        │
│        chấm vừa được ghi nhớ nháy sáng + nhãn "bao-cao-tuan.md / GHI NHỚ"                                 │
└──────────────────────────────────────────────────────────────────────────────────────────────────────────┘
01 NHẬT KÝ NÃO   02 KÝ ỨC MỚI   03 XEM GHI CHÚ   04 CHỈ MỤC (trang, liên kết, phân bố bậc)
05 NGUỒN GỐC (sources/, chỉ đọc)  06 SỬA GẦN ĐÂY  07 CỤM CHỦ ĐỀ (thanh)  08 TỰ HỌC (lần chạy, đã quét, đã ghi, lần tới)
```

- Mạng 3D: `3d-force-graph@1.80.2` (MIT, 05/11/2026, jsDelivr ghim bản) dựng trên three.js; máy không có WebGL thì tự về
  bản đồ 2D của Sổ tay. Nút 2D/3D.
- Nút **Ghi chú** mở chế độ đọc/sửa 3 cột của Sổ tay (giữ nguyên specs/008).
- Nhật ký não: `state/bo-nao-nhat-ky.jsonl` (ghi_nho, Bỏ, sửa ghi chú, tự học) - nguồn cho ô 01, 02, 08 và dòng lệnh.
- Điện thoại: mạng trên, các ô xếp dọc.

## Kịch bản

1. Nút **Bộ não** (thay nút Sổ tay) mở app HUD ở trên; tab/ô **Phân tích**:
   - **Cụm chủ đề**: Kuro tự chia ghi chú thành cụm (vd "Hố móng - cọc ván", "BCSL", "Hồ sơ hoàn công"), tên cụm lấy từ
     ghi chú trung tâm của cụm; bấm cụm -> bản đồ chỉ hiện cụm đó.
   - **Ghi chú trung tâm** (nhiều liên kết nhất), **ghi chú mồ côi** (không liên kết nào), **liên kết ngầm** (2 ghi chú
     nội dung giống nhau mà chưa nối: gợi ý thêm `[[...]]`).
   - **Token**: "Nạp cả ký ức: ~X token/lượt -> nạp theo câu hỏi: ~Y token/lượt".
2. Bản đồ tô màu theo cụm; liên kết ngầm vẽ nét đứt (bật/tắt).
3. Hỏi Kuro "dự án Cầu X dùng cọc ván loại gì": Kuro tự lấy 3-5 ký ức/ghi chú liên quan nhất (kèm tiêu đề ghi chú
   nối với chúng) đặt vào câu hỏi, không nạp cả não. AI cần thêm thì gọi công cụ `tra_nao`.
4. Trong chat bạn nói "từ nay báo cáo tuần gửi thứ Sáu": AI gọi `ghi_nho` -> chat hiện "🧠 Kuro vừa nhớ: Báo cáo tuần
   gửi thứ Sáu [Bỏ]". Bấm Bỏ -> ký ức chuyển vào `memory/.bo/` (lấy lại được).
5. 17:00 mỗi ngày (có chat trong ngày): Kuro đọc lại các phiên trong ngày, rút ký ức mới + bài học, ghi vào não (ký
   ức qua `ghi_nho`, bài học vào `wiki/hoc/<ngày>.md` có `[[liên kết]]` tới ký ức). Pet báo "Kuro vừa học N điều".

## Yêu cầu

- **FR-001 Phân tích không tốn token**: cạnh = `[[liên kết]]` + liên kết md (như 008) + liên kết ngầm (độ giống nội
  dung TF-IDF cosine >= 0,25, tối đa 3 mỗi ghi chú, chỉ giữa ghi chú chưa nối); cụm = lan truyền nhãn (label
  propagation) trên đồ thị; trung tâm = bậc cao nhất. Thuần Python, không thêm thư viện; kho 3000 ghi chú < 5 s.
- **FR-002 Nạp ký ức theo câu hỏi** (mọi bộ não): bỏ nạp nguyên MEMORY.md vào system prompt; mỗi lượt Kuro tìm (BM25
  trên ký ức + wiki của não) lấy tối đa 5 đoạn liên quan, tổng <= ~1.500 token, đặt vào CÂU HỎI (không vào system
  prompt, để prompt cache không vỡ). MEMORY.md ngắn (< 1.500 ký tự) thì vẫn nạp nguyên như cũ.
- **FR-003 Công cụ `tra_nao(cau_hoi, so_ket_qua)`** cho Claude (calc) + Codex (kuro_mcp): trả đoạn liên quan + tiêu đề
  ghi chú nối 1 bước, giới hạn ~2.000 token.
- **FR-004 Công cụ `ghi_nho(chu_de, noi_dung, loai)`** (loai: user | preference | business | decision | lesson):
  Kuro ghi `memory/facts/<slug>.md` (frontmatter `type`, ngày), thêm/sửa 1 dòng MEMORY.md; trùng slug thì cập nhật.
  Không ghi bí mật (key, mật khẩu, token): từ chối nếu nội dung giống key. Sự kiện `ghi_nho` -> chat hiện dòng 🧠 + Bỏ.
- **FR-005 Tự học cuối ngày** (`KURO_TU_HOC=17:00`, `0` = tắt): chỉ chạy khi trong ngày có >= 1 phiên mới; gom tin
  nhắn trong ngày (cắt gọn <= 30.000 ký tự), gọi AI mặc định (Claude: haiku) xin JSON {ky_uc:[...], bai_hoc:[...]},
  ghi qua `ghi_nho` + `wiki/hoc/<YYYY-MM-DD>.md`. Lỗi/hết hạn mức thì bỏ qua, mai chạy lại; không chạy 2 lần một ngày.
- **FR-006** Lời dặn ghi ký ức + dùng `tra_nao` vào CLAUDE.md gốc (prompt mọi bộ não), ngắn.

## Ngoài phạm vi

- graphify / AI rút khái niệm từ PDF (có thể thêm nút "Phân tích sâu" sau).
- Tự học từ tài liệu `01_TAI_LIEU` (đợt sau).

## Cách làm

| Việc | Tệp |
|---|---|
| Phân tích: liên kết ngầm TF-IDF, cụm, trung tâm, mồ côi, ước token; BM25 `tra(cau_hoi)` | `server/bo_nao.py` (mới, dùng `so_tay`) |
| `ghi_nho`, `bo_ky_uc` (chuyển vào `memory/.bo/`), tự học cuối ngày | `server/bo_nao.py` |
| API `/api/bo-nao/{kho}/phan-tich`, `/api/bo-nao/ky-uc/bo` | `server/main.py` |
| Công cụ `tra_nao`, `ghi_nho` | `server/calc.py`, `server/kuro_mcp.py`, `server/cli_engines.py` |
| Nạp ký ức theo câu hỏi thay MEMORY.md; sự kiện `ghi_nho` (Claude + Codex) | `server/engine.py`, `server/cli_engines.py` |
| Lịch tự học 17:00 | `server/scheduler.py` hoặc vòng nền `main.py` |
| Đổi Sổ tay -> Bộ não, tab Phân tích, bản đồ màu cụm + nét đứt, dòng 🧠 + Bỏ trong chat | `dashboard/so-tay.js`, `dashboard/index.html`, `dashboard/app.js` |
| `KURO_TU_HOC`, lời dặn | `env.example`, `CLAUDE.md` |

## Kiểm tra

- Test: liên kết ngầm + cụm trên kho mẫu; BM25 lấy đúng ghi chú; giới hạn token; `ghi_nho` tạo/cập nhật/trùng, chặn
  chuỗi giống key; Bỏ chuyển vào `.bo/`; tự học: JSON giả -> ghi đúng, không chạy 2 lần/ngày; nạp ký ức vào câu hỏi
  không đổi system prompt.
- Chạy thật: mở Bộ não xem Phân tích; một lượt Claude + một lượt Codex gọi `ghi_nho` -> dòng 🧠 hiện; đo token
  system prompt trước/sau.
