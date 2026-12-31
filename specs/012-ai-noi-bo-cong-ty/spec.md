# Đặc tả + kế hoạch: Nâng Kuro thành AI nội bộ công ty

**Nhánh**: `012-ai-noi-bo-cong-ty` (làm trên `main`) | **Ngày**: 2026-12-05 | **Trạng thái**: bản nháp, chờ duyệt và trả lời mục "Cần làm rõ"
**Đầu vào**: "Kuro có đáp ứng các yêu cầu còn thiếu cho một AI nội bộ công ty không" -> soát mã 05/12/2026 -> "Lập kế hoạch".
**Nền**: Đề án GĐ2 (DH-37..47; DH-44 phương án C: AI lai phân tầng bảo mật, có công tắc ngắt), specs/010 (chuyển việc), specs/011 (định tuyến).

## Vì sao: hiện trạng đo trong mã ngày 05/12/2026

| Yêu cầu của AI nội bộ | Hiện trạng | Chỗ trong mã |
|---|---|---|
| Dữ liệu mật không ra ngoài | Có Ollama nhưng người dùng tự chuyển; không có gì phân loại hay chặn tệp mật khi đang dùng AI online | `config.PROVIDERS["ollama"]` |
| Đăng nhập | Không có tài khoản; an toàn nhờ chỉ nghe 127.0.0.1 và `local_only()` | `server/main.py:356` |
| Phân quyền | Không có vai trò, không có phạm vi theo dự án | (không có) |
| Nhật ký | Lịch sử chat, nhật ký não, nhật ký định tuyến ghi trên từng máy; sửa, xóa được | `state/kuro.db`, `state/*.jsonl` |
| Ký ức dùng chung | Ký ức nằm riêng `brains/` từng máy; agent, skill đồng bộ qua GitHub | `server/bo_nao.py` |
| Danh tính khi chuyển việc | Tên tự khai `KURO_TEN`, ai cũng khai tên người khác được | `server/giao_viec.py` |
| Hook chặn theo tệp | Chỉ Claude (`PreToolUse`); hook agy đã gỡ vì chặn nhầm mọi tool; Codex không có | `engine.py:625`, `cli_engines.go_hook_agy()` |
| Cách ly mã tính toán | `tinh_python` chạy `python -I` trong tiến trình con, chỉ giới hạn 120 giây | `server/calc.py` |

## Quyết định kiến trúc (đề xuất, cần duyệt)

**Phương án A (khuyến nghị): Kuro vẫn chạy trên từng máy, chỉ dùng chung "dịch vụ" trên máy chủ trụ sở.**
Máy chủ chạy 3 thứ: Ollama (bộ não nội bộ), dịch vụ chung (tài khoản, phiếu giao việc, nhật ký, kho ký ức chung),
sao lưu. Trang web Kuro vẫn chỉ nghe 127.0.0.1 như nguyên tắc IV; đăng nhập và phân quyền áp ở dịch vụ chung.
`tinh_python` vẫn chạy trên máy của chính người dùng nên chưa cần cách ly.

**Phương án B: một Kuro trên máy chủ, mọi người vào bằng trình duyệt.** Phải viết lại phiên làm việc nhiều người,
đăng nhập trang web, cách ly `tinh_python` (chạy mã thật trên máy chủ chung), sửa nguyên tắc IV. Khối lượng gấp
nhiều lần A, rủi ro cao hơn. Chỉ chọn khi máy kỹ sư không cài được Kuro.

Mọi phần dưới đây viết theo phương án A. Mọi tính năng phải chạy với mọi bộ não (Claude, Codex, agy, OpenRouter,
Ollama...), không chỉ Claude.

## Câu chuyện người dùng (mỗi giai đoạn dùng được ngay, không chờ giai đoạn sau)

1. **Chặn dữ liệu mật (P1, giai đoạn 1).** Kỹ sư mở dự án có hợp đồng hoặc đơn giá, đang chọn Claude. Hỏi "tóm tắt
   phụ lục hợp đồng này". Kuro không gửi lên Claude: nếu có Ollama thì chuyển lượt đó sang Ollama và ghi rõ trên câu
   trả lời; nếu không có thì dừng, báo bằng tiếng Việt lý do và cách xử lý. Câu hỏi ở dự án thường vẫn đi Claude.
2. **Máy chủ AI trụ sở (P2, giai đoạn 2).** Các máy Kuro trong mạng công ty dùng chung một Ollama trên máy chủ, không
   phải nâng cấp từng máy. Trước khi khuyến nghị dùng, có bảng điểm so model nội bộ với AI online trên câu hỏi thật của Phòng.
3. **Danh tính và phân quyền (P3, giai đoạn 3).** Người nhận phiếu là đúng người đó, không ai mạo tên được. Kỹ sư
   dự án A không xem được phiếu, ký ức chung của dự án B nếu không được cấp.
4. **Nhật ký chống sửa (P4, giai đoạn 3).** Trưởng phòng xem được ai, lúc nào, dùng bộ não nào, đọc tệp nào, bị chặn
   mấy lần. Sửa hay xóa một dòng nhật ký thì lần kiểm toàn vẹn kế tiếp phát hiện.
5. **Kho ký ức chung và sao lưu (P5, giai đoạn 4).** Bài học một người đã được duyệt thì cả Phòng dùng. Máy chủ hỏng
   vẫn khôi phục được ký ức, phiếu, nhật ký từ bản sao lưu.

## Yêu cầu

### Giai đoạn 1: Chặn dữ liệu mật (làm ngay, không cần máy chủ)

- **FR-101 Ba mức**: `cong_khai`, `noi_bo`, `mat`. Nguồn phân loại theo thứ tự: (a) danh sách thư mục mật trong Cài
  đặt `KURO_THU_MUC_MAT`, mặc định hai kho hợp đồng trong CLAUDE.md (`...\4.HÀNH CHÍNH QUẢN TRỊ\HỢP ĐỒNG KINH TẾ - HỢP
  ĐỒNG DỰ ÁN`); (b) dòng `muc_mat: mat` trong `QUY_TAC_LAM_VIEC.md` của dự án; (c) từ khóa trong tên tệp
  (danh sách chốt ở mục Cần làm rõ 1). Không khớp gì thì `noi_bo`.
- **FR-102 Kiểm trước khi gửi (mọi bộ não)**: trong `engine.chat()`, trước khi gọi AI, xét thư mục dự án đang mở, tệp
  đính kèm, đường dẫn xuất hiện trong câu hỏi. Có mục `mat` mà bộ não là AI online thì: có Ollama -> chạy lượt đó bằng
  Ollama, câu trả lời có dòng "Lượt này chạy nội bộ vì có tệp mật: ..."; không có -> không gửi, báo lý do và cách xử lý
  (nguyên tắc III).
- **FR-103 Lớp chặn thứ hai cho Claude**: hook `PreToolUse` (cạnh `chan_xoa_kho_mang`) từ chối `Read`, `Grep`, `Glob`
  vào đường dẫn `mat` khi bộ não là AI online. Codex, agy không có hook tin cậy: chỉ dựa FR-102; ghi rõ giới hạn này
  trong Cài đặt (nguyên tắc II: đo lại khi agy có hook dùng được).
- **FR-104 Công tắc "100% nội bộ" (DH-44)**: bật thì mọi lượt, kể cả việc theo lịch và Telegram, chỉ đi Ollama; AI
  online bị ẩn khỏi danh sách chọn. Công tắc nằm trong Cài đặt, chỉ đổi trên chính máy (`local_only`).
- **FR-105 Ghi lại**: mỗi lần chặn hoặc chuyển ghi một dòng vào `state/bao-mat.jsonl` (giờ, dự án, tệp, mức, bộ não định
  dùng, xử lý). Giai đoạn 3 gửi dòng này về nhật ký chung.

### Giai đoạn 2: Máy chủ AI trụ sở

- **FR-201 Chọn máy bằng số đo**: chạy thử 2-3 model nội bộ trên bộ câu hỏi mẫu (FR-203) với máy thuê hoặc máy có sẵn
  trước khi mua; ghi cấu hình, tốc độ, điểm. Không chọn cấu hình theo cảm tính (nguyên tắc II).
- **FR-202 Truy cập**: Ollama gốc không có xác thực (cần xác minh với bản đang dùng) nên đặt sau một cổng có khóa
  truy cập, chỉ mở trong mạng công ty. Kuro đã có địa chỉ Ollama máy khác: thêm nút kiểm tra kết nối, báo lỗi tiếng
  Việt khi máy chủ tắt, ở nhà không vào được mạng công ty.
- **FR-203 Bộ đánh giá**: 20-30 câu hỏi thật của Phòng có đáp án (tính toán kết cấu phụ trợ, bóc khối lượng, đọc bảng
  PDF, tra TCVN), chấm tự động phần số liệu; chạy mỗi khi đổi model. Đây cũng là bộ eval còn thiếu của Kuro.

### Giai đoạn 3: Danh tính, phân quyền, nhật ký (dịch vụ chung trên máy chủ)

- **FR-301 Tài khoản**: mỗi người một tài khoản (cách đăng nhập chốt ở mục Cần làm rõ 3). Kuro trên máy giữ khóa đăng
  nhập, thay `KURO_TEN` tự khai. Mất mạng công ty thì Kuro vẫn chạy phần cá nhân như hiện nay.
- **FR-302 Vai trò và phạm vi**: Kỹ sư, Người kiểm, Trưởng phòng, Quản trị; phạm vi theo dự án hoặc gói thầu. Áp cho
  phiếu giao việc, kho ký ức chung, nhật ký.
- **FR-303 Phiếu giao việc lên dịch vụ chung**: giữ đúng luồng của specs/010 (chờ kiểm -> đang kiểm -> duyệt / trả lại),
  đổi nơi lưu từ ổ X sang dịch vụ chung, xác thực bằng tài khoản. Phiếu cũ trên ổ X được đọc để chuyển sang, không xóa.
- **FR-401 Nhật ký mỗi lượt**: ai, máy, giờ, bộ não, dự án, mức mật, công cụ đã gọi, tệp đã đọc/ghi, lần chặn. Nội dung
  câu hỏi có ghi hay không: chốt ở mục Cần làm rõ 4. Mất mạng thì xếp hàng trên máy, gửi khi có mạng.
- **FR-402 Chống sửa**: nhật ký chỉ thêm, mỗi dòng mang mã băm nối với dòng trước; máy chủ kiểm toàn vẹn hằng ngày và
  báo Quản trị khi chuỗi đứt. Quản trị đọc toàn bộ; Trưởng phòng đọc phòng mình; kỹ sư đọc của mình.

### Giai đoạn 4: Kho ký ức chung và sao lưu

- **FR-501 Hai tầng ký ức**: riêng máy (như nay) và chung Phòng (trên máy chủ). Ghi vào tầng chung phải qua duyệt
  (vùng chờ duyệt -> chính thức, cùng tinh thần DH-59).
- **FR-502 Tra cả hai tầng**: `tra_nao` tìm cả riêng và chung, ghi rõ đoạn nào lấy từ tầng nào; vẫn giữ giới hạn khoảng
  1.500 token mỗi câu (specs/009).
- **FR-503 Sao lưu**: máy chủ sao lưu hằng ngày ký ức chung, phiếu, nhật ký; giữ số bản theo mục Cần làm rõ 5; thử khôi
  phục mỗi tháng và ghi kết quả. Chỗ lưu theo Đề án (PostgreSQL + S3) hoặc đơn giản hơn nếu đủ.

## Kế hoạch theo giai đoạn

| Giai đoạn | Việc chính | Tệp, chỗ đụng tới | Điều kiện bắt đầu | Ước tính (cần xác minh) |
|---|---|---|---|---|
| 1. Chặn dữ liệu mật | Phân loại, kiểm trước khi gửi, hook Claude, công tắc 100% nội bộ, ghi lại | `server/bao_mat.py` (mới), `server/engine.py`, `server/config.py`, `dashboard/index.html`, `dashboard/app.js`, `env.example`, `tests/test_core.py` | Chốt danh sách "mật" (Cần làm rõ 1) | 1-2 ngày |
| 2. Máy chủ AI | Bộ đánh giá, chạy thử model, dựng máy chủ, cổng khóa truy cập, nút kiểm kết nối | `tests/eval/` (mới), `server/config.py`, `dashboard/` | Duyệt ngân sách, có máy (Cần làm rõ 2) | 3-5 ngày sau khi có máy |
| 3. Danh tính, phân quyền, nhật ký | Dịch vụ chung nhỏ (FastAPI) trên máy chủ; Kuro gửi nhật ký, dùng tài khoản; chuyển phiếu khỏi ổ X | thư mục mới `dich-vu-chung/`, `server/giao_viec.py`, `server/engine.py`, `server/config.py` | Xong giai đoạn 2; chốt cách đăng nhập (Cần làm rõ 3, 4) | 2-3 tuần |
| 4. Ký ức chung, sao lưu | Tầng ký ức chung có duyệt, `tra_nao` hai tầng, sao lưu và thử khôi phục | `dich-vu-chung/`, `server/bo_nao.py` | Xong giai đoạn 3 (cần phân quyền) | 1-2 tuần |

Thứ tự bắt buộc: 1 độc lập, làm ngay; 3 cần máy chủ của 2; 4 cần phân quyền của 3.

## Sửa nguyên tắc dự án

Thêm **Nguyên tắc VI. Dữ liệu mật không rời công ty**: phân loại trước khi gửi; tệp mức `mat` chỉ đi bộ não nội bộ;
chặn được thì chặn bằng mã. Tăng phiên bản nguyên tắc lên 1.1.0 (MINOR: thêm nguyên tắc). Phương án A giữ nguyên
nguyên tắc IV cho Kuro trên máy; dịch vụ chung trên máy chủ có quy định riêng (chỉ mạng công ty, bắt buộc tài khoản).

## Ngoài phạm vi

- Tự huấn luyện hay tinh chỉnh model.
- Đưa Kuro hoặc dịch vụ chung ra Internet.
- Thay quy trình ký hồ sơ: kết quả AI vẫn là bản nháp, người có chứng chỉ hành nghề ký.
- Phương án B (Kuro trên máy chủ cho mọi người), trừ khi được chọn ở mục Cần làm rõ 6.

## Rủi ro

| Rủi ro | Cách giảm |
|---|---|
| Phân loại sót: tệp mật nằm ngoài thư mục đã khai | Mặc định `noi_bo` không phải `cong_khai`; có công tắc 100% nội bộ; nhật ký chặn để rà định kỳ |
| Codex, agy đọc tệp mật qua công cụ riêng, hook không chặn được | FR-102 chặn từ đầu lượt theo dự án; ghi rõ giới hạn; ưu tiên Claude hoặc Ollama cho dự án mật |
| Model nội bộ yếu, kỹ sư bỏ dùng | Đo bằng bộ đánh giá trước khi mua; chỉ ép nội bộ với lượt có tệp mật |
| Máy chủ là điểm hỏng duy nhất | Kuro vẫn chạy phần cá nhân khi mất máy chủ; sao lưu và thử khôi phục hằng tháng |
| Phụ thuộc 2 người phát triển | Mỗi giai đoạn có đặc tả, bài kiểm tra, hướng dẫn vận hành máy chủ |

## Cần làm rõ (trước khi lập danh sách việc)

1. **Thế nào là "mật"?** Theo DH-44 gồm đơn giá, hợp đồng, tài chính, kho tra cứu, OCR. Có tính cả bản vẽ thiết kế,
   hồ sơ dự thầu không? Từ khóa tên tệp nào (ví dụ "hop dong", "don gia", "du thau", "phu luc")?
2. **Máy chủ**: công ty đã có máy chủ ở trụ sở chưa, ngân sách cho máy có card đồ họa là bao nhiêu?
3. **Đăng nhập**: công ty có dùng tài khoản domain Windows (Active Directory) không, hay dịch vụ chung tự cấp tài khoản?
4. **Nhật ký** có lưu nội dung câu hỏi và câu trả lời, hay chỉ ghi ai, lúc nào, tệp nào (riêng tư so với kiểm toán)?
5. **Sao lưu** giữ bao lâu (ví dụ 30 bản hằng ngày + 12 bản hằng tháng)?
6. **Chọn phương án A hay B?** Đề xuất A.

## Kiểm tra khi làm

- Giai đoạn 1: test phân loại (thư mục mật, dòng `muc_mat`, từ khóa, mặc định `noi_bo`); lượt có tệp mật + Claude ->
  chuyển Ollama hoặc dừng có lý do; hook từ chối `Read` tệp mật; công tắc 100% nội bộ chặn cả việc theo lịch; chạy thật
  với Claude, Codex, Ollama.
- Giai đoạn 2: bảng điểm bộ đánh giá cho từng model; máy chủ tắt -> Kuro báo rõ, không treo.
- Giai đoạn 3: mạo tên người nhận bị từ chối; kỹ sư ngoài dự án không xem được phiếu; sửa một dòng nhật ký -> kiểm toàn
  vẹn báo đứt chuỗi.
- Giai đoạn 4: ký ức chưa duyệt không vào tầng chung; khôi phục từ bản sao lưu ra đúng dữ liệu.
