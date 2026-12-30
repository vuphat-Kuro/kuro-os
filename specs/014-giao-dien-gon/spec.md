# Đặc tả: Giao diện gọn kiểu Claude Code, Kuro tự chọn cộng sự

**Ngày**: 2026-12-30 | **Trạng thái**: anh Phát đã duyệt đặc tả 30/12/2026; kế hoạch ở `plan.md`, danh sách việc ở `tasks.md`
**Đầu vào**: "ở mục cộng sự này tôi thấy hơi rối có thể bỏ được ko, bạn lên github lấy những agent liên quan đến ngành
xây dựng đẩy lên được ko. Và khi người hỏi thì sẽ tự động phân biệt nên dùng agent nào làm để tránh rườm rà có được
không. Và giao diện tôi muốn thể hiện giống giao diện của claude code có được không."

## 1. Hiện trạng (đã kiểm trong mã ngày 30/12/2026, bản v1.10.14)

- Cột trái hiện 24 cộng sự chia 6 nhóm: Construction quốc tế 9, Kỹ thuật & Thi công 5, Việc thường xuyên PKTTC 4,
  Quản lý & Hồ sơ 3, BIM & Số hóa 1, Tổ đội & Quy trình 1. Tệp ở `agents/*.md`.
- Người dùng phải tự chọn cộng sự trước khi hỏi. Kuro chưa có cơ chế tự chọn (`server/dinh_tuyen.py` mới tự chọn
  nhóm công cụ, chưa chọn cộng sự).
- Mỗi hội thoại gắn với một cộng sự (cột `agent` trong `kuro.db`); lịch sử ở cột phải lọc theo cộng sự đang chọn.
- Thanh trên của khung chat có khoảng 11 nút biểu tượng luôn hiện (đếm trên ảnh anh gửi, sẽ đếm lại trong mã khi lập kế hoạch).
- Giao diện nằm trong `dashboard/index.html` (7.937 dòng) và `dashboard/app.js` (8.917 dòng).
- Agent xây dựng từ GitHub: ĐÃ CÓ. Kho lớn nhất tìm được là `constructelligence-lab/construction-agent-skills`
  (63 sao, giấy phép CC BY 4.0), đã cài ngày 08/12/2026 theo `specs/013`, thành 9 cộng sự nhóm "Construction quốc tế".
  Tìm lại GitHub hôm nay: các kho agent xây dựng khác đều 0 sao, chưa ai kiểm chứng.

## 2. Anh muốn gì

1. Cột trái bớt rối: không còn danh sách dài 24 cộng sự.
2. Hỏi là được: Kuro tự biết việc này nên giao cộng sự nào, người dùng không phải chọn.
3. Giao diện giống Claude Code: gọn, ít nút, tập trung vào hội thoại.
4. Có thêm agent ngành xây dựng lấy từ GitHub.

## 3. Đề xuất (anh đổi được từng điểm)

### Y1. Kuro tự chọn cộng sự
- Câu hỏi đầu của một hội thoại mới: Kuro tự chọn cộng sự hợp nhất. Không chắc thì dùng Kuro Core.
- Phía trên câu trả lời có một nhãn nhỏ, ví dụ "Kỹ sư QS · đổi". Bấm "đổi" để chọn cộng sự khác.
- Mỗi hội thoại chọn một lần rồi giữ nguyên, trừ khi người dùng bấm đổi. Lý do: đổi cộng sự giữa chừng làm mất
  bộ nhớ đệm của AI và tốn thêm token.
- Việc chọn chạy trên máy bằng từ khoá, không gọi AI: không tốn token, không chậm thêm, dùng được với mọi bộ não
  (Claude, Codex, agy, OpenRouter, model miễn phí, Ollama).

### Y2. Cột trái là danh sách hội thoại
- Cột trái hiện các hội thoại gần đây (như Claude Code) và nút "Phiên mới". Mỗi dòng có nhãn nhỏ tên cộng sự.
- Danh sách cộng sự KHÔNG bị xoá: chuyển vào một nút "Cộng sự" mở bảng chọn có ô tìm kiếm. Tạo, sửa, thêm agent
  cũng nằm trong bảng đó.
- Hội thoại cũ vẫn mở được như trước, không mất dữ liệu.
- Tab "Thư mục" (cây thư mục dự án) giữ nguyên.

### Y3. Bố cục gọn kiểu Claude Code
- Giữa màn hình là một cột chat rộng. Ô nhập ở dưới cùng, kèm chọn AI, mức suy nghĩ như hiện nay.
- Thanh trên chỉ còn tối đa 5 nút hay dùng. Các nút còn lại gom vào một menu "...".
- Cột phải (lịch sử, ngữ cảnh) gộp vào cột trái và phần đầu khung chat, mặc định đóng.
- Giữ tên, logo và màu cam của Kuro. Chỉ học bố cục, không sao chép logo hay nhận diện của Claude.

### Y4. Agent từ GitHub
- Chưa thêm đợt này. Lý do: kho tốt nhất đã cài; các kho còn lại chưa đáng tin; thêm agent lúc này làm rối hơn.
- Khi Y1 xong, thêm agent không còn làm rối giao diện. Anh có kho cụ thể nào thì gửi link, em kiểm giấy phép và
  mã rồi cài theo đúng cách của `specs/013`.

## 4. Tiêu chí nghiệm thu

- TC1. Với bộ 30 câu hỏi mẫu (em soạn, anh duyệt, phủ đủ 6 nhóm): Kuro chọn đúng cộng sự ít nhất 24/30 câu;
  các câu còn lại phải rơi về Kuro Core, không được giao nhầm cộng sự chuyên môn khác.
- TC2. Việc chọn mất dưới 50 mili giây và tốn 0 token (đo bằng test).
- TC3. Mở Kuro lên: cột trái không còn danh sách cộng sự; gõ câu hỏi và gửi được ngay, không phải chọn gì.
- TC4. Mọi hội thoại cũ trong `kuro.db` vẫn mở và hỏi tiếp được.
- TC5. Thanh trên của khung chat có không quá 5 nút luôn hiện.
- TC6. Chạy được với Claude và ít nhất một bộ não khác (Codex hoặc agy) trên máy anh.
- TC7. Toàn bộ test hiện có vẫn đạt.

## 5. Ngoài phạm vi đợt này

- Viết lại giao diện bằng khung khác (React, Tauri...): chỉ sửa trên `index.html` và `app.js` hiện có.
- Dùng AI để chọn cộng sự (tốn token mỗi câu hỏi). Chỉ xét lại nếu TC1 không đạt bằng từ khoá.
- Đăng nhập, phân quyền (thuộc `specs/012`).
- Giao diện trên điện thoại: giữ như hiện tại.

## 6. Thứ tự làm (mỗi giai đoạn đẩy lên được riêng)

1. Giai đoạn 1: Y1, Kuro tự chọn cộng sự và nhãn "đổi". Ước tính 1 đến 2 ngày.
2. Giai đoạn 2: Y2, cột trái thành danh sách hội thoại. Ước tính 2 đến 3 ngày.
3. Giai đoạn 3: Y3, gọn thanh trên và cột phải. Ước tính 2 đến 3 ngày.

## 7. Rủi ro

- Anh Nghĩa và phòng PKTTC đang dùng 4 cộng sự "Việc thường xuyên PKTTC" bằng cách bấm chọn. Sau Y2 họ phải bấm
  thêm một lần để mở bảng chọn, hoặc để Kuro tự chọn. Nên báo anh Nghĩa trước khi đẩy Giai đoạn 2.
- Chọn bằng từ khoá có thể nhầm với câu hỏi mơ hồ. Đã có lối thoát: rơi về Kuro Core và nút "đổi".
- `index.html` và `app.js` rất lớn, anh Nghĩa cũng sửa thường xuyên: dễ xung đột khi gộp. Làm từng giai đoạn nhỏ,
  kéo bản mới trước mỗi lần đẩy.
