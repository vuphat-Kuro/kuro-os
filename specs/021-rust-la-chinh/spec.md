# Đặc tả 021: Rust là chính, Python thu hẹp

Ngày: 01/01/2027. Trạng thái: **GĐ 1, 2, 3 đã làm xong trong mã (01/01/2027), chưa đẩy lên GitHub, chờ anh Phát thử. GĐ 4 chưa làm, chờ quyết định (mục 7).**
Yêu cầu: anh Phát và anh Nghĩa đã họp thống nhất: "kiểm tra các phần khác chuyển sang Rust, hạn chế Python lại".
Đặc tả này thay kết luận "giữ Python: chuyển không nhanh hơn" của specs/018 cho phần máy chủ.

## 1. Vì sao (đo ngày 01/01/2027 trên máy anh Phát)

Anh Phát báo mở Kuro vào vỏ Rust bị chậm. Lần mở thật lúc 16:13, máy mới bật được 5 phút:

| Mốc | Giờ | Ghi chú |
|---|---|---|
| Cửa sổ Rust hiện | 16:13:12 | nhanh như thiết kế |
| Máy chủ Python sẵn sàng | 16:13:23 | **chờ khoảng 10 giây**, lúc máy ấm chỉ 1 giây |
| Trang có dữ liệu | 16:13:25 | |

- Cửa sổ là Rust nhưng mọi thứ trong cửa sổ vẫn chờ Python: trang, danh sách phiên, cài đặt đều do máy chủ Python trả.
- Mỗi lần bật, Python nạp 864 tệp, trong đó 28 tệp nhị phân nặng 22 MB. Máy mới bật thì Windows Defender soát lại từng tệp.
  Riêng thư viện gọi Claude kéo theo 252 tệp, 14 MB. Thư viện ảnh 2,9 MB cũng nạp dù chưa dùng.
- Trang còn tải 5 tệp từ Internet (phông chữ Google, marked, dompurify, katex) và chặn vẽ cho tới khi tải xong:
  lần mở đầu trên một máy mất thêm 2,3 giây; mỗi ngày lần mở đầu mất thêm 0,4 giây; mạng bị chặn thì trang trắng lâu hơn.
- Đường mở hiện nay: biểu tượng -> `kuro.vbs` -> Python (`app_desktop.py`, `chon_vo.py`) -> `kuro-vo.exe`. Python đứng trước cả vỏ Rust.
- Không dựng lại được tình huống "máy vừa bật" nếu không khởi động lại máy, nên con số 10 giây là đọc từ giờ ghi tệp, không phải đo lặp lại.

## 2. Kiểm kê (dòng mã, 01/01/2027)

Python 18.286 dòng, Rust 2.869 dòng, trang web (JavaScript) 10.233 dòng.

| Nhóm | Tệp Python | Dòng | Hướng |
|---|---|---|---|
| Đường mở, chọn vỏ | `kuro.vbs`, `chon_vo.py`, phần đầu `app_desktop.py` | ~200 | **Chuyển** (GĐ 1) |
| Phục vụ trang, kiểm tra thiết bị | phần đầu `main.py` | ~300 | **Chuyển** (GĐ 1) |
| API chỉ đọc lúc mở: cài đặt, dự án, phiên, cây tệp, skill, cộng sự, phiên bản, thông báo | `main.py`, `store.py`, `config.py`, `workspace_rules.py` | ~2.000 | **Chuyển** (GĐ 2) |
| Ghi phiên, sổ tay, bộ não, giao việc, lịch, Telegram | `store.py`, `so_tay.py`, `bo_nao.py`, `giao_viec.py`, `scheduler.py`, `telegram.py` | ~2.400 | **Chuyển** (GĐ 3) |
| Cập nhật Kuro | `update.py`, `updater.py` | 628 | **Chuyển** (GĐ 3): cập nhật được cả khi Python hỏng |
| Plugin, kho skill | `goi.py`, `kho.py` | 1.371 | **Chuyển** (GĐ 3) |
| Gọi Codex, Antigravity, AI qua cổng OpenAI | `cli_engines.py`, `model_free.py`, `tiet_kiem.py`, `dinh_tuyen.py` | 2.297 | **Chuyển sau** (GĐ 4), phải đo lại từng bộ não |
| Gọi Claude | `engine.py`, `calc.py` | 1.770 | **Giữ**: hãng chỉ có thư viện Python và TypeScript |
| Luật cấm xoá trên kho mạng | `config.py`, `agy_chan_xoa.py`, `workspace_rules.py` | - | **Giữ một chỗ** ở Python cho tới khi có quyết định riêng |
| OCR, trích chữ PDF, Word/Excel chạy ẩn, `tinh_python`, mã của skill | `doc_pdf.py`, `office_an.py`, `khoi_luong.py`... | ~1.500 | **Giữ**: thư viện chuyên môn chỉ có bản Python |
| Vỏ cửa sổ Python (đường lui) | `app_desktop.py` | 1.974 | Giữ làm đường lui, không phát triển thêm |
| Trang web | `dashboard/*.js` | 10.233 | Giữ JavaScript: chạy trong trình duyệt, không đổi sang Rust được |

Kết luận thẳng: **không bỏ hẳn Python được**. Đích là Python chỉ còn làm 3 việc: gọi Claude, giữ luật an toàn, chạy công cụ chuyên môn.
Khi đó Kuro mở, xem lại phiên cũ, đổi cài đặt, cập nhật đều không cần chờ Python.

## 3. Yêu cầu

- **Y1. Mở nhanh cả khi máy vừa bật.** Giao diện Kuro hiện và bấm được mà không chờ Python. Python bật ngầm phía sau.
- **Y2. Một cửa vào.** Cửa sổ Kuro tự trả trang và các câu hỏi đã chuyển, phần chưa chuyển thì Python trả.
  Địa chỉ trang giữ nguyên `http://127.0.0.1:7788` để không mất cài đặt đã lưu trong trang.
  *(Sửa 01/01/2027 khi làm GĐ 1: bản đầu ghi "`kuro-vo.exe` nghe cổng rồi chuyển tiếp cho Python". Đã bỏ cách đó vì Python sẽ thấy
  mọi máy gọi tới đều là "máy này", làm hỏng kiểm tra thiết bị lạ ở Y3. Thay bằng: vỏ chặn yêu cầu ngay trong cửa sổ của nó, không mở
  cổng nào. Điện thoại và trình duyệt vẫn nói thẳng với Python như cũ.)*
- **Y3. An toàn không lùi.** Kiểm tra thiết bị lạ, mã QR điện thoại, chặn trang web khác gửi lệnh: giữ đúng như hiện nay.
  Python vẫn phải biết địa chỉ thật của máy gọi tới. Luật cấm xoá trên kho mạng vẫn chỉ quyết ở một chỗ.
- **Y4. Đúng số trước.** Mỗi API chuyển sang Rust phải trả kết quả giống hệt bản Python trên dữ liệu thật trước khi thay.
- **Y5. Luôn có đường lui.** Phần Rust hỏng thì Kuro vẫn mở được bằng đường cũ. Không máy nào phải cài Rust.
- **Y6. Mọi máy, mọi bộ não.** Claude, Codex, Antigravity, OpenRouter, FreeLLMAPI đều chạy như trước sau mỗi giai đoạn.
- **Y7. Đo được trên máy thật.** Vỏ Rust ghi các mốc mỗi lần mở vào `state/vo-khoi-dong.log` (bật, hiện cửa sổ, trang hiện, Python sẵn sàng)
  để biết máy nào chậm ở khâu nào, không phải đoán.

## 4. Giai đoạn

| GĐ | Làm gì | Xong thì |
|---|---|---|
| 1. Mở nhanh | Nhật ký mốc mở (Y7). Vỏ Rust tự trả trang, chuyển tiếp phần còn lại cho Python. Biểu tượng chạy thẳng vỏ Rust. 5 tệp Internet không còn chặn trang. Python nạp muộn thư viện Claude và thư viện ảnh | Thấy giao diện Kuro trong 1 giây kể cả máy vừa bật; gửi câu hỏi được khi Python sẵn sàng |
| 2. Xem không cần Python | Các API chỉ đọc lúc mở chuyển sang Rust | Mở Kuro, xem phiên cũ, cây tệp, cài đặt khi Python chưa lên |
| 3. Quản lý không cần Python | Ghi phiên, cập nhật, plugin, lịch, Telegram | Python hỏng vẫn cập nhật và sửa được Kuro |
| 4. Bộ não ngoài Claude | Codex, Antigravity, cổng OpenAI chạy từ Rust | Dùng các bộ não đó không cần Python |

Mỗi giai đoạn đo trước và sau. *(01/01/2027: anh Phát dặn làm liền các giai đoạn, không đẩy lên GitHub, xong hết anh kiểm tra rồi mới đẩy.)*

## 5. Tiêu chí nghiệm thu GĐ 1

- TC1. Máy vừa khởi động lại, mở Kuro: giao diện Kuro (không phải màn hình chờ) hiện trong 1,5 giây. Anh Phát thử, đọc số trong `state/vo-khoi-dong.log`.
- TC2. Máy ấm: trang dùng được không chậm hơn hiện nay (1,8 giây).
- TC3. Rút mạng rồi mở Kuro: trang vẫn hiện đủ, chữ và công thức vẫn đúng.
- TC4. Điện thoại quét mã QR vẫn vào được; máy lạ trong mạng vẫn bị chặn.
- TC5. Đủ bộ test hiện có đạt. Đóng Kuro không sót tiến trình.
- TC6. Cập nhật tự động khi mở vẫn chạy.

## 6. Rủi ro biết trước

- Tải 5 tệp thư viện về đặt trong Kuro cần anh Phát đồng ý (tệp tải từ Internet).
- Chuyển tiếp kết nối mà vẫn giữ được địa chỉ thật của máy gọi (Y3) là phần khó nhất của GĐ 1, phải thiết kế trong kế hoạch.
- Tệp `kuro-vo.exe` sẽ to lên (đọc cơ sở dữ liệu phiên cần thêm thư viện). Mức trần vẫn 10 MB như specs/016.
- GĐ 2 trở đi có hai nơi cùng đọc ghi `kuro.db`: phải chia rõ nơi nào được ghi.

## 7. Kết quả (01/01/2027, bản 1.12.0, chưa đẩy)

Số đo trên máy anh Phát, cổng thử 7799, thư mục state tạm. Nguồn: `state/vo-khoi-dong.log` của lần thử.

### GĐ 1. Mở nhanh: xong

| Tình huống | Trước | Sau |
|---|---|---|
| Máy ấm: trang Kuro hiện | 1,8 - 2,2 giây | 0,49 - 0,66 giây |
| Máy ấm: gửi câu hỏi được (Python lên) | 1,8 - 2,2 giây | 0,9 - 1,5 giây |
| Python lên chậm 6 giây (giả lập máy vừa bật): trang Kuro hiện | sau 7 - 10 giây, trước đó chỉ có màn hình chờ | 0,6 giây |

- Vỏ tự trả trang: `vo/src/tra_trang.rs`. Nhật ký mốc: `vo/src/moc.rs`. Biểu tượng chạy thẳng vỏ: `vo/src/mo.rs`, `vo/src/loi_tat.rs`.
- 5 tệp thư viện và phông chữ nằm trong `dashboard/vendor/` (nguồn và mã băm ở `dashboard/vendor/NGUON.txt`), trang không gọi Internet nữa.
- Python nạp muộn thư viện Claude và thư viện ảnh: `server/nap_muon.py`. `import main` 0,81 giây còn 0,48 giây.
- Chưa kiểm được ở đây: TC1 (phải khởi động lại máy thật rồi đọc `state/vo-khoi-dong.log`), TC4 trên điện thoại thật (phần kiểm tra thiết bị
  của Python không sửa dòng nào, test của nó đạt), TC6 với một bản cập nhật thật.
- Giới hạn biết trước: dọn máy chủ cũ còn treo cổng (`_nha_cong`) chưa chuyển, gặp thì trình mở giao lại cho đường Python cũ. Vỏ chỉ tự sửa
  lối tắt "Kuro OS" khi thư mục state là mặc định. `kuro.vbs` và `tao-loi-tat.ps1` giữ nguyên làm đường lui cho máy chặn tệp `.exe`.

### GĐ 2. Xem không cần Python: xong, trừ phần Cài đặt

Khi Python chưa lên, vỏ tự trả 8 câu hỏi chỉ-đọc cho cửa sổ của nó (`vo/src/api.rs`): nhóm, phiên bản, dự án đang mở, cộng sự, cây tệp
(cấp đầu), danh sách phiên, tin nhắn của một phiên, thông tin một phiên. Python lên rồi thì mọi câu hỏi lại do Python trả.

- Luật: trả ĐÚNG như Python, hoặc không trả để Python trả (khi Python sẽ phải ghi tệp, hỏi mạng, báo lỗi, hoặc vỏ không chắc).
  Vỏ không ghi gì vào `kuro.db`: vẫn chỉ một nơi ghi là Python (rủi ro thứ 4 ở mục 6 không xảy ra).
- Y4: `tests/test_vo_api.py` so từng câu trả lời với Python trên cùng dữ liệu (20 địa chỉ, 15 kiểu hồ sơ cộng sự lạ, 21 trường hợp vỏ phải im).
  So thêm một lần trên dữ liệu thật của máy anh Phát: 12 câu hỏi giống hệt.
- Đo: Python chậm 6 giây thì 12 phiên, 24 cộng sự, cây tệp và tin nhắn của phiên đang mở vẫn hiện ở 0,6 giây. Vỏ trả mỗi câu 1 - 7 ms.
- Yêu cầu khác tới máy chủ trong lúc đó (kể cả gửi câu hỏi) vỏ giữ lại, Python lên thì thả đi: không mất, không báo lỗi.
- **Không chuyển:** Cài đặt (`/api/settings`), danh sách skill, thông báo, thống kê token, hạn mức. Cài đặt dựa trên bảng các bộ não trong
  `config.py` và việc dò phần mềm trên máy; chép sang Rust là có hai bảng phải sửa cùng lúc. Các phần này hiện khi Python lên (khoảng 1 giây).
- Tệp vỏ to lên 1,71 MB thành 2,97 MB vì kèm bộ đọc SQLite. Trần 10 MB.

### GĐ 3. Quản lý không cần Python: xong phần cập nhật và sửa, các phần còn lại không chuyển

Đích của giai đoạn ("Python hỏng vẫn cập nhật và sửa được Kuro") đã đạt:

- Màn hình lỗi của vỏ có thêm nút **Cập nhật và sửa Kuro** (`vo/src/sua.rs`): cất tệp người dùng đã sửa, kéo bản mới, trả lại tệp, cài lại
  thư viện Python, rồi bật lại máy chủ. Cùng các bước với `server/updater.py` nhưng không cần Python của Kuro chạy được.
  Gõ tay cũng được: `vo\kuro-vo.exe sua`.
- Mất mạng thì vẫn cài lại thư viện rồi bật lại. Bộ tự cập nhật của Kuro đang chạy dở thì nút này không chen vào.
- Kiểm: `tests/test_vo_sua.py` trên kho Git giả (kéo bản mới, giữ tệp đã sửa, xung đột thì dùng bản mới và còn bản sao lưu trong
  `git stash list`, mất mạng không hỏng gì). Thử thật trên một bản Kuro giả thiếu thư viện: bấm nút, 1,4 giây sau Kuro lên lại.
- Chưa thử trên một máy hỏng thật và với kho GitHub thật.

**Không chuyển: ghi phiên, plugin, lịch, Telegram.** Lý do:
- Vỏ không mở cổng (Y2 đã sửa), nên điện thoại và Telegram vẫn phải vào Python. Chuyển các việc này sang Rust là có hai bản cùng một việc.
- Ghi phiên ở hai nơi là hai chương trình cùng ghi `kuro.db`: rủi ro mất tin nhắn, trong khi người dùng không nhanh hơn (Python lên sau 1 giây).
- Lịch và Telegram đều kết thúc bằng một lượt hỏi AI, việc đó nằm ở Python. Plugin là mã Python, cài xong cũng phải chạy bằng Python.

### GĐ 4. Bộ não ngoài Claude chạy từ Rust: CHƯA LÀM, cần anh Phát và anh Nghĩa quyết

Không làm trong đợt này vì ba vướng mắc thật, không phải vì thiếu thời gian:

1. **Luật cấm xoá trên kho mạng.** Với Codex, Antigravity và AI qua cổng OpenAI, chính Kuro (Python) chạy công cụ ghi/xoá tệp và chặn xoá
   trên kho công ty. Chuyển vòng chạy công cụ sang Rust thì hoặc phải chép luật sang Rust (trái Y3: luật chỉ quyết ở một chỗ), hoặc mỗi
   công cụ vẫn gọi về Python (không bớt được Python).
2. **Không kiểm được bằng lượt thật.** Tài khoản Antigravity đang bị Google khoá. Codex và OpenRouter tốn tiền của anh Phát. Viết lại
   khoảng 2.300 dòng (`cli_engines.py`, `model_free.py`, `tiet_kiem.py`, `dinh_tuyen.py`) mà không chạy lượt thật là trái Y4 và Y6.
3. **Lợi ích nhỏ.** Ở các bộ não này thời gian chờ là của AI, không phải của Python (đã đo ở specs/018).

Hai lối đi: (a) bỏ GĐ 4, coi 021 xong ở GĐ 3; (b) làm GĐ 4 thành dự án riêng, trước đó quyết chuyển luật cấm xoá sang Rust làm chỗ duy nhất
và cấp tài khoản thử cho từng bộ não. Em đề nghị (a).
