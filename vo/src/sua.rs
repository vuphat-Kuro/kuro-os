//! Cập nhật và sửa Kuro khi máy chủ Python không lên (specs/021 giai đoạn 3): kéo bản mới rồi cài lại thư viện, không cần
//! Python của Kuro chạy được. Cùng các bước 1 và 2 của server/updater.py; bản đó vẫn lo việc tự cập nhật lúc Kuro đang chạy.
//! Dùng từ nút trên màn hình lỗi của vỏ, hoặc gõ `kuro-vo.exe sua`.

use crate::{may_chu, moc};
use std::{fs, io::Write, os::windows::process::CommandExt, path::Path, process::Command, time::{Duration, SystemTime}};

struct Ra { duoc: bool, chu: String }

/// Chạy một lệnh trong thư mục Kuro, ghi vào nhật ký như updater.run_cmd. None: máy không có lệnh đó.
fn goi(goc: &Path, ghi: &dyn Fn(&str), lenh: &[&str]) -> Option<Ra> {
    ghi(&format!("$ {}", lenh.join(" ")));
    let r = Command::new(lenh[0]).args(&lenh[1..]).current_dir(goc)
        .env("GIT_TERMINAL_PROMPT", "0").env("GCM_INTERACTIVE", "never")    // không bật hộp hỏi mật khẩu
        .creation_flags(0x0800_0000)   // CREATE_NO_WINDOW
        .output().ok()?;
    let (chu, loi) = (String::from_utf8_lossy(&r.stdout).into_owned(), String::from_utf8_lossy(&r.stderr).into_owned());
    if !r.status.success() {
        let l = if loi.trim().is_empty() { chu.trim() } else { loi.trim() };
        ghi(&format!("  (mã thoát {}) {}", r.status.code().unwrap_or(-1), l.chars().take(400).collect::<String>()));
    }
    Some(Ra { duoc: r.status.success(), chu })
}

/// Bộ tự cập nhật của Kuro (server/updater.py) đang làm dở: hai bên cùng kéo mã thì hỏng. Quá 15 phút coi như nó đã chết.
fn dang_tu_cap_nhat(state: &Path) -> bool {
    let tep = state.join("update_state.json");
    let moi = fs::metadata(&tep).and_then(|m| m.modified()).ok()
        .is_some_and(|luc| SystemTime::now().duration_since(luc).unwrap_or_default() < Duration::from_secs(900));
    let pha = fs::read_to_string(&tep).ok().and_then(|c| serde_json::from_str::<serde_json::Value>(&c).ok())
        .and_then(|v| v.get("phase").and_then(|p| p.as_str()).map(String::from));
    moi && pha.is_some_and(|p| p != "idle")
}

/// Kéo bản mới và cài lại thư viện. `bao`: từng bước cho người dùng đọc. Ok: nên bật lại máy chủ (kèm lời nhắn);
/// Err: chưa sửa được, kèm việc người dùng cần làm.
pub fn chay(goc: &Path, bao: &dyn Fn(&str)) -> Result<String, String> {
    let state = may_chu::thu_muc_state(goc);
    let ghi = |dong: &str| {
        let _ = fs::create_dir_all(&state);
        if let Ok(mut t) = fs::OpenOptions::new().create(true).append(true).open(state.join("update.log")) {
            let _ = writeln!(t, "[{}] {dong}", &moc::luc()[11..]);
        }
    };
    let buoc = |dong: &str| { ghi(dong); bao(dong) };
    if dang_tu_cap_nhat(&state) {
        return Err("Kuro đang tự cập nhật. Chờ vài phút, cửa sổ mới sẽ tự mở; quá 15 phút chưa thấy thì bấm lại nút này.".into());
    }
    ghi("=== Cập nhật và sửa Kuro từ vỏ Rust (máy chủ Python không lên) ===");
    let git = |ts: &[&str]| goi(goc, &ghi, &[&["git"], ts].concat());
    let duoc = |ts: &[&str]| git(ts).is_some_and(|r| r.duoc);

    // Bước 1: kéo mã nguồn mới, giữ thay đổi cục bộ (như updater.py)
    let mut keo_duoc = false;
    if !goc.join(".git").exists() {
        buoc("Thư mục Kuro không cài bằng Git nên không kéo được bản mới; chỉ cài lại thư viện.");
    } else if let Some(ban) = git(&["status", "--porcelain", "--untracked-files=no"]) {
        let cat = !ban.chu.trim().is_empty() && {
            buoc("Cất tạm các tệp đã sửa trên máy này...");
            duoc(&["stash", "push", "-m", "kuro-auto-update"])
        };
        buoc("Đang kéo bản Kuro mới từ GitHub...");
        keo_duoc = duoc(&["pull", "--ff-only", "origin", "main"]) || duoc(&["pull", "origin", "main"]);
        if !keo_duoc {
            // Dọn merge/rebase dở (dấu <<<<<<< làm Kuro không lên) TRƯỚC, rồi mới trả lại thay đổi cục bộ.
            duoc(&["merge", "--abort"]);
            duoc(&["rebase", "--abort"]);
        }
        if cat && !duoc(&["stash", "pop"]) {
            // Xung đột: chỉ tệp xung đột lấy bản mới; tệp khác giữ thay đổi cục bộ. Stash vẫn còn làm bản sao lưu.
            let xung_dot: Vec<String> = git(&["diff", "--name-only", "--diff-filter=U"])
                .map(|r| r.chu.lines().map(str::trim).filter(|d| !d.is_empty()).map(String::from).collect()).unwrap_or_default();
            let lay_moi = [&["checkout", "HEAD", "--"], &xung_dot.iter().map(String::as_str).collect::<Vec<_>>()[..]].concat();
            if !xung_dot.is_empty() && duoc(&lay_moi) && duoc(&["reset", "-q"]) {
                ghi(&format!("Cảnh báo: {} tệp xung đột với bản mới, đã dùng bản mới cho: {}. Bản đầy đủ còn trong 'git stash list' (kuro-auto-update).",
                             xung_dot.len(), xung_dot.join(", ")));
            } else {
                duoc(&["reset", "--hard", "HEAD"]);
                ghi("Cảnh báo: thay đổi cục bộ xung đột với bản mới, đã dùng bản mới. Bản của bạn còn trong 'git stash list' (kuro-auto-update).");
            }
        }
    } else {
        buoc("Máy chưa có Git nên không kéo được bản mới; chỉ cài lại thư viện.");
    }

    // Bước 2: cài lại thư viện Python. Gói kỹ thuật hỏng thì chỉ cảnh báo, không chặn Kuro lên.
    let py = goc.join(".venv/Scripts/python.exe");
    let (loi, ky_thuat) = (goc.join("requirements.txt"), goc.join("requirements-ky-thuat.txt"));
    let pip = |tep: &Path| goi(goc, &ghi, &[&py.to_string_lossy(), "-m", "pip", "install", "--disable-pip-version-check", "-r", &tep.to_string_lossy()])
        .is_some_and(|r| r.duoc);
    if loi.is_file() {
        if !py.is_file() {
            return Err("Chưa có môi trường Python của Kuro (.venv). Đóng Kuro, chạy setup.bat trong thư mục Kuro rồi mở lại.".into());
        }
        buoc("Đang cài lại thư viện Python (có thể mất vài phút)...");
        if !pip(&loi) {
            return Err("Chưa cài được thư viện Python (kiểm tra mạng). Chi tiết ở state/update.log; hoặc đóng Kuro, chạy setup.bat.".into());
        }
        if ky_thuat.is_file() && !pip(&ky_thuat) {
            ghi("Cảnh báo: một số gói trong requirements-ky-thuat.txt chưa cài được; Kuro vẫn khởi động.");
        }
    }
    let loi_nhan = if keo_duoc { "Đã kéo bản mới và cài lại thư viện." } else { "Chưa kéo được bản mới (kiểm tra mạng); đã cài lại thư viện." };
    ghi(loi_nhan);
    Ok(loi_nhan.into())
}

/// `kuro-vo.exe sua [thư mục Kuro]`: in từng bước; mã thoát 0 là xong, 1 là chưa sửa được.
pub fn lenh(goc: &Path) -> i32 {
    match chay(goc, &|dong| println!("{dong}")) {
        Ok(nhan) => { println!("{nhan}"); 0 }
        Err(loi) => { println!("{loi}"); 1 }
    }
}

#[cfg(test)]
mod thu {
    use super::*;

    #[test]
    fn nhan_ra_bo_tu_cap_nhat_dang_chay() {
        let d = std::env::temp_dir().join(format!("kuro-sua-{}", std::process::id()));
        fs::create_dir_all(&d).unwrap();
        assert!(!dang_tu_cap_nhat(&d));                                   // chưa từng cập nhật
        fs::write(d.join("update_state.json"), r#"{"phase": "idle", "result": "success"}"#).unwrap();
        assert!(!dang_tu_cap_nhat(&d));
        fs::write(d.join("update_state.json"), r#"{"phase": "installing"}"#).unwrap();
        assert!(dang_tu_cap_nhat(&d));
        fs::write(d.join("update_state.json"), "hỏng").unwrap();
        assert!(!dang_tu_cap_nhat(&d));
        fs::remove_dir_all(&d).unwrap();
    }
}
