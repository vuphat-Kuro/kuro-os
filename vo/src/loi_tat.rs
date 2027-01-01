//! Sửa biểu tượng "Kuro OS" đang trỏ tới pythonw + app_desktop.py sang `vo\kuro-vo.exe mo`: lần mở sau cửa sổ hiện
//! mà không phải chờ Python khởi động (specs/021). Chỉ vỏ đang chạy mới gọi: đã chạy được tức là máy này không chặn
//! tệp chạy của Kuro. Muốn quay về đường cũ: chạy tao-loi-tat.ps1 (vỏ sẽ sửa lại, trừ khi đặt KURO_VO=python).
use std::path::{Path, PathBuf};
use windows::{core::{w, Interface, Result, HSTRING}, Win32::{
    System::Com::{CoCreateInstance, CoInitializeEx, CoTaskMemFree, IPersistFile, CLSCTX_INPROC_SERVER, COINIT_APARTMENTTHREADED, STGM_READWRITE},
    UI::Shell::{FOLDERID_Desktop, FOLDERID_Programs, IShellLinkW, SHGetKnownFolderPath, ShellLink, KF_FLAG_DEFAULT},
}};

/// Chỉ sửa biểu tượng của đúng thư mục Kuro này, do tao-loi-tat.ps1 tạo.
fn can_sua(dich: &str, tham_so: &str, goc: &Path) -> bool {
    let thuong = |c: &str| c.replace('/', "\\").to_lowercase();
    let goc = thuong(&goc.to_string_lossy());
    thuong(dich) == format!("{goc}\\.venv\\scripts\\pythonw.exe") && thuong(tham_so).contains(&format!("{goc}\\app_desktop.py"))
}

fn chu(bo: &[u16]) -> String {
    String::from_utf16_lossy(&bo[..bo.iter().position(|c| *c == 0).unwrap_or(bo.len())])
}

/// Đọc một biểu tượng: (đích, tham số). Cần đã CoInitializeEx.
unsafe fn doc(tep: &Path) -> Result<(IShellLinkW, IPersistFile, String, String)> {
    let lk: IShellLinkW = CoCreateInstance(&ShellLink, None, CLSCTX_INPROC_SERVER)?;
    let luu: IPersistFile = lk.cast()?;
    let (mut dich, mut tham_so) = ([0u16; 1024], [0u16; 2048]);
    luu.Load(&HSTRING::from(tep), STGM_READWRITE)?;
    lk.GetPath(&mut dich, std::ptr::null_mut(), 4)?;     // 4 = SLGP_RAWPATH: lấy đúng chữ đã ghi, không dò lại tệp
    lk.GetArguments(&mut tham_so)?;
    Ok((lk, luu, chu(&dich), chu(&tham_so)))
}

/// Sửa một biểu tượng nếu nó là của thư mục Kuro này. true: đã sửa.
unsafe fn sua_tep(tep: &Path, goc: &Path) -> Result<bool> {
    let (lk, luu, dich, tham_so) = doc(tep)?;
    if !can_sua(&dich, &tham_so, goc) { return Ok(false) }
    lk.SetPath(&HSTRING::from(goc.join("vo\\kuro-vo.exe").as_path()))?;
    lk.SetArguments(w!("mo"))?;
    luu.Save(&HSTRING::from(tep), true)?;
    Ok(true)
}

/// Gọi ở luồng riêng. Trả số biểu tượng đã sửa.
pub fn sua(goc: &Path) -> Result<u32> {
    unsafe {
        CoInitializeEx(None, COINIT_APARTMENTTHREADED).ok()?;
        let mut noi: Vec<PathBuf> = [FOLDERID_Desktop, FOLDERID_Programs].iter().filter_map(|ma| {
            let p = SHGetKnownFolderPath(ma, KF_FLAG_DEFAULT, None).ok()?;
            let thu_muc = p.to_string().ok().map(PathBuf::from);
            CoTaskMemFree(Some(p.0 as _));
            thu_muc
        }).collect();
        if let Some(nha) = std::env::var_os("USERPROFILE") {
            noi.push(PathBuf::from(nha).join("OneDrive\\Desktop"));
        }
        Ok(noi.iter().map(|n| n.join("Kuro OS.lnk")).filter(|t| t.is_file() && matches!(sua_tep(t, goc), Ok(true))).count() as u32)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn chi_sua_bieu_tuong_cua_thu_muc_nay() {
        let goc = Path::new("E:\\0.Code\\2.KuroOS");
        assert!(can_sua("E:\\0.Code\\2.KuroOS\\.venv\\Scripts\\pythonw.exe", "\"E:\\0.Code\\2.KuroOS\\app_desktop.py\"", goc));
        assert!(can_sua("e:/0.code/2.kuroos/.venv/scripts/pythonw.exe", "\"e:\\0.code\\2.kuroos\\app_desktop.py\"", goc));
        // đã sửa rồi, Kuro ở thư mục khác, pythonw chạy việc khác: để yên
        assert!(!can_sua("E:\\0.Code\\2.KuroOS\\vo\\kuro-vo.exe", "mo", goc));
        assert!(!can_sua("D:\\Kuro\\.venv\\Scripts\\pythonw.exe", "\"D:\\Kuro\\app_desktop.py\"", goc));
        assert!(!can_sua("E:\\0.Code\\2.KuroOS\\.venv\\Scripts\\pythonw.exe", "viec_khac.py", goc));
    }

    #[test]
    fn sua_bieu_tuong_that() {
        let goc = std::env::temp_dir().join(format!("kuro-loi-tat-{}", std::process::id()));
        std::fs::create_dir_all(&goc).unwrap();
        let (tep, la) = (goc.join("Kuro OS.lnk"), goc.join("Khac.lnk"));
        unsafe {
            let _ = CoInitializeEx(None, COINIT_APARTMENTTHREADED);
            for (t, dich, tham_so) in [(&tep, goc.join(".venv\\Scripts\\pythonw.exe"), format!("\"{}\"", goc.join("app_desktop.py").display())),
                                       (&la, PathBuf::from("C:\\Windows\\notepad.exe"), "a.txt".to_string())] {
                let lk: IShellLinkW = CoCreateInstance(&ShellLink, None, CLSCTX_INPROC_SERVER).unwrap();
                lk.SetPath(&HSTRING::from(dich.as_path())).unwrap();
                lk.SetArguments(&HSTRING::from(tham_so)).unwrap();
                lk.SetDescription(w!("Kuro OS")).unwrap();
                lk.cast::<IPersistFile>().unwrap().Save(&HSTRING::from(t.as_path()), true).unwrap();
            }
            assert_eq!((sua_tep(&tep, &goc), sua_tep(&la, &goc)), (Ok(true), Ok(false)));
            let (_, _, dich, tham_so) = doc(&tep).unwrap();
            assert_eq!((dich.to_lowercase(), tham_so.as_str()), (goc.join("vo\\kuro-vo.exe").to_string_lossy().to_lowercase(), "mo"));
            assert_eq!(sua_tep(&tep, &goc), Ok(false));      // sửa rồi thì thôi
            assert_eq!(doc(&la).unwrap().2.to_lowercase(), "c:\\windows\\notepad.exe");
        }
        let _ = std::fs::remove_dir_all(goc);
    }
}
