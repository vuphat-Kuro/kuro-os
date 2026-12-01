# BỘ CẤU HÌNH & THƯ VIỆN AUTOCAD CHUẨN PT-CAD STANDARD v1.0 (`PT-CAD-04` & `PT-CAD-05`)

> **Phòng Kỹ thuật - Thi công · Công ty CP Đầu tư và Xây dựng Giao thông Phương Thành (`PKTTC`)**
> Sinh đồng bộ từ nguồn chuẩn `06-QuyTac/PT-CAD-Standard/pkttc_standard.json` (v1.0) · Kiểm thử thực tế trên AutoCAD 2020 (`R23.1`).

---

## 1. Danh mục 11 Tệp Sản phẩm Chính thức

| STT | Tên tệp | Loại | Nội dung & Phạm vi sử dụng |
| :---: | :--- | :---: | :--- |
| 1 | `PT-CAD-GENERAL.dwt` | Template nền tảng | 15 Layer `GN-`/`AN-`/`XR-`, 5 TextStyle 100% Unicode (`uv-abc` 2,0 mm + 4 cỡ `Arial Unicode MS`), 13 DimStyle mm (`D*`, `DA3-*`), 3 khung tên + 12 Block lõi, Layout `A3-NOIBO` & `A1-NOIBO` khóa sẵn Viewport (`INSUNITS = 4`, mm) |
| 2 | `PT-CAD-ROAD.dwt` | Template Đường | 34 Layer (`GENERAL` + `19 ROAD/SV/DR`), 5 TextStyle Unicode, 6 DimStyle hệ mét (`DM50`..`DM2000`), `INSUNITS = 6` (m), Layout khóa Viewport |
| 3 | `PT-CAD-BRIDGE.dwt` | Template Cầu | 37 Layer (`GENERAL` + `22 BRIDGE`), 5 TextStyle Unicode, 13 DimStyle mm (`D*`, `DA3-*`), `INSUNITS = 4` (mm), Layout khóa Viewport |
| 4 | `PT-CAD-TEMP.dwt` | Template BPTC | 35 Layer (`GENERAL` + `20 TEMP`), `TP-PERM-REF` thiết lập Transparency 40%, 5 TextStyle Unicode, 13 DimStyle mm, `INSUNITS = 4` (mm), Layout khóa Viewport |
| 5 | `PT-CAD-STANDARD.dws` | CAD Standards | Chứa đầy đủ **76 Layer**, **5 TextStyle (`uv-abc`, `Arial Unicode MS-20`, `Arial Unicode MS`, `Arial Unicode MS-35`, `Arial Unicode MS-50`)**, toàn bộ **DimStyle (`D*`, `DA3-*`, `DM*`)** và **Linetype** để chạy `STANDARDS` / `CHECKSTANDARDS` |
| 6 | `PT-MONOCHROME.ctb` | Plot Style Đen trắng | **CTB Hybrid**: 255 màu ACI đặt `Lineweight = Use object lineweight`; ACI `1-7`, `10-249` in Đen 100%; ACI `8-9` Screening 75%; ACI `250-255` Screening 50% |
| 7 | `PT-COLOR.ctb` | Plot Style Màu | **CTB Hybrid**: 255 màu ACI đặt `Use object color` và `Lineweight = Use object lineweight`; ACI `251-254` Screening 65% làm mờ nền tham chiếu |
| 8 | `PT-LINETYPES.lin` | Thư viện nét | Chuẩn ISO mm: `HIDDEN`, `CENTER`, `DASHED`, `PHANTOM` và 4 nét chuyên ngành (`PT-CAP-DUL`, `PT-ONG-NGAM`, `PT-TALUY`, `PT-RAO`) |
| 9 | `PT-HATCH.pat` | Thư viện Hatch | 5 mẫu Hatch chuẩn đơn vị mm (`PT-CONC`, `PT-STEEL`, `PT-EARTH`, `PT-GRAVEL`, `PT-ASPHALT`) |
| 10 | `PT-TITLEBLOCK.dwg` | Thư viện Khung tên | Chứa và chèn mẫu sẵn **3 Block Khung tên Attribute** (`KT_NOIBO_A3`, `KT_NOIBO_A1`, `KT_DUAN`) với đủ **16 Tag Attribute** |
| 11 | `PT-BLOCKS.dwg` | Thư viện Ký hiệu lõi | Chứa và chèn mẫu sẵn **12 Block ký hiệu lõi** (`PT-SYMB-ELEV`, `COORD`, `KM`, `SEC`, `DET`, `NORTH`, `SLOPE`, `REBAR`, `WELD`, `ASBUILT`, `REV`, `GRID`) |

---

## 2. Hướng dẫn Sử dụng Nhanh trên AutoCAD (2020 - 2025+)

1. **Khai báo đường dẫn mẫu & nét in (`OPTIONS > Files`):**
   - `Template Settings > Drawing Template File Location`: trỏ tới thư mục `PT-CAD-v1\`.
   - `Printer Support File Path > Plot Style Table Search Path`: thêm thư mục `PT-CAD-v1\`.
   - `Support File Search Path`: đảm bảo có thư mục font chứa `uv-abc.shx` và đã cài font `ARIALUNI.TTF` (`Arial Unicode MS` - tích hợp sẵn trong `05-ThuVien/06-Kho-Font/` và gói cài Kuro).
2. **Tạo bản vẽ mới:** Dùng lệnh `NEW` -> chọn đúng Template chuyên ngành (`PT-CAD-BRIDGE.dwt`, `PT-CAD-ROAD.dwt`, `PT-CAD-TEMP.dwt` hoặc `PT-CAD-GENERAL.dwt`).
3. **Kiểm tra chuẩn bằng `.DWS`:** Gõ `STANDARDS` -> gắn `PT-CAD-STANDARD.dws` -> gõ `CHECKSTANDARDS` để kiểm tra Layer, TextStyle, DimStyle, Linetype.
4. **In ấn:** Chọn Page Setup dùng `DWG To PDF.pc3` và bảng nét `PT-MONOCHROME.ctb` (hoặc `PT-COLOR.ctb`). Không đổi thuộc tính màu/nét trực tiếp trên đối tượng (giữ 100% `BYLAYER`).
