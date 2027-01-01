# Nhật ký phiên bản Kuro OS

## [1.12.1] - 2027-01-01
- **Rà toàn bộ công cụ tính, vẽ, điều khiển phần mềm xem cái nào nên chuyển sang Rust (specs/022):**
  - **Mở lại PDF gần như tức thì:** chữ trong PDF nay do Rust trích và được nhớ lại cạnh ảnh trang. Mở lại cùng tệp ở phiên khác
    hay câu hỏi khác: trước mất 0,8 - 2,5 giây, nay khoảng 0,03 giây. Mở lần đầu nhanh hơn tới 30% ở bộ nhiều chữ; bộ ít chữ thì như cũ.
  - **Sửa lỗi:** PDF có ký tự đặc biệt (ví dụ 👉, một số ký hiệu toán) trước làm Kuro báo lỗi, không mở được cả tệp. Nay đọc bình thường.
  - **HaTangBIM:** skill cầu đường dặn AI gom nhiều lệnh vào một lần gửi (`script`) thay vì gọi từng lệnh, đỡ chờ giữa các lệnh.
  - **Đã kiểm, không cần chuyển:** dựng mô hình, xuất khối lượng và điều khiển HaTangBIM, CADCraft vốn đã chạy bằng Rust (mỗi lệnh 1 - 12 ms);
    phép tính thường (`tinh_nhanh`) đã là Rust từ bản 1.10.26.
  - **Không chuyển, có lý do:** đọc số trên ảnh (OCR) 91% thời gian nằm trong thư viện nhận dạng viết bằng C++, Rust không rút được;
    `tinh_python`, phân lớp đất đắp, AutoCAD, Revit, Excel, Word: thời gian chờ nằm ở thư viện hoặc phần mềm ngoài, không nằm ở Python.
  - **Người dùng cần làm:** cập nhật Kuro là xong.
  - **Kiểm thử:** so chữ từng trang của 1.087 PDF thật (21.040 trang, 20,6 triệu ký tự, 210 trang phông TCVN3): giống hệt bản cũ, 0 trang khác.

## [1.12.0] - 2027-01-01
- **Rust là chính, Python thu hẹp (specs/021, thống nhất của anh Phát và anh Nghĩa):**
  - **Mở Kuro nhanh hơn:** giao diện hiện sau khoảng 0,5 giây thay vì 2 giây, kể cả khi máy vừa bật và Python còn đang khởi động
    (trước phải nhìn màn hình chờ tới 10 giây). Danh sách phiên, cộng sự, cây tệp và tin nhắn của phiên đang mở hiện ngay, không chờ Python.
  - **Không cần Internet để hiện trang:** thư viện hiển thị và phông chữ nằm sẵn trong Kuro.
  - **Nút mới "Cập nhật và sửa Kuro"** trên màn hình lỗi: khi Kuro không lên (thiếu thư viện, bản cập nhật hỏng), bấm nút là Kuro tự kéo
    bản mới, cài lại thư viện rồi mở lại. Không phải tự chạy `cap-nhat.bat` nữa. Tệp anh chị đã sửa được giữ lại.
  - Biểu tượng "Kuro OS" chạy thẳng phần Rust. Mỗi lần mở, Kuro ghi các mốc thời gian vào `state/vo-khoi-dong.log` để biết máy nào chậm ở khâu nào.
  - Điện thoại quét mã QR, kiểm tra thiết bị lạ, luật cấm xoá trên kho mạng: giữ nguyên, không sửa dòng nào.
  - Chưa làm: chạy Codex, Antigravity, AI qua cổng OpenAI từ Rust (lý do ở specs/021 mục 7).
  - **Người dùng cần làm:** cập nhật Kuro rồi mở lại. Lần mở đầu còn như cũ (Kuro dọn bộ nhớ đệm cũ và đổi biểu tượng), từ lần thứ hai mới nhanh.
  - **Kiểm thử:** 356 test Python và 41 test Rust đạt; so từng câu trả lời của phần Rust với Python trên dữ liệu thật, giống hệt.

## [1.11.1] - 2026-12-31
- **Đọc bản vẽ PDF nhanh hơn (specs/020):**
  - Mở PDF bằng Rust, nhiều trang cùng lúc: bộ 33 trang A2 còn 1,1 giây thay vì 7,6 giây. Ảnh giống hệt bản cũ.
  - Đọc số trên ảnh (OCR) nhanh hơn, nhiều nhất ở trang dày chữ: 12 giây thay vì 23 giây. Chữ đọc ra giống hệt.
  - Không máy nào phải cài thêm. Máy chặn phần Rust thì Kuro tự dùng cách cũ. Máy bật PdfCraft thì vẫn mở PDF bằng PdfCraft.
  - **Người dùng cần làm:** cập nhật Kuro rồi mở lại.
  - **Kiểm thử:** so 1.541 trang của 283 tệp PDF thật với bản cũ, giống hệt từng điểm ảnh.

## [1.11.0] - 2026-12-31
- **Gom phiên vào nhóm (specs/019, ý của anh Nghĩa):**
  - Kéo một phiên thả lên phiên khác để gom vào đó. Kéo ra tên dự án để bỏ khỏi nhóm.
  - Nút **Nhóm mới** ở đầu cột trái: đặt tên, tích các phiên cần gom. Nút **Chuyển vào nhóm** trên từng phiên, dùng được cả trên điện thoại.
  - Chỉ gom trong cùng một dự án. Nội dung các phiên giữ nguyên, không tốn token. Xoá nhóm thì phiên con vẫn còn.
  - Nhãn "Đang xử lý" ở phiên con không còn bị bẻ thành nhiều dòng.
  - **Người dùng cần làm:** cập nhật Kuro rồi mở lại.

## [1.10.26] - 2026-12-31
- **Rust nằm thẳng trong Kuro (specs/018), không máy nào phải cài Rust:**
  - Bộ tính mới `tinh_nhanh` cho phép tính thường (công thức tay, khối lượng, thành tiền): 0,012 giây một lần tính thay vì 0,044 giây, AI viết ngắn hơn. Phiếu tính `.txt` lưu ở `tinh-toan/`, mở bằng Notepad đọc được từng dòng và kết quả. Dùng cho mọi bộ não. Tiết diện, khung, đọc tệp vẫn dùng `tinh_python`.
  - Cửa sổ Rust thành mặc định. Hỏng thì Kuro tự mở cửa sổ Python. Muốn dùng hẳn cửa sổ Python: ghi `KURO_VO=python` trong tệp `.env`. Tệp `.env` đang có sẵn dòng đó thì vẫn là cửa sổ Python, xoá dòng đó để đổi.
  - CADCraft, BIMCraft, SolidCraft, PdfCraft, HaTangBIM: Kuro chạy thẳng phần mềm, bỏ lớp Python đứng giữa (bật 0,015 giây thay vì 0,115 giây, bớt khoảng 25 MB mỗi phần mềm).
  - Thẻ Plugins mở còn khoảng 1,4 giây, trước là 3,7 giây.
  - **Người dùng cần làm:** cập nhật Kuro rồi mở lại. Lần mở đầu sau cập nhật có thể mất khoảng 4 giây.
  - **Kiểm thử:** đủ bộ 342 test; so khoảng 3.000 biểu thức ngẫu nhiên với Python, khớp.

## [1.10.25] - 2026-12-31
- **Ở ngoài mạng công ty, câu hỏi tới AI nhanh hơn khoảng 2 giây:**
  - Kuro dò kho mạng công ty ngầm ngay khi mở, câu hỏi đầu không phải đợi (đo: 2,53 giây còn 0,55 giây).
  - Đã biết máy đang ở ngoài mạng thì mỗi lần dò lại chỉ chờ 0,3 giây thay vì 2 giây (đo: 2,32 giây còn 0,66 giây). Nối mạng lại thì Kuro tự nhận kho.
  - Máy đang ở trong mạng công ty: cách chờ như cũ. Quy tắc cấm xoá trên kho mạng không đổi.
- **Trang README trên GitHub viết lại, có hình và hướng dẫn chi tiết.**

## [1.10.24] - 2026-12-31
- **Những phần chậm của Kuro chuyển sang Rust (specs/016, 017), hỏng thì tự về bản Python:**
  - Thống kê token: bảng 30 ngày từ 11 giây còn 0,65 giây, các lần sau 0,2 giây (đo trên 5,5 GB nhật ký, số liệu khớp hoàn toàn).
  - Bộ công cụ Kuro cho Codex và Antigravity: bật dưới 0,05 giây và tốn 8 MB khi Kuro đang mở, trước là 0,7 giây và 81 MB.
  - Đọc Excel lớn: tệp 9,4 MB đọc một trang còn 0,45 giây thay vì 10 giây; đọc được thêm một số tệp `.xls` mà bản cũ không đọc được. Dùng cho mọi bộ não.
  - Vỏ cửa sổ bằng Rust, **đang dùng thử**: thấy cửa sổ sau 0,25 giây (vỏ Python 3,4 giây), nhẹ hơn khoảng 45 MB, đủ chat nhỏ, Alt+K và Kuro pet. Bật bằng dòng `KURO_VO=rust` trong tệp `.env`; mặc định vẫn là vỏ Python.
  - Vỏ Python nhớ được cài đặt giao diện (bề rộng cột trái...) sau khi tắt hẳn Kuro.
  - **Người dùng cần làm:** cập nhật Kuro rồi mở lại. Không phải cài Rust.
  - **Kiểm thử:** đủ bộ 335 test; so 606 tệp Excel và 1.116 nhật ký thật với bản cũ; thử vỏ và pet bằng chuột thật trên 2 màn hình; lượt Codex thật. Chưa thử: máy khác, lượt Antigravity thật, tệp BCSL trên mạng công ty, giọng nói Win+H (chỉ kiểm tới lúc gửi phím).

## [1.10.23] - 2026-12-30
- **Giao diện phẳng sát mép như Claude Code, nền tối xám đen:**
  - Bỏ khe hở quanh cột trái, khung chat và cột phải: ba khung dính sát mép cửa sổ và sát nhau, góc vuông, không bóng đổ, chỉ còn một đường kẻ mảnh ngăn cách. Điện thoại và chế độ Kuro thu nhỏ giữ nguyên.
  - Cột trái kéo rộng hẹp được: kéo mép phải của cột (220 đến 520 điểm ảnh, không quá nửa cửa sổ). Bề rộng được nhớ theo từng máy; bấm đúp vào mép để về mặc định 300.
  - Nền tối đổi từ xanh navy sang xám đen trung tính, giữ màu nhấn đỏ và các màu trạng thái. Thanh tiêu đề của ứng dụng máy bàn ở nền tối đổi theo. Nền sáng không đổi.
  - **Người dùng cần làm:** cập nhật Kuro rồi mở lại.
  - **Kiểm thử:** thử trên trình duyệt ở 1600x900: kéo cột trái, tải lại vẫn giữ bề rộng, bấm đúp về mặc định, mở cột phải, cỡ điện thoại. Chưa xem trong cửa sổ ứng dụng máy bàn và chưa soát từng hộp thoại ở nền tối.

## [1.10.22] - 2026-12-30
- **Sửa lỗi công cụ lưu tệp nhầm dự án:**
  - Trước đây công cụ của Kuro (`tinh_python`, `chay_ma_kho`, `dien_hoa`, `phong_to_pdf`, `luu_khoi_luong`) lấy thư mục theo dự án đang mở trên giao diện. Chạy 2 phiên ở 2 dự án, hoặc đổi dự án khi lượt còn chạy, thì script tính và sổ khối lượng rơi sang dự án kia.
  - Nay công cụ lấy thư mục dự án của đúng phiên đang chạy lượt (kể cả lượt tóm tắt); ngoài lượt chat mới dùng dự án đang mở. Codex và Antigravity truyền thẳng thư mục làm việc của AI.
  - **Người dùng cần làm:** cập nhật Kuro rồi mở lại. Tệp đã lưu nhầm trước đây Kuro không tự chuyển, cần thì tự dời bằng tay.
  - **Kiểm thử:** thử thật với Codex và Claude khi phiên ở dự án khác dự án đang mở: script lưu đúng thư mục của phiên. Chưa thử với Antigravity và các bộ não API (đi chung đường mã).

## [1.10.21] - 2026-12-30
- **Phiên con, giai đoạn 3: tự mở khi người dùng nói rõ, giới hạn 3, dòng báo về phiên mẹ (specs/015):**
  - Câu người dùng gõ có "tách ... phiên", "phiên riêng", "phiên khác", "phiên con" hoặc "chạy song song": Kuro tự mở các phiên con được gợi ý trong lượt đó, không cần bấm. Máy chủ so chữ trong câu người dùng, AI không tự quyết được việc mở phiên. Câu thường thì chỉ hiện thẻ.
  - Khi người dùng nói rõ, Kuro nhắc AI viết khối gợi ý ngay trong câu hỏi (khoảng 60 token, chỉ ở các lượt đó): Codex hay bỏ qua lời dặn chung với việc nhỏ, và hội thoại Codex/agy mở trước v1.10.20 chưa có lời dặn.
  - Tối đa 3 phiên con chạy cùng lúc; quá thì từ chối mở thêm và ghi lý do (trên thẻ, hoặc thành dòng báo trong phiên mẹ).
  - Phiên con xong lượt đầu: phiên mẹ có dòng "Phiên con ... đã xong" kèm nút "Sang phiên con"; phiên con lỗi thì ghi "gặp lỗi, mở ra xem". Kuro tự ghi, không gọi AI, và dòng này không được gửi cho AI ở các lượt sau.
  - Cột trái: phiên chạy xong mà chưa mở có chấm xanh (lưu riêng từng thiết bị). Thẻ gợi ý tự đổi thành "Đã mở" khi phiên con xuất hiện.
  - AI chỉ viết khối gợi ý, không viết lời nào: khung trả lời ghi "Em gợi ý tách thành N phiên con bên dưới."
  - Giới hạn đã biết: so chữ đơn giản nên câu như "làm giống phiên khác" cũng bị coi là muốn tách; phiên con do Kuro mở không tự mở tiếp phiên cháu ở lượt đầu.
  - **Người dùng cần làm:** cập nhật Kuro rồi mở lại.
  - **Kiểm thử:** 301 bài test đạt; thử thật với Codex ("tách ra phiên riêng") và Claude ("chạy song song"): 2 phiên con tự mở, có dòng báo, bấm sang đúng phiên con, tải lại trang còn nguyên. Giới hạn 3 và dòng báo "gặp lỗi" mới kiểm bằng test; chưa đo số token thật của phiên mẹ trước và sau dòng báo; chưa chạy thật với agy và bộ não API, chưa thử trên cửa sổ app, điện thoại, hai thiết bị cùng lúc.

## [1.10.20] - 2026-12-30
- **Phiên con, giai đoạn 2: thẻ gợi ý tách việc dưới câu trả lời (specs/015):**
  - Việc giao có phần tách riêng được thì AI gợi ý tối đa 3 việc; Kuro vẽ mỗi việc thành một thẻ ngay dưới câu trả lời.
  - Nút **Mở phiên**: tạo phiên con dưới phiên đang mở và chạy luôn việc đó, cùng thư mục dự án, bộ não, model với phiên mẹ; màn hình vẫn ở phiên mẹ. Nút **Làm tại đây**: làm ngay trong phiên đang mở.
  - Thẻ đã mở đổi thành "Đã mở, sang phiên con". Tải lại trang thẻ vẫn còn.
  - AI gợi ý bằng một khối chữ ở cuối câu trả lời (Kuro tách ra, không hiện cho người dùng), không bằng công cụ, nên dùng chung cho mọi bộ não.
  - Công tắc mới `KURO_PHIEN_CON` (mặc định 1). 0 = tắt lời dặn và thẻ; cây phiên và nút "Tách phiên con" vẫn dùng được. Lời dặn thêm khoảng 175 token (đo trên Codex).
  - Máy chủ: hàm chạy một lượt AI dời ra khỏi vòng lặp WebSocket (`_chay_luot`, `_bat_dau_luot`), thêm `POST /api/sessions/{sid}/con`.
  - Giới hạn đã biết: hội thoại Codex/agy mở trước bản này chưa gợi ý cho tới khi mở hội thoại mới; thẻ đã bấm "Làm tại đây" hoặc phiên con bị đổi tên thì sau khi tải lại hiện lại hai nút; chưa giới hạn số phiên con chạy cùng lúc và chưa có dòng báo về phiên mẹ (giai đoạn 3).
  - **Người dùng cần làm:** cập nhật Kuro rồi mở lại.
  - **Kiểm thử:** 295 bài test đạt; thử thật với Codex và Claude (ra thẻ, mở phiên con, làm tại đây, hai phiên chạy song song, tải lại trang, nền sáng, nền tối). Chưa chạy thật với agy và bộ não API, chưa thử trên cửa sổ app và điện thoại; màn "Bộ não" lúc chữ đang chạy có thể lộ khối đánh dấu vài giây.

## [1.10.19] - 2026-12-30
- **Phiên con, giai đoạn 1: cột trái xếp thành cây và nút "Tách phiên con" (specs/015):**
  - Rê chuột vào một phiên, bấm nút "Tách phiên con" (cạnh nút đổi tên, xoá): Kuro mở phiên mới, gõ việc rồi gửi là phiên đó nằm ngay dưới phiên mẹ, dùng cùng bộ não và model với phiên mẹ.
  - Phiên con thụt dưới phiên mẹ, phiên cháu thụt thêm một cấp (tối đa 2 cấp). Phiên mẹ có mũi tên gập/mở, Kuro nhớ trạng thái gập sau khi tải lại.
  - Xoá phiên mẹ thì phiên con thành phiên thường, không mất dữ liệu. Lúc tìm kiếm danh sách hiện phẳng như cũ.
  - Phiên cũ không đổi: cơ sở dữ liệu chỉ thêm cột `parent`.
  - Chưa có (giai đoạn 2, 3): AI gợi ý phiên con bằng thẻ, tự mở khi người dùng nói "tách phiên riêng", giới hạn 3 phiên con chạy cùng lúc, dòng báo về phiên mẹ.
  - **Người dùng cần làm:** cập nhật Kuro rồi mở lại.
  - **Kiểm thử:** 284 bài test đạt; thử thật trên trình duyệt với Codex (tách, hỏi, tải lại, gập/mở, xoá phiên mẹ, nền sáng, nền tối, màn hình điện thoại). Chưa thử trên cửa sổ app, chưa thử tách từ phiên của dự án khác, chưa chạy thật với agy và bộ não API.

## [1.10.18] - 2026-12-30
- **Ẩn hàng ô công cụ dưới câu trả lời đang chạy:**
  - Trước: mỗi lần AI gọi công cụ, dưới câu trả lời hiện thêm một ô tên kỹ thuật (`Kuro mở PDF`, `mcp__kuro__phong_to_pdf`...), gây rối.
  - Giờ chỉ còn một dòng "Đang sử dụng công cụ: ..." để biết Kuro vẫn đang chạy. Bấm vào dòng đó để xem danh sách công cụ đã gọi, bấm lần nữa để ẩn.
  - Áp dụng cho cả trình duyệt lẫn cửa sổ app (trước đây bấm để xem chỉ có ở chế độ thu nhỏ của app).
  - **Người dùng cần làm:** cập nhật Kuro rồi mở lại.
  - **Kiểm thử:** thử trên trình duyệt: ẩn lúc đầu, bấm thì hiện, bấm lại thì ẩn; `tests.test_soat_ui`, `tests.test_core` 105 bài đạt. Chưa thử trong cửa sổ app và chế độ thu nhỏ.

## [1.10.17] - 2026-12-30
- **Sửa danh sách "đổi" cộng sự không đọc được ở nền tối:**
  - Nguyên nhân: bản 1.10.16 ép chữ trong danh sách thả xuống thành màu đen, trong khi ở nền tối trình duyệt vẽ danh sách nền tối, nên chữ chìm vào nền.
  - Chữ trong danh sách giờ theo màu chữ của giao diện: nền tối chữ sáng, nền sáng chữ tối. Ô chọn ở trang Sổ tay bị cùng lỗi, sửa luôn.
  - **Người dùng cần làm:** cập nhật Kuro rồi mở lại.
  - **Kiểm thử:** đo màu trình duyệt tính ra ở cả hai nền; `tests.test_soat_ui` 15 bài đạt. Chưa nhìn tận mắt danh sách khi mở ra.

## [1.10.16] - 2026-12-30
- **Đọc PDF bản vẽ chính xác hơn: công cụ phóng to trả thêm chữ và số máy đọc được (OCR):**
  - Nguyên nhân: bản vẽ CAD in ra PDF có số kích thước là nét vẽ và bảng khối lượng là ảnh, nên không trích được thành chữ. AI phải nhìn ảnh để đọc số, có lúc nhầm, anh em phải làm 1 - 2 lần mới đúng.
  - Công cụ `phong_to_pdf` giờ trả về ảnh kèm danh sách chữ và số máy đọc được, có vị trí từng số. `?` = máy không chắc, `↕` = số ghi dọc.
  - Dùng chung cho mọi bộ não: Claude và bộ não API qua công cụ trong Kuro, Codex và Antigravity qua `kuro_mcp.py`. Model chỉ đọc chữ được chỉ sang bản OCR thay vì ảnh.
  - Thư viện mới trong `requirements-ky-thuat.txt`: `rapidocr==3.10.1`, `onnxruntime==1.32.0` (khoảng 200 MB, tự cài khi cập nhật, chạy trên CPU, không tải gì lúc chạy). Tắt bằng `KURO_OCR=0`.
- **Kuro tự chọn và tự đổi cộng sự theo câu hỏi (specs/014):**
  - Hội thoại mới: Kuro chọn cộng sự theo từ khóa của câu hỏi, chạy trên máy, không tốn token. Giữa hội thoại: câu hỏi sang việc khác thì tự đổi, có dòng báo "Kuro đổi cộng sự".
  - Chọn tay ở nút "đổi" thì hội thoại được ghim, Kuro không tự đổi nữa; chọn "Kuro tự chọn" để bỏ ghim. Hội thoại cũ, Telegram, lịch hẹn giữ nguyên cộng sự.
  - Tắt bằng `KURO_TU_CHON_CONG_SU=0`, `KURO_TU_DOI_CONG_SU=0`.
- **Giao diện gọn hơn:** hội thoại gom theo dự án; nút tính năng ẩn vào menu "..." và hiện khi cần; khung chat rộng tối đa 1280 px (trước 860).
- **Kuro bớt chậm khi kho mạng công ty không tới được:** dò kho mạng chạy song song, không chặn lượt trả lời.
- **Người dùng cần làm:** cập nhật Kuro rồi mở lại. Lần cập nhật này tải thêm thư viện nên lâu hơn thường lệ.
- **Kiểm thử:** bộ test 281 bài đạt (1 bỏ qua). Thử thật trên bộ bản vẽ 59 trang A3: Claude và Codex đọc đúng 10/10 dòng bảng khối lượng trang 21; OCR đúng 8/8 số kích thước. Chưa thử thật với Antigravity (tài khoản trên máy thử bị khóa) và bộ não API; chưa thử khổ A1, bản quét mờ.

## [1.10.15] - 2026-12-29
- **Agent bóc bảng nguyên tử theo quy tắc v0.4: dữ liệu duyệt hồ sơ và nơi lưu bản vẽ gốc:**
  - Nguyên nhân: bộ trường chung chưa có người duyệt, ngày duyệt hồ sơ; nơi lưu bản vẽ gốc chỉ ghi chung chung nên mỗi máy một cách.
  - Bước 1 ghi dữ liệu duyệt của từng đợt bản vẽ (`CH-15a..h`): số quyết định, ngày, cơ quan, người ký, thẩm tra, thẩm định, trạng thái, đợt thay thế.
  - Khi nhập kho đã được duyệt: chép bản vẽ gốc vào `04_KHO_DU_AN` theo mã đợt, không ghi đè, kiểm SHA-256 rồi ghi `duong_dan_kho` (`CH-15i`); ghi sổ nhập kho `ver_nhap_kho` (`CH-16a..l`).
  - Hồ sơ chưa có thông tin nào thì để trống, không chặn việc bóc và nhập kho.
  - Sửa `agents/ky-su-boc-bang-nguyen-tu.md`, trang quy trình, skill `boc-bang-nguyen-tu-goc`; bản dự phòng ngoại tuyến đồng bộ với ổ chung, thêm nhóm 13 An toàn giao thông.
  - **Người dùng cần làm:** cập nhật Kuro rồi mở phiên bóc mới. Dòng xác nhận đầu phiên phải ghi `QUY TẮC: v0.4 | BỘ TRƯỜNG: v0.4`.
  - **Kiểm thử:** `tests.test_agent_workflow`, `tests.test_workspace_rules` 12 bài đạt; mở trang quy trình bằng Chrome hiển thị đúng. Chưa chạy thử một phiên bóc với AI thật.

## [1.10.14] - 2026-12-29
- **Gói Bản đồ Cầu Đường 0.3.0 đăng nhập qua Cổng làm việc chung:**
  - Nguyên nhân: Bản đồ sắp nằm sau Cổng của hệ thống quản trị công ty (một tài khoản, đăng nhập một lần); khi đó tài khoản Bản đồ cũ không đăng nhập được nữa.
  - `goi/bando-cau-duong/bando-cau-duong/scripts/ket_noi.py`: tự nhận biết địa chỉ đã khai là Cổng có Bản đồ hay Bản đồ chạy riêng. Là Cổng thì đăng nhập bằng tài khoản Cổng, gọi Bản đồ qua `/ban-do`; cookie phiên chỉ nằm trong bộ nhớ, không ghi ra đĩa. Bản đồ chạy riêng làm như cũ.
  - Lỗi đổi sang câu báo tiếng Việt: sai mật khẩu, tài khoản bị khóa, gõ sai quá nhiều lần (không tự thử lại), phải đổi mật khẩu ở Cổng, chưa được giao quyền Bản đồ, chờ ghép tài khoản, Cổng ngừng, Bản đồ đã chuyển sang Cổng (kèm địa chỉ Cổng).
  - Hộp Khai kết nối: nhãn "Địa chỉ Cổng hoặc Bản đồ", "Tài khoản Cổng (mã nhân viên)"; dòng trạng thái ghi "qua Cổng".
  - **Người dùng cần làm:** chưa cần làm gì. Khi quản trị báo Bản đồ đã chuyển sang Cổng: Plugins › Bản đồ Cầu Đường › Khai kết nối, nhập địa chỉ Cổng và tài khoản Cổng.
  - **Kiểm thử:** `tests/test_goi_bando.py` 25 bài đạt (7 bài mới). Chạy thật với Cổng và Bản đồ bản thử trên máy: khai kết nối, hỏi dự án, ghi sản lượng, khóa tài khoản ở Cổng rồi hỏi lại. Chưa hỏi qua khung chat Kuro với AI thật.

## [1.10.13] - 2026-12-28
- **Phân định nơi lưu tệp giữa quy tắc dự án và nhóm agent `Việc thường xuyên PKTTC`:**
  - Nguyên nhân: quy tắc dự án buộc lưu mọi kết quả vào thư mục đang mở, trong khi agent PKTTC quy định lưu ở kho NGHIA; lời dặn không nói bên nào thắng.
  - `server/workspace_rules.py`: agent có nơi lưu riêng trong thư mục ngoại lệ thì lưu theo agent; không truy cập được thì hỏi. Agent khác vẫn theo quy tắc dự án. Máy không khai thư mục ngoại lệ thì không có câu này.
- **`tinh_python` theo Kuro Standard:** dự án có `02_KURO_XU_LY` thì script lưu vào `02_KURO_XU_LY/tinh-toan/`, không tạo `tinh-toan/` ở gốc. Script cũ không bị di chuyển.
- **Diễn hoạ:** ghi rõ trong mô tả công cụ và `README.md` rằng ảnh vào `03_KET_QUA/dien-hoa/` khi dự án có thư mục đó (mã đã làm đúng từ trước).
- **Xưng hô thống nhất:** Kuro xưng "em", gọi người dùng là "anh" kèm tên đã khai; người dùng yêu cầu khác (vd "chị") thì theo yêu cầu (`CLAUDE.md`, `AGENTS.md`, `server/engine.py`).
- **Agent bóc bảng nguyên tử:** câu cấm xóa chỉ áp cho kho ngoài NGHIA; trong NGHIA chỉ xóa khi người dùng yêu cầu và đúng danh sách đã duyệt. Sửa cả trang quy trình.
- **Kiểm thử:** thêm 2 bài trong `tests/test_workspace_rules.py`. Chưa chạy thử agent PKTTC với AI thật.

## [1.10.11] - 2026-12-22
- **Có Claude Opus 5.6 và Sonnet 5.6** (`claude-opus-5-6`, `claude-sonnet-5-6`):
  - Nguyên nhân còn hiện 5.5: Kuro lấy danh sách model từ Claude Code đi kèm `claude-agent-sdk`; bản 0.2.180 (Claude Code 2.1.321) chỉ biết 5.5.
  - `requirements.txt`: `claude-agent-sdk>=0.2.201` (Claude Code 2.1.354). Lần cập nhật này tải thêm khoảng 161 MB, có thể mất vài phút.
  - `server/config.py`, `server/main.py`: danh sách dự phòng của Claude và danh sách hãng Anthropic API key đổi sang 5.6. Opus 5.5, Sonnet 5.5 vẫn chọn được ở hãng Claude.
  - Antigravity giữ 5.5 vì `agy models` chưa có 5.6.
  - **Kiểm thử:** gửi tin thật bằng `opus` và `sonnet` qua SDK 0.2.201, model trả lời là 5.6; test liên quan đến model đạt. Hãng Anthropic API key chưa gọi thử, ID lấy từ tài liệu Anthropic.

## [1.10.10] - 2026-12-21
- **Agent `XNKL thanh, quyết toán` tra hợp đồng qua kho HĐ công ty, không hỏi đường dẫn nữa:**
  - Nguyên nhân: cấu hình gói để `index_cong_ty: null` và agent bị buộc hỏi khi giá trị này `null`; thư mục `HOP DONG` của dự án XL01 chỉ có `1.pdf`..`5.pdf` nên không thấy HĐ 313/HĐTC.2026 (Habico) dù HĐ có trong `TỔNG HỢP.xlsx`.
  - Agent (`agents/xac-nhan-thanh-quyet-toan.md`, mục Tra cứu hợp đồng): nguồn chính là `TỔNG HỢP.xlsx` (sheet `HĐ Phương Thành`, `HĐ Đối Tác`), lọc số HĐ và mã công trình, mở bản scan theo cột Link hoặc `Năm <năm>\<thư mục gói>\{PHƯƠNG THÀNH | 1 DẤU}\`, mỗi cấp chỉ liệt kê 1 cấp; thư mục `HOP DONG` của dự án chỉ là nguồn phụ; chỉ hỏi khi đã tra hết và nêu rõ đã tra những đâu.
  - Gói dùng chung trên ổ NGHIA lên 8.1.4-kuro (cập nhật trực tiếp trên ổ, không qua git): `config/cau-hinh.json` 3.2.0-kuro thêm `index_cong_ty`, `index_hd_du_an`, `index_cong_trinh` và `thu_muc_hd_cong_ty` từng dự án; `references/cau-hinh-ghi-chu.md`, `CHANGELOG_KURO.md`, `MANIFEST.json` cập nhật; bản cũ sao lưu ở `_backup/`.
  - **Kiểm thử:** mô phỏng đúng các bước mới tìm ra bản scan HĐ 313/HĐTC.2026 và 372/HĐTC.2026 (XL01, năm 2026); chưa chạy thử agent trong Kuro.

## [1.10.09] - 2026-12-21
- **Hãng Anthropic API key (`anthropic`) chọn được nhiều model:** thêm danh sách cố định `ANTHROPIC_MODELS` (Opus 5.5, Sonnet 5.5, Fable 5.2, Haiku 5.5, ID `claude-*-5-5` / `claude-fable-5-2`) trong `server/main.py`; trước đây chỉ hiện model mặc định. ID chưa kiểm trên API thật.

## [1.10.08] - 2026-12-21
Gộp các sửa cục bộ 16-17/12/2026 bị bộ cập nhật cất vào `git stash` khi kéo 1.10.07 (xung đột duy nhất ở `VERSION`), áp lại trên 1.10.07.
- **Sửa bộ cập nhật (`server/updater.py`):** trả stash bị xung đột thì chỉ tệp xung đột lấy bản mới, tệp khác giữ sửa cục bộ (trước đây `reset --hard` bỏ cả bộ, ví dụ 41 tệp vì 1 tệp `VERSION`); không tách được thì vẫn về bản mới như cũ, stash luôn giữ làm bản sao lưu. Test `tests/test_updater_stash.py` (kho git tạm, đạt; bản cũ không đạt).
- **Ca kiểm toán HK1 (số liệu dự án thật)** không phát hành qua kho công khai: thêm vào `.gitignore`, tài liệu chỉ ghi tệp lưu trên máy người kiểm.
- **Kiểm toán hố móng CVT: chương trình v2.2, khung phương pháp v1.6** (anh Kiều Linh Nghĩa duyệt 16/12/2026):
  - Dạng hố 2 hàng cừ song song (`strip`, hầm dài nhiều đốt): vách A/B, gối chèn khi tháo chống, văng dọc, cột chống tạm; B₁ = min(B/√2; T) cho (I4); đất phía trong hố đã xử lý (`in_phi`, `in_c`, `in_gamma`, `in_gamma_dn`) chỉ vào áp lực bị động; `gdh.depth_mode`.
  - Sửa `chay_kiem_toan.py`, `kiem/kiem_doc_lap_dam_cu.py`, `kiem_doc_lap_goi_dan_hoi.py`, `kiem_excel_com.py`, README, agent và skill; thêm khung v1.6, 2 tệp mẫu; bỏ bản v2.1 khỏi `chuong_trinh/` (còn trong lịch sử git).
  - **Kiểm thử 21/12:** `--hoi-quy` KHỚP 5 mốc T11; ca HK1 trùng 2.532 số với kết quả 16/12, chỉ khác 3 dòng mối hàn văng dọc N = 0 do bản sửa mặt bằng `strip`.
- **`server/office_an.py`:** chạy Excel/Word COM và xuất PDF ngầm trên desktop ẩn (không bật hộp thoại "Publishing..."); `CLAUDE.md` mục 6, `server/calc.py` truyền `KURO_ROOT`; dùng trong `dn-thanhtoan-chiphi`, `duyet-vat-tu-thi-cong`, `soan-thao-cong-van`, `word-ho-so-tu-dong`, `XacNhanThanhQuyetToan`.
- **`phan-lop-dat-dap` 1.1.0:** plugin AutoCAD `PKTTC.NenDuong` (`plugin/`), đọc tệp đối tượng plugin (`pldd/nguon_txt.py`); `tu_kiem.py` đạt.
- **Sửa lỗi plugin đã cài (vd AutoCAD COM) tự mất, phải cài lại:**
  - Nguyên nhân: Kuro nạp `.env` (`KURO_STATE_DIR=state`, `KURO_BRAINS_DIR=brains`) vào môi trường, nên lệnh test do AI trong Kuro chạy kế thừa đường dẫn thật. 9 tệp test dùng `os.environ.setdefault(...)` nên không đổi sang thư mục tạm, chạy thẳng trên `state/goi-cai.json` thật; `tests/test_goi_autocad_com.py` gọi `goi.go("autocad-com")` ở `setUp`/`tearDown` nên gỡ plugin của người dùng (`tests/test_goi.py` cũng gỡ `solidcraft`, `pdfcraft`, `bimcraft`...).
  - Sửa: các tệp `tests/test_agent_workflow.py`, `test_goi.py`, `test_goi_autocad_com.py`, `test_model_free.py`, `test_soat_*.py` ghi đè `KURO_STATE_DIR`/`KURO_BRAINS_DIR` sang thư mục tạm; `test_goi_bando.py` thêm `KURO_BRAINS_DIR`.
  - Quy trình cập nhật (`server/updater.py`, `cap-nhat.bat`) không đụng `state/` (đã `.gitignore`); khởi động lại (`config.sync_bundled`) giữ nguyên plugin còn có trong `goi/`.
  - **Kiểm thử:** chạy `tests.test_goi_autocad_com` + `tests.test_goi` (18 test đạt) với môi trường trỏ vào bản sao `state` có 4 plugin: `goi-cai.json` không đổi (bản test cũ chạy cùng điều kiện xóa `autocad-com`); `ensure_dirs()` sau đó vẫn giữ đủ 4 plugin.

## [1.10.07] - 2026-12-21
- Rút gọn danh mục skill trong prompt (khoảng 1.7k token mỗi lượt): danh mục chỉ còn tên và mô tả 100 ký tự, đường dẫn thư mục skill nêu một lần; áp dụng cho đường Claude và lượt đầu của Codex/agy (`server/engine.py`).

## [1.10.06] - 2026-12-17
- **Skill mới `phan-lop-dat-dap` 1.0.0: phân lớp đắp nền đường trên trắc ngang thiết kế DWG/DXF** (anh Kiều Linh Nghĩa duyệt 17/12/2026):
  - Lõi Python `scripts/pldd/` gộp 2 nhánh đã dùng cho hồ sơ thật: `vung_ve_san` (vùng vật liệu vẽ sẵn, ví dụ đường công vụ cát + sét bao: lề theo dốc lề, nền theo đáy khuôn, đánh số riêng từng vật liệu) và `ket_cau_nen` (ô kết cấu nền ghép từ đường nét, nhận vật liệu theo bề dày; kiểu `song_song`, `le_nen`; tách Trái/Phải).
  - Mọi tên layer, tỉ lệ, MSS, cửa sổ gom, chiều dày, độ dốc, thông tin pháp lý, khung tên nằm trong JSON: 2 hồ sơ nhận dạng (`dcv_ma_hieu`, `tdtn_tk_dbo`), 2 mẫu cấu hình dự án để trống thông tin dự án.
  - Lệnh `scripts/pldd_cli.py moi-truong | khao-sat | chay [--mau <cọc>]`: xuất Excel khối lượng, hồ sơ PDF A3 (kiểu `ket_cau_nen`), DWG bản sao có lớp trên nhóm `RD-FILL-*` (Arial TTF), đọc ngược DWG kiểm số đối tượng; bản vẽ gốc chỉ đọc.
  - `requirements-ky-thuat.txt`: thêm `reportlab==4.4.9` (xuất PDF).
  - **Kiểm thử:** `scripts/tu_kiem.py` đạt; chạy lại 2 bộ hồ sơ đã duyệt (17 + 138 trắc ngang) trùng 9.883/9.883 và 14.365/14.365 ô số Excel, DWG đọc ngược khớp 100%; chạy từ bản chép sạch của skill đạt. Giới hạn: mới thử trên AutoCAD 2020; bản vẽ khác 2 kiểu trên cần thêm hồ sơ nhận dạng hoặc mã đọc mới.

## [1.10.05] - 2026-12-17
- **Plugin mới `bimcraft` (BIMCraft, mô hình BIM/IFC, Rust, MIT OR Apache-2.0, nguồn `IPedrax/BIMCraft`), cài giống SolidCraft/CADCraft:**
  - `goi/bimcraft/goi.json`, skill `bimcraft-ifc`, `scripts/bimcraft_setup.py` (status/install/uninstall) và `scripts/mcp_chay.py` (MCP headless `bimcraft-cli mcp`). Ghim bản portable `v1.0.0-pre.1` (~78 MB), cài `%LOCALAPPDATA%\Programs\BIMCraft`. MCP chỉ nạp khi câu hỏi nhắc `bimcraft`, `bim`, `ifc`, `.ifc`, `.rvt`, `.bimc`, `revit`...
  - `goi/_chung/cai_phan_mem.py`: thêm khóa `sums` trong CFG (tên tệp tổng kiểm của release, mặc định `SHA256SUMS.txt`) vì BIMCraft dùng `SHA256SUMS`. Các gói cũ không đổi.
  - `dashboard/app.js`: pet hiện hình "kết nối" khi gọi tool bimcraft. `server/engine.py`: IFC/BIM ưu tiên BIMCraft nếu đã bật.
  - **Kiểm thử:** `tests/test_goi.py` 14 test đạt (thêm test bật BIMCraft và tự nạp MCP theo tệp .ifc); cài thật trên máy (tải, kiểm SHA-256, giải nén đạt), MCP trả 18 tool; tab Plugins hiện thẻ BIMCraft. Chưa thử dựng/đổi mô hình IFC thật qua MCP.

## [1.10.04] - 2026-12-17
- **Plugin `pkttc-cad` 1.0.10: mở khóa cài cho mọi máy trong phòng** (anh Kiều Linh Nghĩa quyết định 17/12/2026; chi tiết ở `goi/pkttc-cad/CHANGELOG.md`):
  - `goi/pkttc-cad/goi.json`: bỏ `khoa_cai`, tab Plugins cho cài trên máy khác. Máy còn gói `autocad` hoặc `texthub` cũ tự chuyển sang gói này ở lần khởi động sau.
  - Gộp các bản 1.0.8 đến 1.0.10 vào gói (trước đây gói trên kho còn 1.0.7): sửa 6 lỗi tìm được khi kiểm thử từng lệnh trên AutoCAD 2020 qua COM (`PKCAD_INIT` đơn vị m, `U` sau lệnh Dim, `XX`, `SL`, `CQ`, `VV`/`VD`), bỏ công cụ `DTA` hết hạn, bỏ bí danh `FIXFONT`/`AJSFIXFONT`, `FILEDIA` mặc định 1, `LGDC`/`LOPC` có tệp và chạy được trên máy khác máy gốc.
  - `scripts/pkttc_setup.py`: `install` từ chối hạ cấp khi máy đang có bản mới hơn gói (`--force` nếu chủ ý).
  - **Kiểm thử:** `tests/test_goi.py` 13 test (1 test khóa cài tự bỏ qua vì gói đã mở khóa); trên AutoCAD 2020: 280 lệnh gõ thử, 156 ca chức năng, 12 ca cho điểm mới. Giới hạn: mới thử một máy, AutoCAD 2020, nhánh .NET 4.8.

## [1.10.03] - 2026-12-16
- **Gói plugin mới `autocad-com`: điều khiển trực tiếp AutoCAD đang mở trên Windows qua Python COM (`acadcom`, MIT):**
  - `goi/autocad-com/goi.json`: khai báo plugin tích hợp sẵn (`skill: "autocad-com"`, `pip`: `pywin32>=306`, `openpyxl>=3.1`, `shapely>=2.0`, `import`: `win32com`, `openpyxl`, `shapely`), không cài thêm add-in vào AutoCAD và không cần máy chủ MCP, dùng song song với `pkttc-cad` và `texthub-cad`.
  - `goi/autocad-com/autocad-com/`: kèm thư viện `acadcom/` (`core.py`, `read.py`, `bom.py`, nguồn MIT `andyluu98/autocad-com-claude`), `LICENSE`, `SKILL.md` chuẩn hóa cho Kuro OS, `scripts/kiem_tra_com.py` (kiểm tra kết nối COM chỉ đọc), 4 tài liệu tham khảo trong `references/`, 4 ví dụ trong `examples/` và `benchmark/do-toc-do.py` (đã thêm bảo vệ UTF-8 stdout và xuất kết quả ví dụ 01/04 vào thư mục làm việc hiện hành thay vì thư mục skill).
  - `goi/README.md`: bổ sung mô tả gói `autocad-com`.
  - **Kiểm thử:** thêm `tests/test_goi_autocad_com.py` (4/4 test đạt), chạy lại `tests/test_goi.py` (12/12 test đạt), kiểm `server/goi.py list` và `scripts/kiem_tra_com.py`.

## [1.10.02] - 2026-12-15
- **Agent `ky-su-kiem-toan-ho-mong-cvt` v1.2: chương trình kiểm toán vòng vây cọc ván thép v2.1 theo khung phương pháp v1.5** (anh Kiều Linh Nghĩa duyệt 15/12/2026):
  - `tools/KiemToanHoMongCVT/chuong_trinh/20261215_KiemToanVongVay_CVT_v2.1.html` (thay bản v2.0): Sơ đồ 2 của Điều 7.3.2.6 TCVN 11815:2017 dùng dung trọng tự nhiên cho lớp không thấm (nhãn γ ở Hình 7.11b, thay quyết định D1 cũ dùng γ_đn); áp lực bị động đất dính giảm lực dính trong 1 m lớp mặt dưới đáy đào (Phụ lục D mục 13); tầng chống, tầng neo, gối chèn bệ là gối tì một chiều (gối có phản lực kéo bị loại rồi giải lại dầm cừ, kể cả phương án gối đàn hồi). Bảng thuyết minh, hai tệp Excel, hình 3D và tệp MCT dầm cừ đổi theo.
  - `tools/KiemToanHoMongCVT/khung_phuong_phap/20261215_..._v1.5_BoSung.md`: văn bản khung v1.5; ghi chú thay thế trong v1.2 (mục D1) và v1.3 (CT-B11, ví dụ D7). Phần B ghi hai điểm đã được đồng ý nhưng chưa cài, chờ xác nhận lại (chỉ kiểm Sơ đồ 1 khi nước cân bằng; không cộng hiệu nước âm vào vế giữ), kèm số so sánh.
  - `tools/KiemToanHoMongCVT/chay_kiem_toan.py` (v1.1 rồi v1.2): dừng mã 2 khi tệp vào khác số liệu chương trình thực dùng, `--chap-nhan-khac`, `--so-voi`, `--chi-tiet`, bảng 4 loại dòng, cảnh báo hợp lý (`goi_da_loai`, `phan_luc_doi_dau`, `tai_dao_chieu`), ghi `mct/dump_dam_cu.json` và `mct/dump_khung.json`, 5 mốc hồi quy mới.
  - `tools/KiemToanHoMongCVT/kiem/`: thêm `kiem_doc_lap_dam_cu.py` (phương pháp lực, gối tì một chiều), `kiem_doc_lap_khung_han.py` (kèm `bang_D3_tcvn5575_2024.json` đọc từ PDF TCVN 5575:2024), `kiem_doc_lap_goi_dan_hoi.py`, `quet_thong_so.py`; `kiem_mct.py`, `kiem_mct_cu.py` tự tìm tệp dump cạnh tệp MCT; bỏ `_dump.json`, `_dumpB.json` cũ.
  - `agents/ky-su-kiem-toan-ho-mong-cvt.md`, `skills/kiem-toan-ho-mong-cvt/` (thêm `references/thong-so.md`, viết lại `references/phuong-phap.md`): nguyên tắc kiểm toán (tính đúng, đạt hay không đạt đều báo thật), vòng điều chỉnh thông số, khuôn báo cáo, cách đọc cảnh báo mới. Bản sao đồng bộ ở `tools/KiemToanHoMongCVT/agent/`.
  - `tools/KiemToanHoMongCVT/mau/`: bộ mẫu T11 của v2.1 (JSON mặc định, Excel thuyết minh, 10 tệp MCT kèm dump).
  - **Kết quả bộ mẫu T11:** 55 mục kiểm, không đạt từ 11 xuống 6; không còn tải đảo chiều. Kết quả chạy bằng v2.0 không so thẳng được với v2.1, hồ sơ đang lập dở phải chạy lại.
  - **Kiểm thử:** `chay_kiem_toan.py --hoi-quy` khớp 5 mốc mới; tính lại độc lập dầm cừ 14 trên 14 trường hợp (lệch M dưới 0,06%), kiểm lật giai đoạn 1, 718 cấu kiện khung, 252 mối hàn, 12 trường hợp gối đàn hồi; giải lại 10 tệp MCT từ nội dung tệp; Excel thật tính lại 294 công thức thuyết minh, 0 lỗi. Chưa chạy bộ `tests/` chung (thay đổi không chạm mã máy chủ).

## [1.10.01] - 2026-12-11
- **Skill mới `/dn-thanhtoan-chiphi`: lập hồ sơ đề nghị thanh toán chi phí theo biểu mẫu chung Phương Thành** (công tác phí, dịch vụ/phần mềm trả trực tuyến, chi hộ):
  - `skills/dn-thanhtoan-chiphi/SKILL.md`: quy trình 8 bước, 2 điểm dừng xin xác nhận (chốt số tiền; chứng từ sai/thiếu). Số tiền là số VNĐ thực tế bị trừ trên tài khoản/thẻ (đã gồm thuế và phí chuyển đổi ngoại tệ), không quy đổi tỷ giá; thẻ tín dụng = hạn mức trước giao dịch - hạn mức khả dụng còn lại. Soát hóa đơn đúng tên, MST, địa chỉ Công ty.
  - `skills/dn-thanhtoan-chiphi/scripts/lap_ho_so.py`: sinh Giấy đề nghị (.docx), Bảng kê chứng từ (.xlsx, dựng bằng chính Excel qua COM, không ghi bằng openpyxl vì làm hỏng tệp mẫu), Báo cáo kết quả công tác (.docx, khi là công tác phí) từ 1 tệp `cau_hinh.json`; xuất PDF bằng Word/Excel, đặt ảnh chứng từ lên trang A4, gộp bộ hồ sơ `00 BO HO SO THANH TOAN - <ten>.pdf` (pypdfium2). Tự chặn khi tổng người nhận/dòng đề nghị lệch tổng bảng kê, tổng Excel tính lại lệch cấu hình, thiếu tệp chứng từ; đọc số bằng chữ có tự kiểm.
  - `skills/dn-thanhtoan-chiphi/mau/`: 3 mẫu trống (đã xóa dữ liệu hồ sơ cũ, số "10" lạc ở tiêu đề mẫu báo cáo, tên người trong thuộc tính tệp) và `cau_hinh_mau.json`.
  - Bản gốc dùng chung toàn phòng: `X:\KY THUAT THI CONG\NGHIA\02_THU_VIEN_TRI_THUC_VA_DU_LIEU_AI\04_Bieu_mau_nghiep_vu_chuan_toan_Cong_ty\SKILL_DN_THANHTOAN_CHIPHI\` (v1.0.1, có MANIFEST và README cài đặt).
  - **Kiểm thử:** chạy 2 ca (hồ sơ Claude Max T12.2026 2 người nhận, công tác phí 2 đợt có báo cáo công tác), soát bằng mắt các trang PDF tự lập.

## [1.10.0] - 2026-12-11
- **Mở được tệp từ bảng thông báo và sửa lỗi đường dẫn UNC bị markdown cắt đôi:**
  - `dashboard/app.js`: giữ nguyên văn đường dẫn Windows/UNC bằng thẻ tạm `@@KP<n>@@` trước khi qua `marked` rồi trả lại sau khi dựng HTML (`_PATH_GUARD_RE`, `_escHtmlText`). Trước đây markdown coi `\\` là dấu `\` được thoát nên `\\may-chu\thu-muc\tep.xlsx` ra HTML chỉ còn một gạch, hết là đường dẫn UNC và chỉ nửa sau bị nhận thành nút mở tệp cụt. Đường dẫn trong \` \` vẫn giữ nguyên như cũ.
  - `dashboard/app.js`: `_INLINE_WIN_FILE_RE` cho phép dấu cách trong thân đường dẫn (`\\may-chu\Public\KY THUAT THI CONG\...`), dừng lười ngay tại đuôi tệp đã biết nên không nuốt chữ phía sau, giới hạn 240 ký tự.
  - `dashboard/app.js`: bấm đường dẫn trong nội dung **Trung tâm & Lịch sử thông báo** mở thẳng tệp bằng Windows (`tb-detail-content`). Mở thẳng thay vì bảng tùy chọn như khung chat vì popover `position:fixed` bị `<dialog>` modal che.
  - `dashboard/index.html`: khung chi tiết thông báo cuộn cả hai chiều nên thanh trượt ngang luôn nằm ở đáy khung nhìn; bảng `width:max-content`, ô `white-space:nowrap` để tên file không bị bẻ xuống nhiều dòng.
  - **Giao diện:** `dashboard/app.js?v=107`, `dashboard/sw.js` (`kuro-os-v56`).

## [1.9.18] - 2026-12-11
- **Soát toàn bộ mã nguồn, sửa 101 lỗi tiềm ẩn và giảm đốt token** (commit `420dff2`):
  - **Giảm token:** hội thoại nghỉ quá 60 phút mà ngữ cảnh trên `KURO_NGHI_LAM_MOI_TOKEN` (mặc định 40000, `0` = tắt) thì Kuro mở hội thoại mới, chỉ mang 8 tin gần nhất; PDF và ký ức đã gửi trong hội thoại đang nối không gửi lại mỗi câu; Model Free và Ollama (không có bộ nhớ đệm) không còn công cụ Agent; nút "Tự học ngay" không chạy trùng vòng tự học nền; thống kê token tính đúng giá ghi đệm 1 giờ (x2) và tách nguồn "Thử nghiệm".
  - **Sửa lỗi:** `tinh_python` chạy có hạn giờ, dự án trên ổ mạng thì ghi tạm vào `state`; kết quả kiểm tra ổ mạng được nhớ tạm 60 giây; `KURO_CLI_IM_LANG_S` (mặc định 1800) dừng CLI Codex/agy bị treo; các lỗi biên, mã hóa, đua tranh và xử lý lỗi còn thiếu ở `engine`, `main`, `model_free`, `scheduler`, `giao_viec`, `updater`, `workspace_rules` và giao diện.
  - **Giao diện:** `dashboard/app.js?v=104`, `so-tay.js?v=9`, `bo-nao.js?v=8`.
  - **Kiểm thử:** thêm 5 tệp `tests/test_soat_*.py`; 218 test đều qua (trước: 145 test, 2 hỏng).

## [1.9.17] - 2026-12-09
- **Kênh thông báo tự động `00_THONG_BAO` tách riêng & Trung tâm Lịch sử thông báo của Kuro Pet:**
  - `server/giao_viec.py`: bổ sung `thu_muc_thong_bao()`, `quet_thong_bao()` quét kênh `99_TEMP\00_THONG_BAO\<Ten_Chuan>\*.md` (tự tạo thư mục trong `dang_ky()`, chống spam theo `mtime_ns`, hỗ trợ `nhac_khi_mo: true` báo 1 lần khi mở Kuro trong ngày); lưu lịch sử cục bộ `state/lich-su-thong-bao.jsonl` (tối đa 200 mục) với `ghi_lich_su_thong_bao()`, `danh_sach_thong_bao()`, `chi_tiet_thong_bao()` và `danh_dau_da_doc()`.
  - `server/main.py`: mở rộng `giao_viec_loop()` (quét lần đầu sau 10 s, sau đó 30 s) và `_bao_lich_xong()` để ghi lịch sử cho `giao_viec`, `thong_bao`, `nhac` và phát sự kiện WebSocket `type: "thong_bao"`; thêm 3 API `GET /api/thong-bao`, `GET /api/thong-bao/{uid}` và `POST /api/thong-bao/da-doc`.
  - `dashboard/index.html`, `dashboard/app.js?v=102`, `dashboard/sw.js` (`kuro-os-v51`), `app_desktop.py`: thêm nút chuông **Thông báo** kèm badge chưa đọc trên header, hộp thoại 2 cột **Trung tâm & Lịch sử thông báo** (lọc Tất cả / Chưa đọc / Báo cáo / Giao việc / Nhắc việc, đọc chi tiết Markdown, mở tệp nguồn, hỏi Kuro xử lý, đánh dấu đã đọc hết), xử lý bong bóng `window.__petThongBao()` và mục **Lịch sử thông báo** trong menu chuột phải của Kuro Pet.
  - `tests/test_thong_bao.py`: kiểm thử quét tách kênh `00_THONG_BAO`, nhắc khi mở, đồng bộ lịch sử, đọc chi tiết Markdown và đánh dấu đã đọc (`2/2` test đạt).

## [1.9.16] - 2026-12-09
- **Sửa lỗi `API Error: 400 Bad Request` khi `Model Free` xử lý tệp PDF, ảnh trong `tool_result` và vượt trần `max_tokens`:**
  - `server/model_free.py`: xử lý an toàn khối `document` (PDF base64/text/binary) trong `tool_result` và `user` (bóc chữ bằng `pypdfium2` + giải mã TCVN3 qua `doc_pdf._chu_trang()`, PDF scan không có chữ trả hướng dẫn mở ảnh PNG `.attachments/pdf_*`, cắt gọn block lạ và giới hạn `tool_result` `MAX_TOOL_RESULT_CHARS = 120_000`); hỗ trợ ảnh trong `tool_result` có tỉa ảnh cũ (`MAX_IMAGES_PER_TURN = 4`, `4 MB`), cache `vision` và `max_completion_tokens` từ danh mục Kilo, ưu tiên model có thị giác khi request có ảnh (`thu_tu_model(..., can_anh=True)`), chặn `max_tokens` theo trần model, bung `error.metadata.raw`/`detail` và ghi log chẩn đoán 4xx.
  - `tests/test_model_free.py`: bổ sung `PdfDocumentImageAndClampTests` (`15/15` test đạt).

## [1.9.15] - 2026-12-09
- **Chặn mở trùng proxy Headroom ở cổng `8787` và tắt sạch khi thoát Kuro:**
  - `server/tiet_kiem.py`: thêm `_cong_dang_mo()` kiểm tra cổng `8787` trước khi mở `headroom.exe` trong `headroom_mo()` để tránh mở trùng và không ghi đè `_headroom["cho_phep"]` khi đã có tiến trình khác giữ cổng; thêm `headroom_tat()`.
  - `server/main.py`: gọi `engine.tiet_kiem.headroom_tat()` khi thoát server (`lifespan`) để không để lại tiến trình `headroom.exe` giữ cấu hình cũ qua lần cập nhật.
  - `tests/test_core.py`: thêm `test_headroom_khong_mo_trung_va_tat_sach` trong lớp `Headroom`.

## [1.9.14] - 2026-12-09
- **Đồng nhất tên thư mục chuẩn dùng `_` cho cả `99_TEMP\` và `99_TEMP\00_CHUYEN_VIEC\` + danh bạ `DANH_BA.md`:**
  - `server/giao_viec.py`, `server/main.py`, `server/engine.py`, `dashboard/app.js?v=100`, `dashboard/index.html`: `ten_thu_muc()` đổi sang không dấu nối bằng dấu gạch dưới `_` (vd `Nghia_Kieu`, `Hoang_Quoc_Viet`); `dang_ky()` và `kiem_tra()` tự tạo đồng thời `00_CHUYEN_VIEC\<Ten_Chuan>\`, `99_TEMP\<Ten_Chuan>\` và đồng bộ bảng `00_CHUYEN_VIEC\DANH_BA.md` (giữ nguyên biệt danh và vai trò đã điền tay).
  - `_khop_nguoi_nhan()` và `phan_tich_chuyen()` đọc thêm tên Kuro, `Tên gọi khác` và `Mã máy` từ `DANH_BA.md`, đồng thời hiển thị kèm `Vai trò / Ghi chú` khi báo trùng tên hoặc liệt kê đồng nghiệp ở `/chuyen` và `GET /api/giao-viec/nguoi-nhan`. `system_append()` nhắc rõ thư mục làm việc chuẩn theo tên Kuro trong `99_TEMP`.
- **Cập nhật 4 agent chuẩn PKTTC, skill & đặc tả:** đồng bộ quy tắc lưu nháp `99_TEMP\<Ten_Kuro>\` (chưa khai tên mới dùng `<COMPUTERNAME>`) trong `agents/ky-su-boc-bang-nguyen-tu.md`, `agents/ky-su-ke-hoach.md`, `agents/soan-thao-cong-van.md`, `agents/xac-nhan-thanh-quyet-toan.md`, `agents/quy-trinh/*.archify.md`, `skills/soan-thao-cong-van/SKILL.md` và `specs/010-chuyen-viec/spec.md`.
- **Kiểm thử:** cập nhật `tests/test_core.py` lớp `GiaoViec` kiểm tra tạo song song 2 thư mục, giữ ghi chú/biệt danh khi đồng bộ `DANH_BA.md`, khớp biệt danh/mã máy và không lẫn `DANH_BA.md` vào phiếu (`91/91` test đạt cùng `tests/test_agent_workflow.py`).

## [1.9.13] - 2026-12-08
- **Plugin tích hợp sẵn `Model Free` (`goi/model-free/goi.json`):**
  - Cài/gỡ bằng một nút trong **Cài đặt -> Plugins**; khi cài sẽ tự hiện tab **`Model Free`** ngay cạnh nút **`Codex`** trong bảng chọn model và tự ẩn khi gỡ (`server/config.py`, `server/goi.py`, `goi/README.md`).
  - `server/model_free.py`, `server/main.py`, `server/tiet_kiem.py`: mặc định lấy danh sách model miễn phí công khai từ Kilo AI (`https://ai-gateway.kilo.ai/api/v1/models`, cache 5 phút, không cần tài khoản/API key) qua cầu chuyển đổi nội bộ Anthropic `/v1/messages` <-> OpenAI `/chat/completions` (hỗ trợ stream, `thinking`, `tool_use`/`tool_result`, hình ảnh base64 và `count_tokens`). Hỗ trợ tuỳ chọn nối cổng local khác (như OFM standalone `http://127.0.0.1:18900`) trong **Cài đặt -> Model Free** (tự nhận Anthropic hoặc fallback OpenAI).
  - `dashboard/app.js?v=99`, `dashboard/index.html`: bổ sung style `.prov-free`, nút `↻ Làm mới`, cảnh báo không gửi dữ liệu mật qua gói free công khai, ẩn/hiện provider theo trạng thái cài plugin và cập nhật tab ngay sau khi cài/gỡ.
  - `tests/test_model_free.py`: kiểm thử vòng đời plugin, xác thực cầu nối, chuyển đổi giao thức và cổng tuỳ chỉnh (`22/22` test đạt cùng `test_multi_provider.py`, `test_goi.py`).

## [1.9.12] - 2026-12-08
- **Tự động nạp MCP `kuro` (gồm công cụ `giao_viec`) cho Google Antigravity CLI (`agy`):**
  - `server/cli_engines.py`: thêm `dam_bao_mcp_agy()` kiểm tra `~/.gemini/config/mcp_config.json`, tự chạy `agy mcp add --env KURO_MCP_RELOAD_ENV=1 kuro ...` và `agy mcp enable kuro` để nạp `server/kuro_mcp.py` bằng Python trong venv Kuro; gọi lúc khởi động Kuro (`server/main.py`) và trước mỗi lượt `agy`.
  - `server/engine.py`, `server/main.py`: bổ sung `QUY_TAC_AGY_MCP` vào `cli_prompt(..., agy_mcp=...)` hướng dẫn `agy` gọi `giao_viec` qua MCP `kuro`, và hiển thị các MCP trong `mcp_config.json` trên tab Ngữ cảnh.
  - `server/giao_viec.py`: `ten_toi()` đọc tươi `KURO_TEN` từ `.env` khi chạy dưới `KURO_MCP_RELOAD_ENV=1`, tránh giữ tên cũ khi đổi cài đặt.
- **Xử lý nội dung chuyển việc & đảm bảo chuyển đúng người:**
  - `server/giao_viec.py`, `server/kuro_mcp.py`, `server/main.py`: thêm `_khop_nguoi_nhan()`, `phan_tich_chuyen()` (tách đúng tên người nhận nhiều chữ và phần nội dung chuyển), `hanh_dong="danh_sach"`, chặn tự chuyển cho chính mình, hỗ trợ `tep` dạng chuỗi đơn, và thêm 2 API `GET /api/giao-viec/nguoi-nhan`, `POST /api/giao-viec/phan-tich`.
  - `dashboard/app.js?v=96`, `dashboard/index.html`: lệnh `/chuyen` gọi `/api/giao-viec/phan-tich` trước để khóa cứng đúng `nguoi_nhan` và truyền đủ nội dung chuyển; báo lỗi và giữ nguyên ô nhập nếu sai/trùng người nhận hoặc tự gửi cho mình.
  - `server/dinh_tuyen.py`: mở rộng `TU_KHOA["giao_viec"]` cho các câu tự nhiên (`chuyen viec`, `gui viec`, `/chuyen`, `chuyen ... cho`).
- **Chuẩn hóa liên kết tệp Markdown/Codex:** `dashboard/app.js`, `server/main.py` xử lý đường dẫn có khoảng trắng, hậu tố `:dòng`, đường dẫn UNC `//server/share/...` và `/D:/...`.
- **Kiểm thử:** `tests/test_core.py` bổ sung test định tuyến tự nhiên, `phan_tich_chuyen`, chặn tự gửi và `dam_bao_mcp_agy()` (`83/83` test đạt).

## [1.9.11] - 2026-12-07
- **Chuyển việc (specs/010) dùng thư mục chung cố định `X:\KY THUAT THI CONG\NGHIA\99_TEMP\00_CHUYEN_VIEC`, mỗi người một thư mục:**
  - `server/giao_viec.py`: lưu "Tên của bạn" thì tạo thư mục con đúng tên, bỏ dấu (vd `Nghia Kieu`); phiếu nằm trong thư mục người nhận, tệp chép kèm ở `<người nhận>\<mã phiếu>\`. Người nhận phải đã có thư mục: "anh Nghĩa" khớp `Nghia Kieu`; không khớp ai hoặc khớp nhiều người thì từ chối và liệt kê tên đang có (hết lỗi gõ sai tên mà phiếu không tới ai).
  - Ổ X chỉ kiểm lúc mở Kuro và khi bấm nút **Kiểm tra kết nối** mới cạnh ô tên (`POST /api/giao-viec/ket-noi`); chưa nối (đi công tác) thì vòng 30 s không quét phiếu, không gõ ổ mạng; đang quét mà mất ổ X thì tự ngừng.
  - `dashboard/index.html`, `dashboard/app.js?v=95`: bỏ ô "Thư mục chung (ổ X)" (`KURO_GIAO_VIEC_DIR` chỉ còn để test); dòng trạng thái ✅/⚠️ kèm giờ kiểm; ghi chú dưới ô tên đổi theo kết nối (nối được: hướng dẫn `/chuyen <người nhận> <nội dung>`; chưa nối: "Chưa kết nối được với ổ chung X:\"); máy chủ chưa khởi động lại sau cập nhật thì báo rõ thay vì `undefined`.
- **Kuro nhận biết người đang dùng và gọi theo tên:** `server/engine.py` đưa `KURO_TEN` vào system prompt (Claude + Codex/agy); `CLAUDE.md` đổi quy tắc xưng hô: gọi theo tên đã khai, chưa khai thì gọi "bạn", người dùng yêu cầu khác thì theo yêu cầu.
- **Kiểm thử:** `tests/test_core.py` lớp `GiaoViec` thêm kiểm thư mục theo người, khớp tên người nhận, trùng tên, nút kiểm tra kết nối (2/2 test đạt).

## [1.9.10] - 2026-12-03
- **Cơ chế đánh dấu "Chuẩn Phòng KT-TC" (`chuan_pkttc: true`) tự động đồng bộ bản chuẩn mới nhất từ GitHub:**
  - `agents/ky-su-boc-bang-nguyen-tu.md`, `agents/ky-su-ke-hoach.md`, `agents/soan-thao-cong-van.md`, `agents/xac-nhan-thanh-quyet-toan.md`: gắn cờ `chuan_pkttc: true` và đồng bộ khớp với `brains/Brain Default/agents/`.
  - `server/config.py`: thêm `la_agent_chuan_pkttc()` và cập nhật `sync_bundled()` để mọi agent gắn cờ chuẩn Phòng KT-TC (cùng tài liệu quy trình `agents/quy-trinh/*`) luôn tự động ghi đè bằng bản chuẩn mới nhất khi khởi động sau `cap-nhat.bat`, đồng thời sao lưu bản sửa cục bộ cũ (nếu có) vào `agents/_backup_chuan_pkttc/`.
  - `server/engine.py`, `server/main.py`: bổ sung `chuan_pkttc` trong `list_agents_info()` / `GET /api/agents/{slug}` và bảo toàn `chuan_pkttc`, `skills` khi lưu qua `PUT /api/agents/{slug}` hoặc `POST /api/agents/upload`.
  - `dashboard/index.html`, `dashboard/app.js?v=87`: hiển thị badge `Chuẩn Phòng KT-TC · Tự đồng bộ` trên thẻ agent và thông báo trong dialog chỉnh sửa.
- **Đồng bộ đường dẫn kho chuẩn mới (`05_DU_LIEU_SO_NGUYEN_TU`, `02_THU_VIEN_TRI_THUC_VA_DU_LIEU_AI`):**
  - Cập nhật `CLAUDE.md`, `skills/boc-bang-nguyen-tu-goc/` (kèm tài liệu dự phòng ngoại tuyến), các agent PKTTC và trang quy trình `agents/quy-trinh/xac-nhan-thanh-quyet-toan.html`.
- **Kiểm thử:** mở rộng `tests/test_agent_workflow.py` (`4/4` test đạt) kiểm tra cờ `chuan_pkttc`, ép đồng bộ kèm sao lưu `_backup_chuan_pkttc/` và giữ nguyên bản sửa cục bộ của agent thường.

## [1.9.9] - 2026-12-03
- **Đồng bộ 4 agent gốc nhóm `Việc thường xuyên PKTTC` (`agents/`):**
  - Cập nhật `ky-su-boc-bang-nguyen-tu.md`, `ky-su-ke-hoach.md`, `soan-thao-cong-van.md`, `xac-nhan-thanh-quyet-toan.md` theo bản ngày `2026-12-03` trong `brains/Brain Default/agents/` (quy tắc lưu nháp theo mã máy `99_TEMP\<COMPUTERNAME>`, kho chính `04_KHO_DU_AN`, kế thừa `.db` và tệp Excel/Word kỳ trước, chuẩn công thức động `KL_NGUYEN_TU` / `TINH_BO_SUNG_VTC` và kiểm ảnh in thử của `XNKL`).
- **Trang giới thiệu & sơ đồ quy trình tương tác Archify cho 4 agent nhóm `Việc thường xuyên PKTTC`:**
  - `agents/quy-trinh/*.html`, `agents/quy-trinh/*.archify.md`: tạo 4 trang Explainer có sơ đồ `@workflow` và thanh bước `@steps` tương tác cho từng agent trong nhóm.
  - `server/config.py`, `server/engine.py`, `server/main.py`: tự đồng bộ `agents/quy-trinh/` sang brain khi khởi động (`ensure_dirs`, `sync_bundled`), thêm `find_agent_workflow_html()`, trường `has_workflow_guide` và route `GET /api/agents/{slug}/workflow`.
  - `tests/test_agent_workflow.py`: bổ sung unit test kiểm tra đồng bộ file, chặn path traversal và endpoint trả về HTML/404.
- **Nút hành động gọn dạng icon-hover trên thẻ Agent (`dashboard/index.html`, `dashboard/app.js?v=86`):**
  - Thêm nút **Quy trình** mở modal `#agent-workflow-dialog` xem trực tiếp trang quy trình Archify (kèm nút mở tab mới).
  - Thu gọn các nút `Quy trình`, `Sửa / Điều phối`, `Xóa` về 1 hàng chỉ hiển thị biểu tượng mặc định và trượt mở nhãn chữ khi di chuột hoặc focus.

## [1.9.8] - 2026-12-02
- **Nhóm agent "Việc thường xuyên PKTTC" đặt ngay dưới "Hệ thống" và cập nhật agent `XNKL thanh, quyết toán`:**
  - `dashboard/app.js`, `dashboard/index.html`: bổ sung nhóm `Việc thường xuyên PKTTC` vào `GROUP_ICONS`, `getGroupIcon()`, `preferredOrder` (ngay sau `Hệ thống`), datalist gợi ý và nâng `app.js?v=85`.
  - `agents/soan-thao-cong-van.md`, `agents/ky-su-ke-hoach.md`, `agents/xac-nhan-thanh-quyet-toan.md`: chuyển vào nhóm `Việc thường xuyên PKTTC` (cùng `ky-su-boc-bang-nguyen-tu`); cập nhật quy trình agent `XNKL thanh, quyết toán` (để trống cột/dòng `Ghi chú` trên phiếu in trừ khi người soát chốt, dồn toàn bộ diễn giải vào sheet `GHI_CHU`).
- **Sửa lỗi `[WinError 206] The filename or extension is too long` khi chạy agent có prompt dài trên Windows:**
  - `server/cli_engines.py`: chuyển `agy` sang `--input-format stream-json --output-format stream-json`, truyền prompt qua `stdin` thay vì cờ `-p`.
  - `server/engine.py`: thêm `_luu_system_prompt_file()` và truyền `--append-system-prompt-file` cho `claude` trên Windows khi phần system prompt mở rộng vượt 26.000 ký tự.
  - `tests/test_core.py`: thêm test kiểm tra truyền `stdin` của `agy` và ghi tệp system prompt của `claude`.
- **Hoàn thiện quy tắc ngoại lệ sửa/xóa thư mục `NGHIA` trên kho mạng:**
  - `server/config.py`, `server/engine.py`, `server/workspace_rules.py`: nhận diện ổ MSYS `/x/`, cho phép biểu thức đổi `/x/` sang `X:\` trong lệnh nhắm vùng ngoại lệ, loại `description` khỏi chuỗi kiểm tra hook `chan_xoa_kho_mang`, tự tiêm `<cap_nhat_quy_tac_kuro>` khi nối lại phiên Claude cũ (`--resume`) để không bị giữ quy tắc cũ.
  - `tests/test_kho_mang.py`: bổ sung test cho các tình huống chuyển/xóa trong `NGHIA`, chặn vùng ngoài `NGHIA` và tiêm quy tắc khi resume.

## [1.9.7] - 2026-12-02
- **Agent "Kỹ sư bóc bảng dữ liệu nguyên tử gốc" (nhóm Việc thường xuyên PKTTC) và quy tắc tra tiêu chuẩn/định mức theo từ khóa:**
  - Cài gói `KURO_AGENT_BOC_BANG_NGUYEN_TU v0.2`: agent `ky-su-boc-bang-nguyen-tu` và skill `boc-bang-nguyen-tu-goc`, làm việc trên thư mục chung `04_DU_LIEU_SO_NGUYEN_TU`. Đổi nhóm của gói từ "Quản lý & Hồ sơ" sang "Việc thường xuyên PKTTC". Ký ức đi kèm nằm trong brain (không theo git).
  - `CLAUDE.md`: thêm mục "Tiêu chuẩn, quy chuẩn, định mức (kích hoạt theo từ khóa)" (6 dòng). Chỉ khi việc nhắc tiêu chuẩn/định mức mới đọc `HUONG_DAN_KURO.md` trong kho `03_Tieu_chuan_TCVN_QCVN_va_Dinh_muc`, nên phiên không liên quan không tốn thêm token. Cập nhật luật kho mạng: thư mục NGHIA được đọc/ghi/xóa, nơi khác chỉ đọc.
  - Phần trên kho mạng (không theo git): `HUONG_DAN_KURO.md` thêm mục 8 (quy tắc tra mặc định) và mục 9 (nhắc chưng cất), công cụ `cong_cu\cho_chung_cat.py`, thư mục hàng đợi `CHO_CHUNG_CAT\` (mỗi máy một tệp), `NHAT_KY_QUY_TAC.md`.
  - Đã thử công cụ hàng đợi (nhắc, trùng mã giữa hai máy, từ chối, tổng hợp) trên thư mục tạm. CHƯA thử qua phiên Kuro thật với từng bộ não (Claude, agy, codex) và chưa mở dashboard kiểm icon agent mới.

## [1.9.6] - 2026-12-02 (chưa phát hành)
- **Gop plugin Convert Font (TextHub) vao plugin AutoCAD PKTTC, mot menu KTTC chung, ten lenh tieng Viet (`pkttc-cad` 1.0.2):**
  - Van de: bundle `pkttc-cad` da nap dung (lenh `PKCAD_*`, 83 AutoLISP chay duoc) nhung khong co menu; ban thu dau (menu bang LISP) lai de mat nhom "Text" cua TextHub khi khoi dong lai AutoCAD vi menu KTTC bi tao truoc.
  - `goi/texthub` chuyen vao `goi/pkttc-cad/texthub-cad` (cung skill `texthub-cad`, script, kho font); chi con MOT plugin trong Cai dat > Plugins, `goi.json` khai 2 skill va `thay_the: [autocad, texthub]`. `pkttc_setup.py` cai/go/kiem tra ca 2 bundle trong AutoCAD (van la `PKTTC.CAD.bundle` + `PKTTC.TextHub.bundle`, chua gop thanh mot DLL).
  - Menu KTTC viet bang C# trong `Pkttc.Cad.dll` (`MenuKttc.cs`, ca .NET 4.8 va .NET 8): nhom **Chung** (doi ten tu PKTTC CAD; bo lenh RR) va nhom **Doi font sang Unicode** (TextHub, chi hien tren AutoCAD 2020). Moi muc: ten tieng Viet ben trai, lenh goc ben phai (tab). Tao truoc nhom "Text" cu cua TextHub neu no chen vao truoc. Loi ghi o `%LOCALAPPDATA%\PKTTC\menu.log`.
  - Da bo menu LISP ban thu dau khoi `PKTTC_Loader.lsp`. DLL .NET 4.8 va .NET 8 build lai thanh cong; `config.sync_bundled` don skill cua goi da go va bat goi thay the.
  - CHUA THU tren AutoCAD that: menu C# chua duoc nap thu (ket noi AutoCAD bi ngat luc kiem), can khoi dong lai AutoCAD de kiem menu, ky tu tab (cot lenh ben phai) va chu co dau.
  - Chua giai thich duoc: hop thoai Text Style hien "ARIALUNI.ttf" thay vi "Arial Unicode MS" du font da cai (Windows thay ho font, XData style dung, do chu co dau ra dung).
  - **Font chuan doi tu Arial Unicode MS sang Arial (`pkttc-cad` 1.0.3, TextHub 0.9.4):** Arial Unicode MS xau va khong co chu dam. Style moi `Arial-20`, `Arial`, `Arial-35`, `Arial-50` (2 cai sau dam that, file `arialbd.ttf`). `PKCAD_INIT` va lenh `111` doi TEN style cu `Arial Unicode MS*` (chu va Dim dang dung tu theo) roi dat font Arial. Da tao lai 4 mau `.dwt`, `.dws`, `PT-BLOCKS.dwg`, `PT-TITLEBLOCK.dwg` bang AutoCAD 2020 that; Layout A1/A3 dat san thiet bi `AutoCAD PDF (General Documentation)`. TextHub: font dich mac dinh Arial (build lai DLL, 19/19 PlanTests dat), bo Arial khoi danh sach "font loi".
  - **Nguyen nhan "Arial thuong mat chu Viet" (ghi nhan truoc day) la do thiet bi PDF, khong phai font:** thu that tren AutoCAD 2020 thi man hinh ve du chu Viet; PDF tu `DWG To PDF.pc3` va `AutoCAD PDF (Smallest File)` KHONG nhung Arial thuong (chu dam van nhung nen kho nhan ra) con 3 thiet bi `AutoCAD PDF (General Documentation / High Quality Print / Web and Mobile)` nhung dung. Ky tu Arial khong co (`⌀ ℃ ㎡ ① ⇒ ✓ ₂`...) va cach thay: `pkttc-cad/references/KY_TU_DAC_BIET.md`.
  - **02/12/2026 (pkttc-cad 1.0.5, TextHub 0.9.5):** quy tac ve chi dung bo Arial: chu Dim la `Arial` (`Arial-20` cho chu 2,0 mm), `uv-abc` SHX chi con la style tuy chon tao san. TextHub: font dich mac dinh cho nguon SHX cung la Arial. Bo `ARIALUNI.ttf` (Arial Unicode MS, 23 MB) khoi kho font. Tao lai mau voi DimStyle va chu ky hieu dung Arial. Menu KTTC thu lai khi AutoCAD khoi dong bang COM.
  - Da thu tren AutoCAD 2020 that: `PKCAD_INIT` (DLL C#) doi ten style cu `Arial Unicode MS*` thanh `Arial*`, DIMTXSTY D50/DM500 = Arial, DA3-50 = Arial-20; menu KTTC du 2 nhom, nhan tieng Viet, tab, macro.

## [1.9.5] - 2026-12-02
- **Sửa lỗi Kuro Desktop bị đơ cứng 100% CPU ngay khi mở:**
  - `dashboard/app.js`: sửa biểu thức `_FOLDER_PATH_RE` bỏ quantifier lồng nhau `(?:...+)+` gây catastrophic backtracking (ReDoS) khi lịch sử chat có đoạn inline `code` dài kết thúc bằng dấu `\`.
  - `dashboard/index.html`: nâng `app.js?v=83`.
- **Mở quyền `Grep`/`Read`/`Glob` trực tiếp trên kho mạng `Public\KY THUAT THI CONG` và ngoại lệ đủ quyền cho thư mục `NGHIA`:**
  - `server/config.py`, `server/engine.py`: thêm `DATA_PUBLIC_KTTC`, tự quy đổi đường dẫn UNC sang ổ đĩa đã map (`doi_unc_sang_o_map`, vd `X:\KY THUAT THI CONG`) khi truyền `add_dirs` vào `ClaudeAgentOptions` để Claude Code tin cậy cả đường dẫn UNC ở chế độ `dontAsk`.
  - Thêm `KHO_MANG_DUOC_PHEP` (mặc định `\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\NGHIA`, cấu hình qua `KURO_KHO_MANG_DUOC_PHEP`) cho phép đọc, tạo, sửa, đổi tên, di chuyển và xóa trong vùng ngoại lệ; vẫn giữ nguyên khóa cấm xóa/chỉ đọc nghiêm ngặt cho mọi thư mục kho mạng khác (kể cả tiền tố giả và `..` traversal).
  - Đồng bộ hướng dẫn trong `server/engine.py`, `server/workspace_rules.py`, `server/tiet_kiem.py`, `CLAUDE.md` và bổ sung bộ kiểm thử `tests/test_kho_mang.py`.

## [1.9.4] - 2026-12-01
- **Thay plugin "Lam viec voi AutoCAD (chuan PKTTC)" cu bang plugin AutoCAD PKTTC dong goi san (`goi/pkttc-cad`):**
  - Plugin moi: chuan PT-CAD STANDARD (76 layer, 5 TextStyle Unicode, DimStyle, bo mau .dwt/.dws/.ctb), 83 AutoLISP chuan hoa, lenh `PKCAD_*` (kiem toan, khoa Viewport, quet Dim Override), nap AutoCAD 2020-2027+ (.NET 4.8 / .NET 8.0), cai mot nut khong can Admin, hoan tac `.old`, kiem SHA-256 theo `MANIFEST.txt`. May khac chi can `git pull` va bam Cai dat trong Cai dat > Plugins.
  - Tinh gon: bo kho font 361 tep (41 MB, trung hoan toan voi kho cua `texthub`). `pkttc_setup.py` goi `texthub_setup.py` de chep kho vao `%LOCALAPPDATA%\PKTTC\KhoFont` va cai Arial Unicode MS; chi con yeu cau 1 font TrueType (bo Be Vietnam Pro vi chuan khong dung). Bo `auto-update` (chua tung noi vao `cap-nhat.bat`) va 2 tep TICH_HOP trung nhau. Goi giam tu ~66 MB con 3,3 MB.
  - Go goi `autocad` cu (ezdxf, layer 1..9) va 2 script `pkttc_dxf.py`, `kiem_dxf.py`: quy tac layer cu mau thuan voi 76 layer chuan moi. May da cai goi cu se tu don skill `autocad-pkttc` o lan khoi dong sau (`config.sync_bundled`).
  - `.gitattributes`: `goi/pkttc-cad/pkttc-cad/payload/** -text` de git khong doi xuong dong lam sai ma bam MANIFEST tren may khac.
  - Test: `tests/test_goi.py` doi sang `pkttc-cad`, them kiem MANIFEST nguyen ven, kho font dung chung, don goi mo coi. Chua thu cai that vao AutoCAD tren may khac; chi thu cai/hot-shared/go vao thu muc tam.

## [1.9.3] - 2026-11-30
- **Sua loi phan hoi cua Kuro khong dan link toi tep ket qua (khong co tuy chon mo tep):**
  - `dashboard/app.js`: ten tep tuong doi viet thang trong van ban (vd `04_Gold_Views/BCSL/x.xlsx`, `BAO_CAO.md`) va thu muc co dau cach trong `code` (vd `05 Du an mau\XL01_MR_HCMC_LT`) nay thanh nut co menu mo tep. May chu tu tim duong dan that. Chua nhan: thu muc chi co dau `/` trong `code`, chu kieu `buoc38a den 38d`.
  - `index.html`: `app.js?v=79` de trinh duyet nap ban moi. Moi thu regex bang node, chua thu tren giao dien that.

## [1.9.2] - 2026-11-30
- **Sua loi "Kuro OS chua khoi dong duoc may chu: SyntaxError (doc_pdf.py)" sau khi bam cap nhat tu GitHub:**
  - Nguyen nhan: `git stash pop` cua trinh cap nhat bi xung dot voi ban moi, de lai dau `<<<<<<<` trong `server/doc_pdf.py`. Da gop ban `phong_to` (GitHub) voi duong PdfCraft (may nay), `doc()` dung chung `thu_muc()`.
  - `server/updater.py`: neu `stash pop` xung dot thi `git reset --hard HEAD` ve ban moi sach, giu stash lam ban sao luu va ghi canh bao vao log. Chua thu chay lai nut cap nhat that.
- Kem cac thay doi dang lam do: plugin `goi/*`, `goi.py`, `cli_engines`, `engine`, dashboard, test.

## [1.9.1] - 2026-11-26
- **MCP theo yêu cầu: không nạp tool MCP ngoài vào mọi phiên (đo: tool SolidCraft chiếm 35K ký tự, khoảng 10K token mỗi lần gọi, ở cả phiên làm hồ sơ không dùng CAD):**
  - Mục MCP trong `state/mcp.json` có khóa riêng `_kuro: {khi_can, tu_khoa}` chỉ được nạp khi câu hỏi nhắc tên hoặc từ khóa (không phân biệt hoa thường/dấu), rồi giữ nạp trong phiên đó (`state/mcp-phien.json`) để danh sách tool không đổi giữa chừng, tránh mất prompt cache. Khóa `_kuro` bị bỏ trước khi đưa cho Claude; MCP chưa nạp được liệt kê một dòng trong system prompt.
  - `goi.json` hỗ trợ `mcp_tu_khoa`; nút Cài MCP ghi khóa `_kuro`. Đã khai cho `solidcraft`, `cadcraft`, `pdfcraft`, `chili3d`, `librecad`. Muốn nạp rộng hơn: thêm từ khóa rồi Gỡ/Cài lại MCP. Chưa chạy phiên chat thật để đo token sau thay đổi.
- Kèm các thay đổi đang làm dở của người bảo trì: nút mức suy nghĩ theo khả năng từng model (mặc định Trung bình, khóa `kuro_thinking_effort`), `app_desktop.py` (dọn tiến trình `app_desktop.py` cũ khi khởi động), `cli_engines`, `config`, `main`, giao diện Plugins/Cài đặt.

## [1.9.0] - 2026-11-25
- **Thêm 7 plugin/kho vào Kuro, thẻ Plugins thu gọn và có hàng Phần mềm + MCP riêng:**
  - Plugin mới trong `goi/`: `librecad` (CAD 2D, winget, MCP tự viết), `pdfcraft`, `cadcraft`, `solidcraft` (app Rust: tải bản portable ghim phiên bản, kiểm SHA-256, cài `%LOCALAPPDATA%\Programs`, chạy nền; nhận bản cài tay ở Program Files và registry), `chili3d` (web + cầu nối MCP npm `@chili3d/mcp`), `cli-hub` (pip `cli-anything-hub`). Mã cài dùng chung ở `goi/_chung/cai_phan_mem.py`.
  - Kho skill thêm `kho/cli-anything` (HKUDS/CLI-Anything, Apache-2.0, ghim `34f5195`): 71 skill CLI dựng sẵn, quy trình dựng CLI cho phần mềm GUI, meta-skill CLI-Hub. `dong_bo_kho` cho `skill_don` kèm `mo_ta`.
  - Giao diện Plugins: thẻ thu gọn (bấm mới xổ chi tiết), mỗi plugin có hàng Phần mềm (Cài/Gỡ/Mở) và hàng MCP (Cài MCP/Gỡ MCP, API `/api/plugins/mcp`); `goi.json` hỗ trợ `mcp_cai` và `${KURO_ROOT}`/`${KURO_PYTHON}` trong khối `mcp`.
  - Chưa thử: tải SolidCraft thật (220 MB), cú pháp `dxf2pdf` của LibreCAD trên bản đã cài. MCP CADCraft 0.20.1 chưa giới hạn thư mục.
- Kèm các thay đổi đang làm dở của người bảo trì (ngữ cảnh token, đường dẫn tệp, cli_engines, engine, store, demo bóng chat).

## [1.8.9] - 2026-11-23
- **Thêm mục Cài đặt Plugins trong Cài đặt hệ thống & tích hợp plugin Convert Font to Unicode (PKTTC TextHub v0.9.3):**
  - Tách hộp thoại Cài đặt thành 2 tab **Lõi AI & Hệ thống** và **Plugins** (đồng bộ Soft UI Sáng/Tối).
  - Hiển thị danh sách plugin tích hợp sẵn trong `goi/` (`autocad`, `texthub`) kèm mô tả, phiên bản, skill/agent/MCP và trạng thái thư viện Python; hỗ trợ cài/gỡ ngay trên máy tính người dùng.
  - Hỗ trợ cài plugin từ gói bên ngoài Kuro qua kéo thả / chọn tệp `.zip`, `.kuro-plugin` (tối đa 100 MB) hoặc chọn thư mục cục bộ; lưu tách biệt ở `state/plugins/` để không mất khi cập nhật Kuro; chặn Zip Slip, symlink, cờ pip không an toàn và ghi đè skill/agent lõi.
  - Tích hợp trọn bộ **Convert Font to Unicode - Đổi chữ TCVN3/VNI trong AutoCAD (PKTTC TextHub v0.9.3)** vào `goi/texthub/` kèm hỗ trợ khóa `kiem_tra` và API `/api/plugins/setup` để kiểm tra phiên bản AutoCAD, kho 361 font SHX/TTF và cài/cập nhật/cài font/gỡ AutoCAD trực tiếp bằng một nút.

## [1.8.8] - 2026-11-23
- **Thêm Distilly vào kho skill (`kho/distilly`, MIT, ghim commit `0afc45c`):** chưng cất tài liệu thành hồ sơ người (Person Profile) cho agent. Tìm bằng `tim_skill`, đọc bằng `doc_skill`; mã `tools/*.py` chỉ chạy qua `chay_ma_kho` sau khi chủ máy duyệt ở Cài đặt > Kho skill (chưa duyệt, bị chặn).
  - Bỏ bộ cài npm, `tests/`, `docs/` và `install_distilly.py`. Bộ thu thập Feishu/DingTalk/Slack cần khoá API do người dùng tự nhập ở terminal riêng.
  - `tools/dong_bo_kho.py` đồng bộ riêng từng nguồn (`dong_bo_kho.py distilly`), nguồn còn lại giữ nguyên, khỏi tải lại repo lớn.
  - Thêm `requests` vào `requirements.txt` (Distilly cần).

## [1.8.7] - 2026-11-20
- **Bộ cài `KuroOS-Setup.exe` (Inno Setup, thư mục `installer/`), cùng kiểu bộ cài mỏng như Javis OS:**
  - Bộ cài chỉ mang `bootstrap.ps1` và biểu tượng; chạy ẩn, tự cài Git, `git clone` Kuro về `C:\Kuro-os\Kuro` (để nút Cập nhật bằng git vẫn chạy), rồi gọi `cai-dat-tu-dong.ps1` cài Python, Node.js, WebView2, Claude Code, Antigravity, Codex, `.venv`, thư viện. Không cần quyền quản trị.
  - Wizard có khung log trực tiếp, tiến độ 5 bước, ảnh logo theo 7 mức DPI, trang điều khoản trước khi cài, ba ô tùy chọn (biểu tượng Desktop, tự chạy cùng Windows, công cụ AI), cài im lặng `/VERYSILENT /KURODIR=`. Cài lỗi thì có ô mở nhật ký; chạy lại thì bước đã xong được bỏ qua.
  - Gỡ cài đặt tắt Kuro đang chạy và GIỮ thư mục Kuro (ký ức, lịch sử, `.env`). Cài xong giải phóng cổng 7788 nếu chính bản Kuro đó đang chạy.
  - Build bằng `installer\build-installer.bat` (cần Inno Setup 6). Chưa ký số nên SmartScreen sẽ cảnh báo; chưa thử wizard trên máy sạch.
- `cai-dat-tu-dong.ps1` thêm cờ `-BoQuaCli` (không cài Claude Code, Antigravity) và `-KhongTaoIcon`; `HUONG-DAN-CAI-DAT.md` thêm hướng dẫn dùng bộ cài.

## [1.8.6] - 2026-11-20
- **Hạn mức sử dụng AI lấy số thật, mức suy nghĩ nối thật tới từng model:**
  - Claude: phần trăm phiên 5 giờ và tuần lấy từ lệnh `/usage` của Claude Code (hạn mức thật của cả tài khoản, chạy cục bộ không gọi model, cache 60 giây, nút Cập nhật ép lấy lại). Trước đó là số lượt hỏi trong Kuro chia cho 45 và 350 do tự đặt (hiện 11.1% khi thật là 98%).
  - Agy và Codex: hãng không có cách hỏi hạn mức nên bỏ phần trăm, chỉ hiện số lượt hỏi trong Kuro và ghi rõ "Hãng không cung cấp hạn mức".
  - Mức suy nghĩ Cao / Tiêu chuẩn / Tắt giờ được gửi theo từng tin (trước đây chỉ đổi nhãn nút): Claude dùng `effort` high/medium, Tắt = tắt hẳn suy nghĩ nếu model cho phép (Opus/Sonnet/Haiku 5.5 không tắt hẳn được nên dùng `effort=low`); Agy đổi hậu tố model `-high/-medium/-low` (cờ `--effort` xung đột với model có hậu tố); Codex dùng `model_reasoning_effort`.
  - Thêm `/api/thinking_support`: hỏi chính Claude Code và danh sách model của agy để làm mờ nút khi model không chỉnh được mức suy nghĩ và đổi mô tả dòng Tắt cho đúng.

## [1.8.5] - 2026-11-20
- **Tab Ngữ cảnh lấy số thật từ bộ đếm của Claude Code (cùng nguồn với lệnh `/context`), không còn tự nhẩm bằng hằng số:**
  - Cửa sổ Opus/Sonnet/Haiku 5.5 là `1.000.000` (trước hiện nhầm 200k); buffer tự nén cố định `33k` thay vì 5% cửa sổ.
  - Skills tách đúng: danh mục skill Kuro đo thật bằng hiệu hai lần đo (khoảng `3.9k`), không cộng toàn văn 28 SKILL.md (trước hiện `43.2k`). System prompt, System tools, Custom agents (mới thêm vào thanh) đều là số đo thật.
  - Memory files chỉ gồm tệp Claude Code thực sự nạp ở thư mục dự án đang mở, không còn liệt kê cố định `CLAUDE.md`, `AGENTS.md`, `KE-HOACH.md`, `facts`.
  - Messages nạp lại phiên vào Claude Code để đếm cả kết quả tool và tệp đính kèm (phiên thử: `204.5k` thật so với `5.7k` ước tính cũ). Cache 10 phút cho phần cố định.
  - Hệ số ước tính theo từng bộ tách từ: Claude `1.7` ký tự/token, Agy/Gemini `2.8` (đo thật); trước dùng `3.5-3.6` của tiếng Anh.
  - Bảng cửa sổ theo hãng: Agy `1M`, Codex `272k` (`codex debug models`), DeepSeek `1.048.576`, GLM 5.2/5.3 `1M` (4.7/5.1 `200k`), Kimi K3 `1.048.576` (K2 `262.144`); ghi đè bằng `KURO_CONTEXT_WINDOW_<AI>` trong `.env`. Phần nền của Agy đo thật `11.1k` token.
  - Đã xác minh Agy nạp `AGENTS.md` ở thư mục làm việc và KHÔNG nạp `CLAUDE.md`.
  - Giao diện: thêm đoạn Custom agents vào thanh ngữ cảnh, bỏ ép tối thiểu 1% mỗi đoạn, thêm tooltip nguồn số liệu.

## [1.8.4] - 2026-11-20
- **Đồng bộ hệ thống biểu tượng Lucide Icons mặc định & SVG chuyên ngành cầu đường KURO:**
  - Nhúng Inline SVG Symbol Sprite (`#kuro-icon-sprite`, 0 KB tài nguyên ngoài, chỉ gồm đúng các biểu tượng thực sự sử dụng) thống nhất nét `1.85px` bo đầu `round`, tự động thích ứng màu theo cả Bản Sáng và Bản Tối.
  - Kết hợp bộ 8 SVG chuyên ngành cầu đường & hạ tầng thiết kế riêng của KURO (`kuro-ic-bridge`, `kuro-ic-hardhat`, `kuro-ic-scaffold`, `kuro-ic-sheetpile`, `kuro-ic-survey`, `kuro-ic-qs`, `kuro-ic-bim`, `kuro-ic-qaqc`) cùng logo nhận diện KURO.
  - Cập nhật biểu tượng tab Thư mục (`folder-tree`) và toàn bộ vị trí Thư mục dự án / Workspace sang `folder-open`.
- **Tinh chỉnh UI/UX & sửa lỗi trạng thái đang xử lý:**
  - Sửa triệt để lỗi kẹt trạng thái `"Đang xử lý"` giả do sự kiện nền WebSocket (`session_saved`, `fs_changed`, `workspace_changed`, `final`) tự gắn lại phiên vào `runningSessions`; bổ sung xử lý sự kiện `turn_error`.
  - Nâng nút hạn mức sử dụng AI lên kích thước `32x32px` đồng bộ với thanh công cụ, hiển thị 3 ngưỡng màu: xanh dương (`< 70%`), vàng nhạt (`70% - 89%`) và đỏ (`>= 90%`).
  - Thanh Ngữ cảnh để rỗng sạch phần còn lại (`Free space`) thay vì tô đen; đổi nhãn bóng chat người dùng thành `TÔI:`; bỏ dải đỏ đậm trên đỉnh khung nhập chat; chỉ làm nổi viền đỏ đúng nhóm và cộng sự đang chọn làm việc.

## [1.8.3] - 2026-11-20
- **Nâng cấp giao diện Soft UI nổi khối đồng bộ Sáng / Tối (giữ nguyên toàn bộ kiến trúc & nghiệp vụ):**
  - Áp dụng phong cách Soft UI nổi khối 3 cột bo góc, viền rõ và đổ bóng 3D theo tông màu Phương Thành (Xanh Navy & Đỏ nhấn), đồng bộ hoàn toàn cấu trúc giữa chế độ **Sáng (mặc định)** và **Tối (Navy Đêm)** bằng nút chuyển nhanh trên thanh tiêu đề (chuyển màu đồng loạt tức thì, tự lưu lựa chọn).
  - Căn chuẩn bong bóng người dùng bên phải, Kuro trả lời bên trái; tự mở rộng vùng hội thoại và khung nhập chat theo kích thước cửa sổ khi phóng to.
  - Tinh gọn thanh tiêu đề: bỏ nổi màu đỏ cố định trên nút Phiên mới, ẩn badge trạng thái `Sẵn sàng`, gom nút Ngữ cảnh & Lịch sử thành nút mũi tên `>` / `<` ở sau cùng kèm hiệu ứng trượt thu gọn / mở rộng mượt mà cho panel phải, sửa lỗi cắt đỉnh dấu tiếng Việt (`Bản tối`).

## [1.8.2] - 2026-11-19
- **Quy tắc làm việc nằm trong chính thư mục dự án (`QUY_TAC_LAM_VIEC.md`):**
  - Mỗi lượt chat Kuro đọc lại tệp `QUY_TAC_LAM_VIEC.md` ở gốc dự án: có tệp thì làm đúng theo nội dung hiện tại (kể cả khi người dùng đã tự sửa), không có tệp thì làm việc bình thường. Kuro không giữ quy tắc trong nội bộ; mẫu Kuro Standard chỉ dùng để viết tệp lần đầu khi chọn **Áp dụng Kuro Standard** (tạo 3 thư mục + tệp quy tắc, không ghi đè tệp đã có).
  - Đổi tên `QUY_TAC_RIENG.md` thành `QUY_TAC_LAM_VIEC.md`. Dự án làm từ 1.8.1 (đã chọn Kuro Standard, có hoặc không có `QUY_TAC_RIENG.md`) được tự gộp thành một tệp `QUY_TAC_LAM_VIEC.md`.
  - Hộp thoại **Quy tắc** sửa trực tiếp toàn bộ tệp `QUY_TAC_LAM_VIEC.md`; xóa trắng nội dung và lưu là bỏ quy tắc.
- **Gốc dự án gọn đúng 3 thư mục:** tệp/ảnh đính kèm khung chat và bản sao ảnh diễn họa giờ lưu trong `02_KURO_XU_LY/.attachments` (dự án không có thư mục này thì vẫn ở `.attachments` như cũ); tệp đính kèm cũ ở gốc dự án vẫn mở được.

## [1.8.1] - 2026-11-19
- **Bảo vệ kho mạng công ty `\\phuongthanhtranconsin.data.com` (kể cả ổ map X:, Y:...):**
  - Luật mới: Kuro **cấm xóa** mọi tệp/thư mục trên kho mạng, **kể cả khi người dùng yêu cầu** (người dùng tự xóa bằng tay); không tự tạo tệp trên kho, chỉ thêm/tạo khi người dùng yêu cầu đích danh. Ghi trong `CLAUDE.md`, `AGENTS.md` và lời dặn AI.
  - Chặn cứng: hook `PreToolUse` của Claude Code từ chối lệnh shell, mã tính toán, script có xóa/di chuyển tệp trên kho mạng; nút xóa tệp trên giao diện (`/api/fs/delete`) từ chối đường dẫn trên kho mạng.
  - Antigravity (`agy`): hook chặn xóa đã thử cài ở bản trước bị gỡ vì chặn nhầm mọi công cụ của agy (cả đọc tệp); Kuro tự gỡ mục `kuro-chan-xoa-kho-mang` khỏi `~/.gemini/config/hooks.json`. Với agy/codex hiện chỉ có luật trong lời dặn.
- **Quy tắc thư mục dự án (Kuro Standard) & Quy tắc riêng:**
  - Chuẩn 3 thư mục `01_TAI_LIEU` (đầu vào) / `02_KURO_XU_LY` (trung gian) / `03_KET_QUA` (kết quả) với 7 quy tắc làm việc, kèm tệp `QUY_TAC_RIENG.md` cho quy định riêng từng dự án. Nút **Quy tắc** trên cây thư mục để bật/tắt chuẩn và sửa quy tắc riêng; mở dự án mới thì Kuro hỏi có áp dụng chuẩn không.
  - Quy tắc thư mục và luật kho mạng giờ được gửi lại **mỗi lượt** cho agy/codex (trước chỉ gửi lượt đầu, hội thoại cũ không nhận được quy tắc mới). Kuro Standard ghi rõ cấu trúc 9 thư mục Phòng KT-TC chỉ dành cho kho mạng, không dùng để sắp xếp thư mục dự án.
  - Diễn họa lưu ảnh vào `03_KET_QUA/dien-hoa` khi dự án dùng Kuro Standard.
- **Cây thư mục & mở tệp:** cây thư mục tự làm mới khi tệp trong dự án thay đổi (chỉ theo dõi khi đang mở tab Thư mục); đường dẫn tệp trong câu trả lời thành liên kết bấm mở được (cả UNC, `file://`), có menu mở bằng ứng dụng khác / mở thư mục chứa; chặn chạy trực tiếp tệp thực thi (.exe, .bat, .ps1...).
- **Kho Báo cáo sản lượng hàng tháng (BCSL):** thêm đường dẫn `\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\BCSL HANG THANG` và quy tắc tra cứu (hỏi lại khi chưa rõ gói thầu/tháng/chỉ tiêu, không quét đệ quy, ưu tiên tệp `TỔNG HỢP BCSL ĐẾN T<tháng>.<năm>.xlsx`) vào `CLAUDE.md`.

## [1.8.0] - 2026-11-19
- **Kết nối đa nhà cung cấp AI & chạy song song độc lập theo từng phiên:**
  - Mục **Cài đặt > Lõi AI** nâng cấp thành quản lý đa kết nối: bật đồng thời Google Antigravity (`agy`), Claude Code (`claude`), ChatGPT (`codex`) và các hãng API/Ollama, lưu key/URL/model mặc định và kiểm tra kết nối riêng từng hãng.
  - Menu chọn nhanh model ngay dưới khung chat gom nhóm theo các hãng đang bật, có tab lọc hãng, ô tìm kiếm nhanh và nhãn phân biệt `[AGY]` / `[Claude]` / `[Codex]` trên nút chọn & danh sách phiên.
  - Mỗi phiên lưu riêng `provider`, `model` và bản đồ mã hội thoại theo hãng (`conv_ids`), cho phép chạy song song nhiều phiên khác hãng và tự động bàn giao ngữ cảnh khi đổi hãng giữa phiên.
  - Hạn mức Quota và Context Inspector cập nhật theo đúng nhà cung cấp AI của phiên đang mở; Agent hỗ trợ gán AI + model mặc định.
- **Kuro App Desktop & Tự cập nhật ổn định trên mọi máy Windows:**
  - Bổ sung phím tắt `Ctrl + F5` / `Ctrl + Shift + R` (tải lại sạch bỏ cache) và `F5` / `Ctrl + R` trực tiếp trên Kuro App Desktop (WebView2), không cần tắt mở lại app.
  - Sửa lỗi màn hình `127.0.0.1 refused to connect` khi cập nhật trên máy khác: tách riêng cài `requirements.txt` (thêm `python-multipart`) và `requirements-ky-thuat.txt`, chờ cổng nhả hẳn tránh `WinError 10048`, bỏ qua Windows Proxy cho `127.0.0.1`, tăng thời gian chờ khởi động máy chủ và báo lỗi rõ ràng nếu thiếu gói.
  - Sửa nút `Cập nhật lại từ GitHub` không còn bị co xuống dòng và gỡ bỏ khung tự sửa số phiên bản trên giao diện.
  - Bổ sung cơ chế quản lý tiến trình con `winproc` (chạy ngầm + Job Object không để tiến trình mồ côi) và hệ thống gói tiện ích tùy chọn (`goi/autocad`).

## [1.7.8] - 2026-11-17
- Triệt tiêu hoàn toàn hiện tượng nhấp nháy cửa sổ terminal (Command Prompt console đen) khi mở Kuro và khi thực hiện tác vụ:
  - **Khởi động 100% ngầm (Zero-Flash Startup):** Tối ưu hóa file `run.bat` tự động ủy quyền thực thi sang `kuro.vbs` chạy qua `wscript.exe` / `pythonw.exe`, đóng cửa sổ cmd ngay lập tức sau 0 giây, không còn bất kỳ màn hình console đen nào xuất hiện.
  - **Chạy lệnh ngầm không tạo Console (`CREATE_NO_WINDOW`):** Sửa đổi toàn bộ các hàm gọi lệnh con của hệ điều hành Windows (`subprocess.run`, `subprocess.check_output`, `subprocess.Popen`) trên toàn bộ hệ thống (`app_desktop.py`, `server/calc.py`, `server/main.py`, `server/update.py`), gán cờ `creationflags=0x08000000` (`CREATE_NO_WINDOW`).
  - **Loại bỏ `os.system` gây nháy:** Thay thế triệt để các lệnh gọi `os.system(...)` (như kiểm tra giải phóng cổng `taskkill`, `netstat`) vốn luôn tạo tiến trình `cmd.exe` mới trên màn hình bằng `subprocess.run` ngầm hoàn toàn.
  - **Trải nghiệm mượt mà:** Khắc phục triệt để hiện tượng nháy đen màn hình mỗi khi: khởi động Kuro, AI tính toán kỹ thuật Python (`tinh_python`), kiểm tra trạng thái Tailscale/Mạng nội bộ, kiểm tra cập nhật git định kỳ mỗi giờ, hoặc mở hộp thoại chọn tệp/thư mục.

## [1.7.7] - 2026-11-17
- Khôi phục và nâng cấp toàn diện nút vòng tròn Hạn mức sử dụng AI (Quota Ring & Rate Limit):
  - **Vòng tròn tiến độ trực quan (Quota Ring):** Chuyển đổi biểu tượng trạng thái sẵn sàng tĩnh thành vòng tròn tiến độ động (SVG Circular Progress), biểu thị % hạn mức sử dụng theo block 5 giờ của model AI đang dùng. Tự động đổi màu (Cyan: dồi dào, Vàng: mức cao, Đỏ: gần chạm ngưỡng).
  - **Bảng theo dõi hạn mức Block 5 giờ & Tuần:** Nhấp vào nút vòng tròn để mở popover theo dõi chi tiết:
    - **Phiên 5 giờ (Block 5h):** Tỷ lệ %, số lượt hỏi đã dùng, mốc giờ làm mới (`reset_time`) và thời gian còn lại (`reset_in`).
    - **Hạn mức tuần:** Tỷ lệ % và số lượt hỏi tích lũy trong 7 ngày, mốc reset vào sáng Thứ Hai.
    - **Thông tin model:** Hiển thị chính xác tên model đang chạy (`gemini-3.8-flash-medium`, `claude-sonnet-5-5`...) kèm nút "Cập nhật" số liệu tức thì.
  - **Tự động đồng bộ:** Tự động tính toán và làm mới số liệu sau mỗi câu hỏi hoàn thành hoặc khi mở popover.

## [1.7.6] - 2026-11-17
- Tự động tải danh sách Model chọn nhanh khi cấu hình Google Antigravity (agy) và các AI:
  - **Tải danh sách model trực quan:** Khi mở Cài đặt hệ thống và chọn `Google Antigravity (agy)` (hoặc Claude), Kuro tự động nạp toàn bộ danh sách các model khả dụng tương ứng (`Gemini 3.8 Flash`, `Gemini 4 Argon`, `Gemini 4 Hydrogen`, `Claude Sonnet 5.5`...) vào hộp chọn dropdown.
  - **Tránh sai sót khi nhập tay:** Người dùng không còn phải tự gõ tên model hay lo gõ sai chính tả. Mặc định tự động chọn model khuyên dùng `gemini-3.8-flash-medium` khi cài mới lần đầu.
  - **Linh hoạt tùy biến:** Vẫn giữ nguyên ô nhập tùy biến và danh sách gợi ý tự động (datalist) cho người dùng nâng cao muốn dùng model đặc biệt.

## [1.7.5] - 2026-11-17
- Bảo mật kết nối: mặc định Kuro chỉ cho máy này dùng (127.0.0.1). Trước đây bản Desktop luôn mở cho cả mạng LAN, ai cùng mạng cũng mở được Kuro, đọc tệp và chat với AI trên máy bạn.
- Muốn dùng điện thoại: gõ /remote, bấm "Bật cho điện thoại kết nối", mở lại Kuro rồi quét mã QR. Mã QR có mã ghép bí mật; thiết bị chưa quét bị chặn. **Điện thoại đã kết nối trước đây phải quét lại mã QR một lần.**
- Key, cài đặt, duyệt mã kho, cập nhật, mã QR: chỉ làm được trên chính máy tính, điện thoại đã ghép cũng không đổi được.

## [1.7.4] - 2026-11-17
- Giao diện dễ đọc hơn: mọi chữ chức năng (huy hiệu, giờ phiên, số đếm nhóm, phím tắt) tối thiểu 11px; bỏ viền màu dày một bên ở bong bóng tin nhắn và thẻ phiên bản, thay bằng viền mảnh đều.
- Tối ưu hóa thanh mục lục nhật ký câu hỏi (Chat Nav Hub) gom gọn tập trung:
  - **Khắc phục triệt để lỗi vạch rải rác:** Xóa bỏ cơ chế dàn trải vạch câu hỏi theo tỷ lệ chiều cao trang (`offsetTop / scrollHeight`) vốn khiến các thanh bị rải rác lộn xộn hoặc đè chồng lên nhau dọc toàn bộ mép phải màn hình.
  - **Gom toàn bộ vạch về Dock tập trung (Chat Nav Hub):** Tập trung các thanh đánh dấu vào một khung HUD nhỏ gọn, cố định ở góc trên bên phải khung chat (`top: 65px; right: 12px;`).
  - **Hiển thị trực quan và có trật tự:** Gồm biểu tượng `📑` kèm huy hiệu đếm số lượng câu hỏi, các vạch được xếp thẳng hàng, cách đều nhau ($3$ px), tự động làm sáng vạch tương ứng (màu cyan) khi kỹ sư cuộn đến câu hỏi đó.
  - **Bảng mục lục câu hỏi nhanh (Table of Contents Popover):** Nhấp vào nút `📑` hoặc hover vào vạch để mở danh sách mục lục tập trung toàn bộ các câu hỏi trong phiên, bấm vào câu nào sẽ cuộn mượt đến ngay vị trí đó kèm hiệu ứng highlight.

## [1.7.3] - 2026-11-17
- Sửa lỗi công thức hiện nguyên văn kiểu `$L = 36.2\text{ m}$`: khung chat dựng công thức LaTeX (`$...$`, `$$...$$`, `\(...\)`, `\[...\]`) bằng KaTeX, với mọi AI. Giá tiền kiểu "$5" và khối code giữ nguyên.

## [1.7.2] - 2026-11-17
- Cải tiến toàn diện thanh lọc nhóm cộng sự (Agent Filter Bar) chuẩn UX gọn gàng & linh hoạt:
  - **Chế độ hiển thị thu gọn bằng Biểu tượng (Icon-only mode):** Mặc định các chip nhóm chỉ hiển thị biểu tượng đặc trưng (🛡️ Hệ thống, 🏗️ Kỹ thuật & Thi công, 📋 Quản lý & Hồ sơ, 🌐 BIM & Số hóa, 👥 Tổ đội...), kích thước nhỏ gọn 28x26px.
  - **Tooltip thông minh:** Khi rê chuột vào biểu tượng nhóm, tooltip hiển thị đầy đủ tên nhóm và số lượng cộng sự (ví dụ: `Kỹ thuật & Thi công (4 cộng sự)`).
  - **Bung chi tiết khi kích hoạt (Expand-on-active):** Khi click chọn nhóm bất kỳ (hoặc nhóm Tất cả), chip đang chọn sẽ tự động bung rộng hiển thị trọn vẹn biểu tượng, tên nhóm và số lượng với nền cyan phát sáng nổi bật. Click lại vào chính chip đó sẽ hủy lọc (quay về Tất cả).
  - **Cơ chế xử lý danh sách nhóm dài:**
    - **Cuộn ngang bằng con lăn chuột (`wheel`):** Hỗ trợ lăn chuột trực tiếp trên thanh filter để cuộn ngang mượt mà, không lo danh sách nhóm bị tràn hay cắt xén.
    - **Nút trượt điều hướng trái/phải (`‹` và `›`):** Tự động xuất hiện khi danh sách nhóm vượt quá chiều rộng sidebar, tự động vô hiệu hóa (disable mờ) khi chạm đầu/cuối danh sách.
    - **Menu thả xuống nhanh (`▾` Dropdown):** Nút danh mục ở góc phải cho phép mở popover dọc xem toàn bộ danh sách nhóm và số lượng, bấm chọn nhảy thẳng tới nhóm cần lọc ngay lập tức.
    - **Tự động cuộn tới chip active:** Khi chọn một nhóm, chip đó được tự động cuộn vào trung tâm tầm nhìn.
- Nâng cấp nút dừng phản hồi & Đa luồng phiên hội thoại độc lập (Multi-Session Concurrent Stream):
  - **Nút Dừng phản hồi (Stop button):** Khi AI đang phản hồi, biểu tượng gửi tin tự động chuyển thành biểu tượng Stop vuông nổi bật (`⏹`), màu đỏ cam cảnh báo. Nhấn vào sẽ lập tức dừng phản hồi của phiên đó, ngắt process CLI nền và hiển thị thông báo `_(Đã dừng phản hồi theo yêu cầu)_`.
  - **Đa phiên xử lý độc lập, song song:** Chuyển đổi cơ chế chạy phản hồi sang các Task asyncio nền riêng biệt theo từng phiên (`session_id`), giải phóng hoàn toàn vòng lặp WebSocket. Kỹ sư có thể chuyển qua lại giữa các phiên khác nhau, gõ và gửi tin nhắn đồng thời mà không phải chờ đợi phiên trước xong.
  - **Chỉ báo trạng thái trực quan:** Thẻ phiên ở cột Lịch sử tự động hiển thị huy hiệu `Đang xử lý` khi đang chạy ngầm; thanh trạng thái hiển thị số lượng phiên đang xử lý song song.
  - **Chuẩn hóa hiển thị tên Agent:** Sửa đổi dấu gạch chéo kép `//` thành dấu hai chấm `:` chuẩn mực (ví dụ: `KURO CORE:`).

## [1.7.0] - 2026-11-17
- Diễn hoạ bản vẽ chạy trên máy (ComfyUI + RealVisXL V5 + ControlNet Union SDXL): gửi ảnh vào chat kèm câu "diễn hoạ ...", Kuro vẽ 2 phương án ảnh thật giữ đúng nét, lưu vào `<dự án>/dien-hoa/`. Nhận bản vẽ nét, ảnh hiện trạng, ảnh mô hình 3D/BIM; dùng được với mọi AI.
- Tự bật ComfyUI khi cần, tự tắt sau 10 phút rảnh. Máy khác cài bằng `cai-dien-hoa.bat` (cần card NVIDIA từ 8 GB, tải khoảng 11,5 GB).

## [1.6.1] - 2026-11-17
- Nâng cấp toàn diện Agent "Xác nhận thanh quyết toán thầu phụ và đội thi công" phiên bản gói v2:
  - **Tích hợp trọn bộ nghiệp vụ chuyên sâu:** Soát xét và đối chiếu khối lượng đa tầng (1.XNKL), vật tư thi công theo BVTC/BPTC (2.VTC), định mức hao hụt vật tư luân chuyển (3.VTLC), đánh giá tiến độ hợp đồng (4.DGTD), và kiểm soát công nhật hiện trường.
  - **Đóng gói 2 bộ mẫu Excel chính thức:** `MAU_XNKL-DOT_KTTC.xlsx` (phiếu đợt) và `MAU_XNKL-QT_KTTC.xlsx` (phiếu quyết toán 5 sheet đầy đủ) tại `tools/XacNhanThanhQuyetToan/mau/` và `QLDA/03-MauBieu/02-Excel/`.
  - **Bổ sung 6 kỹ năng (skills) ngành mới:** `so-sanh-phu-luc-hop-dong` (BoQ Comparator), `duyet-vat-tu-thi-cong` (hệ thống 4 mẫu DNVT-01..04), `kiem-tra-dong-bo-bvtc`, `kiem-tra-khoi-luong`, `soan-thao-cong-van`, và `xlsx`.
  - **Tích hợp bộ công cụ tự động hóa:** `BoQ_Comparator`, `kiem_tra_san_pham.py`, `tinh_lai_excel.py` (tính lại công thức qua Excel COM).
  - **Tuân thủ tuyệt đối các nguyên tắc đã thống nhất:**
    - Kho dữ liệu công ty `\\phuongthanhtranconsin.data.com\` (hoặc ổ Y:) là Read-Only chỉ để tra cứu tài liệu và lấy mẫu.
    - Tra cứu hợp đồng bắt buộc qua file Excel đầu mục `TỔNG HỢP.xlsx` và `DANH MỤC HỌP ĐỒNG, PHỤ LỤC HỢP ĐỒNG DỰ ÁN.xls`, tuyệt đối không quét đệ quy.
    - Mọi tệp bảng tính kết quả bắt buộc lưu vào thư mục dự án hiện hành trên máy người dùng (Active Workspace), cấm lưu vào `QLDA/99-Temp/` hay đường dẫn ảo; hỏi lại người dùng nếu chưa rõ cấu trúc lưu.

## [1.5.18] - 2026-11-17
- Thiết lập rào chắn quy tắc lưu tệp kết quả và bảo vệ kho dữ liệu công ty:
  - **Kho mạng UNC công ty là kho Read-Only (Chỉ đọc & Tra cứu):** Xác lập nguyên tắc bất khả xâm phạm trên toàn hệ thống (`AGENTS.md`, `CLAUDE.md`, `facts/kho-du-lieu-phuong-thanh.md`, `server/engine.py`): Thư mục mạng `\\phuongthanhtranconsin.data.com\12.KỸ THUẬT THI CÔNG` và các kho hợp đồng chỉ phục vụ đọc, tra cứu tài liệu và lấy file mẫu. Tuyệt đối không tự ý lưu tệp kết quả, tạo thư mục rác hay ghi đè lên kho mạng chung công ty (trừ khi có chỉ đạo rõ ràng từ người dùng).
  - **Quy định nơi lưu kết quả bắt buộc (Active Workspace trên máy người dùng):** Mọi tệp tin kết quả do AI/tool sinh ra (.xlsx, .html, .docx, .py, script, báo cáo, biểu mẫu...) bắt buộc phải lưu vào thư mục dự án hiện hành trên máy người dùng đang cài (Active Workspace đang mở trong Kuro, ví dụ: `D:\1`, `projects/...`).
  - **Nguyên tắc hỏi vị trí lưu khi chưa rõ:** Nếu trong thư mục dự án hiện hành chưa có quy tắc phân loại thư mục lưu (hoặc chưa rõ cấu trúc lưu cho hạng mục đó), AI bắt buộc phải hỏi lại người dùng vị trí muốn lưu trước khi thực hiện ghi tệp, tuyệt đối không tự ý lưu vào các vị trí chưa được phép.

## [1.5.17] - 2026-11-17
- Chuẩn hóa thư mục lưu trữ và bổ sung bộ tệp mẫu cho Agent Xác nhận thanh quyết toán:
  - Loại bỏ hoàn toàn đường dẫn ảo `QLDA/99-Temp/qlda/` trong `agents/xac-nhan-thanh-quyet-toan.md` và `skills/kiem-toan-ho-mong-cvt/SKILL.md` (vốn là tàn dư của hệ thống cũ, gây lỗi thiếu thư mục khi cài trên máy mới).
  - Quy định chuẩn xác vị trí lưu tệp: Mọi tệp bảng tính xác nhận thanh quyết toán phải được tạo và lưu trực tiếp trong thư mục dự án đang làm việc (`<Workspace>/5. XAC NHAN KHOI LUONG/<Ten_Doi>/` hoặc `<Workspace>/XAC_NHAN_KHOI_LUONG/`).
  - Đóng gói sẵn bộ tệp Excel mẫu chuẩn mực tại `tools/XacNhanThanhQuyetToan/mau/Mau_XacNhan_ThanhQuyetToan_ThauPhu.xlsx` gồm đầy đủ 6 sheet chuyên môn: `TTC` (Thông tin chung), `1.XNKL` (Phiếu xác nhận khối lượng đợt / quyết toán), `2.VTC` (Vật tư thi công theo BVTC), `3.VTLC` (Hao hụt vật tư luân chuyển BPTC), `4.DGTD` (Đánh giá tiến độ hợp đồng), `GHI_CHU` (Đối soát nội bộ BĐH vs Phòng KTTC).
  - Bổ sung công cụ `tools/XacNhanThanhQuyetToan/tao_ho_so_mau.py` để AI tự động nhân bản file mẫu sang thư mục dự án khi bắt đầu soát xét hồ sơ.
  - Chuẩn hóa toàn bộ danh xưng trong agent sang "kỹ sư phụ trách / người dùng" để áp dụng cho mọi máy tính trong công ty.

## [1.5.16] - 2026-11-17
- Hoàn thiện toàn diện giao diện Chat Input chuẩn Claude Desktop & Antigravity 2.0:
  - Menu nút cộng (+) đa cấp (Flyout Submenu): Bổ sung mục "Trình kết nối (Connectors) >" với các công tắc toggle (Python tính toán, Claude in Chrome, project-report-mcp, Google Drive...) và "Plugin & Kỹ năng >" tích hợp ô tìm kiếm cùng danh mục kỹ năng hạ tầng giao thông.
  - Bổ sung nút Thinking Pill (Mức độ suy nghĩ: Cao / Tiêu chuẩn / Tắt) và vòng tròn trạng thái hoạt động (Status Ring spinner) ngay trên thanh đáy Bottom Toolbar.
  - Nút Gửi tròn (Send button) và toàn bộ hàng điều khiển nằm tách biệt ở dòng dưới cùng, tuyệt đối không chèn hay đè lên vùng nhập văn bản.
- Cô lập và sửa triệt để cơ chế lưu Model riêng cho từng phiên làm việc:
  - Khắc phục hiện tượng đổi model ở một phiên làm các phiên khác bị đổi theo: Tách biệt biến model môi trường `provider_env(chosen_model)` với model toàn cục của `.env`, đồng thời chỉ định `effective_model` cho từng lượt chat của session.
  - Sửa hàm chuyển đổi Agent không tự động đóng phiên đang mở nếu đã có lịch sử.
- Thiết lập kho dữ liệu mạng dùng chung - Công ty CP ĐTXD Giao thông Phương Thành:
  - Chuẩn hóa 3 đường dẫn UNC mạng dùng chung trong `server/config.py` và `env.example`: Thư viện KTTC (`\\phuongthanhtranconsin.data.com\12.KỸ THUẬT THI CÔNG`), Kho HĐ Dự án (`HĐ các Dự án`), Kho HĐ Thầu phụ (`Hợp đồng kinh tế - Linh\HỢP ĐỒNG`).
  - Xây dựng module `server/tra_cuu_hop_dong.py` và API `/api/contracts/search`: Tra cứu tức thì (<0.05s) qua 2 file Excel index `TỔNG HỢP.xlsx` và `DANH MỤC HỌP ĐỒNG, PHỤ LỤC HỢP ĐỒNG DỰ ÁN.xls`, tuyệt đối không quét đệ quy tránh treo mạng công ty.
  - Lưu trữ quy định tra cứu vào hệ thống ký ức bền vững `facts/kho-du-lieu-phuong-thanh.md`, `MEMORY.md`, `AGENTS.md` và `CLAUDE.md`.

## [1.5.15] - 2026-11-16
- Chuẩn hóa persona Agent và cơ chế gọi công cụ kiểm toán hố móng CVT:
  - Khắc phục việc Agent tự động xưng hô cố định "anh Nghĩa" trên mọi máy: Loại bỏ việc hardcode tên cá nhân trong `agents/ky-su-kiem-toan-ho-mong-cvt.md` và `agents/xac-nhan-thanh-quyet-toan.md`, chuyển sang cơ chế xưng hô linh hoạt theo kỹ sư phụ trách / người dùng trên máy.
  - Bổ sung chỉ thị bắt buộc trong Agent: Khi người dùng yêu cầu xuất file báo cáo (Excel, HTML), Agent phải trực tiếp thực thi script `python tools/KiemToanHoMongCVT/chay_kiem_toan.py` hoặc dùng công cụ ghi tệp để tạo file thật ra thư mục dự án (`projects/<tên_dự_án>/`), cấm xuất mã thô và bảo người dùng copy dán vào Notepad.
  - Hướng dẫn người dùng khởi tạo **Phiên mới (➕ Phiên mới)** sau khi thêm quyền công cụ `Bash` để AI giải phóng hoàn toàn ngữ cảnh cấm đoán cũ.

## [1.5.14] - 2026-11-16
- Mở khóa toàn diện quyền ghi tệp và thực thi script cho Google Antigravity & OpenAI Codex (Fix write_file permission):
  - Khắc phục triệt để lỗi máy cài mới báo "phiên làm việc bị khóa quyền ghi tệp trực tiếp / write_file bị chặn trên hệ thống" khi yêu cầu xuất tệp HTML hoặc Excel (.xlsx).
  - Tự động bổ sung quyền `Bash` và `Write` vào danh mục `KURO_ALLOWED_TOOLS` mặc định, cho phép AI chạy script Python kiểm toán kỹ thuật và ghi tệp trực tiếp vào thư mục dự án.
  - Tự động gắn cờ `--dangerously-skip-permissions` khi gọi Google Antigravity (`agy`) ở chế độ headless và đặt chế độ `workspace-write` cho Codex khi phiên có quyền ghi tệp hoặc chạy shell.
  - Loại bỏ hoàn toàn câu nhắc cấm đoán ghi file trong system prompt (`cli_prompt`), hướng dẫn AI chủ động tạo tệp báo cáo thật ra đĩa thay vì chỉ xuất mã nguồn thô và bảo người dùng copy dán vào Notepad.

## [1.5.13] - 2026-11-13
- Cô lập và lưu cố định Model AI riêng biệt cho từng phiên làm việc (Session Model Isolation):
  - Khắc phục triệt để lỗi đổi model ở một vị trí khiến các phiên khác bị đổi theo: Model được lưu cố định vào cơ sở dữ liệu SQLite theo từng phiên (`sessions.model`), loại bỏ hiện tượng ghi đè model phiên vào trạng thái toàn cục `active_state.json`.
  - Hiển thị huy hiệu Model (Model Badge) trực quan ngay trên từng thẻ phiên trong danh sách Lịch sử hội thoại ở sidebar, giúp kỹ sư dễ dàng quan sát phiên nào đang dùng mô hình AI nào (Gemini Argon, Claude Opus 5.5, Sonnet,...).
  - Tự động cập nhật và đồng bộ mô hình AI tương ứng giữa thanh Model Pill dưới đáy khung chat, thông tin Model trong Panel Ngữ cảnh (Context Inspector) và cơ sở dữ liệu ngay khi chuyển phiên.
  - Xóa sạch biến model chờ (`pendingSessionModel`) khi mở phiên cũ hoặc sau khi khởi tạo phiên thành công, ngăn ngừa hoàn toàn tình trạng rò rỉ model từ phiên mới sang các phiên đã tồn tại.

## [1.5.12] - 2026-11-13
- Thiết kế lại hoàn toàn khung nhập nội dung chat (Chat Input Box) theo chuẩn hiện đại của Claude Code và Antigravity 2.0:
  - Tách biệt vùng nhập văn bản và hàng công cụ đáy (Bottom Toolbar): Nút gửi tin nhắn tròn bo góc tinh tế nằm ở góc dưới cùng bên phải, không còn bị chèn hay che khuất nội dung gõ phím.
  - Chuyển thanh chọn Model AI xuống đáy khung chat (Model Pill): Cho phép người dùng chuyển đổi mô hình AI riêng biệt cho từng cuộc hội thoại trực tiếp ngay tại vị trí soạn thảo mà không phải nhìn lên góc trên màn hình.
  - Bổ sung nút dấu cộng (+) đa năng: Tích hợp menu đính kèm tệp tin tài liệu (.xlsx, .docx, .pdf, .dwg...), thêm thư mục dự án qua cửa sổ Windows native (`pick_file.ps1`, `pick_folder.ps1`), gọi nhanh danh mục lệnh gạch chéo (/), kiểm tra ngữ cảnh và danh mục 22 kỹ năng chuyên môn.
  - Bổ sung thanh chọn Chế độ thực thi (Mode Pill): Tùy chọn nhanh giữa Tự động (Auto), Lập kế hoạch trước khi làm (Plan Mode) và Bám đuổi mục tiêu bền bỉ (Goal Mode).
  - Nâng cấp bộ đính kèm tệp đa năng: Hỗ trợ đính kèm cả ảnh lẫn tài liệu kỹ thuật, tự động lưu vào `.attachments/` và gắn kèm thông tin vào ngữ cảnh câu hỏi cho AI xử lý.

## [1.5.11] - 2026-11-13
- Khắc phục triệt để lỗi Kuro bị kẹt không phản hồi khi đang xem dở câu trả lời (phải chuyển phiên rồi mở lại mới thấy nội dung):
  - Bổ sung cơ chế phát sự kiện `turn_complete` từ backend mang trọn vẹn toàn bộ câu trả lời (`answer`) sau khi AI sinh xong và lưu vào cơ sở dữ liệu.
  - Tối ưu hóa hiệu năng render giao diện với Throttled Render (`scheduleBotRender` qua `requestAnimationFrame` 60fps), loại bỏ hoàn toàn hiện tượng nghẽn luồng WebView2 (Render Choking) khi nhận dồn dập hàng chục token Markdown mỗi giây.
  - Bổ sung cơ chế WebSocket Heartbeat Ping/Pong (15 giây) định kỳ hai chiều, giữ kết nối thông suốt liên tục khi AI suy nghĩ lâu hoặc chạy script kiểm toán Python mất nhiều thời gian.
  - Tích hợp bộ tự động phục hồi và đồng bộ (Auto-Recovery Sync): nếu giao diện đang ở trạng thái xử lý mà kết nối bị ngắt quãng hoặc quá thời gian chờ, hệ thống tự động kiểm tra và kéo toàn bộ câu trả lời đã lưu về hiển thị ngay lập tức mà không cần người dùng phải bấm chuyển phiên.

## [1.5.10] - 2026-11-13
- Sửa lỗi cú pháp JavaScript gây treo đơ giao diện khởi động: Khắc phục triệt để lỗi Unexpected token trong tệp app.js khiến ứng dụng không tải được danh sách cộng sự, gợi ý câu hỏi nhanh và trạng thái kết nối.
- Nâng cấp số phiên bản cache và Service Worker (v44 / kuro-os-v24) để trình duyệt và WebView2 tự động làm mới mã nguồn, không bị kẹt cache phiên bản cũ.

## [1.5.9] - 2026-11-13
- Khắc phục triệt để lỗi không mở được ứng dụng Desktop Kuro OS trên máy mới tải về:
  - Bổ sung các thư viện Desktop cốt lõi (`pywebview`, `pywin32`, `pythonnet`, `psutil`, `qrcode`, `pillow`) vào `requirements.txt`.
  - Nâng cấp `setup.bat` thông minh: tự động phát hiện mọi biến thể Python trên máy (`py -3.13`, `py -3.12`, `py -3.11`, `py`, `python`), không chặn tiến trình cài đặt nếu người dùng chưa cài Claude Code CLI.
  - Cơ chế tự phục hồi trong `app_desktop.py`: tự động cài bù gói `pywebview` nếu thiếu, tự động mở trên trình duyệt web kèm thông báo hướng dẫn thay vì bị crash ẩn.
- Chuẩn hóa hệ thống kiểm tra và cập nhật phiên bản:
  - Đồng bộ toàn bộ nhãn hiển thị phiên bản tĩnh trên giao diện (`v1.5.9`), chấm dứt triệt để hiện tượng hiển thị nhãn cũ `1.4` gây hiểu lầm.
  - Bổ sung nút "⚡ Cập nhật lại từ GitHub" trong hộp thoại phiên bản, cho phép người dùng chạy lại tiến trình cập nhật mã nguồn và cài thư viện bất cứ lúc nào kể cả khi đang ở bản mới nhất.
  - Bổ sung hộp thoại phản hồi rõ ràng khi nhấp nút "Kiểm tra bản mới trên GitHub" để người dùng nắm rõ tình trạng cập nhật của máy.

## [1.5.8] - 2026-11-12
- Kích hoạt tính năng xem trước trực tiếp toàn bộ các tệp và tài nguyên trong Panel Ngữ cảnh:
  - Tệp bộ nhớ (Memory files): Nhấp chuột trực tiếp vào bất kỳ tệp bộ nhớ nào (`CLAUDE.md`, `AGENTS.md`, `MEMORY.md`, `KE-HOACH.md`...) để mở ngay hộp thoại Modal xem trước nội dung tài liệu định dạng Markdown hoàn chỉnh.
  - Kỹ năng chuyên môn (Skills): Nhấp chuột vào từng kỹ năng để mở tệp hướng dẫn nghiệp vụ chuẩn (`SKILL.md`).
  - Tác nhân AI (Agents): Nhấp chuột vào từng kỹ sư chuyên môn để xem nhanh tệp định nghĩa vai trò và persona (`agents/*.md`).
  - Kết quả đầu ra (Artifacts): Nhấp chuột để xem trước tệp văn bản hoặc thẻ thông tin mở tệp bằng phần mềm chuyên dụng (Excel, Word, AutoCAD, PDF...).
- Mở rộng phạm vi tìm nạp tệp tin an toàn (`resolve_fs_target`): Cho phép API `/api/fs/file`, `/api/fs/open`, `/api/fs/reveal` truy xuất liền mạch cả thư mục dự án (workspace), thư mục gốc hệ thống (ROOT) và kho tri thức bộ não (BRAIN).

## [1.5.7] - 2026-11-12
- Nâng cấp Panel Ngữ cảnh (Context Breakdown) chuẩn phong cách Claude Code: Chuyển đổi các mục đếm tĩnh thành danh mục Accordion (thu gọn/mở rộng `▸` / `▾`) kèm badge số lượng thực tế.
- Bóc tách chi tiết từng thành phần ngữ cảnh:
  - Công cụ MCP & Hệ thống (MCP & System Tools): Hiển thị chi tiết từng công cụ (`kuro · tinh_python`, `system · Read`, `system · Write`, `system · Edit`, `system · Glob`, `system · Grep`, `system · Bash`, `system · WebSearch`, `system · WebFetch`...) kèm số token thực tế của từng công cụ.
  - Tệp bộ nhớ (Memory files): Quét và hiển thị chi tiết từng tệp bộ nhớ (`CLAUDE.md`, `AGENTS.md`, `MEMORY.md`, `KE-HOACH.md`...) kèm số token thực tế và hỗ trợ nhấp chuột để xem trước nhanh tệp tin.
  - Năng lực chuyên môn (Skills): Liệt kê đầy đủ 22 kỹ năng chuyên môn hạ tầng (Biện pháp thi công, BIM tự động hoá, Kiểm toán hố móng...) kèm số token thực tế từ nội dung SKILL.md.
  - Tác nhân tùy chỉnh (Agents): Liệt kê chi tiết 13 kỹ sư AI chuyên môn kèm số token persona thực tế.
- Khắc phục triệt để việc hardcode số liệu thống kê: Mọi bộ đếm, biểu đồ phân bổ token (Progress Bar) và tỷ lệ sử dụng ngữ cảnh đều được tính toán tự động và đồng bộ thời gian thực theo đúng phiên làm việc hiện tại.

## [1.5.6] - 2026-11-12
- Tối ưu giao diện thanh công cụ Cây thư mục: Ẩn các nút Tạo tệp và Tạo thư mục trên thanh tiêu đề để giao diện gọn gàng, thoáng mắt. Các thao tác Tạo tệp mới, Tạo thư mục mới, Đổi tên, Xóa, Sao chép, Dán vẫn được giữ nguyên đầy đủ trong Menu chuột phải (Context Menu).

## [1.5.5] - 2026-11-12
- Tìm kiếm đệ quy toàn bộ cây thư mục dự án (Recursive File Search): Nâng cấp ô tìm kiếm trong tab Cây thư mục để quét sâu vào mọi thư mục con, hiển thị danh sách kết quả trực quan kèm đường dẫn chi tiết và đánh dấu từ khóa khớp.
- Mở tệp tin bằng phần mềm chuyên dụng trên Windows: Double-click vào bất kỳ tệp tin nào (hoặc bấm nút "Mở trên Windows") để tự động khởi chạy bằng phần mềm mặc định trên máy tính (Microsoft Excel cho .xlsx, Word cho .docx, AutoCAD cho .dwg/.dxf, Adobe Acrobat cho .pdf...).
- Thẻ thông tin tệp chuyên dụng (Binary File Card): Khắc phục triệt để hiện tượng hiển thị ký tự mã nhị phân khi xem trước tệp Excel/Word/CAD. Thay thế bằng giao diện thẻ đẹp mắt kèm nút mở trực tiếp và mở thư mục trong Explorer.
- Bộ công cụ quản lý tệp tin chuẩn Windows ngay trên giao diện: Hỗ trợ tạo tệp mới, tạo thư mục mới, sao chép (Copy), dán (Paste), đổi tên (Rename - F2), xóa tệp/thư mục (Delete) qua cả Menu chuột phải (Context Menu) và thanh công cụ tiện ích.

## [1.5.4] - 2026-11-12
- Thanh vạch điều hướng câu hỏi (Message Ticks Rail): Hiển thị các vạch tick trên mép phải thanh cuộn đánh dấu câu hỏi của người dùng. Rê chuột vào sẽ hiện popover danh sách 15 câu hỏi xung quanh vị trí xem, bấm vào để cuộn nhanh và nháy sáng câu hỏi (theo phong cách Javis OS).
- Nút cuộn nhanh xuống cuối (Scroll to Bottom): Tự động hiển thị nút tròn khi người dùng cuộn lên xem lịch sử trao đổi, bấm vào để lướt ngay xuống tin nhắn mới nhất.
- Chọn Model AI riêng biệt cho từng cuộc hội thoại (Per-Session Model): Cho phép đổi model độc lập cho từng phiên chat mà không làm ảnh hưởng đến các phiên chat khác hay cấu hình chung toàn cục.
- Dán ảnh trực tiếp từ bộ nhớ tạm (Clipboard Image Paste): Hỗ trợ nhấn Ctrl+V khi vừa chụp ảnh màn hình (Snipping Tool, Win+Shift+S) hoặc kéo thả ảnh vào khung chat. Tự động lưu an toàn vào thư mục `.attachments/` của dự án, hiển thị thumbnail xem trước và đính kèm đường dẫn cho AI phân tích.

## [1.5.3] - 2026-11-12
- Bổ sung tính năng sao chép và dán (copy/paste) file vào khung chat chuẩn phong cách Claude Code: Khi copy file trong Windows Explorer (Ctrl+C), nhấn Ctrl+V vào khung chat sẽ tự động điền đường dẫn tuyệt đối của file (tự động bao nháy kép nếu tên file có khoảng trắng).
- Hỗ trợ copy cùng lúc nhiều file và kéo thả (drag & drop) file từ Windows Explorer vào khung chat.
- Tích hợp cầu nối đọc Clipboard Windows (CF_HDROP) qua DesktopApi và API nội bộ `/api/clipboard/files`.

## [1.5.2] - 2026-11-12
- Chuẩn hóa luồng khởi động lại sau khi cập nhật: Luôn tự động mở lại ứng dụng Desktop native (`app_desktop.py`), khắc phục triệt để việc mở nhầm sang trình duyệt web (`127.0.0.1:7788`).
- Cập nhật kuro.vbs và cap-nhat.bat ưu tiên chạy ứng dụng Desktop native qua `pythonw.exe`.

## [1.5.1] - 2026-11-12
- Tích hợp Agent Xác nhận thanh quyết toán thầu phụ và đội thi công (nhóm Quản lý & Hồ sơ).
- Bổ sung công cụ kiểm tra sản phẩm đầu ra `tools/kiem_tra_san_pham.py`.
- Tối ưu biểu tượng giao diện và bộ 3 câu hỏi gợi ý nhanh (Quick Prompts) chuyên môn thanh quyết toán trên Dashboard.
- Nâng cấp cơ chế thông báo cập nhật, tự động hiển thị mô tả phiên bản từ GitHub.

## [1.5.0] - 2026-11-11
- Nâng cấp nhận diện logo và biểu tượng ứng dụng chuẩn trên Taskbar và Desktop.
- Cải tiến cây thư mục và danh sách dự án gần đây.
- Bổ sung Agent Kiểm toán hố móng mố trụ cầu và cống thoát nước.
