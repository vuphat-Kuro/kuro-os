# Kuro - Trợ lý AI cho kỹ sư hạ tầng

Kuro chạy trên máy của bạn và trả lời tiếng Việt. Giao diện là trang web nội bộ, kết nối Telegram nếu muốn. Kuro nhớ thông tin dự án, dùng bộ skill ngành (biện pháp thi công, QS, QC, tiến độ, BIM, an toàn) và tính toán bằng script có lưu lại.

## Cài lần đầu (khoảng 10 phút)

**Cần có:**
- Windows 10 hoặc 11.
- [Git](https://git-scm.com/download/win).
- [Python 3.13](https://www.python.org/downloads/): lúc cài nhớ tích "Add python.exe to PATH".
- [Node.js](https://nodejs.org) và Claude Code: mở cửa sổ lệnh rồi gõ `npm install -g @anthropic-ai/claude-code`. Claude Code là phần chạy nền **miễn phí**, không cần tài khoản Claude.
- **Một AI để Kuro dùng**, chọn một trong các loại sau:
  - Tài khoản Claude (gói Pro/Max)
  - Tài khoản ChatGPT: cài thêm Codex (`npm install -g @openai/codex`) rồi chạy `codex login`
  - Google Antigravity: cài `agy` theo hướng dẫn trong ⚙ Cài đặt, rồi chạy `agy` một lần để đăng nhập
  - Anthropic API key
  - [OpenRouter](https://openrouter.ai): một key dùng được GPT, Gemini, Claude...
  - DeepSeek
  - GLM (Z.ai)
  - Kimi
  - [Ollama](https://ollama.com): chạy trên máy, miễn phí, không cần mạng
- Lời mời vào repo này: repo riêng tư, nhờ người quản lý thêm tài khoản GitHub của bạn.

**Các bước:**

1. Mở cửa sổ lệnh ở thư mục muốn đặt Kuro, rồi gõ:
   ```bat
   git clone https://github.com/vuphat-Kuro/kuro-os.git Kuro
   ```
   Lần đầu, cửa sổ đăng nhập GitHub sẽ hiện ra. Đăng nhập bằng tài khoản đã được mời.
2. Vào thư mục `Kuro`, bấm đúp `setup.bat`.
3. Nếu chọn tài khoản Claude: mở PowerShell, gõ `claude auth login` và đăng nhập. Dùng AI khác thì bỏ qua bước này.
4. Trên màn hình chính (Desktop) và trong menu Start có biểu tượng **Kuro** (chibi kỹ sư đội mũ bảo hộ). Bấm đúp vào biểu tượng: Kuro chạy ngầm, không hiện cửa sổ đen, và trình duyệt tự mở http://127.0.0.1:7788.
5. Lần đầu mở, Kuro hiện màn hình **Chọn AI cho Kuro**:
   - Chọn AI, dán key, điền tên model nếu hãng yêu cầu.
   - Bấm **Lưu và kiểm tra kết nối**.
   - Thấy dòng chữ xanh "Kết nối được" là dùng được.
   - Đổi AI lúc nào cũng được ở **⚙ Cài đặt**.

## Kho skill và việc chạy ngầm

- **Kho skill** (`kho/`): 230 skill lấy từ GitHub: 226 skill DDC ngành xây dựng (BIM, IFC, bóc khối lượng, dự toán,
  tiến độ, an toàn, hợp đồng), archify (vẽ sơ đồ), anatomy (hình minh hoạ), graphify, spec-kit. Bạn hỏi bình thường,
  Kuro tự tìm skill phù hợp và ghi rõ đã dùng skill nào.
- **Mã trong kho chỉ chạy khi đã duyệt.** Xem và duyệt ở ⚙ Cài đặt > Kho skill. Mã bị sửa sau khi duyệt tự bị chặn.
- **Việc theo lịch** (⚙ Cài đặt > Việc theo lịch, bật/tắt và Chạy thử được): báo cáo tiến độ tuần (7 giờ sáng thứ Hai),
  soát hồ sơ mới trong dự án (20 giờ mỗi tối, chỉ gọi AI khi có tệp mới), kiểm tra kho có bản mới (9 giờ sáng thứ Hai).
- **Người bảo trì cập nhật kho**: sửa `kho/nguon.json` (commit mới) rồi chạy `.venv\Scripts\python tools\dong_bo_kho.py`.
  Chữ thay ngay; mã đổi mà chưa duyệt thì giữ bản cũ, bản mới nằm ở `kho/_cho-duyet/`. Không đóng gói mã GPL/AGPL
  (IfcOpenShell, xeokit) và dữ liệu giá CWICR (cấm thương mại). Đặc tả: `specs/002-kho-repo-chay-ngam/`.

## Diễn hoạ bản vẽ (tuỳ chọn, chạy trên máy)

Gửi ảnh vào khung chat kèm câu có chữ **"diễn hoạ"** (hoặc "render"), ví dụ "diễn hoạ thành nhà phố 3 tầng, mặt tiền
kính, buổi chiều". Kuro vẽ **2 phương án** ảnh thật giữ đúng nét bản vẽ, hiện ngay trong chat và lưu vào
`<dự án>/dien-hoa/` (dự án có `03_KET_QUA` thì trong `03_KET_QUA/dien-hoa/`). Dùng được với mọi AI; bản vẽ không gửi ra Internet (chỉ câu mô tả được gửi cho AI để dịch).

- **Loại ảnh** Kuro tự nhận theo câu chữ: mặc định là bản vẽ nét; có "hiện trạng" hoặc "ảnh chụp" thì là ảnh chụp
  công trình; có "mô hình", "3D", "Revit", "BIM" thì là ảnh mô hình.
- **Cài**: bấm đúp `cai-dien-hoa.bat`. Cần card NVIDIA từ 8 GB VRAM, 7-Zip, khoảng 12 GB trống; tải khoảng 11,5 GB
  (ComfyUI, RealVisXL V5, ControlNet Union SDXL). Đứt mạng thì chạy lại để tải tiếp. Cài vào thư mục `ComfyUI` cạnh
  thư mục Kuro (đổi bằng biến `KURO_COMFYUI_DIR`).
- **Tốc độ đo được** (RTX 4060 Laptop 8 GB): lần đầu khoảng 2 phút kể cả bật ComfyUI, các lần sau khoảng 1 phút cho 2 ảnh.
- Kuro tự bật ComfyUI khi cần và tự tắt sau 10 phút rảnh để trả VRAM. Đặc tả: `specs/003-dien-hoa-ban-ve/`.

## Tắt Kuro

Bấm đúp `tat-kuro.bat` trong thư mục Kuro. Nếu Kuro không mở được, bấm đúp `run.bat` để xem lỗi hiện trên cửa sổ đen.

## Cập nhật

Khi có bản mới, Kuro hiện thông báo màu cam trên giao diện, kèm danh sách thay đổi. Nếu bạn đã bật Telegram, Kuro nhắn thêm qua Telegram. Cách cập nhật:

Bấm đúp `cap-nhat.bat`. Script tự tắt Kuro, tải bản mới, làm mới biểu tượng rồi mở lại Kuro.

Cập nhật **không** đụng tới key (`.env`), lịch sử chat (`state/`) hay ký ức của bạn (`brains/`).

Skill và agent đi kèm cũng được cập nhật theo. Riêng skill bạn đã tự sửa thì Kuro giữ nguyên bản của bạn, và cửa sổ Kuro sẽ ghi dòng `[goi-kem] giữ bản bạn đã sửa: ...`. Muốn nhận bản mới thì xoá thư mục skill đó trong `brains/Brain Default/.claude/skills/`, rồi khởi động lại Kuro.

## Lưu ý

- Mỗi người dùng một máy, một tài khoản AI hoặc key riêng.
- ChatGPT và Antigravity chỉ được tự chạy lệnh (viết và chạy script tính toán) khi thêm `Bash` ở ⚙ Cài đặt > Tool được phép. Khi đó AI chạy lệnh trên máy bạn không có hộp cát, nên chỉ bật trên máy của mình.
- Với AI khác Claude, chất lượng dùng công cụ (đọc file, tính toán, gọi skill) tuỳ model. Nên chọn model mạnh của hãng. Kuro chỉ mở ở `127.0.0.1`, máy khác trong mạng không vào được.
- Câu trả lời của Kuro là bản nháp hỗ trợ. Hồ sơ chính thức phải được người có chứng chỉ hành nghề kiểm tra và ký.
- Tài liệu kỹ thuật chi tiết: [KE-HOACH.md](KE-HOACH.md).

## Nguồn skill và giấy phép

| Skill | Nguồn | Giấy phép |
|---|---|---|
| Kho `kho/` (DDC, archify, anatomy, graphify, spec-kit) | Xem `kho/nguon.json` (url, commit) | MIT / Apache-2.0, giấy phép gốc trong từng thư mục |
| `pm-hse`, `pm-investigate`, `pm-report`, `pm-rfi`, `pm-risk` | [claude-civil-pm-skills](https://github.com/ChineduNlem/claude-civil-pm-skills) | MIT (file `LICENSE` trong từng thư mục) |
| `constructability-risk-review`, `lookahead-constraint-sweep`, `productivity-assumption-stress-test`, `load-path-sanity-check` | [constructelligence-lab/construction-agent-skills](https://github.com/constructelligence-lab/construction-agent-skills) | CC BY 4.0 |
| Các skill còn lại và các agent | Tác giả Kuro | Dùng nội bộ |
