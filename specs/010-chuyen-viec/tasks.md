# Danh sách việc: Chuyển việc (010) + Định tuyến (011)

Làm 010 trước (anh Nghĩa cần dùng), 011 sau; 011 xếp `giao_viec` vào nhóm công cụ riêng.

## 010 Chuyển việc

- [x] T001 `server/giao_viec.py`: so tên, tạo/đọc/cập nhật phiếu, chép tệp cục bộ (<= 200 MB), quét hộp thư, không xoá
- [x] T002 Test 010 (thư mục tạm thay ổ X)
- [x] T003 Công cụ `giao_viec` Claude + Codex; `KURO_TEN`, `KURO_GIAO_VIEC_DIR` (Cài đặt, env.example); lời dặn CLAUDE.md
- [x] T004 Vòng theo dõi 30 s (ổ không vào được không treo) + sự kiện `giao_viec` + pet bong bóng, bấm mở chat
- [x] T005 Chạy thật: 2 tên trên 1 máy, gửi -> nhận -> duyệt/trả lại -> gửi lại

## 011 Định tuyến

- [x] T006 `server/dinh_tuyen.py`: phân loại nhóm, hợp nhóm theo phiên, câu dễ; test 20 câu mẫu
- [x] T007 Claude: tools/allowed_tools/MCP kuro theo nhóm; Codex: enabled_tools theo nhóm
- [x] T008 Gợi ý model (chip + đổi cho phiên); số công cụ trên bảng phiên; nhật ký định tuyến
- [x] T009 Chạy thật Claude + Codex, so token trước/sau
