//! Máy chủ Python của Kuro: tiến trình con nằm trong Job "tắt khi đóng", nên vỏ chết kiểu gì nó cũng tắt theo.
use std::{
    fs, io::{self, Read, Write}, net::{SocketAddr, TcpStream}, os::windows::{io::AsRawHandle, process::CommandExt},
    path::{Path, PathBuf}, process::{Child, Command, Stdio}, thread, time::{Duration, Instant},
};
use windows::Win32::{Foundation::{CloseHandle, HANDLE}, System::JobObjects::*};

/// Giá trị trong biến môi trường, không có thì đọc .env của Kuro.
pub fn cai_dat(goc: &Path, ten: &str) -> Option<String> {
    let co = |v: String| Some(v).filter(|v| !v.is_empty());
    std::env::var(ten).ok().and_then(co)
        .or_else(|| doc_env(&fs::read_to_string(goc.join(".env")).unwrap_or_default(), ten).and_then(co))
}

fn doc_env(chu: &str, ten: &str) -> Option<String> {
    chu.lines().filter_map(|d| d.trim().split_once('='))
        .find(|(k, _)| k.trim() == ten).map(|(_, v)| v.trim().trim_matches(['"', '\'']).to_string())
}

pub fn cong(goc: &Path) -> u16 {
    cai_dat(goc, "KURO_PORT").and_then(|v| v.parse().ok()).unwrap_or(7788)
}

pub fn thu_muc_state(goc: &Path) -> PathBuf {
    goc.join(cai_dat(goc, "KURO_STATE_DIR").unwrap_or_else(|| "state".into()))
}

fn nhat_ky(goc: &Path) -> PathBuf {
    thu_muc_state(goc).join("vo-may-chu.log")
}

/// Bật máy chủ. Phải giữ HANDLE trả về tới hết đời vỏ: Windows đóng nó khi vỏ tắt, và giết cả cây tiến trình.
pub fn bat(goc: &Path) -> io::Result<(Child, HANDLE)> {
    fs::create_dir_all(thu_muc_state(goc))?;
    let nhat_ky = fs::File::create(nhat_ky(goc))?;
    let job = tao_job()?;
    let con = Command::new(goc.join(".venv/Scripts/pythonw.exe"))
        .args(["-X", "utf8", "server/main.py"]).current_dir(goc)
        .stdin(Stdio::null()).stdout(nhat_ky.try_clone()?).stderr(nhat_ky)
        .creation_flags(0x0800_0000)   // CREATE_NO_WINDOW
        .spawn()?;
    // Gán ngay sau khi tạo, trước khi python kịp mở tiến trình con. Không cho cả vỏ vào Job: WebView2 cần sống thêm
    // một chút sau khi vỏ tắt để ghi xong cài đặt của trang.
    unsafe { AssignProcessToJobObject(job, HANDLE(con.as_raw_handle())) }?;
    Ok((con, job))
}

/// Tắt máy chủ cùng mọi tiến trình con của nó.
pub fn tat(job: HANDLE) {
    let _ = unsafe { CloseHandle(job) };
}

/// Theo máy chủ từ lúc bật tới lúc tắt: gọi `len` khi nó trả lời, rồi `chet` khi nó tắt hoặc quá 60 giây không lên.
pub fn canh(mut con: Child, cong: u16, len: impl FnOnce(), chet: impl FnOnce()) {
    let bat_dau = Instant::now();
    while matches!(con.try_wait(), Ok(None)) && bat_dau.elapsed() < Duration::from_secs(60) {
        if san_sang(cong) {
            len();
            let _ = con.wait();
            break;
        }
        thread::sleep(Duration::from_millis(50));
    }
    chet();
}

/// Mấy dòng cuối nhật ký máy chủ, kèm cách sửa (vỏ Python gợi ý tương tự nhưng không có nút Cập nhật và sửa Kuro).
pub fn ly_do(goc: &Path) -> (String, &'static str) {
    let chu = String::from_utf8_lossy(&fs::read(nhat_ky(goc)).unwrap_or_default()).into_owned();
    let dong: Vec<&str> = chu.lines().filter(|d| !d.trim().is_empty() && !d.starts_with("INFO:")).collect();   // INFO: nhật ký truy cập
    (dong[dong.len().saturating_sub(12)..].join("\n"), goi_y(&chu))
}

fn goi_y(chu: &str) -> &'static str {
    if chu.contains("No module named") || chu.contains("python-multipart") {
        "Thiếu thư viện Python: bấm Cập nhật và sửa Kuro. Chưa được thì đóng Kuro, chạy setup.bat rồi mở lại."
    } else if chu.contains("10048") {
        "Cổng của Kuro đang bị ứng dụng khác giữ: chạy tat-kuro.bat rồi bấm Khởi động lại."
    } else {
        "Nếu Kuro đang cập nhật thì cứ chờ, cửa sổ mới sẽ tự mở. Không phải thì bấm Khởi động lại; vẫn lỗi thì bấm Cập nhật và sửa Kuro."
    }
}

fn tao_job() -> io::Result<HANDLE> {
    unsafe {
        let job = CreateJobObjectW(None, None)?;
        let mut tt = JOBOBJECT_EXTENDED_LIMIT_INFORMATION::default();
        // BREAKAWAY_OK: bộ cập nhật phải tách ra được để sống tiếp khi Kuro tắt (như server/winproc.py)
        tt.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | JOB_OBJECT_LIMIT_BREAKAWAY_OK;
        SetInformationJobObject(job, JobObjectExtendedLimitInformation, &tt as *const _ as _, size_of_val(&tt) as u32)?;
        Ok(job)
    }
}

/// Máy chủ đã trả lời /health chưa. Nối thẳng 127.0.0.1 nên không dính proxy của máy công ty.
pub fn san_sang(cong: u16) -> bool {
    let han = Duration::from_millis(800);
    let Ok(mut s) = TcpStream::connect_timeout(&SocketAddr::from(([127, 0, 0, 1], cong)), han) else { return false };
    let _ = s.set_read_timeout(Some(han));
    let mut dau = [0u8; 12];
    write!(s, "GET /health HTTP/1.0\r\nHost: 127.0.0.1:{cong}\r\n\r\n").is_ok() && s.read_exact(&mut dau).is_ok() && la_200(&dau)
}

fn la_200(dau: &[u8]) -> bool {
    dau.starts_with(b"HTTP/1.") && dau.ends_with(b" 200")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn doc_tep_env() {
        let chu = "# KURO_PORT=1\nKURO_PORT_CU=5\n KURO_PORT = \"7790\" \r\nKURO_STATE_DIR='D:/s'\nRONG=\n";
        assert_eq!(doc_env(chu, "KURO_PORT").as_deref(), Some("7790"));
        assert_eq!(doc_env(chu, "KURO_STATE_DIR").as_deref(), Some("D:/s"));
        assert_eq!(doc_env(chu, "RONG").as_deref(), Some(""));
        assert_eq!(doc_env(chu, "KHONG_CO"), None);
    }

    #[test]
    fn goi_y_theo_loi() {
        assert!(goi_y("ModuleNotFoundError: No module named 'fastapi'").contains("Cập nhật và sửa Kuro"));
        assert!(goi_y("[Errno 10048] error while attempting to bind").contains("tat-kuro.bat"));
        assert!(goi_y("").contains("Khởi động lại"));
    }

    #[test]
    fn dong_dau_http() {
        assert!(la_200(b"HTTP/1.1 200"));
        assert!(!la_200(b"HTTP/1.1 503"));
        assert!(!la_200(b"SSH-2.0 200"));
    }
}
