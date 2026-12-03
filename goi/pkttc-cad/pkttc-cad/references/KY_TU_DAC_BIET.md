# Ký tự đặc biệt khi dùng font Arial (chuẩn PT-CAD từ 01/12/2026)

Thử trên AutoCAD 2020 (màn hình và xuất PDF), style `Arial` và `Arial-35` (đậm).

## Đã vẽ đúng, dùng bình thường
- Toàn bộ chữ Việt có dấu (`Ả Ế ọ Ố Ỡ Ơ Ư ợ ẫ ờ ặ Đ ...`), cả chữ thường và đậm.
- `Ø` (gõ `%%c` hoặc ký tự `Ø`), `±` (`%%p`), `°` (`%%d`), `² ³ ½ ¼ ¾`, `≥ ≤ ≠ ≈ ∞ √ ∆ Σ π µ`, chữ Hy Lạp `φ Φ α β γ δ ε θ λ ω Ω`, `‰ ′ ″`, mũi tên `← ↑ → ↓`, `• × ÷ – — “ ” €  ₫`, `▲ ▼ ■ □ ● ○`.

## Arial không có: AutoCAD tự mượn font khác, dễ lỗi
Trên màn hình AutoCAD vẫn hiện (mượn font Windows khác, nét không đồng bộ). Khi in PDF một số ký tự **mất hẳn** (đã gặp với `⌀` và `℃`), và máy khác có thể hiện ô trống hoặc `?`. Đừng gõ các ký tự này:

| Ký tự lỗi | Thay bằng |
|---|---|
| `⌀` `∅` (đường kính) | `%%c` (ra `Ø`), hoặc `Ø`, hoặc `φ` |
| `℃` `℉` | `°C`, `°F` (gõ `%%dC`) |
| `㎡` `㎥` `㎝` `㎜` `㎞` | `m²`, `m³`, `cm`, `mm`, `km` |
| `₀`..`₉` (chỉ số dưới), `⁰` `⁴`..`⁹` `⁺` `⁻` (số mũ) | MTEXT: số mũ `10\S-6^;`, chỉ số dưới `H\S^2;O` (dạng `\S` trên^dưới;) |
| `①`..`⑩`, `⑴`.. | vẽ vòng tròn + chữ, hoặc block ký hiệu, hoặc `(1)` |
| `⇒` `➔` | `→` (có trong Arial) hoặc `->` |
| `✓` `✔` `✗` `★` | chữ `OK`, `x`, hoặc block ký hiệu |
| Ký hiệu từ Word/Excel dán sang (`Ⅰ Ⅱ`, dấu gạch đặc biệt) | gõ lại bằng chữ La Mã thường `I II` và gạch `-` |

## In PDF: chọn đúng thiết bị
- Dùng `AutoCAD PDF (General Documentation).pc3` hoặc `High Quality Print` hoặc `Web and Mobile`: nhúng font, chữ Việt đủ trên mọi máy.
- KHÔNG dùng `DWG To PDF.pc3` và `AutoCAD PDF (Smallest File).pc3`: không nhúng Arial thường, máy xem PDF thiếu Arial (điện thoại, trình xem web) mất hoặc sai chữ Việt. Chữ đậm vẫn nhúng nên khó nhận ra khi thử.
- Các Layout `A1-NOIBO` và `A3-NOIBO` trong mẫu `.dwt` đã đặt sẵn `AutoCAD PDF (General Documentation)`.
- Cần gửi PDF cho nơi dùng trình xem rất cũ: xuất PDF rồi kiểm lại bằng chính trình xem đó, hoặc bật "Convert all text to geometry" trong thuộc tính thiết bị PDF (mất khả năng tìm chữ).

## Bản vẽ cũ dùng `Arial Unicode MS`
`PKCAD_INIT` (và lệnh `111`) đổi tên style `Arial Unicode MS`, `-20`, `-35`, `-50` thành `Arial`, `Arial-20`, `Arial-35`, `Arial-50` rồi đặt font Arial; mọi chữ và Dim đang dùng style đó tự theo. Bản vẽ không chạy hai lệnh này thì giữ nguyên font cũ.

## Đề xuất thêm (chưa làm)
Lệnh `PKCAD_FONTCHECK`: quét TEXT, MTEXT, thuộc tính Block, Dim, bảng; liệt kê chữ có ký tự ngoài Arial theo bảng trên và (nếu bạn đồng ý) thay tự động `℃` sang `°C`, `㎡` sang `m²`, `⌀`/`∅` sang `Ø`.
