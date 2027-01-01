//! `kuro-vo.exe mo`: biểu tượng Kuro chạy thẳng lệnh này, không qua Python (specs/021). Cùng việc với mo_rust ở
//! server/chon_vo.py: chép tệp chạy ra state/vo (để git pull không bị Windows khoá tệp), bật bản sao, chờ nó báo HIEN.
//! Hỏng kiểu gì cũng mở Kuro bằng đường cũ (pythonw app_desktop.py).
use crate::{may_chu, moc};
use std::{
    fs, io::{self, BufRead, BufReader, Write}, net::{SocketAddr, TcpListener}, path::{Path, PathBuf},
    process::{Child, Command, Stdio}, sync::mpsc, thread, time::{Duration, Instant},
};
use windows::{core::HSTRING, Win32::{
    Foundation::CloseHandle, Security::Cryptography::{BCryptHash, BCRYPT_SHA256_ALG_HANDLE},
    System::Threading::{OpenMutexW, SYNCHRONIZATION_ACCESS_RIGHTS},
}};

const HAN: Duration = Duration::from_secs(8);

enum Viec { Xong, DuongCu, VoPython }

pub fn chay(goc: &Path) {
    let viec = thu(goc).unwrap_or_else(|ly_do| { ghi(goc, &ly_do); Viec::VoPython });
    let mut lenh = Command::new(goc.join(".venv/Scripts/pythonw.exe"));
    lenh.arg(goc.join("app_desktop.py")).current_dir(goc);
    match viec {
        Viec::Xong => return,
        Viec::VoPython => { lenh.env("KURO_VO", "python"); }
        Viec::DuongCu => {}
    }
    if let Err(e) = lenh.spawn() {
        ghi(goc, &format!("không mở được Kuro bằng Python: {e}"));
    }
}

/// Thêm một dòng vào state/vo-rust.log (cùng tệp với server/chon_vo.py).
pub fn ghi(goc: &Path, dong: &str) {
    if let Ok(mut f) = fs::OpenOptions::new().create(true).append(true).open(goc.join("state/vo-rust.log")) {
        let _ = writeln!(f, "{} {dong}", moc::luc());
    }
}

fn thu(goc: &Path) -> Result<Viec, String> {
    let t0 = moc::ms();
    if !may_chu::cai_dat(goc, "KURO_VO").unwrap_or_else(|| "rust".into()).eq_ignore_ascii_case("rust") {
        return Ok(Viec::DuongCu);
    }
    let cong = may_chu::cong(goc);
    if !vo_dang_mo(cong) && !cong_ranh(cong) {
        return Ok(Viec::DuongCu);     // Kuro vỏ Python hoặc máy chủ mồ côi đang giữ cổng: đường cũ biết dọn (chon_vo._nha_cong)
    }
    let (ban, ma) = ban_sao(goc).map_err(|e| format!("không chép được vỏ Rust: {e}"))?;
    let hong = ban.with_file_name("hong.txt");
    if fs::read_to_string(&hong).is_ok_and(|c| c.trim() == ma) {
        return Ok(Viec::VoPython);    // bản này từng hỏng: không bắt người dùng chờ lại, có bản mới mới thử
    }
    let Err(ly_do) = bat(goc, &ban, t0) else { return Ok(Viec::Xong) };
    let _ = fs::write(&hong, &ma);
    Err(ly_do + ". Từ giờ mở vỏ Python tới khi có bản vỏ Rust mới; muốn thử lại thì xoá state/vo/hong.txt")
}

/// Đã có vỏ Rust của Kuro trên cổng này (tên khoá như cua_so::MotKuro).
fn vo_dang_mo(cong: u16) -> bool {
    match unsafe { OpenMutexW(SYNCHRONIZATION_ACCESS_RIGHTS(0x0010_0000), false, &HSTRING::from(format!("Local\\KuroOS_Vo_{cong}"))) } {
        Ok(khoa) => { let _ = unsafe { CloseHandle(khoa) }; true }
        Err(_) => false,
    }
}

fn cong_ranh(cong: u16) -> bool {
    [[127, 0, 0, 1], [0, 0, 0, 0]].iter().all(|d| TcpListener::bind(SocketAddr::from((*d, cong))).is_ok())
}

/// 12 chữ số đầu của SHA-256, như hashlib.sha256(...).hexdigest()[:12] ở server/chon_vo.py.
fn ma_tep(noi_dung: &[u8]) -> io::Result<String> {
    let mut ra = [0u8; 32];
    unsafe { BCryptHash(BCRYPT_SHA256_ALG_HANDLE, None, noi_dung, &mut ra) }.ok().map_err(io::Error::other)?;
    Ok(ra[..6].iter().map(|b| format!("{b:02x}")).collect())
}

/// Bản sao của vo/kuro-vo.exe để chạy, tên có mã nội dung (cùng tên với ban_sao ở server/chon_vo.py). Dọn bản cũ.
fn ban_sao(goc: &Path) -> io::Result<(PathBuf, String)> {
    let noi_dung = fs::read(goc.join("vo/kuro-vo.exe"))?;
    let (ma, cho) = (ma_tep(&noi_dung)?, goc.join("state/vo"));
    fs::create_dir_all(&cho)?;
    let ban = cho.join(format!("kuro-vo-{ma}.exe"));
    if !ban.is_file() {
        let tam = cho.join(format!("kuro-vo-{ma}.{}", std::process::id()));
        fs::write(&tam, &noi_dung)?;
        fs::rename(&tam, &ban)?;
    }
    for cu in fs::read_dir(&cho)?.flatten().map(|t| t.path()) {
        if cu != ban && cu.file_name().is_some_and(|t| t.to_string_lossy().starts_with("kuro-vo-")) {
            let _ = fs::remove_file(cu);     // còn đang chạy thì lần sau dọn
        }
    }
    Ok((ban, ma))
}

/// Bật vỏ, chờ dòng HIEN. Thoát mã 0 mà không báo = Kuro đã mở sẵn, vỏ vừa đưa nó lên trước.
fn bat(goc: &Path, ban: &Path, t0: u64) -> Result<(), String> {
    let nhat_ky = fs::OpenOptions::new().create(true).append(true).open(goc.join("state/vo-rust.log")).map_err(|e| e.to_string())?;
    let mut con = Command::new(ban).current_dir(goc).env("KURO_T0", t0.to_string())
        .stdin(Stdio::null()).stdout(Stdio::piped()).stderr(nhat_ky)
        .spawn().map_err(|e| format!("không chạy được vỏ Rust: {e}"))?;
    let (gui, nhan) = mpsc::channel();
    let ra = con.stdout.take().expect("đã xin ống đầu ra");
    thread::spawn(move || {
        let mut dong = String::new();
        let _ = BufReader::new(ra).read_line(&mut dong);
        let _ = gui.send(dong);
    });
    match nhan.recv_timeout(HAN) {
        Ok(dong) if dong.starts_with("HIEN") => Ok(()),
        Ok(_) => match cho_tat(&mut con, Duration::from_secs(1)) {
            Some(0) => Ok(()),
            Some(ma) => Err(format!("vỏ Rust tự tắt, mã {ma}")),
            None => Err(tat(&mut con)),
        },
        Err(_) => Err(tat(&mut con)),
    }
}

fn cho_tat(con: &mut Child, han: Duration) -> Option<i32> {
    let bat_dau = Instant::now();
    loop {
        if let Ok(Some(ma)) = con.try_wait() { return Some(ma.code().unwrap_or(-1)) }
        if bat_dau.elapsed() >= han { return None }
        thread::sleep(Duration::from_millis(20));
    }
}

fn tat(con: &mut Child) -> String {
    let _ = con.kill();      // máy chủ nằm trong Job của vỏ nên tắt theo
    let _ = con.wait();
    format!("vỏ Rust không báo đã hiện cửa sổ sau {} giây", HAN.as_secs())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ma_tep_giong_python() {
        // hashlib.sha256(b"abc").hexdigest()[:12]
        assert_eq!(ma_tep(b"abc").unwrap(), "ba7816bf8f01");
    }

    #[test]
    fn chep_ban_sao_va_don_ban_cu() {
        let goc = std::env::temp_dir().join(format!("kuro-mo-{}", std::process::id()));
        fs::create_dir_all(goc.join("vo")).unwrap();
        fs::create_dir_all(goc.join("state/vo")).unwrap();
        fs::write(goc.join("vo/kuro-vo.exe"), "abc").unwrap();
        for cu in ["kuro-vo-000000000000.exe", "kuro-vo-cu-1.exe", "kuro-mcp.exe", "hong.txt"] { fs::write(goc.join("state/vo").join(cu), "x").unwrap() }
        let (ban, ma) = ban_sao(&goc).unwrap();
        assert_eq!((ma.as_str(), fs::read(&ban).unwrap()), ("ba7816bf8f01", b"abc".to_vec()));
        let mut con: Vec<String> = fs::read_dir(goc.join("state/vo")).unwrap().map(|t| t.unwrap().file_name().to_string_lossy().into_owned()).collect();
        con.sort();
        assert_eq!(con, ["hong.txt", "kuro-mcp.exe", "kuro-vo-ba7816bf8f01.exe"]);
        let _ = fs::remove_dir_all(goc);
    }
}
