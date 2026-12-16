# Gói tiện ích tùy chọn

Mỗi thư mục con là một gói (`goi.json` + skill + script). Gói đi cùng mã nguồn Kuro nhưng **không vào brain** cho tới khi
người dùng yêu cầu cài.

- Trong giao diện Kuro: mở **Cài đặt -> Plugins** để xem danh sách plugin tích hợp sẵn, cài/gỡ trên máy hoặc cài thêm từ gói plugin bên ngoài (`.zip` / `.kuro-plugin` / thư mục).
- Trong khung chat Kuro: nói "cài gói AutoCAD" (AI gọi tool `goi_tien_ich`). "Gỡ gói ..." để gỡ.
- Dòng lệnh: `.venv\Scripts\python server\goi.py list | cai pkttc-cad | go pkttc-cad`
- Cài = chép skill vào `brains/<brain>/.claude/skills/` và `pip install` thư viện còn thiếu (cần mạng nếu thiếu).
  Sau đó bản cài tự cập nhật theo mã nguồn mỗi lần Kuro khởi động.
- Skill chỉ được mở khi việc liên quan: mô tả trong `SKILL.md` nói rõ khi nào dùng.

## Thêm gói mới
`goi/<id>/goi.json` (`ten`, `mo_ta`, `skill`, `pip`, `import`, tùy chọn `phien_ban`, `kiem_tra`) và thư mục `goi/<id>/<skill>/SKILL.md`; tên thư mục
skill phải trùng giá trị `skill` trong `goi.json`. Nếu gói có cài đặt phần mềm riêng trên máy (như plugin AutoCAD), khai thêm `"kiem_tra": "scripts/<script>.py status"` để giao diện Plugins hiển thị trạng thái trên máy và nút Cài/Cập nhật/Gỡ.

## Gói hiện có
- `pkttc-cad`: bộ plugin AutoCAD 2020-2027+ của Phòng KT-TC, MỘT gói MỘT nút cài, MỘT menu `KTTC` (tên lệnh tiếng Việt, lệnh gốc ở cột phải). Gồm 2 skill: `pkttc-cad` (chuẩn PT-CAD STANDARD: 76 layer, 5 TextStyle Unicode, DimStyle, bộ mẫu .dwt/.ctb, 83 AutoLISP, lệnh `PKCAD_*`) và `texthub-cad` (đổi chữ TCVN3/VNI sang Unicode: quét, đổi, quản lý font/style, cổng cho trợ lý Kuro, kho font 361 tệp). Trong AutoCAD vẫn là 2 bundle (`PKTTC.CAD.bundle`, `PKTTC.TextHub.bundle`) do `pkttc_setup.py` cài/gỡ cùng lúc. Thay các gói `autocad` và `texthub` cũ (goi.json `thay_the`: máy đã cài gói cũ tự chuyển sang gói này ở lần khởi động sau). Payload có `MANIFEST.txt` (SHA-256), `.gitattributes` đặt `-text` để git không đổi xuống dòng làm sai mã băm.
- `autocad-com`: bộ công cụ `acadcom` (MIT, `github.com/andyluu98/autocad-com-claude`) điều khiển trực tiếp AutoCAD bản đầy đủ đang mở trên Windows qua COM/ActiveX bằng Python: dựng bản vẽ nhiều đối tượng trong tài liệu mới, đọc/thống kê (`survey`, `tables`, `title_blocks`), bóc và soát khối lượng bảng kê vật tư (`bom.check_table`). Chạy một script Python thay vì gọi MCP từng lệnh, không có MCP và không cài thêm add-in vào AutoCAD; dùng song song với `pkttc-cad`/`texthub-cad` (cần `pywin32`, `openpyxl`, `shapely`; không hỗ trợ AutoCAD LT). Kiểm thử: `python -X utf8 -m unittest tests.test_goi_autocad_com`.
- `librecad`: tích hợp LibreCAD (CAD 2D, GPLv2): cài/gỡ bằng winget từ Cài đặt > Plugins (không kèm mã LibreCAD), skill `librecad-cad` đổi DXF/DWG sang PDF/PNG/SVG và mở bản vẽ qua dòng lệnh LibreCAD. Cú pháp CLI cần xác minh trên bản đã cài.
- `pdfcraft` (PdfCraft, PDF), `cadcraft` (CADCraft, DXF/DWG), `solidcraft` (SolidCraft, CAD 3D tham số): tải bản portable x64 ĐÃ GHIM phiên bản từ GitHub Release, kiểm SHA-256 theo `SHA256SUMS.txt` của release (chữ ký `.asc` không được kiểm), cài vào `%LOCALAPPDATA%\Programs\<Tên>` không cần admin, tải chạy nền (trạng thái `dang_cai`, bấm "Làm mới"). Kèm MCP qua `mcp_chay.py`. Mã cài dùng chung ở `goi/_chung/cai_phan_mem.py` (đổi phiên bản: sửa `tag` trong `<app>_setup.py` và `mcp_chay.py`). Cả ba Apache-2.0/MIT.
- `chili3d`: cầu nối MCP `@chili3d/mcp` (npm, ghim 0.1.0, cần Node 20+) cài ở `state/chili3d-mcp`; trang Chili3D (AGPL-3.0) mở từ chili3d.com, Kuro không kèm mã.
- `cli-hub`: cài gói pip `cli-anything-hub` (ghim 0.4.1) vào Python của Kuro, kèm skill dặn hỏi người dùng từng lần trước khi `cli-hub install <CLI>`. Không có MCP. Skill của ~70 CLI dựng sẵn và quy trình dựng CLI mới nằm ở kho skill `kho/cli-anything` (ghim `34f5195`, Apache-2.0).
- `model-free`: bật nhà cung cấp `Model Free` (tab ngay cạnh `Codex` trong bảng chọn model), lấy danh sách model miễn phí công khai từ Kilo AI (không cần tài khoản/API key) qua cầu chuyển đổi Anthropic `/v1/messages` <-> OpenAI `/chat/completions` tích hợp sẵn trong server, hoặc tuỳ chọn trỏ sang cổng local khác (vd OFM standalone `http://127.0.0.1:18900`) trong Cài đặt > AI > Model Free.
- `bando-cau-duong`: nối Kuro với nền tảng Bản đồ Cầu Đường (quản lý dự án cầu đường trên bản đồ) bằng **tài khoản nền tảng riêng của từng người**. Nút "Khai kết nối" mở hộp khai địa chỉ, tên đăng nhập, mật khẩu (mã hoá Windows DPAPI vào `state/bando-cau-duong.json`, không đi qua chat); "Ngắt kết nối" tắt mà giữ thông tin để khai lại (đổi máy chủ). MCP `bando` 12 công cụ: xem tiến độ, sản lượng, giá trị theo hạng mục, công việc, hồ sơ, vấn đề, "Chờ tôi xử lý"; ghi sản lượng, tạo và trả lời vấn đề theo hai bước (đọc lại, chờ người dùng đồng ý, mã xác nhận làm `client_id` chống ghi trùng). Cần nền tảng ≥ 0.3.0. Kiểm thử: `python -X utf8 -m unittest tests.test_goi_bando`.
- Gói có khối `mcp` có thêm hàng "MCP" trong Cài đặt > Plugins với nút Cài MCP / Gỡ MCP (ghi/xóa riêng khối đó trong `state/mcp.json`, không đụng skill; không ghi đè mục MCP cùng tên mà bạn đã tự khai báo khác). Có hiệu lực cho phiên chat mới.
- Phát hiện phần mềm đã cài: thư mục của Kuro, rồi `Program Files\<Tên>`, rồi PATH; phiên bản lấy từ registry Uninstall. Bản cài tay (MSI) được nhận là "Đã cài", không ép cập nhật; gỡ bản đó làm trong Cài đặt Windows.
- Chuỗi `${KURO_ROOT}` và `${KURO_PYTHON}` trong khối `mcp` của `goi.json` được thay bằng đường dẫn thật lúc cài gói (cần khởi động lại Kuro để `server/goi.py` mới có hiệu lực; gói đã bật trước đó thì Tắt rồi Bật lại).
