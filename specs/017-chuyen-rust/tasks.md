# Danh sách việc: Chuyển sang Rust (đặc tả 017)

## Giai đoạn A: Thống kê token

- [x] T001 Test trước: so Rust với Python trên nhật ký mẫu có ca khó, Rust hỏng, nhớ qua lần mở sau (`tests/test_doc_token.py`)
- [x] T002 `vo/src/doc_token.rs`, lệnh `kuro-vo.exe doc-token`
- [x] T003 `chon_vo.ban_sao` dùng chung cho cửa sổ và phần tính
- [x] T004 `token_stats.py`: gọi Rust một lượt, nhớ vào `state/token-cache.json`, đường lui Python
- [x] T005 So từng tệp trên nhật ký thật và đo
- [ ] T006 Anh Phát dùng thử

Kết quả đo 31/12/2026 trên máy anh Phát:

| | Python | Rust |
|---|---|---|
| Bảng 30 ngày, lần đầu | 11,0 giây | 0,65 giây |
| Bảng 30 ngày, sau khi mở lại Kuro | 11,0 giây | 0,18 giây |

So từng tệp: 1.116 nhật ký, 5,48 GB, 40.920 lần gọi AI: không lệch tệp nào, không tệp nào Rust phải nhường Python.
Đo khi Windows đã nạp sẵn nhật ký trong bộ nhớ. Lần đầu sau khi bật máy phải đọc từ ổ đĩa nên lâu hơn, chưa đo.

## Giai đoạn B: Bộ công cụ cho Codex và Antigravity

- [x] T010 Test trước: trả lời giống bản Python, Kuro tắt, bản Kuro cũ, đứt giữa lệnh, trang lạ gọi vào (`tests/test_cau_mcp.py`)
- [x] T011 `vo/src/cau_mcp.rs`, lệnh `kuro-vo.exe mcp`
- [x] T012 `POST /api/mcp` và `kuro_mcp.tra_loi_rpc`, thư mục dự án đi theo từng yêu cầu
- [x] T013 Khai cho Codex và agy, thử tệp trước khi khai, hỏng thì khai Python
- [x] T014 Lượt thật với Codex: gọi `tinh_python` qua đường mới, ra đúng, script lưu đúng dự án
- [ ] T015 Lượt thật với Antigravity: đã bắt tay và lấy danh sách công cụ; chưa gọi được công cụ vì Google báo tài khoản bị khoá
- [ ] T016 Anh Phát dùng thử

| | Python | Rust, Kuro đang mở | Rust, Kuro tắt |
|---|---|---|---|
| Bật và lấy danh sách công cụ | 0,7 giây | 0,01 - 0,05 giây | 1,1 giây (Python cộng thời gian dò) |
| Bộ nhớ | 81 MB | 8 MB | 97 MB |

Sự cố 31/12/2026: `test_cau_mcp.py` bản đầu nạp Kuro trước khi đặt thư mục tạm, nên `test_goi` chạy cùng nhóm ghi rỗng `state/mcp.json`
thật. Đã dựng lại hai mục CadCraft, HaTangBIM. Test `TachDuLieuThat` nay chặn mọi tệp test quên bước này.

## Giai đoạn C: Đọc Excel lớn

- [x] T020 Đo trước trên hồ sơ thật: nhanh hơn 10-14 lần, đạt ngưỡng 3 lần
- [x] T021 `vo/src/doc_excel.rs`, lệnh `kuro-vo.exe doc-excel`; `server/doc_excel.py` cho AI dùng, có đường lui
- [x] T022 So từng ô với `openpyxl`, `xlrd` trên các tệp Excel có trên máy (`tests/test_doc_excel.py` giữ các ca khó)
- [x] T023 Chỉ dẫn nằm trong mô tả công cụ `tinh_python`; đã thử lượt Codex thật (đặt ở chỗ khác thì Codex vẫn dùng openpyxl)
- [ ] T024 Thử trên tệp BCSL thật: chưa làm được, máy đang ngoài mạng công ty

| Hồ sơ thanh toán 9,4 MB | openpyxl | Rust |
|---|---|---|
| Liệt kê trang tính | 6,2 giây | 0,75 giây |
| Đọc một trang | 10,1 giây | 0,45 giây |

So 606 tệp thật: tệp nào cả hai bên cùng đọc được thì giá trị khớp hết. Một số tệp `.xls` chỉ Rust đọc được. Tệp nhỏ thì hai bên như nhau.
Hai lỗi bắt được nhờ tệp thật: ô xuống dòng kiểu Windows; ngày có định dạng `"Hà Nội, ngày" dd "tháng" mm` bị trả ra số (phải dùng calamine 0.41).

## Các giai đoạn sau (mỗi giai đoạn làm khi anh Phát đồng ý)

- [x] D Kuro pet: kế hoạch ở `specs/016-vo-rust/plan.md` mục 6, việc T311 - T324. Xong 31/12/2026
