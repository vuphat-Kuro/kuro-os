# Bẫy khi làm việc với AutoCAD dòng lệnh (đã gặp, lõi đã xử lý)

| Bẫy | Cách lõi xử lý | Khi vẫn lỗi |
|---|---|---|
| Đường dẫn tương đối hoặc gạch chéo ngược làm `accoreconsole` không mở được tệp | `cad.cad()` đổi sang đường dẫn tuyệt đối, gạch chéo xuôi | Kiểm tên tệp có ký tự lạ |
| Bản vẽ có xref thiếu, AutoCAD dừng ở "Press ENTER" | Tệp lệnh mở đầu bằng 2 dòng trống | Xem `chen_*.log` trong thư mục kết quả |
| Bản vẽ đang mở ở tab Layout, kết quả vẽ nhầm vào Layout | `nap_ket_qua.lsp` đặt `TILEMODE 1`, `CTAB Model` | |
| Chữ dùng phông SHX hiển thị lỗi tiếng Việt, không đúng chuẩn PT-CAD | Tạo TextStyle `Arial` (arial.ttf) nếu chưa có; đọc ngược kiểm style | |
| Chạy lại bị chồng đối tượng | Lệnh LISP xóa đối tượng cũ trên `RD-FILL-*` của bản sao trước khi vẽ; mỗi lần chạy mở lại bản gốc | |
| Lưu đè bản gốc | `chen_ket_qua` từ chối khi tên ra trùng bản gốc hoặc đã tồn tại | |
| Mở nhầm bản cũ cùng tên (danh sách tệp gần đây của AutoCAD, liên kết tên ngắn trong khung chat) | Tên tệp có thời điểm chạy, mỗi lần một thư mục mới | Luôn giao đường dẫn đầy đủ |
| `FILEDIA` bị để 0 sau khi chạy | Tệp lệnh trả `FILEDIA 1` ở cuối | Gõ `FILEDIA 1` |
| DXF 150-260 MB đọc mất vài phút | Đệm `.pkl` cạnh DXF; DXF kiểm đọc ngược nằm trong thư mục tạm, tự dọn | |
| Máy không có AutoCAD bản đầy đủ (AutoCAD LT không có `accoreconsole`) | `moi-truong` báo; dùng DXF có sẵn với `--khong-dwg` | Đặt biến `PLDD_ACCORECONSOLE` nếu AutoCAD cài ở chỗ khác |
| Bash (Git Bash) đổi dạng đường dẫn khi truyền cho chương trình Windows | Gọi Python trực tiếp với đường dẫn trong dấu ngoặc kép | Đặt `MSYS2_ARG_CONV_EXCL="*"` |
