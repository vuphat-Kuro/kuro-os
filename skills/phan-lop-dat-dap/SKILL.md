---
name: Phân lớp đắp nền đường
description: "Phân lớp đắp K95, K95*, K98, CPDD, cát và đất bao trên trắc ngang thiết kế DWG/DXF: khảo sát bản vẽ, chạy mẫu 1 cọc, xuất Excel khối lượng, hồ sơ PDF A3 và DWG bản sao có lớp."
group: Vận hành
---

# Phân lớp đắp nền đường trên trắc ngang thiết kế

Skill chạy **chương trình phân lớp đã kiểm trên dự án thật** (lõi `pldd`, Python). AI không tự viết mã tính, không tự nhẩm số: chỉ hỏi tham số, soạn tệp cấu hình, gọi lệnh `pldd_cli.py`, đọc báo cáo kiểm và báo trung thực.

Đã kiểm 12/2026: 138 trắc ngang đường công vụ (cát K90 + sét bao K90) và 17 trắc ngang đường đầu cầu (K95*, K95, K98*, CPDD). Kết quả trùng từng ô với bản người dùng đã duyệt.

## 1. Khi nào dùng
- Người dùng cần chia lớp đắp theo chiều dày thi công, tính diện tích, khối lượng từng lớp, tọa độ KC-CĐ mặt lớp, hồ sơ nghiệm thu phân lớp.
- Đầu vào là trắc ngang thiết kế dạng DWG hoặc DXF.
- Không dùng cho: trắc ngang dạng PDF scan, san nền, hoàn công theo số đo (chưa có).

## 2. Luật cứng
1. **Không tự giả định tham số.** Hỏi người dùng trước khi chạy: phạm vi (đoạn, nhánh do đơn vị mình làm), hạng mục, vật liệu, chiều dày từng hạng mục, quy tắc độ dốc lớp, cách đánh số, mẫu hồ sơ, thông tin pháp lý. Chiều dày lấy theo thi công thử hoặc BPTC đã duyệt. Bảng `cau_hinh/goi_y_chieu_day.json` chỉ để gợi ý cho người dùng chọn.
2. **Bản vẽ gốc chỉ đọc.** DWG kết quả luôn là bản sao mới, lớp phân lớp nằm trên nhóm layer `RD-FILL-*`.
3. **Duyệt mẫu trước, chạy toàn bộ sau.** Luôn chạy `--mau <cọc>` trên 1 cọc đại diện, giao người dùng duyệt, rồi mới chạy cả phạm vi.
4. **Không chèn chữ phụ lên bản vẽ.** Trên DWG chỉ có số lớp, TextStyle Arial TrueType. Không dùng phông SHX.
5. **Không sinh số đo giả.** Cột cao độ thực tế để trống, chỉ điền từ số đo hiện trường.
6. **Lệch thì báo, không sửa cho khớp.** Chênh với nhãn thiết kế hoặc với bảng khối lượng chỉ được cảnh báo kèm số chênh, tên tệp và cọc. Không chỉnh hình học để khớp số.
7. **Không sửa lõi khi đang phục vụ người dùng.** Bản vẽ không nhận được thì soạn hồ sơ nhận dạng mới (JSON). Nếu buộc phải sửa mã lõi thì báo người dùng trước. Sửa xong phải chạy `tu_kiem.py` đạt và chạy lại một bộ đã duyệt thấy trùng số.
8. **Lưu kết quả trong thư mục dự án đang mở.** Không ghi lên kho mạng công ty, trừ vùng ngoại lệ người dùng cho phép.
9. **Giao tệp kèm đường dẫn đầy đủ.** Tên tệp có mã dự án, hạng mục, lý trình và thời điểm chạy, để không mở nhầm bản cũ.

## 3. Chạy lệnh
Dùng Python của Kuro: `<KURO>\.venv\Scripts\python.exe`, thêm `-X utf8`. `<SKILL>` là thư mục chứa tệp này.

```text
python -X utf8 "<SKILL>/scripts/pldd_cli.py" moi-truong
python -X utf8 "<SKILL>/scripts/pldd_cli.py" khao-sat "<bản vẽ.dwg>" --ra "<dự án>/phan_lop/khao_sat"
python -X utf8 "<SKILL>/scripts/pldd_cli.py" chay --cau-hinh "<dự án>/phan_lop/<ma>.json" --mau <tên cọc> [--nhanh 1B] [--hang-muc K98]
python -X utf8 "<SKILL>/scripts/pldd_cli.py" chay --cau-hinh "<dự án>/phan_lop/<ma>.json"
python -X utf8 "<SKILL>/scripts/tu_kiem.py"
```

- `moi-truong`: thiếu thư viện thì cài theo dòng lệnh nó in ra (`requirements.txt`). Không có AutoCAD thì chỉ chạy được khi có DXF và dùng `--khong-dwg`.
- `khao-sat`: chỉ đọc. Lệnh tự chuyển DWG sang DXF (đệm ở `<ra>/_dem`), thử các hồ sơ nhận dạng, rồi in số trắc ngang, các hàng/nhánh, nhãn diện tích có trên bản vẽ. Mã thoát 3 nghĩa là không nhận được.
- `chay`: tạo thư mục mới `<thu_muc_ra>/<ngày_giờ>_<mã>[_MAU_<cọc>]/`, gồm Excel, PDF (kiểu `ket_cau_nen`), DWG bản sao và `bao_cao.json`. Mặc định lệnh chèn DWG bằng AutoCAD dòng lệnh rồi đọc ngược để đếm đối tượng. Lệch số đối tượng thì dừng.
- Bản vẽ 150-260 MB mất vài phút mỗi tệp ở lần đọc đầu. Lần sau lệnh dùng tệp đệm `.pkl` cạnh DXF.

## 4. Quy trình 9 bước
| Bước | Việc | Dừng hỏi người dùng |
|---|---|---|
| 0 | Hỏi đủ tham số ở luật 1; hỏi nơi lưu nếu dự án chưa có quy ước | **Có** |
| 1 | `moi-truong` | Khi thiếu thư viện hoặc AutoCAD |
| 2 | `khao-sat` bản vẽ: hồ sơ nào khớp, bao nhiêu TN, hàng/nhánh nào, nhãn diện tích nào | Khi không khớp hồ sơ nào: báo, đề xuất soạn hồ sơ mới (references/ho-so-nhan-dang.md) |
| 3 | Chép mẫu `cau_hinh/mau_du_an_<kiểu>.json` vào thư mục dự án, điền theo câu trả lời | Thông tin pháp lý, khung tên: hỏi, không tự điền |
| 4 | `chay --mau <cọc đại diện>` | **Có**: giao PDF/Excel/DWG mẫu, chờ duyệt |
| 5 | Sửa cấu hình theo ý người dùng, chạy lại mẫu tới khi duyệt | |
| 6 | `chay` toàn bộ phạm vi | |
| 7 | Đọc `bao_cao.json` và sheet bất thường hoặc đối chiếu: tổng khối lượng, chênh so hồ sơ, số TN, K9, đọc ngược DWG | Lệch lớn: báo kèm tên tệp, cọc, số chênh |
| 8 | Báo kết quả theo mẫu ở mục 6 | |

## 5. Hai kiểu bản vẽ hỗ trợ
| Kiểu | Hồ sơ có sẵn | Nhận dạng vùng | Quy tắc phân lớp | Đầu ra |
|---|---|---|---|---|
| `vung_ve_san` | `dcv_ma_hieu` | Vùng vật liệu vẽ sẵn thành vòng kín trên layer riêng | Mặt chuẩn là đáy khuôn. Vật liệu `co_le`: lề song song dốc lề, lớp lề cuối chưa đầy gộp lên; nền song song mặt chuẩn. Vật liệu khác: lớp 1 đỉnh gấp khúc. Đánh số riêng từng vật liệu, từ trên xuống | Excel (tổng hợp, khối lượng, kiểm khối lượng, bất thường, tọa độ, sheet từng nhánh) + DWG |
| `ket_cau_nen` | `tdtn_tk_dbo` | Ô kết cấu ghép từ đường nét, phân loại theo bề dày trung bình; vật liệu ghép = lề + hố đắp | `song_song` (chiều dày cố định từ trên xuống) hoặc `le_nen` (lề trên đáy vật liệu tham chiếu, nền dưới đáy đó). Tách Trái/Phải | Excel có công thức + PDF A3 (bìa, tổng hợp, sơ đồ, bảng W-L, bản vẽ từng cọc, khung tên để trống tên ký) + DWG |

Chi tiết tham số: `references/cau-hinh-du-an.md`. Quy tắc nghiệp vụ và căn cứ: `references/quy-tac-nghiep-vu.md`. Bẫy AutoCAD: `references/bay-autocad.md`.

## 6. Plugin AutoCAD PKTTC.NenDuong (dùng chung lõi)
Từ 17/12/2026 người dùng làm việc phân lớp trong AutoCAD bằng plugin. Plugin gồm các lệnh `PKPL_THIETLAP`, `PKPL_KIEM`, `PKPL_TINH`, `PKPL_XOA`, `PKPL_XUAT`, `PKPL_HANGLOAT`, `PKPL_NHANDANG`, và gọi chính `pldd_cli.py` của skill này. Cài, gỡ, xem trạng thái: `plugin/cai_plugin.py install | status | uninstall`. Hướng dẫn chi tiết: `plugin/README.md`.
- Khi người dùng nhờ "phân lớp trong AutoCAD" hoặc hỏi lệnh: hướng dẫn plugin; kiểm `cai_plugin.py status` trước.
- Mọi sửa lõi phải giữ đúng định dạng tệp đối tượng (`pldd/nguon_txt.py`) và tệp vẽ (`TepVe`), vì plugin phụ thuộc hai định dạng này. Sửa xong chạy `tu_kiem.py`, rồi chạy `plugin/kiem/thu_accoreconsole.py` trên một bản vẽ đã duyệt.

## 7. Mẫu báo cáo cho người dùng
1. **Kết luận trước**: số TN, tổng khối lượng từng hạng mục hoặc vật liệu, chênh so hồ sơ (%).
2. **Bộ kiểm**: tổng các lớp bằng diện tích vùng (K2); điểm xuất bảng nằm trên biên đa giác, lệch lớn nhất bao nhiêu mm (K9); đọc ngược DWG khớp bao nhiêu trên bao nhiêu đối tượng.
3. **Bất thường**: cọc, loại, số chênh, căn cứ. Ví dụ: nhãn lệch, lớp 1 mỏng dưới 10 cm (TCVN 9436:2012 Điều 7.3.1, cần xác minh với bản đang dùng), dốc lề sai.
4. **Tệp giao**: đường dẫn đầy đủ từng tệp.
5. **Chưa làm, chưa kiểm**: nêu rõ.
