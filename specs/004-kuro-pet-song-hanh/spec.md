# Đặc tả tính năng: Kuro pet chạy song hành với cửa sổ Kuro OS

**Nhánh**: `004-kuro-pet-song-hanh` (làm trên `main`) | **Ngày tạo**: 2026-11-30 | **Trạng thái**: Đã làm, chờ người dùng duyệt hình (SC-004)

**Đầu vào**: "Tôi muốn có thể mở song hành, có nghĩa là vừa mở được Kuro OS vừa mở được pet; với lại pet nhìn xấu quá."
Trước đó người dùng đã yêu cầu: pet giống hình nền Kuro (robot trắng, mũ bảo hộ vàng, kính mặt xanh), bấm vào có
bảng tuỳ chọn (phóng to, thu nhỏ, mở cuộc trò chuyện nhỏ), cử động nhiều hơn khi đang nghĩ và làm việc.

**Hiện trạng (bản 59464c2)**: pet chỉ là chế độ "bong bóng" của chính cửa sổ Kuro: muốn thấy pet thì cửa sổ Kuro phải
thu lại, không xem được cả hai cùng lúc. Hình pixel 32x36 ô vẽ tay, người dùng chê xấu.

## Làm rõ

### Phiên 2026-11-30
- Hỏi: kiểu vẽ pet? → Đáp: vector mượt như logo.
- Hỏi: chế độ bong bóng của Alt+K? → Đáp: bỏ bong bóng, Alt+K chỉ còn đầy đủ <-> chat nhỏ.
- Hỏi: ẩn pet rồi bật lại ở đâu? → Đáp: nút trên thanh trên cùng.

## Kịch bản sử dụng

### Câu chuyện 1 - Pet đứng cạnh khi đang dùng Kuro (P1)

Kỹ sư mở Kuro OS ở cửa sổ đầy đủ để làm việc. Một Kuro pet nhỏ đứng ở góc màn hình (trên thanh taskbar), luôn nổi
trên các cửa sổ khác (Kuro, AutoCAD, Excel). Kỹ sư vẫn dùng cửa sổ Kuro bình thường; pet không che, không chiếm
taskbar, không cướp con trỏ gõ phím.

**Chấp nhận**: (1) mở Kuro thì cửa sổ chính và pet cùng hiện; (2) thu nhỏ cửa sổ Kuro xuống taskbar, pet vẫn ở đó;
(3) gõ trong Kuro, AutoCAD không bị pet lấy mất tiêu điểm; (4) kéo pet đi chỗ khác, lần mở sau pet ở đúng chỗ đó;
(5) tắt Kuro thì pet tắt theo.

### Câu chuyện 2 - Pet báo Kuro đang làm gì (P1)

Kỹ sư gửi câu hỏi rồi chuyển sang AutoCAD. Nhìn pet là biết Kuro đang nghĩ, đang chạy công cụ, đang viết câu trả lời
hay đã xong và có tin mới, không cần mở cửa sổ Kuro.

**Chấp nhận**: (1) 4 trạng thái nhìn khác nhau rõ ràng ở cỡ mặc định; (2) trạng thái đổi trong vòng 1 giây sau khi
Kuro đổi việc; (3) trả lời xong mà cửa sổ Kuro đang ẩn hoặc thu nhỏ thì pet báo "có tin mới" đến khi kỹ sư mở lại.

### Câu chuyện 3 - Bấm vào pet để điều khiển (P1)

Bấm vào pet hiện bảng tuỳ chọn: mở cửa sổ Kuro (đưa lên trước, đặt con trỏ vào ô chat), mở chat nhỏ, phóng to pet,
thu nhỏ pet, ẩn pet. Kéo pet để di chuyển.

**Chấp nhận**: (1) bảng tuỳ chọn hiện đủ, không bị cắt khi pet đứng sát mép màn hình; (2) mỗi mục làm đúng việc
ghi trên nhãn; (3) cỡ pet và trạng thái ẩn/hiện được nhớ sau khi mở lại Kuro.

### Câu chuyện 4 - Pet đẹp, giống Kuro trên hình nền (P1)

Pet nhìn ra ngay là nhân vật Kuro trên logo: robot trắng bóng, mũ bảo hộ vàng, kính mặt xanh đậm có mắt phát sáng,
tai nghe xanh. Đường nét mượt, sắc ở mọi tỉ lệ màn hình (100%, 125%, 150%), không răng cưa, không khung nền vuông.

**Chấp nhận**: người dùng xem ảnh và chạy thử rồi duyệt là đẹp (phải duyệt trước khi phát hành).

## Yêu cầu chức năng

- **FR-001**: Pet là cửa sổ riêng của app desktop, chạy song song với cửa sổ Kuro chính; không có nút trên taskbar.
- **FR-002**: Pet luôn nổi trên cùng và không nhận tiêu điểm bàn phím khi bấm hay kéo.
- **FR-003**: Nền quanh nhân vật trong suốt hoàn toàn; chỉ phần thân nhân vật bắt chuột.
- **FR-004**: Pet nhận trạng thái từ chính Kuro trên máy (rảnh, đang nghĩ, đang chạy công cụ, đang viết, có tin mới),
  kể cả khi cửa sổ chính đang thu nhỏ.
- **FR-005**: Mỗi trạng thái có cử động riêng; máy bật "giảm chuyển động" của Windows thì đứng yên.
- **FR-006**: Bảng tuỳ chọn: mở Kuro, mở chat nhỏ, phóng to, thu nhỏ, ẩn pet. Bật lại pet từ cửa sổ Kuro
  bằng một nút nhỏ hình Kuro trên thanh trên cùng (cạnh nút sáng/tối), bấm để ẩn/hiện pet.
- **FR-007**: Vị trí, cỡ, bật/tắt pet lưu theo từng máy (trong `state/`), không đồng bộ giữa các máy.
- **FR-008**: Phần pet nằm trong mã Kuro để mọi máy cài Kuro đều có; máy không tạo được cửa sổ pet thì Kuro vẫn chạy
  bình thường, không báo lỗi chặn.
- **FR-009**: Bỏ chế độ bong bóng: Alt+K chỉ còn đầy đủ <-> chat nhỏ. Pet thay vai trò bong bóng (tránh hai con
  Kuro trên màn hình). Mã pixel của bản 59464c2 trong cửa sổ chính được gỡ.
- **FR-010**: Pet vẽ vector mượt giống logo (khối bo tròn, bóng sáng, mắt phát sáng); cử động mượt: nhún nhẹ khi
  rảnh, chớp mắt, đảo mắt + 3 chấm suy nghĩ khi nghĩ, nhìn xuống bảng gõ chữ khi chạy công cụ, mấp máy khi viết,
  nháy mắt khi có tin mới. Dáng ngoài cố định (đo 2026-11-30: chỉ cắt cửa sổ theo hình mới trong suốt được, xem
  plan.md), nên không nghiêng đầu hay vẫy tay ra ngoài dáng.

## Tiêu chí thành công

- **SC-001**: Mở Kuro, trong 3 giây pet hiện cùng cửa sổ chính; app không mở chậm thêm quá 0,5 giây so với hiện tại.
- **SC-002**: Gõ liên tục trong AutoCAD hoặc Kuro 1 phút, pet không lần nào lấy mất tiêu điểm.
- **SC-003**: Pet chạy hoạt hình không làm CPU tăng quá 2% khi rảnh (đo bằng Task Manager).
- **SC-004**: Người dùng duyệt hình pet là đẹp.

## Phạm vi không làm

- Pet trên điện thoại, pet trên trình duyệt web (chỉ app desktop Windows).
- Pet đi lại trên màn hình, nói chuyện bằng bong bóng chữ, âm thanh.
- Nhiều pet hoặc đổi nhân vật.

## Giả định

- App desktop dùng pywebview (WebView2) như hiện tại; mở được nhiều cửa sổ trong cùng tiến trình.
- Cửa sổ trong suốt của WebView2 chạy được trên Windows 10/11 (phải đo ở bước kế hoạch, theo nguyên tắc II).
- Hình mẫu lấy từ `dashboard/kuro_os_512.png` (logo hiện có), không dùng nhân vật của app khác.
