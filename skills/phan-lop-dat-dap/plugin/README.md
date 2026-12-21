# Plugin AutoCAD PKTTC.NenDuong (phân lớp đắp nền đường)

Vỏ .NET mỏng trong AutoCAD. Plugin chỉ làm 3 việc: thu đối tượng của bản vẽ đang mở, gọi lõi Python `pldd` của skill `phan-lop-dat-dap`, vẽ kết quả. Mọi quy tắc phân lớp nằm trong lõi. Skill (cho Kuro) và plugin (cho người dùng AutoCAD) dùng chung một lõi, nên cho cùng một kết quả.

## Cài
```text
<Python của Kuro> plugin\cai_plugin.py install      (cài hoặc cập nhật; đóng AutoCAD nếu đang nạp bản cũ)
<Python của Kuro> plugin\cai_plugin.py status       (bản gói, bản đã cài, Python, lõi, môi trường)
<Python của Kuro> plugin\cai_plugin.py uninstall
```
- Thư mục cài: `%APPDATA%\Autodesk\ApplicationPlugins\PKTTC.NenDuong.bundle`. Không cần quyền quản trị.
- AutoCAD nạp plugin từ lần mở sau.
- `Contents\pldd.cfg` ghi đường dẫn Python của Kuro và `pldd_cli.py` trong `skills\` của Kuro. Mỗi lần Kuro cập nhật, plugin tự dùng lõi mới, không phải cài lại (trừ khi DLL đổi phiên bản).

## Lệnh
| Lệnh | Việc |
|---|---|
| `PKPL_THIETLAP` | Gán tệp cấu hình dự án (.json) và mã nguồn (kiểu `vung_ve_san` nhiều nguồn) cho bản vẽ. Thiết lập lưu trong bản vẽ, không ghi tệp cạnh bản vẽ |
| `PKPL_KIEM` | Chỉ đọc: tính và in số trắc ngang, khối lượng từng hạng mục hoặc nhánh, so với hồ sơ; không vẽ, không xuất tệp |
| `PKPL_TINH` | Phân lớp rồi vẽ lên bản vẽ đang mở. Chọn phạm vi: `TatCa`, `ChonVung` (khung chứa nhãn cọc) hoặc `Mau` (1 cọc). Lọc hạng mục hoặc nhánh nếu cần. Nếu tên bản vẽ chưa có đuôi `_PL`, lệnh đề nghị lưu bản sao `<tên>_PL.dwg` trước. Vẽ lại thì thay đối tượng cũ cùng trắc ngang, không chồng. Một lần Ctrl+Z hoàn tác cả lượt |
| `PKPL_XOA` | Xóa đối tượng do plugin vẽ (nhận bằng dấu ẩn XDATA `PKTTC_PLDD`), trong vùng chọn hoặc toàn bộ; không đụng đối tượng khác |
| `PKPL_XUAT` | Xuất Excel khối lượng, hồ sơ PDF (kiểu `ket_cau_nen`) vào `thu_muc_ra` của cấu hình, mỗi lần một thư mục mới |
| `PKPL_HANGLOAT` | Chạy cả bộ bản vẽ nguồn của cấu hình bằng AutoCAD dòng lệnh (DWG bản sao, đọc ngược kiểm), như lệnh `chay` của skill |
| `PKPL_NHANDANG` | Dạy nhận dạng bản vẽ mới. Người dùng chỉ lần lượt một đối tượng mẫu cho từng vai trò (chữ cọc, lý trình, tim, đường tự nhiên, ô kết cấu...); plugin dựng hồ sơ nhận dạng .json. Ghi đường dẫn hồ sơ vào khóa `ho_so_nhan_dang` của cấu hình rồi chạy `PKPL_KIEM` |

Trên bản vẽ chỉ có số lớp, TextStyle `Arial` TrueType, layer theo `layer_cad` của cấu hình (nhóm `RD-FILL-*`). Mỗi đối tượng mang XDATA: mã trắc ngang, hạng mục, phiên bản plugin, thời điểm vẽ.

## Dựng lại DLL
```text
<Python> plugin\build_plugin.py        (Win_net48 bằng csc + AutoCAD 2020-2024 trên máy; Win_net8 bằng dotnet + NuGet AutoCAD.NET 25)
```
Mã nguồn `nguon\NenDuong.cs` viết theo C# 5 (csc của .NET Framework 4.8). Chỉ dùng `accoremgd`, `acdbmgd` nên nạp được cả trong AutoCAD dòng lệnh (dùng để kiểm).

## Kiểm
- `kiem\thu_accoreconsole.py <dwg> <cấu hình> <thư mục ra> [mã nguồn]`: kịch bản nạp DLL, chạy `PKPL_THIETLAP`, chạy `PKPL_TINH` 2 lần, lưu bản A, chạy `PKPL_XOA`, lưu bản B. Đạt khi bản A đúng số đối tượng tệp vẽ lõi ghi (có XDATA, chữ Arial) và bản B không còn đối tượng của plugin.
- `kiem\gia_lap_xuat_doi_tuong.py`: giả lập phần xuất đối tượng của plugin từ DXF, để kiểm lõi đọc tệp đối tượng mà không cần AutoCAD.

## Giới hạn bản 0.1.0
- Cần Kuro trên máy (dùng Python và skill của Kuro). Máy không có Kuro thì chưa chạy được; muốn chạy được cần gói Python nhúng (bản sau).
- Mới thử trên AutoCAD 2020 (nhánh .NET 4.8), qua AutoCAD dòng lệnh. Nhánh .NET 8 (AutoCAD 2025+) đã biên dịch nhưng chưa chạy thử.
- Chưa có nhóm "Nền đường" trên menu KTTC; dùng lệnh gõ.
- Khi `PKPL_TINH`, `PKPL_XUAT` chạy, AutoCAD đứng chờ đến khi lõi tính xong. Bản vẽ lớn có thể mất 1-2 phút.
