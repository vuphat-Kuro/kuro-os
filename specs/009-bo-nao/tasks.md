# Danh sách việc: App Bộ não

## Giai đoạn 1: Phân tích + tra cứu (máy chủ)

- [x] T001 `server/bo_nao.py`: TF-IDF, liên kết ngầm, cụm (label propagation), trung tâm, mồ côi, ước token
- [x] T002 `server/bo_nao.py`: `tra(cau_hoi, n)` BM25 + đoạn trích + hàng xóm 1 bước, giới hạn token
- [x] T003 API phân tích; test T001-T002

## Giai đoạn 2: Ghi nhớ + nạp theo câu hỏi

- [x] T004 `ghi_nho` / `bo_ky_uc` (`memory/.bo/`), chặn chuỗi giống key; test
- [x] T005 Công cụ `tra_nao`, `ghi_nho` cho Claude + Codex (`KURO_MCP_TOOLS` cùng thứ tự)
- [x] T006 `engine`: bỏ nạp nguyên MEMORY.md (trừ khi ngắn), nạp đoạn liên quan vào câu hỏi; sự kiện `ghi_nho`
- [x] T007 Lời dặn trong CLAUDE.md gốc

## Giai đoạn 3: Tự học cuối ngày

- [x] T008 `tu_hoc()`: gom chat trong ngày, gọi AI xin JSON, ghi ký ức + `wiki/hoc/<ngày>.md`, chặn chạy 2 lần; lịch
  `KURO_TU_HOC`; báo pet; test với AI giả

## Giai đoạn 4: Giao diện

- [x] T009 Nhật ký não `state/bo-nao-nhat-ky.jsonl` + API (ghi_nho, Bỏ, sửa, tự học)
- [x] T010 App Bộ não HUD (theo 2 video): đầu số liệu, thanh ĐỌC/GHI NHỚ/TỰ HỌC + dòng lệnh, mạng 3D
  (3d-force-graph, màu cụm, nhãn trung tâm, thẻ rê chuột, nháy chấm vừa nhớ, về 2D khi không có WebGL)
- [x] T011 8 ô số liệu thật: nhật ký, ký ức mới, xem ghi chú, chỉ mục, nguồn gốc, sửa gần đây, cụm, tự học
- [x] T012 Nút Ghi chú -> chế độ Sổ tay 3 cột (giữ 008); điện thoại xếp dọc
- [x] T013 Chat: dòng "🧠 Kuro vừa nhớ ... [Bỏ]"

## Giai đoạn 5: Kiểm tra

- [x] T014 Chạy thật Claude + Codex (`ghi_nho`, nạp ký ức), đo token trước/sau, chụp màn hình so với 2 video
