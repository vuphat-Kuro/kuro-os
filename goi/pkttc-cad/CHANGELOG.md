# Lịch sử phiên bản `pkttc-cad`

## 1.0.10 (17/12/2026)
- Bỏ công cụ `DTA` (tệp `DTA (v2).VLX` báo "Hết hạn !"): gỡ tệp, lệnh và mục menu.
- **Phát hành cho cả phòng:** bỏ khóa `khoa_cai` trong `goi.json`, máy khác cài được từ tab Plugins của Kuro (anh Kiều Linh Nghĩa quyết định 17/12/2026).
- `LGDC`, `LOPC`: bổ sung `NK-WorkSpace.cuix` và `Profiles.arg` vào `Contents/Shared/` (lấy từ `AutoLisp\Thu vien` của kho gốc; trước đây gói thiếu nên hai lệnh báo không tìm thấy tệp).
  - `LGDC` chép tệp giao diện sang `%LOCALAPPDATA%\PKTTC\GiaoDien\NK-WorkSpace.cuix` rồi nạp bản sao đó (không nạp thẳng tệp trong bundle: AutoCAD ghi tùy biến vào tệp đang nạp và giữ tệp, cập nhật plugin sẽ làm mất hoặc hỏng). Chạy lại `LGDC` là trả giao diện về bản chuẩn. Lệnh tự đặt `FILEDIA = 0` trong lúc chạy `MENULOAD` rồi trả lại.
  - `LOPC` sửa dòng `MenuFile` của `Profiles.arg` sang tệp giao diện của máy đang chạy trước khi nhập. Tệp gốc ghi `C:\0.DATA\Tien ich P.KT-TC\Thu vien\NK-WorkSpace`; nhập nguyên văn thì AutoCAD báo "Customization file load failed" và mất menu (đã gặp khi thử trên AutoCAD 2020). Profile nhập vào tên `Profiles` và thành Profile đang dùng; cần khởi động lại AutoCAD.
  - `Profiles.arg` trong gói là bản đã lọc bằng `nguon/lam_sach_profiles_arg.py` (kho Kuro là kho công khai): bỏ 279 giá trị là lịch sử tệp và đường dẫn riêng của máy lập ra nó năm 2020 (danh sách tệp vừa mở, tệp vừa chèn, Drawing Recovery, tên tài khoản, đường dẫn tin cậy); giữ phần thiết lập. Bản gốc ở kho AutoLisp của phòng không đổi.
  - Đã thử hai lệnh trên AutoCAD 2020 bằng một Profile tạm. Chưa thử trên AutoCAD đời khác (`Profiles.arg` xuất từ AutoCAD 2020).
- Đổi font theo tên lệnh của phòng: chỉ còn `VFC`, `VFCA`, `C2U`. Bỏ hai bí danh `FIXFONT`, `AJSFIXFONT` (tên lệnh của plugin AJS; máy có AJS thì hai tên này luôn mở công cụ AJS, không chạy `VFC`) khỏi LISP và menu.
- `FILEDIA` mặc định 1: mỗi lần mở bản vẽ trong AutoCAD giao diện, bộ nạp đặt lại `FILEDIA = 1` nếu đang là 0 (không áp dụng cho `accoreconsole`).
- Sửa lỗi do 1.0.9 gây ra ở `XX`: bỏ `QAFLAGS` làm `EXPLODE` chỉ nhận từng đối tượng, không quét chọn được. Nay chọn trước bằng `ssget` rồi `EXPLODE` cả tập với `QAFLAGS = 1` trong khung `pk:begin`/`pk:end` (Esc hay `U` đều trả `QAFLAGS` về giá trị cũ).
- Menu KTTC còn 258 mục / 269 lệnh LISP.
- Kiểm thử trên AutoCAD 2020 giao diện qua COM với `FILEDIA = 1`: 280 lệnh gõ thử (4 lệnh không chạy tự động: `CQ` thử riêng, `LGDC`, `LOPC` thử riêng, `XOATENMAYINREG` xóa registry) và 156 ca chức năng, không ca nào treo; so từng ca với 1.0.9 chỉ khác ở các điểm đã sửa. Thêm 10 ca cho điểm mới (`FILEDIA` tự về 1 khi mở bản vẽ, `DTA` đã bỏ, `XX` chọn trước rồi `U` một lần) và 2 ca `LGDC`, `LOPC`.
- **Giới hạn đã biết khi phát hành:** mới thử trên một máy, AutoCAD 2020, nhánh .NET 4.8; nhánh .NET 8 (AutoCAD 2025 trở lên) mới biên dịch, chưa chạy. Chưa thử in thật (`INN`, `INP`, `MPL`), `TEXTOEXCEL`, bản vẽ dự án lớn. Phần lớn lệnh mới kiểm tới dòng nhắc đầu và thoát bằng Esc. Các công cụ VLX/FAS (`CAC`, `AVT`, `MPL`, `CF`, `CHUYENDOIFONT`, `VLX?`) không có mã nguồn.

## 1.0.9 (16/12/2026)
- Sửa các lỗi tìm được khi kiểm thử từng lệnh trên AutoCAD 2020 giao diện qua COM (287 lệnh, 150 ca chức năng):
  - `PKCAD_INIT` (C#): nhận được đơn vị `m` (trước đây `m`/`M` báo "Invalid option keyword" vì trùng tiền tố với `mm`); nhập sai thì báo và không khởi tạo; hết in lặp dòng nhắc.
  - `000_PKTTC_Runtime.lsp` (`pk:native`): biến tạm (`CLAYER`) đặt trong `commandWillStart`, trả trong `commandEnded` nên nằm trong bước Undo của lệnh gốc. `U` sau `DT`, `DX`, `DR`, `DD`, `T`, `RT`, `QD`... không còn để layer hiện hành ở `AN-DIM`/`AN-TEXT`.
  - `000_PKTTC_Runtime.lsp` (`pk:begin`): chỉ khung ngoài cùng mở nhóm Undo. `SL` (gọi `CHL`, `CTL`, `CLEL`, `CDL`) hoàn tác trọn bằng một lần `U`.
  - `XX`: bỏ `QAFLAGS` (không có tác dụng vì biến về 0 trước khi chọn; `U` sau lệnh làm `QAFLAGS` kẹt ở 1).
  - `CQ`: chỉ đóng thẳng khi `DBMOD = 0`; bản vẽ có thay đổi (kể cả chỉ đổi biến, zoom) thì để AutoCAD hỏi. Trước đây gửi `_.CLOSE _Y` nên với `FILEDIA = 0` bản vẽ bị đóng và bỏ thay đổi không hỏi.
  - `VV`, `VD`: gõ ở tab Model thì nhắc chuyển Layout (trước đây `VV` treo chờ Esc, `VD` báo "Command not allowed in Model Tab").
  - `CR`: chỉ đặt `DIMCEN`, không đổi layer (trước đây Esc để lại layer hiện hành `GN-AXIS-CL`).
- Menu KTTC: hai mục `FIXFONT`, `AJSFIXFONT` đổi tên thành "Đổi bảng mã bằng công cụ AJS" (máy có plugin AJS thì lệnh mở công cụ AJS, không có thì chạy `VFC`).
- `pkttc_setup.py`: `install` và `install --hot-shared` từ chối khi máy đang có bản mới hơn gói (thêm `--force` nếu chủ ý hạ cấp); có test `test_khong_ha_cap_ban_dang_cai_moi_hon`.
- Khôi phục mã nguồn 1.0.8 bị lần tự cập nhật Kuro 11/12/2026 cất vào `git stash` (gói trên máy từng lùi về 1.0.7 trong khi bản cài là 1.0.8).

## 1.0.8 (09/12/2026)
- Kiểm tra đối chiếu 1-1 và kiểm thử A/B toàn bộ 93 tệp AutoLISP/FAS/VLX so với bộ gốc (`D:\...\AutoLisp`) trên `accoreconsole.exe` (AutoCAD 2020) và vá triệt để các lỗi phát hiện được:
  - Bổ sung 10 tệp block ký hiệu (`CD.DWG`, `CD1..3.DWG`, `MC1..4.DWG`, `DDOC.DWG`, `DDOC1.DWG`) vào `Contents/Shared/Blocks/` (trước đây thiếu khỏi bundle khiến `CD`/`WC`/`DS` và `UP` lỗi không chèn được block), cập nhật `PKTTC_Loader.lsp` (2 bản), `build_pkttc_cad.py` (`PackageContents.xml` + stage `*.fas`/`*.vlx`), giữ `Templates/` sạch gọn.
  - Sửa `000_PKTTC_Runtime.lsp`: đổi Layer mặc định fallback từ `"AN-DETAIL"` (lệch bảng 76 Master Layers) sang `"GN-DETAIL"`; sửa `pk:restore-frame` và `pk:end-undo` bỏ `*push-error-using-command*`/`*pop-error-mode*`, đưa hoàn trả biến hệ thống/file/DCL/`*error*` lên trước mọi lời gọi lệnh và dùng `command-s` an toàn (tránh `"INTERNAL error in FAIL"` khiến không trả `OSMODE`).
  - Sửa `AutoLoadPKTTC_QLDA.lsp`: thêm hàm `PK:load-bin-cmd` chống đệ quy vô tận (`set sym nil` + `findfile` + `apply sym nil`) cho 7 tệp `.VLX`/`.FAS`, sửa tên lệnh thật của `convertfont.VLX` (`CHUYENDOIFONT`, `CFU`, `CFT`, `CFV`, `CFX`, `CFK`, `CF-`, `CF+`, giữ alias `CONVERTFONT`) và `vlx.VLX` (`VLX?`, giữ alias `VLX`), bỏ `ARROW_ON_POLYLINE` (đã comment trong `Arrow.lsp`).
  - Cập nhật `tao_menu.py` và tái sinh `MenuKttc.cs` khớp 100% lệnh LISP thực tế (272 lệnh LISP / 261 mục menu).
  - Sửa `Lenh tat Cad.LSP` (`PKLT:edit-prev`): luôn `(ssget)` hoặc `(ssget "_P")` trước khi gọi `vl-cmdf` cho `C/R/RO/S/SC/RF/DRO` (tránh lỗi `Unknown command "M"`).
  - Sửa lỗi từ khóa `"_non"` tại prompt không hỗ trợ: bỏ `"_non"` trong `_.COPYBASE`/`_.PASTEBLOCK` ở `Block Quick (Lenh B - BB - QB).lsp` và `Trich chi tiet (TCT).lsp`, trong `_.-PLOT` ở `INP - In Preview de copy hinh sang Excel.lsp` (thêm `OSMODE=0`), và trong `_.-BOUNDARY` ở `SS.lsp`.
  - Gia cố `Trich chi tiet (TCT).lsp`: kiểm tra kết quả `_.PASTEBLOCK` là `INSERT` mới trước khi `_.XCLIP`/`_.MOVE` để tránh treo/lỗi khi clipboard trống.
  - Sửa `Arrow.lsp` (`c:Ar3`): thay `(ai_sysvar '("OSNAPZ" . 1))` bằng `(setvar "OSNAPZ" 1)` vì `pk:begin`/`pk:end` đã quản lý `OSNAPZ`, loại bỏ phụ thuộc ngoài `AI_SYSVAR`.
- Xuất bộ hồ sơ nghiệm thu & kiểm chứng tại `nguon/kiem_thu/` (`doi_chieu_tinh.py`, `chay_kiem_thu_ab.py`, `BANG_KIEM_TRA_93_LISP.xlsx`, `BAO_CAO_KIEM_TRA_LISP.md`).

## 1.0.6 - 1.0.7 (03-08/12/2026)
- Tối ưu trình nạp LISP 3 tầng, đóng gói `PKTTC.CAD.bundle` kèm `TextHub` và khóa `khoa_cai` giới hạn cài đặt trong phạm vi máy phát triển trong giai đoạn kiểm thử.

## 1.0.5 (02/12/2026)
- Quy tắc vẽ chỉ dùng bộ Arial: chữ Dim (`DIMTXSTY`) là `Arial` (`Arial-20` cho Dim chữ 2,0 mm), `TEXTSTYLE` mặc định `Arial`; 14-20 DimStyle trong các mẫu `.dwt/.dws` đã đặt lại, 10 chữ ký hiệu dùng `uv-abc` trong khung tên/thư viện Block đã chuyển sang Arial. `uv-abc` (SHX) vẫn tạo sẵn nhưng tùy chọn, không nằm trong quy tắc (`text_styles_standard` còn 4 style Arial).
- Menu KTTC: thử lại 40 lần (mỗi 2 giây) nếu AutoCAD khởi động bằng COM chưa sẵn sàng. Đã thử trên AutoCAD 2020: menu có đủ 2 nhóm, nhãn tiếng Việt, tab và macro đúng; `PKCAD_INIT` đổi tên style `Arial Unicode MS*` cũ thành `Arial*` đúng.

## 1.0.3 (01/12/2026)
- Font chuẩn đổi từ `Arial Unicode MS` sang `Arial` (có chữ đậm thật, có sẵn trong Windows, đẹp hơn): style `Arial-20`, `Arial`, `Arial-35` và `Arial-50` (đậm). `PKCAD_INIT` và `111` đổi tên style cũ `Arial Unicode MS*` rồi đặt font Arial; `UP` vẫn hiểu tên cũ.
- Tạo lại bộ mẫu `.dwt`, `.dws`, `PT-BLOCKS.dwg`, `PT-TITLEBLOCK.dwg` với style mới; Layout `A1/A3-NOIBO` đặt sẵn thiết bị `AutoCAD PDF (General Documentation)`.
- TextHub 0.9.4: font đích mặc định `Arial`.
- Thêm `references/KY_TU_DAC_BIET.md`: ký tự Arial không có và cách thay.

## 1.0.2 (01/12/2026)
- Menu `KTTC` viết bằng C# (`MenuKttc.cs`), tên lệnh tiếng Việt, cột phải là lệnh gốc; nhóm `Chung` (bỏ `RR`) và nhóm `Đổi font sang Unicode` (TextHub, AutoCAD 2020).
- Gộp TextHub (0.9.3) vào gói: `texthub-cad/`, `pkttc_setup.py` cài/gỡ cả 2 bundle.

## 1.0.0 (01/12/2026)
- Đóng gói `PKTTC.CAD.bundle` đa nhánh `.NET 4.8` (`R23.1-R24.3`) + `.NET 8.0` (`R25.0-R29.0`) + `Shared` (`R22.0-R29.0`).
- Tích hợp 76 Master Layers, 5 TextStyle Unicode (`uv-abc`, `Arial Unicode MS-20`, `Arial Unicode MS`, `Arial Unicode MS-35` Bold, `Arial Unicode MS-50` Bold), 12 tệp chuẩn `PT-CAD-v1`, 16 font SHX Unicode, kho 361 font TrueType/SHX và trọn bộ 83 tệp AutoLISP PKTTC đã kiểm thử trên AutoCAD 2020.
- Triển khai các lệnh .NET chính: `PKCAD_ABOUT`, `PKCAD_INIT`, `PKCAD_AUDIT`, `PKCAD_FIX_VPORT` (xử lý mọi Layout & Layer khóa), `PKCAD_DIM_OVERRIDES` (chỉ báo cáo, không xóa), `PKCAD_RELOAD`, `PKCAD_CHECK_UPDATE`.
- Triển khai `pkttc_setup.py` và `cai_dat.ps1` hỗ trợ cài đặt đa máy không cần Admin và cập nhật 3 đường an toàn.
