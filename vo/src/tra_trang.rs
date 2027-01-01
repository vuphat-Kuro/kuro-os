//! Vỏ tự trả các tệp tĩnh của trang (thư mục dashboard/) ngay trong WebView của nó, không chờ máy chủ Python (specs/021).
//! Chỉ chặn yêu cầu của chính cửa sổ này và không mở cổng mạng nào: điện thoại, trình duyệt vẫn hỏi thẳng Python,
//! nên luật thiết bị lạ vẫn chỉ nằm ở Python. Tệp không có ở đây, /api, /ws, /health: để yên cho Python trả.
use crate::api;
use std::{cell::RefCell, fs, path::{Path, PathBuf}, rc::Rc, sync::{atomic::{AtomicBool, Ordering}, Arc}};
use webview2_com::{take_pwstr, ClearBrowsingDataCompletedHandler, Microsoft::Web::WebView2::Win32::*, WebResourceRequestedEventHandler};
use windows::{core::{Interface, Result, HSTRING, PWSTR}, Win32::UI::Shell::SHCreateMemStream};
use wry::{WebView, WebViewExtWindows};

/// Trang hỏi địa chỉ này để biết máy chủ Python lên chưa: vỏ trả "0" là chưa, "1" là rồi (xem cau_noi::kich_ban).
pub const HOI_SAN_SANG: &str = "/__vo/san-sang";
const KHONG_LUU: &str = "Cache-Control: no-cache, no-store, must-revalidate\nPragma: no-cache\nExpires: 0\n";

fn kieu(duoi: &str) -> Option<&'static str> {
    Some(match duoi {
        "html" => "text/html; charset=utf-8", "js" => "text/javascript; charset=utf-8", "css" => "text/css; charset=utf-8",
        "json" => "application/json", "txt" => "text/plain; charset=utf-8",
        "png" => "image/png", "webp" => "image/webp", "ico" => "image/x-icon", "woff2" => "font/woff2",
        _ => return None,
    })
}

/// (đường dẫn, phần sau dấu ?) của địa chỉ, bỏ phần #... None: không phải địa chỉ của Kuro.
fn duong(dia_chi: &str, cong: u16) -> Option<(&str, &str)> {
    let d = dia_chi.strip_prefix(&format!("http://127.0.0.1:{cong}"))?;
    let d = &d[..d.find('#').unwrap_or(d.len())];
    let (d, hoi) = d.split_once('?').unwrap_or((d, ""));
    d.starts_with('/').then_some((d, hoi))
}

/// Các yêu cầu tới máy chủ mà trang gửi khi Python chưa lên: vỏ giữ lại, Python lên thì thả cho đi tiếp.
#[derive(Clone, Default)]
pub struct Cho(Rc<RefCell<Vec<ICoreWebView2Deferral>>>);

impl Cho {
    pub fn tha(&self) {
        for yeu_cau in self.0.borrow_mut().drain(..) {
            let _ = unsafe { yeu_cau.Complete() };
        }
    }
}

/// Tệp tĩnh ứng với đường dẫn, kèm kiểu nội dung. Có `..`, `\`, `:`, `%`, tệp ẩn hay kiểu tệp lạ thì để Python xử.
fn tep(thu_muc: &Path, duong: &str) -> Option<(PathBuf, &'static str)> {
    let ten = if duong == "/" { "index.html" } else { &duong[1..] };
    if ten.starts_with("api/") || ten.contains(['\\', ':', '%']) || ten.split('/').any(|p| p.is_empty() || p.starts_with('.')) {
        return None;
    }
    let kieu = kieu(ten.rsplit_once('.')?.1)?;
    let tep = thu_muc.join(ten);
    tep.is_file().then_some((tep, kieu))
}

/// Đầu trả lời. Trang, mã và kiểu dáng không cho lưu đệm, giống `_apply_no_cache` ở server/main.py.
fn dau(duong: &str, kieu: &str) -> String {
    let khong_luu = duong == "/" || [".html", ".js", ".css"].iter().any(|d| duong.ends_with(d));
    format!("Content-Type: {kieu}\n{}", if khong_luu { KHONG_LUU } else { "" })
}

/// Từ giờ vỏ tự trả tệp tĩnh cho trang Kuro trong cửa sổ này. `len`: máy chủ Python đã trả lời hay chưa. Khi chưa:
/// câu hỏi chỉ-đọc lúc mở thì vỏ tự trả (api.rs), mọi yêu cầu khác tới máy chủ nằm chờ trong `Cho` tới khi gọi `tha()`.
pub fn gan(trang: &WebView, goc: &Path, cong: u16, len: Arc<AtomicBool>) -> Result<Cho> {
    let (wv, env, thu_muc) = (trang.webview(), trang.environment(), goc.join("dashboard"));
    let (cho, noi) = (Cho::default(), api::Noi::cua(goc));
    let dang_cho = cho.clone();
    unsafe {
        wv.AddWebResourceRequestedFilter(&HSTRING::from(format!("http://127.0.0.1:{cong}/*")), COREWEBVIEW2_WEB_RESOURCE_CONTEXT_ALL)?;
        let mut the = 0i64;
        wv.add_WebResourceRequested(&WebResourceRequestedEventHandler::create(Box::new(move |_, su_kien| {
            let Some(su_kien) = su_kien else { return Ok(()) };
            let yeu_cau = su_kien.Request()?;
            let (mut dia_chi, mut cach) = (PWSTR::null(), PWSTR::null());
            yeu_cau.Uri(&mut dia_chi)?;
            yeu_cau.Method(&mut cach)?;
            let (dia_chi, cach) = (take_pwstr(dia_chi), take_pwstr(cach));
            let Some((duong, hoi)) = duong(&dia_chi, cong) else { return Ok(()) };
            let (noi_dung, dau) = if duong.starts_with("/api/") || duong == "/health" {
                if len.load(Ordering::Relaxed) { return Ok(()) }      // Python đã lên: nó trả
                let Some(tra) = noi.as_ref().filter(|_| cach == "GET").and_then(|n| api::tra(n, duong, hoi)) else {
                    dang_cho.0.borrow_mut().push(su_kien.GetDeferral()?);
                    return Ok(());
                };
                (tra.to_string().into_bytes(), format!("Content-Type: application/json\n{KHONG_LUU}"))
            } else if cach != "GET" {
                return Ok(());
            } else if duong == HOI_SAN_SANG {
                (if len.load(Ordering::Relaxed) { b"1".to_vec() } else { b"0".to_vec() }, format!("Content-Type: text/plain\n{KHONG_LUU}"))
            } else {
                // Không đọc được tệp thì không trả gì: yêu cầu đi tiếp tới Python như trước
                let Some((noi_dung, kieu)) = tep(&thu_muc, duong).and_then(|(t, k)| Some((fs::read(t).ok()?, k))) else { return Ok(()) };
                (noi_dung, self::dau(duong, kieu))
            };
            let dong = if noi_dung.is_empty() { None } else { SHCreateMemStream(Some(&noi_dung)) };
            su_kien.SetResponse(&env.CreateWebResourceResponse(dong.as_ref(), 200, &HSTRING::from("OK"), &HSTRING::from(dau))?)
        })), &mut the)?;
    }
    Ok(cho)
}

/// Xoá service worker (và kho đệm của nó) mà bản Kuro cũ đã cài trong hồ sơ của vỏ. Trang bị service worker giữ thì
/// yêu cầu của nó không qua `gan`, nên phải xoá xong mới được tải trang sớm. `xong(true)`: đã xoá.
pub fn bo_sw(trang: &WebView, xong: impl FnOnce(bool) + 'static) -> Result<()> {
    unsafe {
        trang.webview().cast::<ICoreWebView2_13>()?.Profile()?.cast::<ICoreWebView2Profile2>()?.ClearBrowsingData(
            COREWEBVIEW2_BROWSING_DATA_KINDS(COREWEBVIEW2_BROWSING_DATA_KINDS_SERVICE_WORKERS.0 | COREWEBVIEW2_BROWSING_DATA_KINDS_CACHE_STORAGE.0),
            &ClearBrowsingDataCompletedHandler::create(Box::new(move |ket_qua| { xong(ket_qua.is_ok()); Ok(()) })))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn chi_nhan_dia_chi_kuro() {
        assert_eq!(duong("http://127.0.0.1:7788/", 7788), Some(("/", "")));
        assert_eq!(duong("http://127.0.0.1:7788/app.js?v=3#x", 7788), Some(("/app.js", "v=3")));
        assert_eq!(duong("http://127.0.0.1:7788/api/sessions?agent=all&limit=300", 7788), Some(("/api/sessions", "agent=all&limit=300")));
        for xau in ["http://127.0.0.1:77880/", "http://127.0.0.1:7788.evil.com/", "https://127.0.0.1:7788/", "http://127.0.0.1:7788"] {
            assert_eq!(duong(xau, 7788), None, "{xau}");
        }
    }

    #[test]
    fn chi_tra_tep_tinh_co_that() {
        let goc = std::env::temp_dir().join(format!("kuro-tra-trang-{}", std::process::id()));
        fs::create_dir_all(goc.join("vendor/fonts")).unwrap();
        for t in ["index.html", "app.js", "vendor/fonts/a.woff2", "bi-mat.env", ".an.js"] { fs::write(goc.join(t), "x").unwrap() }
        assert_eq!(tep(&goc, "/"), Some((goc.join("index.html"), "text/html; charset=utf-8")));
        assert_eq!(tep(&goc, "/app.js").map(|t| t.1), Some("text/javascript; charset=utf-8"));
        assert_eq!(tep(&goc, "/vendor/fonts/a.woff2").map(|t| t.1), Some("font/woff2"));
        // ra ngoài thư mục, tệp ẩn, kiểu lạ, chưa có, của Python: không trả
        for xau in ["/../app.js", "/vendor/../app.js", "/vendor\\..\\app.js", "/C:/x.js", "/%2e%2e/app.js", "/.an.js", "/bi-mat.env",
                    "/khong-co.js", "/api/x.json", "/health", "/ws", "//app.js", "/vendor/", HOI_SAN_SANG] {
            assert_eq!(tep(&goc, xau), None, "{xau}");
        }
        let _ = fs::remove_dir_all(goc);
    }

    #[test]
    fn trang_va_ma_khong_luu_dem() {
        assert!(dau("/", "text/html").contains("no-store"));
        assert!(dau("/app.js", "text/javascript").contains("no-store"));
        assert!(!dau("/vendor/fonts/a.woff2", "font/woff2").contains("no-store"));
    }
}
