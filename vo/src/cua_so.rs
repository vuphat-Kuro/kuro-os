//! Phần gọi thẳng Windows: một Kuro duy nhất, màu thanh tiêu đề, hộp chọn thư mục, mở liên kết bằng trình duyệt.
use crate::chat_nho::O;
use std::{ffi::c_void, path::Path};
use windows::{
    core::{w, Result, HSTRING},
    Win32::{
        Foundation::*,
        Graphics::{Dwm::{DwmSetWindowAttribute, DWMWINDOWATTRIBUTE}, Gdi::{GetMonitorInfoW, MonitorFromRect, MONITORINFO, MONITOR_DEFAULTTONEAREST}},
        System::{Com::*, Threading::*},
        UI::{Input::KeyboardAndMouse::{RegisterHotKey, MOD_ALT, MOD_NOREPEAT}, Shell::*, WindowsAndMessaging::*},
    },
};

/// Vỏ đang giữ chỗ. `goi`: lần mở sau gõ cửa. `chet`: vỏ này đã mất máy chủ, lần mở sau được thay chỗ.
pub struct MotKuro { goi: HANDLE, chet: HANDLE }

impl MotKuro {
    /// None: đã có Kuro đang chạy tốt và vừa được gọi lên trước, vỏ này phải thoát.
    /// Bộ cập nhật tắt máy chủ rồi mở lại Kuro: vỏ cũ lúc đó mang dấu `chet` nên tự nhường chỗ, không cần cờ riêng.
    pub fn giu_cho(cong: u16) -> Result<Option<MotKuro>> {
        let ten = |duoi: &str| HSTRING::from(format!("Local\\KuroOS_Vo_{cong}{duoi}"));   // tên như server/chon_vo.py
        unsafe {
            let khoa = CreateMutexW(None, true, &ten(""))?;     // giữ tới hết đời vỏ, Windows tự nhả
            let da_co = GetLastError() == ERROR_ALREADY_EXISTS;
            let kuro = MotKuro { goi: CreateEventW(None, false, false, &ten("_goi"))?, chet: CreateEventW(None, true, false, &ten("_chet"))? };
            if da_co {
                let thay = WaitForSingleObject(kuro.chet, 0) == WAIT_OBJECT_0;
                let _ = AllowSetForegroundWindow(ASFW_ANY);
                SetEvent(kuro.goi)?;
                if !thay { return Ok(None) }
                WaitForSingleObject(khoa, 10_000);
                kuro.may_chu_chet(false);
            }
            Ok(Some(kuro))
        }
    }

    pub fn may_chu_chet(&self, chet: bool) {
        let _ = unsafe { if chet { SetEvent(self.chet) } else { ResetEvent(self.chet) } };
    }

    /// Chạy `bao` mỗi khi có lần mở Kuro khác gõ cửa.
    pub fn nghe(&self, bao: impl Fn() + Send + 'static) {
        let goi = self.goi.0 as isize;
        std::thread::spawn(move || while unsafe { WaitForSingleObject(HANDLE(goi as _), INFINITE) } == WAIT_OBJECT_0 { bao() });
    }
}

/// Cùng mã với vỏ Python để thanh tác vụ gộp chung một biểu tượng.
pub fn dat_ma_ung_dung() {
    let _ = unsafe { SetCurrentProcessExplicitAppUserModelID(w!("kuro.os.infrastructure.assistant.desktop.v1")) };
}

/// Màu lấy từ _TITLEBAR_PALETTE trong app_desktop.py. Windows 10 không có 34 - 36 thì bỏ qua, chỉ đổi sáng/tối.
pub fn mau_tieu_de(cua_so: isize, toi: bool) {
    let dat = |ma: i32, gt: u32| unsafe {
        DwmSetWindowAttribute(HWND(cua_so as _), DWMWINDOWATTRIBUTE(ma), &gt as *const u32 as *const c_void, 4)
    };
    if dat(20, toi as u32).is_err() {
        let _ = dat(19, toi as u32);
    }
    let (nen, chu, vien) = if toi { (0x001C1C1C, 0x00ECECEC, 0x002E2E2E) } else { (0x00F0E6DF, 0x00361B0E, 0x00E4D2C5) };
    let _ = (dat(35, nen), dat(36, chu), dat(34, vien));
}

fn thanh_o(r: RECT) -> O { O { x: r.left, y: r.top, w: r.right - r.left, h: r.bottom - r.top } }

/// Khung cửa sổ hiện tại, tính cả viền.
pub fn khung(cua_so: isize) -> O {
    let mut r = RECT::default();
    let _ = unsafe { GetWindowRect(HWND(cua_so as _), &mut r) };
    thanh_o(r)
}

/// Vùng dùng được (trừ thanh tác vụ) của màn hình chứa `o`, hoặc màn hình gần nó nhất.
pub fn vung_man_hinh(o: O) -> O {
    let r = RECT { left: o.x, top: o.y, right: o.x + o.w, bottom: o.y + o.h };
    let mut tt = MONITORINFO { cbSize: size_of::<MONITORINFO>() as u32, ..Default::default() };
    let _ = unsafe { GetMonitorInfoW(MonitorFromRect(&r, MONITOR_DEFAULTTONEAREST), &mut tt) };
    thanh_o(tt.rcWork)
}

/// Đặt khung và thứ tự nổi. Chat nhỏ: luôn nổi, bo góc. Cửa sổ lớn: như thường.
pub fn dat_khung(cua_so: isize, o: O, nho: bool) {
    let h = HWND(cua_so as _);
    let bo_goc: u32 = if nho { 2 } else { 0 };    // DWMWCP_ROUND | DEFAULT
    unsafe {
        let _ = DwmSetWindowAttribute(h, DWMWINDOWATTRIBUTE(33), &bo_goc as *const u32 as *const c_void, 4);
        let _ = SetWindowPos(h, Some(if nho { HWND_TOPMOST } else { HWND_NOTOPMOST }), o.x, o.y, o.w, o.h, SWP_FRAMECHANGED);
    }
}

/// Độ rõ 0 - 255; None: bỏ hẳn lớp mờ.
pub fn do_ro(cua_so: isize, ro: Option<u8>) {
    let h = HWND(cua_so as _);
    unsafe {
        let cu = GetWindowLongPtrW(h, GWL_EXSTYLE);
        let lop = WS_EX_LAYERED.0 as isize;
        let moi = if ro.is_some() { cu | lop } else { cu & !lop };
        if moi != cu { SetWindowLongPtrW(h, GWL_EXSTYLE, moi); }
        if let Some(ro) = ro { let _ = SetLayeredWindowAttributes(h, COLORREF(0), ro, LWA_ALPHA); }
    }
}

/// Chuột đang ở trên cửa sổ, hoặc người dùng đang gõ trong nó.
pub fn dang_dung(cua_so: isize) -> bool {
    let (o, mut p) = (khung(cua_so), POINT::default());
    unsafe {
        let _ = GetCursorPos(&mut p);
        let tren = (o.x..=o.x + o.w).contains(&p.x) && (o.y..=o.y + o.h).contains(&p.y);
        tren || GetAncestor(GetForegroundWindow(), GA_ROOT).0 as isize == cua_so
    }
}

/// Alt+K toàn máy, kể cả khi đang ở AutoCAD. Phần mềm khác đã giữ phím này thì chỉ ghi nhật ký.
pub fn nghe_alt_k(bao: impl Fn() + Send + 'static) {
    std::thread::spawn(move || unsafe {
        if let Err(e) = RegisterHotKey(None, 1, MOD_ALT | MOD_NOREPEAT, 'K' as u32) {
            eprintln!("Không đăng ký được phím tắt Alt+K: {e}");
            return;
        }
        let mut tin = MSG::default();
        while GetMessageW(&mut tin, None, 0, 0).as_bool() {
            if tin.message == WM_HOTKEY { bao() }
        }
    });
}

/// Hộp chọn thư mục của Windows; bấm Huỷ thì trả chuỗi rỗng. Gọi ở luồng riêng, hộp thoại chặn luồng tới khi đóng.
pub fn chon_thu_muc(cua_so: isize, bat_dau: &str) -> String {
    let hop = || -> Result<String> {
        unsafe {
            let hop: IFileOpenDialog = CoCreateInstance(&FileOpenDialog, None, CLSCTX_INPROC_SERVER)?;
            hop.SetOptions(hop.GetOptions()? | FOS_PICKFOLDERS | FOS_FORCEFILESYSTEM)?;
            if Path::new(bat_dau).is_dir() {
                if let Ok(muc) = SHCreateItemFromParsingName::<_, _, IShellItem>(&HSTRING::from(bat_dau.replace('/', "\\")), None) {
                    hop.SetFolder(&muc)?;
                }
            }
            hop.Show(Some(HWND(cua_so as _)))?;
            let ten = hop.GetResult()?.GetDisplayName(SIGDN_FILESYSPATH)?;
            let chu = ten.to_hstring().to_string_lossy();
            CoTaskMemFree(Some(ten.0 as _));
            Ok(chu)
        }
    };
    unsafe {
        let _ = CoInitializeEx(None, COINIT_APARTMENTTHREADED);
        let chu = hop().unwrap_or_default();
        CoUninitialize();
        chu
    }
}

/// Mở bằng trình duyệt mặc định. Chỉ nhận liên kết web và thư: ShellExecute với thứ khác có thể chạy chương trình.
pub fn mo_ngoai(dia_chi: &str) {
    if la_lien_ket(dia_chi) {
        unsafe { ShellExecuteW(None, w!("open"), &HSTRING::from(dia_chi), None, None, SW_SHOWNORMAL) };
    }
}

fn la_lien_ket(dia_chi: &str) -> bool {
    ["http://", "https://", "mailto:"].iter().any(|d| dia_chi.get(..d.len()).is_some_and(|t| t.eq_ignore_ascii_case(d)))
}

#[cfg(test)]
mod tests {
    #[test]
    fn chi_mo_lien_ket() {
        for tot in ["https://a.vn", "HTTP://a.vn", "mailto:a@b.vn"] { assert!(super::la_lien_ket(tot), "{tot}"); }
        for xau in ["file:///C:/x.exe", "C:\\x.exe", "ms-settings:", "javascript:1", "", "đđđđđđđđ"] { assert!(!super::la_lien_ket(xau), "{xau}"); }
    }
}
