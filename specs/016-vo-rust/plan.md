# Kế hoạch kỹ thuật: Vỏ cửa sổ Kuro viết bằng Rust

**Đặc tả**: `spec.md` (anh Phát duyệt 31/12/2026) | **Trạng thái**: anh Phát duyệt 31/12/2026

## 1. Đã thử khả thi (31/12/2026, máy anh Phát, bản thử ngoài repo)

Cửa sổ Rust tối thiểu: hiện màn hình chờ, bật máy chủ Kuro thật bằng Python, máy chủ sẵn sàng thì mở trang Kuro.

| Mốc tính từ lúc chạy tệp | Lần 1 (máy chưa nạp sẵn) | Lần 2 | Lần 3 |
|---|---|---|---|
| Màn hình chờ hiện ra | 0,88 giây | 0,37 giây | 0,38 giây |
| Máy chủ Python sẵn sàng | 6,8 giây | 1,6 giây | 1,6 giây |
| Trang Kuro tải xong | 7,8 giây | 2,4 giây | 1,8 giây |

- Tệp chạy 0,6 MB, dựng từ đầu mất 48 giây. Bản đủ tính năng sẽ lớn hơn, mức trần vẫn là 10 MB (TC4).
- Trang nhớ được dữ liệu qua các lần tắt mở (thử bằng mã ngẫu nhiên, 3 lần mở ra cùng một mã).
- Lệnh trang gửi về có kèm địa chỉ nguồn, nên lọc được trang lạ (Y4).

### Kết quả Giai đoạn 0 (31/12/2026, `vo/do_vo.py`, 5 lần xen kẽ, cổng 7799, `state` tạm)

| Mốc | Vỏ Python: trung vị (chậm nhất) | Vỏ Rust: trung vị (chậm nhất) |
|---|---|---|
| Thấy khung cửa sổ | 3,92 giây (6,47) | 0,15 giây (0,41) |
| Màn hình chờ vẽ xong | không có | 0,71 giây (1,49) |
| Trang Kuro dùng được | 5,45 giây (8,24) | 3,93 giây (4,70) |
| Bộ nhớ riêng, không tính WebView2 | 852 MB (581 - 1.134) | 537 MB (326 - 1.048) |
| Bộ nhớ WebView2 | 432 MB | 410 MB |

- TC1, TC2 đạt. TC4 đạt (0,6 MB). TC6 đạt ở cả hai vỏ.
- TC3 đạt theo trung vị nhưng số dao động rất mạnh vì máy chủ tự mở chương trình AI lúc khởi động; đo thêm 3 lần nữa
  vỏ Rust ra 880 - 1.060 MB. KHÔNG kết luận vỏ Rust tốn ít bộ nhớ hơn.
- TC5: bấm X và giết vỏ đột ngột (3 lần) đều không sót tiến trình trong 5 giây. Riêng một lần bấm X trước đó còn 2 tiến
  trình sau 5 giây, chưa rõ là gì, hơn 10 lần sau không lặp lại. Theo dõi tiếp ở T109.
- Phép đo chạy thẳng tệp Rust, chưa qua lớp chọn vỏ (R2), lớp này thêm khoảng 0,05 giây.
- Thư mục dựng `vo/target/` nặng gần 400 MB (bản phát hành), 900 MB nếu dựng cả bản thử: `vo/dung.py` tự dọn sau khi dựng.

### Đo lại sau Giai đoạn 1 (31/12/2026)

Mở qua `app_desktop.py` như người dùng, gồm cả lớp chọn vỏ. 4 lần xen kẽ, trung vị (lần chậm nhất).

| | Vỏ Python | Vỏ Rust |
|---|---|---|
| Thấy cửa sổ (TC1) | 3,26 s (6,91) | 0,25 s (3,05) |
| Trang dùng được (TC2) | 4,90 s (9,12) | 3,12 s (4,05) |
| Bộ nhớ vỏ + máy chủ (TC3), đo lại 3 lần sau Giai đoạn 2 | 158 MB (159) | 101 MB (102) |
| Tệp chạy (TC4) | - | 0,6 MB |

- Lần chậm nhất 3,05 s là lần đầu chạy tệp vừa chép, các lần sau 0,2 - 0,3 s. Mỗi khi có bản vỏ mới sẽ chậm một lần như vậy.
- Các số bộ nhớ đo trước đó (kể cả bảng Giai đoạn 0) SAI vì tính lẫn `agy` chạy tạm lúc mở Kuro để hỏi hạn mức (200 - 500 MB).
  `do_vo.py` nay chỉ tính vỏ và máy chủ. WebView2 tính riêng: Python 440 MB, Rust 404 MB.
- TC5 (nút X và giết vỏ), TC6, TC7, TC8, TC9 đạt. TC8 thử trên bản sao Kuro với kho git giả. TC5 chưa thử lúc AI đang trả lời.

### Chat nhỏ (Giai đoạn 2, 31/12/2026)

- Chạy cùng một kịch bản chuột và phím thật trên hai vỏ: đổi lớn - nhỏ, kéo, đổi cỡ 8 cạnh, tự mờ, F5, nhấp đúp, Alt+K.
  Kết quả giống nhau. Alt+K 24 lần với thời gian giữ phím khác nhau: 0 lần sai.
- Vị trí chỉ ghi khi đổi chế độ và khi đóng cửa sổ (vỏ Python ghi sau mỗi lần kéo). Vỏ bị giết ngang thì mất vị trí vừa kéo.
- Máy chủ chết lúc đang ở chat nhỏ thì cửa sổ về cỡ lớn, vì màn hình lỗi không có nút phóng to.
- Thêm `serde_json` để đọc ghi tệp cài đặt mà không làm mất phần của pet; Giai đoạn 3 cũng cần.

## 2. Các quyết định

**R1. Thư viện: `tao` (cửa sổ) + `wry` (WebView2), không dùng Tauri trọn bộ.** Kuro đã có máy chủ, trang và cách cập
nhật riêng nên không cần phần còn lại của Tauri. Bản Tauri 3 cũng mới ở mức thử nghiệm. `wry` là lõi của Tauri, dùng
WebView2 có sẵn của Windows như vỏ hiện tại. Lệnh Windows (thanh tiêu đề, phím tắt, độ mờ, clipboard) gọi qua thư viện
`windows` của Microsoft.

**R2. `app_desktop.py` là nơi chọn vỏ.** Hiện có sáu chỗ mở Kuro (`kuro.vbs`, `run.bat`, `run-app.bat`, `cap-nhat.bat`,
`tao-loi-tat.ps1`, `server/updater.py`), tất cả đều gọi tệp này. Thêm một đoạn ở đầu: `KURO_VO=rust` và có tệp Rust thì
mở vỏ Rust, không thì chạy như cũ. Sáu chỗ kia giữ nguyên. Lớp này thêm khoảng 0,05 giây (đo 6 lần, trung vị).

**R3. Đường lui tự động.** Đoạn chọn vỏ chờ vỏ Rust báo "cửa sổ đã hiện", tối đa 8 giây. Không thấy báo, hoặc vỏ Rust tự
tắt vì lỗi, thì tắt vỏ Rust và mở vỏ Python, ghi lý do vào `state/vo-rust.log`.

**R4. Chạy bản sao, không chạy tệp trong repo.** Windows khoá tệp đang chạy nên `git pull` sẽ hỏng. Đoạn chọn vỏ chép
`vo/kuro-vo.exe` sang `state/vo/` rồi chạy bản sao, tên có mã nội dung để bản mới không đè bản đang mở. Bản cũ được
dọn ở lần mở sau.

**R5. Máy chủ là tiến trình con, nằm trong Job của Windows.** Vỏ chạy `pythonw server/main.py`, là cách chạy không cửa sổ
đã có sẵn. Job đặt "tắt khi đóng" nên vỏ chết kiểu gì thì máy chủ và AI con cũng tắt. Job phải cho phép tách ra (cờ
`BREAKAWAY_OK`, như `server/winproc.py`), vì bộ cập nhật cần sống sau khi Kuro tắt. Nhật ký máy chủ ghi
ra `state/vo-may-chu.log`, màn hình lỗi đọc mấy dòng cuối của tệp này.

**R6. Một Kuro duy nhất.** Mở lần hai thì đưa cửa sổ đang mở lên trước rồi thoát. Riêng khi vỏ đang mở đã mất máy chủ (bộ
cập nhật vừa tắt nó) thì vỏ cũ tự đóng, vỏ mới thay vào. *Đổi khi làm: bỏ cờ `--thay-the`*, vì lúc cập nhật thì bộ cập
nhật đang chạy là bản cũ, chưa biết cờ mới; cách này không cần sửa `server/updater.py`.

**R7. Trang không phải sửa.** Vỏ chèn sẵn đối tượng `window.pywebview.api` có đúng 14 lệnh, cùng tên và kiểu trả về, rồi
phát sự kiện `pywebviewready`. *Ngoại lệ: `get_clipboard_files` không khai báo*, trang tự hỏi `/api/clipboard/files`, cùng hàm Python. Lệnh chạy ở luồng riêng, không làm đứng cửa sổ. Lệnh chưa làm ở giai đoạn đó thì
KHÔNG khai báo, vì trang đã tự ẩn tính năng khi thiếu lệnh; phải kiểm lại từng chỗ trang gọi.

**R8. Chỉ nhận lệnh từ trang Kuro.** So địa chỉ nguồn đúng bằng `http://127.0.0.1:<cổng>`. Khung nhúng chứa HTML do AI
viết có nguồn khác nên bị từ chối. Liên kết ra ngoài mở bằng trình duyệt mặc định.

**R9. Nhớ cài đặt của trang.** Dữ liệu trang để ở `state/webview/`. Máy chủ đã đặt `no-store` cho trang, sẽ kiểm trên cả
`app.js` để cập nhật xong không dính bản cũ. Vỏ Python sửa trước bằng hai tham số của `pywebview`: tắt chế độ riêng tư và
đặt cùng kiểu thư mục, nhưng tên khác (`state/webview-py/`) để hai vỏ không tranh khoá của nhau.

**R10. Tệp chạy để trong repo**: `vo/kuro-vo.exe`, kèm mã nguồn trong `vo/`. Chỉ dựng lại khi mã vỏ đổi. Có test so mã
nguồn với tệp chạy để không ai sửa mã mà quên dựng lại.

**R11. Pet tính sau.** Vẽ và động tác nằm ở `dashboard/pet.js`; vỏ chỉ dựng cửa sổ trong suốt và chuyển sự kiện. Viết kế
hoạch chi tiết khi tới Giai đoạn 3.

## 3. Tệp thêm và sửa

| Tệp | Việc |
|---|---|
| `vo/Cargo.toml`, `vo/Cargo.lock`, `vo/src/*.rs` | Mã vỏ: `main` (vòng lặp), `may_chu` (tiến trình, Job), `cau_noi` (14 lệnh), `cua_so` (Windows) |
| `vo/src/chat_nho.rs` | Chat nhỏ: tính vị trí, cỡ, độ mờ; đọc ghi `state/floating_window.json` chung với vỏ Python |
| `vo/cho.html` | Màn hình chờ và màn hình báo lỗi |
| `vo/dung.py` | Chạy test, dựng, chép ra `vo/kuro-vo.exe`, dọn `vo/target/` |
| `vo/kuro-vo.exe` | Tệp chạy cho các máy không có Rust |
| `server/chon_vo.py` | Chọn vỏ và đường lui (R2-R4) |
| `app_desktop.py` | Gọi lớp chọn vỏ; nhớ cài đặt trang (R9) |
| `env.example`, `.gitattributes`, `CHANGELOG.md` | `KURO_VO=python`; `*.exe binary` |
| `tests/test_vo.py` | Test phần chọn vỏ, đường lui, mã nguồn khớp tệp chạy |

## 4. Cách kiểm

- Test tự động cho phần Python; `cargo test` cho phần đọc cổng, lọc nguồn lệnh, đọc phản hồi `/health`.
- Thử thật trên cổng 7799 với thư mục `state` tạm, không đụng dữ liệu của anh.
- Đo TC1-TC3 bằng một tập lệnh, mỗi vỏ 5 lần xen kẽ, báo trung vị và lần chậm nhất. Phép đo tính từ lúc chạy
  `app_desktop.py`, tức gồm cả lớp chọn vỏ, vì đó là điều người dùng thấy.
- TC10 cần một máy khác: nhờ máy anh Nghĩa.

## 5. Rủi ro riêng của kế hoạch

- **Diệt virus chặn tệp chép sang `state/vo/`**: R3 đưa về vỏ Python, nhưng người dùng phải chờ thêm tới 8 giây mỗi lần
  mở. Vì vậy hỏng một lần thì nhớ lại, lần sau mở thẳng vỏ Python tới khi có tệp Rust mới.
- **Máy thiếu WebView2**: vỏ hiện tại cũng cần nên không tệ hơn; vẫn rơi về vỏ Python.
- **Hai bản `localStorage`**: đổi qua lại giữa hai vỏ thì cài đặt của trang không theo sang. Chấp nhận.

## 6. Giai đoạn 3: Kuro pet (anh Phát duyệt 31/12/2026; bước 3a, 3b xong)

**Được gì.** Trước giai đoạn này vỏ Rust chưa có pet, ai bật `KURO_VO=rust` là mất pet. Xong giai đoạn này thì vỏ Rust ngang vỏ Python và mới đổi
được mặc định. Riêng pet KHÔNG nhanh hơn, không nhẹ hơn: hình và số khung như cũ. Vỏ Python vẫn giữ làm đường lui (R3).

### 6.1 Đã thử (bản thử ngoài repo, dùng đúng `dashboard/pet.js` và hình thật)

| Cỡ pet (điểm ảnh) | Trang vẽ 99 khung | Gửi sang Rust | Rust giải mã | Vỏ Python giải mã | Bộ nhớ thêm |
|---|---|---|---|---|---|
| 90 (nhỏ nhất, màn hình 100%) | 272 ms | 8 ms, 1,5 MB | 28 ms | 41 ms | 3 MB |
| 180 | 275 ms | 15 ms, 5,1 MB | 85 ms | 57 ms | 13 MB |
| 315 (lớn nhất, màn hình 150%) | 394 ms | 37 ms, 14 MB | 201 ms | 197 ms | 39 MB |

- Điểm ảnh sau giải mã giống hệt vỏ Python ở cả ba cỡ (lệch 0/255). Vẽ một khung mất 0,15 ms.
- Nền trong suốt thật; góc trống không nhận chuột, giữa thân nhận chuột; lúc hiện không cướp tiêu điểm của cửa sổ đang dùng.
- Menu gốc của Windows hiện đủ chữ Việt và biểu tượng, tự theo màu sáng/tối.
- Chưa thử: kéo bằng chuột thật, thả tệp, Win+H, `ms-screenclip:`, hai màn hình. Đây là lời gọi Windows giống vỏ Python đang dùng.

### 6.2 Quyết định

- **P1. Không sửa trang.** `dashboard/pet.js` vẫn vẽ khung hình và bong bóng. Vỏ chỉ khai thêm 5 lệnh `pet_trang_thai`, `pet_khung`,
  `pet_dong_tac`, `pet_bong_bong`, `pet_hien` trong `cau_noi.rs`.
- **P2. Pet chạy ở luồng riêng** có vòng thông điệp riêng, như vỏ Python: trang nặng thì pet vẫn cử động, kéo pet không làm đứng Kuro.
  Hai bên chỉ nhắn tin cho nhau.
- **P3. Chỉ luồng chính ghi `state/floating_window.json`.** Pet báo vị trí, cỡ, ẩn/hiện mới cho luồng chính ghi, để không ghi đè vị trí
  chat nhỏ. Mục `pet` giữ nguyên dạng nên đổi qua lại hai vỏ thì pet vẫn đứng chỗ cũ.
- **P4. Giải mã và nén ảnh bằng bộ có sẵn của Windows (WIC).** Không thêm thư viện.
- **P5. Menu gốc của Windows** (`TrackPopupMenu`) thay menu WinForms. Đủ mục như cũ, bấm ra ngoài hoặc Esc là Windows tự đóng, nên bỏ
  được bộ hẹn giờ canh chuột. Dáng menu hơi khác bản cũ.
- **P6. Pet hỏng không được kéo Kuro tắt theo.** Vỏ dựng với `panic = "abort"`, một lỗi không bắt trong pet là mất cả cửa sổ. Mã pet vì
  vậy không dùng `unwrap`/`expect`, lỗi thì ghi nhật ký và tắt riêng pet; nút Pet trên thanh tự ẩn (`pet_hien` trả `null`).
- **P7. Máy chủ dừng thì ẩn pet**, trang lên lại thì hiện: các mục menu đều cần trang.
- **P8. Một bản mẫu lệnh nhanh.** Chuyển đoạn mẫu trong `app_desktop.py` ra `vo/lenh-nhanh-mau.txt`, hai vỏ cùng đọc. Tệp
  `state/pet-lenh-nhanh.txt` người dùng đã sửa giữ nguyên.
- **P9. Pet tạo sau khi trang tải xong**: không làm chậm lúc mở Kuro (giữ TC1, TC2).

### 6.3 Từng tính năng

| Tính năng | Vỏ Python | Vỏ Rust | Bước |
|---|---|---|---|
| Hiện pet, 7 trạng thái, động tác, ngủ sau 5 phút | Cửa sổ phân lớp | Như cũ | 3a |
| Kéo, nhớ chỗ, 5 cỡ, ẩn/hiện, bong bóng | Như trên | Như cũ | 3a |
| Menu: mở Kuro, chat nhỏ, lịch sử thông báo, phóng to, thu nhỏ, ẩn | WinForms | Menu Windows | 3a |
| Thả tệp lên pet | `WM_DROPFILES` | Như cũ | 3b |
| Hỏi thứ vừa copy (chữ, ảnh, tệp) | Pillow, clipboard | Clipboard Windows, WIC nén PNG | 3b |
| Chụp màn hình | `ms-screenclip:`, chờ 60 giây | Như cũ, không có thì chụp cả màn hình | 3b |
| Lệnh nhanh | Đọc tệp, điền `{copy}` `{thang}` `{nam}` | Như cũ | 3b |
| Nói câu hỏi (Win+H) | Giả phím | Như cũ | 3b |
| Kiểm tra AutoCAD / Revit | psutil | Liệt kê tiến trình bằng Windows | 3b |

### 6.4 Tệp

- Thêm `vo/src/pet.rs` (cửa sổ, vẽ, chuột, menu), `vo/src/pet_viec.rs` (phần tính toán), `vo/src/pet_may.rs` (clipboard, chụp, tệp),
  `vo/lenh-nhanh-mau.txt`.
- Sửa `vo/src/{main,cau_noi,chat_nho}.rs`, `vo/Cargo.toml` (thêm nhóm hàm Windows), `app_desktop.py` (chỉ đọc mẫu từ tệp), `tests/`.

### 6.5 Cách kiểm

- `cargo test`: thứ tự biểu cảm, kẹp vào màn hình, cài đặt hỏng thì về mặc định, ghi pet không mất vị trí chat nhỏ, đọc lệnh nhanh, điền
  mẫu, khung hình hỏng hoặc quá lớn thì từ chối. Dùng cùng ca với `tests/test_core.py`.
- Thử thật ở cổng 7799 với `state` tạm: đủ các dòng bảng 6.3, F5 trang, tắt máy chủ giữa chừng, tắt Kuro không sót cửa sổ pet.
- Đo lại TC1-TC4, chạy đủ bộ test. Tệp chạy phải dưới 2 MB (nay 1,4 MB).

### 6.6 Rủi ro

- **Mở Kuro từ pet mà cửa sổ không lên trước**: Windows chặn chương trình tự nhảy lên. Bấm pet là thao tác thật nên phải được phép; kiểm đầu tiên
  ở bước 3a vì mọi mục menu dựa vào nó.
- **Gắn tệp khi chat nhỏ chưa mở xong**: vỏ Python chờ cứng 0,45 giây. Vỏ Rust chạy lệnh đúng thứ tự, không đủ thì giữ mức chờ đó.
- **Hai màn hình khác tỉ lệ**: máy anh Phát có hai màn hình, kéo pet qua lại giữa hai bên ở T314.

### 6.7 Không làm

Không thêm tính năng pet mới, không đổi hình, không bỏ vỏ Python, chưa đổi mặc định (T303).
