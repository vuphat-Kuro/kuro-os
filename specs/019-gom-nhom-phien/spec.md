# Đặc tả 019: Gom phiên vào nhóm

Ngày: 31/12/2026. Người yêu cầu: anh Phát, từ ý của anh Nghĩa ("Kéo thả phiên linh hoạt": một dự án có 71 phiên,
muốn có một phiên tổng rồi kéo các phiên liên quan vào).

## Làm gì
1. Kéo một phiên thả lên phiên khác: thành phiên con của phiên đó. Kéo ra tên dự án: thành phiên lẻ.
2. Nút **Nhóm mới**: đặt tên, tích các phiên cần gom.
3. Nút **Chuyển vào nhóm** trên từng phiên, dùng được trên điện thoại (không kéo thả được).
4. Nhãn "Đang xử lý" không bẻ dòng, tên model dài thì rút gọn bằng dấu ba chấm.

## Quy tắc
- Nhóm là một phiên bình thường có phiên con (cột `parent` của specs/015), không có loại dữ liệu mới.
- Chỉ gom trong cùng một dự án. Không thả vào chính nó, không thả phiên mẹ vào phiên con cháu của nó.
- Chuyển phiên mẹ thì các phiên con đi theo. Xoá nhóm thì phiên con được giữ lại.
- Gom nhóm không đổi nội dung, không đổi giờ cập nhật, không gọi AI nên không tốn token.
- Nhóm xếp theo hoạt động mới nhất bên trong.

## Cách làm
- Luật "phiên nào được vào đâu" nằm một chỗ, bằng Rust: `vo/src/xep_phien.rs`, lệnh `kuro-vo.exe xep-phien`.
- Máy chủ: `POST /api/sessions/xep-nhom` (`server/phien_con.py` gọi Rust rồi ghi `kuro.db`).
- Kéo thả và nút nằm trong trang web nên viết bằng JavaScript: `dashboard/app.js`.
- Không có bản Python dự phòng: `kuro-vo.exe` bị chặn thì báo lỗi rõ, không đổi gì.

## Kiểm thử
- Rust: `luat_xep`. Python: `test_gom_phien_vao_nhom`, `test_nhom_cu_nam_ngoai_gioi_han_van_du`. Giao diện: `test_soat_ui`.
