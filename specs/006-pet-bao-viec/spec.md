# Đặc tả + kế hoạch: Kuro pet báo việc và lệnh nhanh

**Nhánh**: `006-pet-bao-viec` (trên `main`) | **Ngày**: 2026-11-30 | **Nền**: specs/004, 005 | **Đầu vào**: "Nghĩ thêm
công việc tác dụng của pet" -> 6 gợi ý -> người dùng: "làm hết".

## Yêu cầu

1. **Tệp mới trong dự án**: tệp mới xuất hiện trong `01_TAI_LIEU/` của dự án đang mở (không có thư mục đó thì gốc dự
   án, chỉ 1 cấp, chỉ tệp hồ sơ: pdf, dwg, dxf, xls(x), doc(x), ảnh, ifc) -> pet bong bóng "Có tệp mới ..."; bấm -> chat
   nhỏ có sẵn đường dẫn. Không theo dõi dự án nằm trên kho mạng (nặng, chỉ đọc). Tệp phải đứng yên 2 lần quét (chép xong).
2. **Nhắc việc theo lịch**: loại việc hẹn mới `nhac` (chỉ nhắc, không gọi AI), có thể `mot_lan`. Người dùng nói với Kuro
   ("nhắc tôi ngày 25 hằng tháng 8h làm BCSL") -> AI gọi công cụ `hen_nhac` (Claude và Codex). Đến giờ -> pet bong bóng
   (cả khi đang mở Kuro) + Telegram như cũ. Việc hẹn có AI (báo cáo tuần, soát hồ sơ) chạy xong cũng báo qua pet;
   bấm bong bóng mở đúng phiên kết quả.
3. **Bản Kuro mới**: kiểm tra phiên bản thấy bản mới -> pet hình updating + bong bóng; bấm -> chạy cập nhật (có hỏi lại).
4. **Kết nối**: Kuro đang chạy công cụ AutoCAD/Revit/IFC/Tekla -> pet hình connecting thay cho working. Menu "Kiểm tra
   AutoCAD/Revit": báo app nào đang mở.
5. **Lệnh nhanh**: menu pet có các câu hỏi mẫu ngành; bấm -> chat nhỏ điền sẵn, người dùng sửa và tự gửi. Danh sách nằm
   trong `state/pet-lenh-nhanh.txt` (mỗi dòng `Tên | câu hỏi`, `{copy}` = chữ vừa copy, `{thang}`/`{nam}` = tháng/năm),
   mục "Sửa lệnh nhanh" mở tệp bằng Notepad.
6. **Nói thay gõ**: menu "Nói câu hỏi" -> chat nhỏ + bật nhập giọng nói của Windows (Win+H).

## Cách làm

| Việc | Tệp |
|---|---|
| Quét tệp mới mỗi 10 s (`pet_theo_doi.quet`), broadcast `{type: "tep_moi"}` | `server/pet_theo_doi.py` (mới), `server/main.py` |
| `kieu: nhac` + `mot_lan`, `scheduler.them/xoa_nhac`, hook `khi_xong` -> broadcast `{type: "nhac"}` | `server/scheduler.py`, `server/main.py` |
| Công cụ `hen_nhac(hanh_dong, ten, cron, noi_dung, mot_lan, id)` | `server/calc.py`, `server/kuro_mcp.py`, `server/cli_engines.py` |
| Bong bóng có hành động khi bấm (`__petBamBongBong`), động tác một lần từ JS (`api.pet_dong_tac`) | `dashboard/pet.js`, `app_desktop.py` |
| Hook tệp mới, nhắc, bản mới, công cụ CAD -> `noi` | `dashboard/app.js` |
| Menu: lệnh nhanh, sửa lệnh nhanh, nói câu hỏi, kiểm tra AutoCAD/Revit | `app_desktop.py` |

## Kiểm tra

- Test: đọc tệp lệnh nhanh + thay `{thang}`; `them_nhac` kiểm cron sai; nhắc `mot_lan` tự tắt; quét tệp mới bỏ tệp đang
  chép và thư mục Kuro.
- Bộ thử app: broadcast giả `tep_moi`, `nhac` -> bong bóng hiện; bấm bong bóng -> hành động.
- Chưa thử được tự động: Win+H (giọng nói), cập nhật thật.

## Danh sách việc

- [x] T1 `pet_theo_doi.py` + vòng quét trong `main.py`
- [x] T2 `scheduler`: nhac, mot_lan, them/xoa, khi_xong; `main.py` broadcast
- [x] T3 công cụ `hen_nhac` cho Claude + Codex
- [x] T4 `pet.js`: hành động bong bóng, ảnh nhac/cap_nhat/noi; `app_desktop.py`: pet_dong_tac, menu mới, lệnh nhanh
- [x] T5 `app.js`: tep_moi, nhac, bản mới, công cụ CAD
- [x] T6 test + bộ thử

**Kết quả 2026-11-30**: 49/49 test; bộ thử app: bong bóng tệp mới -> bấm -> đường dẫn vào ô chat, nhắc việc, bản mới, lệnh nhanh (tháng 11/2026), trạng thái điều khiển CAD, kiểm tra kết nối, menu dựng không lỗi. Chưa thử: Win+H, cập nhật thật, AI gọi hen_nhac qua lượt chat thật.
