# Cài đặt

## 1. Chuẩn bị

| Thành phần | Yêu cầu |
|---|---|
| Hệ điều hành | Windows 10 hoặc 11 |
| AutoCAD | Bản đầy đủ (AutoCAD, AutoCAD Architecture, Mechanical...). Không dùng được với AutoCAD LT. |
| Python | 3.10 trở lên, tải tại python.org; khi cài, chọn "Add Python to PATH" |
| Git | Để tải repo; có thể tải tệp ZIP thay thế |
| Claude | Claude Code (trong Claude Desktop hoặc dòng lệnh) |

## 2. Tải repo và cài thư viện

```powershell
git clone https://github.com/andyluu98/autocad-com-claude.git
cd autocad-com-claude
pip install -r requirements.txt
```

Thư viện được cài: `pywin32` (gọi COM), `openpyxl` (ghi Excel), `shapely` (hình học tường, diện tích phòng).

## 3. Kiểm tra kết nối

1. Mở AutoCAD, mở một bản vẽ bất kỳ hoặc để bản vẽ trống.
2. Chạy:

```powershell
python examples/01_thong-ke-ban-ve.py
```

Kết quả đúng: danh sách bản vẽ đang mở và thống kê đối tượng của bản vẽ đang hiển thị.

Nếu báo "Chua mo AutoCAD": AutoCAD chưa chạy, hoặc Python và AutoCAD chạy ở hai quyền khác nhau (một bên "Run as administrator"). Mở cả hai với cùng quyền.

## 4. Chạy các ví dụ

| Lệnh | Kết quả |
|---|---|
| `python examples/02_dung-mat-bang-nha.py` | Bản vẽ mới với 4 mặt bằng nhà 8 x 20 m, khoảng 10 giây |
| `python examples/03_tao-ban-ve-mau-bang-ke.py` | Bản vẽ mới có 2 bảng kê vật tư mẫu |
| `python examples/04_boc-khoi-luong-bang-ke.py Drawing3` | Excel tổng hợp và soát bảng kê của bản vẽ tên chứa "Drawing3" |
| `python benchmark/do-toc-do.py` | Số đo tốc độ trên máy của bạn |

Các ví dụ tạo bản vẽ mới không tự lưu. Lưu bằng lệnh SAVEAS trong AutoCAD nếu muốn giữ.

## 5. Mở bằng Claude Code

Mở thư mục `autocad-com-claude` trong Claude Code. Claude tự đọc `CLAUDE.md` và skill `autocad-com`. Khi Claude xin quyền chạy lệnh `python`, đồng ý để Claude chạy script.
