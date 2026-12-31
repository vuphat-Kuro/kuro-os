<p align="center">
  <img src="dashboard/kuro_logo_512.png" width="150" alt="Logo Kuro">
</p>

<h1 align="center">Kuro OS</h1>

<p align="center">
  <b>Trợ lý AI cho kỹ sư hạ tầng giao thông</b><br>
  Cầu, đường, cống, cảng, dân dụng: hiện trường, QC/QS, hồ sơ và BIM.<br>
  Chạy trên Windows, dùng được với nhiều hãng AI.
</p>

<p align="center">
  <a href="#cài-đặt">Cài đặt</a> ·
  <a href="#mở-kuro-lần-đầu">Mở lần đầu</a> ·
  <a href="#dùng-hằng-ngày">Dùng hằng ngày</a> ·
  <a href="#cập-nhật-và-tắt-kuro">Cập nhật</a> ·
  <a href="#gặp-lỗi-thì-làm-gì">Gặp lỗi</a> ·
  <a href="CHANGELOG.md">Có gì mới</a>
</p>

![Kuro đọc tệp Excel kích thước bệ trụ, tính thể tích bê tông và ghi rõ nguồn số liệu](docs/hinh/man-hinh-chinh.png)

*Kuro đọc tệp Excel trong dự án, tính thể tích bê tông 4 bệ trụ rồi ghi rõ ô dữ liệu, script tính và điều cần xác minh.
Các hình trong trang này chụp từ Kuro v1.10.24, số liệu là dữ liệu mẫu.*

## Kuro làm được gì

| Việc | Kuro giúp thế nào |
|---|---|
| **Khối lượng, dự toán** | Đọc bản vẽ PDF, Excel; lập bảng khối lượng, đối chiếu dự toán và thanh toán |
| **Biện pháp, kiểm toán** | Soạn biện pháp thi công, tính kết cấu phụ trợ, vòng vây cọc ván thép |
| **Chất lượng, hồ sơ** | Soát hồ sơ nghiệm thu, soạn công văn, RFI, báo cáo |
| **Tiến độ, sản lượng** | Lập và soát tiến độ, tổng hợp sản lượng, nhắc việc theo lịch |
| **CAD, BIM** | Nối AutoCAD, Revit, IFC qua plugin; diễn hoạ bản vẽ thành ảnh |

Ba nguyên tắc Kuro luôn được dặn:

- **Không tự nhẩm.** Phép tính chạy bằng script Python, có kiểm tra chéo và để lại đường dẫn script để anh em mở ra soát.
- **Số liệu phải có nguồn.** Không chắc thì ghi "(cần xác minh)".
- **Kết quả là bản nháp.** Hồ sơ chính thức phải được người có chứng chỉ hành nghề kiểm tra và ký.

## Cài đặt

Lần đầu mất khoảng 10 phút, tuỳ tốc độ mạng.

### Cần có

- Windows 10 (1809 trở lên) hoặc Windows 11.
- Tài khoản GitHub đã được mời vào kho này (kho riêng, chưa được mời thì mở link sẽ báo lỗi 404).
- Một tài khoản AI hoặc API key: xem bảng [Chọn AI](#chọn-ai).

Python 3.13, Node.js, WebView2, Claude Code CLI và Antigravity CLI **không cần cài trước**: `setup.bat` tự cài phần còn thiếu.

### Các bước

1. Mở PowerShell, cài Git (máy có Git rồi thì bỏ qua):

   ```powershell
   winget install --id Git.Git -e
   ```

2. Đóng PowerShell, mở lại rồi tải Kuro về ổ C:

   ```powershell
   git clone https://github.com/vuphat-Kuro/kuro-os.git C:\Kuro-os\Kuro
   ```

   GitHub hỏi đăng nhập thì đăng nhập bằng tài khoản đã được mời.

3. Mở thư mục `C:\Kuro-os\Kuro`, bấm đúp **`setup.bat`**. Windows hỏi quyền quản trị thì bấm **Yes**. Đừng tắt cửa sổ đen khi đang chạy.
4. Cửa sổ báo cài đặt hoàn tất thì ra màn hình chính, bấm đúp biểu tượng **Kuro OS**.

> [!IMPORTANT]
> Để Kuro ở thư mục có đường dẫn **ngắn** như `C:\Kuro-os\Kuro` hoặc `D:\KuroOS`. Đặt sâu trong nhiều thư mục thì Windows
> có thể không tải được vài tệp có tên dài.

> [!TIP]
> Muốn biết máy còn thiếu gì trước khi cài, bấm đúp `kiem-tra-may.bat`. Hướng dẫn từng bước, kể cả cách cài tay:
> [HUONG-DAN-CAI-DAT.md](HUONG-DAN-CAI-DAT.md).

## Mở Kuro lần đầu

<img src="docs/hinh/cai-dat-ai.png" width="430" align="right" hspace="16" alt="Bảng cài đặt, phần chọn và đăng nhập AI">

1. Lần đầu Kuro tự mở bảng này. Muốn mở lại, bấm **Cài đặt hệ thống** ở góc dưới bên trái.
2. Ở **AI mặc định hệ thống**, chọn hãng AI anh em đang có.
3. Đăng nhập hoặc dán API key:
   - Claude: bấm **Đăng nhập Claude CLI**.
   - Hãng dùng key: bấm **Cấu hình**, dán key.
4. Bấm nút **Lưu & kiểm tra**. Báo kết nối được là xong.
5. Bấm biểu tượng thư mục ở thanh trên cùng, chọn thư mục dự án. Kuro đọc và lưu tệp trong thư mục này.
6. Gõ câu hỏi rồi bấm Enter.

Có thể bật nhiều hãng AI cùng lúc và chọn riêng cho từng phiên chat.

<br clear="all">

### Chọn AI

| Hãng | Cần gì | Đăng nhập |
|---|---|---|
| **Claude** (Pro/Max) | Tài khoản trả phí | Nút **Đăng nhập Claude CLI**, hoặc gõ `claude auth login` |
| **ChatGPT** (qua Codex) | Tài khoản ChatGPT | Gõ `npm install -g @openai/codex`, rồi `codex login` |
| **Google Antigravity** | Tài khoản Google | Gõ `agy` một lần trong PowerShell |
| **Anthropic, OpenRouter, DeepSeek, GLM (Z.ai), Kimi** | API key của hãng | Dán key trong Cài đặt |
| **Model Free, FreeLLMAPI** | Không mất phí | Cài ở tab **Plugins** |
| **Ollama** | Máy đủ mạnh | Chạy trên máy, không cần mạng |

> [!NOTE]
> Chất lượng đọc tệp, tính toán và gọi công cụ tuỳ vào model. Việc quan trọng nên chọn model mạnh của hãng.
> AI chạy qua mạng thì câu hỏi và nội dung tệp liên quan được gửi tới hãng đó.

## Dùng hằng ngày

![Màn hình khi bắt đầu phiên mới](docs/hinh/man-hinh-mo-dau.png)

### Hỏi và giao việc

- Gõ câu hỏi như nói với đồng nghiệp. Ví dụ: *"Đọc tệp kích thước bệ trụ, tính thể tích bê tông từng bệ và tổng"*.
- Kéo thả bản vẽ, Excel, Word, ảnh vào khung chat, hoặc bấm nút **+** cạnh ô nhập.
- Gõ `/` để gọi lệnh và skill. **Enter** để gửi, **Shift+Enter** để xuống dòng.
- Bấm tên model dưới ô nhập để đổi AI cho riêng phiên đó.

### Cộng sự, thư mục và menu

<table>
  <tr>
    <th width="33%">Cộng sự</th>
    <th width="33%">Thư mục dự án</th>
    <th width="33%">Menu ba chấm</th>
  </tr>
  <tr valign="top">
    <td><img src="docs/hinh/cong-su.png" alt="Danh sách cộng sự"></td>
    <td><img src="docs/hinh/thu-muc.png" alt="Cây thư mục dự án"></td>
    <td><img src="docs/hinh/menu.png" alt="Menu ba chấm ở góc trên bên phải"></td>
  </tr>
  <tr valign="top">
    <td>24 cộng sự theo chuyên môn: QS, QA/QC, biện pháp, trắc địa, an toàn... Kuro <b>tự chọn</b> theo câu hỏi. Muốn chọn tay thì bấm <b>đổi</b> cạnh tên.</td>
    <td>Xem, tìm và mở tệp của dự án. Nút <b>Quy tắc</b> đặt cách đặt tên và nơi lưu tệp cho riêng dự án đó.</td>
    <td>Danh sách cộng sự, phiên bản, nối điện thoại, bộ não, thông báo, thống kê token, đổi nền sáng tối.</td>
  </tr>
</table>

### Phiên con

Việc phát sinh giữa chừng có thể tách ra phiên riêng để phiên chính không bị dài. Di chuột vào phiên ở cột trái rồi bấm
**Tách phiên con**, hoặc bấm **Mở phiên** trên thẻ gợi ý dưới câu trả lời. Phiên con nằm ngay dưới phiên mẹ.

Dự án nhiều phiên thì gom lại: bấm **Nhóm mới**, hoặc kéo một phiên thả lên phiên khác. Kéo ra tên dự án để bỏ khỏi nhóm.
Trên điện thoại dùng nút **Chuyển vào nhóm**.

### Kuro nhớ việc

Nói *"nhớ là..."* hoặc *"từ nay..."* thì Kuro ghi lại để dùng cho lần sau. Mỗi ngày lúc 17 giờ Kuro đọc lại chat trong ngày và
tự rút bài học. Xem ở menu ba chấm > **Bộ não**.

### Chat nhỏ và Kuro pet

Nhấn **Alt+K** để thu Kuro thành khung chat nhỏ nổi trên AutoCAD, Excel; nhấn lần nữa để mở lớn lại. Chú robot Kuro pet đứng
trên màn hình cho biết Kuro đang làm gì:

<p align="center">
  <img src="kuro_os_pet_assets/kuro_pet_states_preview.jpg" width="560" alt="Chín trạng thái của Kuro pet: làm việc, suy nghĩ, phản hồi, ngủ, sẵn sàng, hoàn thành, cần chú ý, cập nhật, kết nối">
</p>

Bấm chuột phải vào pet để mở menu và lệnh nhanh:

| Menu của pet | Lệnh nhanh, tự sửa được |
|---|---|
| <img src="docs/hinh/pet-menu.png" width="420" alt="Menu chuột phải của Kuro pet"> | <img src="docs/hinh/pet-lenh-nhanh.png" width="340" alt="Danh sách lệnh nhanh"> |

Ngoài ra có thể kéo thả tệp thẳng vào pet, chụp một vùng màn hình để hỏi, hoặc hỏi về thứ vừa copy.

### Trên điện thoại

<img src="docs/hinh/dien-thoai.png" width="230" align="right" hspace="16" alt="Giao diện Kuro trên điện thoại">

1. Trên máy tính, mở menu ba chấm > **Đồng bộ ĐT**, bấm **Bật cho điện thoại kết nối**.
2. Tắt Kuro rồi mở lại.
3. Mở lại **Đồng bộ ĐT**, quét mã QR bằng camera điện thoại.

Cùng Wi-Fi thì dùng được ngay. Đi hiện trường thì cài thêm Tailscale trên cả máy tính và điện thoại.

Mặc định Kuro **chỉ máy tính này dùng được**. Khi đã cho phép, chỉ thiết bị quét mã QR mới vào được; key, cài đặt và cập nhật
vẫn chỉ đổi được trên máy tính.

Kuro cũng trả lời qua Telegram khi điền `TELEGRAM_BOT_TOKEN` và `TELEGRAM_OWNER_IDS` trong tệp `.env`.

<br clear="all">

### Nền sáng, nền tối

![Kuro ở nền tối](docs/hinh/nen-toi.png)

## Mở rộng

### Plugin: AutoCAD, Revit, BIM, PDF

<img src="docs/hinh/plugin.png" width="430" align="right" hspace="16" alt="Tab Plugins trong bảng cài đặt">

Mở **Cài đặt hệ thống** > **Plugins**, bấm **Cài đặt** hoặc **Bật trong Kuro**. Có sẵn 15 plugin:

- **AutoCAD:** bộ chuẩn PKTTC, điều khiển bản vẽ đang mở, LibreCAD, CADCraft.
- **Revit và BIM:** Revit đang mở, BIMCraft, HaTangBIM cho cầu đường.
- **3D:** SolidCraft, Chili3D.
- **PDF:** đọc, gộp, tách, xoay bằng PdfCraft.
- **Khác:** Bản đồ Cầu Đường, AI miễn phí, nén token.

Plugin chỉ tốn token khi việc cần tới nó.

<br clear="all">

### Kho skill

Ngoài 31 skill ngành có sẵn, Kuro có kho 349 skill mã nguồn mở về BIM, bóc khối lượng, hợp đồng, an toàn, vẽ sơ đồ... Cứ hỏi
bình thường, Kuro tự tìm skill hợp việc và ghi tên skill đã dùng.

**Mã trong kho chỉ chạy khi đã duyệt** ở Cài đặt > Kho skill. Mã bị sửa sau khi duyệt sẽ tự bị chặn.

### Việc theo lịch

Bật, tắt và chạy thử ở Cài đặt > **Việc theo lịch**:

| Việc | Khi nào |
|---|---|
| Báo cáo tiến độ tuần | 7 giờ sáng thứ Hai |
| Soát hồ sơ mới trong dự án (chỉ gọi AI khi có tệp mới) | 20 giờ mỗi tối |
| Kiểm tra kho skill có bản mới | 9 giờ sáng thứ Hai |

### Diễn hoạ bản vẽ thành ảnh

Gửi ảnh bản vẽ kèm chữ **"diễn hoạ"**, ví dụ *"diễn hoạ thành nhà phố 3 tầng, mặt tiền kính, buổi chiều"*. Kuro vẽ
**2 phương án** giữ đúng nét bản vẽ và lưu vào `<dự án>/dien-hoa/`.

<details>
<summary>Yêu cầu máy và cách cài</summary>

- Cần card NVIDIA từ 8 GB VRAM, 7-Zip và khoảng 12 GB trống.
- Bấm đúp `cai-dien-hoa.bat`, tải khoảng 11,5 GB. Đứt mạng thì chạy lại để tải tiếp.
- Bộ cài nằm ở thư mục `ComfyUI` cạnh thư mục Kuro, đổi bằng biến `KURO_COMFYUI_DIR`.
- Đo trên RTX 4060 Laptop 8 GB: lần đầu khoảng 2 phút, các lần sau khoảng 1 phút cho 2 ảnh.
- Thêm chữ "hiện trạng" nếu gửi ảnh chụp công trình, "mô hình" hoặc "Revit" nếu gửi ảnh mô hình.
- Ảnh được vẽ ngay trên máy, không gửi ra Internet. Chỉ câu mô tả được gửi cho AI để dịch.
- Đặc tả: `specs/003-dien-hoa-ban-ve/`.

</details>

### Cửa sổ Rust và bộ tính Rust

Kuro mở bằng cửa sổ viết bằng Rust. Đo trên một máy:

| | Vỏ Python (cũ) | Vỏ Rust (mặc định) |
|---|---:|---:|
| Thấy cửa sổ | 3,39 giây | 0,25 giây |
| Gõ được câu hỏi | 5,95 giây | 2,89 giây |
| Bộ nhớ | 159 MB | 112 MB |

Vỏ Rust hỏng thì Kuro tự quay về vỏ Python. Muốn dùng hẳn vỏ Python: ghi `KURO_VO=python` trong tệp `.env`, tắt và mở lại Kuro.

Phép tính thường (công thức tay, khối lượng, thành tiền) chạy bằng bộ tính Rust `tinh_nhanh`, phiếu tính lưu ở `tinh-toan/`.
Tiết diện, khung, đọc tệp vẫn dùng Python.

## Cập nhật và tắt Kuro

- **Cập nhật:** Kuro báo khi có bản mới, bấm **Cập nhật ngay**. Hoặc bấm đúp `cap-nhat.bat`.
- **Tắt hẳn:** bấm đúp `tat-kuro.bat`.

Cập nhật **không** đụng tới key (`.env`), lịch sử chat (`state/`) và ký ức (`brains/`).

Skill anh em đã tự sửa được giữ nguyên. Muốn nhận bản mới của skill đó thì xoá thư mục của nó trong
`brains/Brain Default/.claude/skills/` rồi mở lại Kuro.

## Gặp lỗi thì làm gì

| Hiện tượng | Cách xử lý |
|---|---|
| Mở link GitHub báo 404 | Tài khoản chưa được mời, hoặc chưa đăng nhập đúng tài khoản |
| `setup.bat` báo thiếu thành phần | Cài tay theo [HUONG-DAN-CAI-DAT.md](HUONG-DAN-CAI-DAT.md), rồi chạy lại `setup.bat` |
| Bấm biểu tượng mà Kuro không lên | Bấm đúp `run.bat` để xem lỗi trong cửa sổ đen, chụp lại gửi người phát triển |
| Kuro không trả lời | Mở Cài đặt, bấm **Lưu & kiểm tra** ở hãng AI đang dùng; đăng nhập lại nếu báo hết hạn |
| Điện thoại không vào được | Kiểm tra đã bấm **Bật cho điện thoại kết nối**, đã mở lại Kuro và đã quét mã QR |

## Lưu ý an toàn

- Mỗi người dùng một máy, một tài khoản AI hoặc key riêng. Không gửi tệp `.env` cho người khác vì trong đó có key.
- AI được phép tự chạy lệnh trên máy để tính toán và tạo tệp. Muốn chặn thì bỏ `Bash` ở Cài đặt > **Tool được phép**;
  khi đó Kuro làm được ít việc hơn.
- Tệp kết quả lưu vào thư mục dự án đang mở. Kho mạng của công ty chỉ để đọc và tra cứu,
  trừ thư mục được phép ghi.

## Dành cho người phát triển

<details>
<summary>Cấu trúc thư mục, kho skill và tài liệu</summary>

| Thư mục | Nội dung |
|---|---|
| `server/` | Máy chủ FastAPI: phiên chat, nối các hãng AI, công cụ, lịch |
| `dashboard/` | Giao diện |
| `app_desktop.py` | Vỏ cửa sổ Python (mặc định) |
| `vo/` | Vỏ cửa sổ và công cụ tốc độ cao viết bằng Rust |
| `agents/`, `skills/` | Cộng sự và skill ngành |
| `goi/` | Plugin |
| `kho/` | Kho skill mã nguồn mở |
| `specs/` | Đặc tả, kế hoạch, danh sách việc của từng tính năng |
| `tests/` | Bộ kiểm tra tự động |

- **Cập nhật kho skill:** sửa `kho/nguon.json` (commit mới) rồi chạy `.venv\Scripts\python tools\dong_bo_kho.py`. Mã đổi mà
  chưa duyệt thì giữ bản cũ, bản mới nằm ở `kho/_cho-duyet/`. Không đóng gói mã GPL/AGPL và dữ liệu giá CWICR (cấm dùng
  thương mại). Đặc tả: `specs/002-kho-repo-chay-ngam/`.
- **Mọi thiết lập** kèm giải thích: [env.example](env.example).
- **Tài liệu kỹ thuật:** [KE-HOACH.md](KE-HOACH.md). **Lịch sử thay đổi:** [CHANGELOG.md](CHANGELOG.md).

</details>

Phát triển bởi **Vũ Ngọc Phát** và **Kiều Linh Nghĩa**.

## Nguồn skill và giấy phép

| Skill | Nguồn | Giấy phép |
|---|---|---|
| Kho `kho/` (DDC, CLI-Anything, Construction, archify, anatomy, graphify, spec-kit, distilly) | Xem `kho/nguon.json` (url, commit) | MIT, Apache-2.0, CC BY 4.0 (bộ Construction); giấy phép gốc trong từng thư mục |
| `pm-hse`, `pm-investigate`, `pm-report`, `pm-rfi`, `pm-risk` | [claude-civil-pm-skills](https://github.com/ChineduNlem/claude-civil-pm-skills) | MIT (file `LICENSE` trong từng thư mục) |
| `constructability-risk-review`, `lookahead-constraint-sweep`, `productivity-assumption-stress-test`, `load-path-sanity-check` | [constructelligence-lab/construction-agent-skills](https://github.com/constructelligence-lab/construction-agent-skills) | CC BY 4.0 |
| Các skill còn lại và các agent | Tác giả Kuro | Dùng nội bộ |
