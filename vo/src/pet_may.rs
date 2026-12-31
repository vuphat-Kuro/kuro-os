//! Các việc pet làm với máy: clipboard, chụp màn hình, mở tệp, giả phím Win+H, xem phần mềm nào đang mở.
//! Như pet.rs: KHÔNG dùng unwrap/expect.
use std::{collections::HashSet, path::Path, thread, time::{Duration, Instant}};
use windows::{
    core::{w, Error, Result, HSTRING, PCWSTR},
    Win32::{
        Foundation::*,
        Graphics::{Gdi::*, Imaging::*},
        System::{Com::*, DataExchange::*, Diagnostics::ToolHelp::*, Memory::*, Ole::{CF_BITMAP, CF_HDROP, CF_UNICODETEXT}, SystemInformation::GetLocalTime},
        UI::{Input::KeyboardAndMouse::*, Shell::*, WindowsAndMessaging::*},
    },
};

pub enum Copy { Tep(Vec<String>), Anh(Vec<u8>), Chu(String), Trong }

/// Mở clipboard, tự đóng. Phần mềm khác có thể đang giữ nó trong chốc lát nên thử vài lần.
struct MoClip;
impl MoClip {
    fn mo() -> Option<MoClip> {
        for _ in 0..10 {
            if unsafe { OpenClipboard(None) }.is_ok() { return Some(MoClip) }
            thread::sleep(Duration::from_millis(30));
        }
        None
    }
}
impl Drop for MoClip { fn drop(&mut self) { let _ = unsafe { CloseClipboard() }; } }

pub fn so_clip() -> u32 { unsafe { GetClipboardSequenceNumber() } }

/// Thứ vừa copy: tệp, rồi ảnh, rồi chữ (thứ tự như vỏ Python).
pub fn vua_copy() -> Copy {
    let Some(_giu) = MoClip::mo() else { return Copy::Trong };
    if let Ok(h) = unsafe { GetClipboardData(CF_HDROP.0 as u32) } {
        let tep = ten_tep(HDROP(h.0));
        if !tep.is_empty() { return Copy::Tep(tep) }
    }
    if let Some(png) = anh_clip() { return Copy::Anh(png) }
    match chu_clip() { c if c.trim().is_empty() => Copy::Trong, c => Copy::Chu(c) }
}

pub fn chu_copy() -> String { MoClip::mo().map(|_giu| chu_clip()).unwrap_or_default() }
pub fn anh_copy() -> Option<Vec<u8>> { MoClip::mo().and_then(|_giu| anh_clip()) }

fn chu_clip() -> String {
    unsafe {
        let Ok(h) = GetClipboardData(CF_UNICODETEXT.0 as u32) else { return String::new() };
        let h = HGLOBAL(h.0);
        let p = GlobalLock(h) as *const u16;
        if p.is_null() { return String::new() }
        let chu = std::slice::from_raw_parts(p, GlobalSize(h) / 2);       // không tin là có ký tự kết thúc
        let ra = String::from_utf16_lossy(chu.split(|c| *c == 0).next().unwrap_or_default());
        let _ = GlobalUnlock(h);
        ra
    }
}

fn anh_clip() -> Option<Vec<u8>> {
    unsafe { ra_png(HBITMAP(GetClipboardData(CF_BITMAP.0 as u32).ok()?.0)).ok() }
}

/// Đường dẫn trong một gói tệp (kéo thả hoặc copy từ Explorer).
pub fn ten_tep(goi: HDROP) -> Vec<String> {
    unsafe {
        (0..DragQueryFileW(goi, u32::MAX, None)).map(|i| {
            let mut chu = vec![0u16; DragQueryFileW(goi, i, None) as usize + 1];
            let n = DragQueryFileW(goi, i, Some(&mut chu)) as usize;
            String::from_utf16_lossy(&chu[..n.min(chu.len())])
        }).filter(|t| !t.is_empty()).collect()
    }
}

/// Ảnh Windows -> tệp PNG trong bộ nhớ. Luồng gọi phải đã CoInitializeEx.
fn ra_png(hb: HBITMAP) -> Result<Vec<u8>> {
    unsafe {
        let wic: IWICImagingFactory = CoCreateInstance(&CLSID_WICImagingFactory, None, CLSCTX_INPROC_SERVER)?;
        let anh = WICConvertBitmapSource(&GUID_WICPixelFormat24bppBGR, &wic.CreateBitmapFromHBITMAP(hb, HPALETTE::default(), WICBitmapIgnoreAlpha)?)?;
        let ra = SHCreateMemStream(None).ok_or_else(Error::from_thread)?;
        let nen = wic.CreateEncoder(&GUID_ContainerFormatPng, std::ptr::null())?;
        nen.Initialize(&ra, WICBitmapEncoderNoCache)?;
        let mut khung = None;
        nen.CreateNewFrame(&mut khung, std::ptr::null_mut())?;
        let khung = khung.ok_or_else(Error::from_thread)?;
        khung.Initialize(None)?;
        khung.WriteSource(&anh, std::ptr::null())?;
        khung.Commit()?;
        nen.Commit()?;
        let mut dai = 0;
        ra.Seek(0, STREAM_SEEK_END, Some(&mut dai))?;
        ra.Seek(0, STREAM_SEEK_SET, None)?;
        let (mut png, mut doc) = (vec![0u8; dai as usize], 0);
        ra.Read(png.as_mut_ptr() as _, dai as u32, Some(&mut doc)).ok()?;
        png.truncate(doc as usize);
        Ok(png)
    }
}

/// Công cụ khoanh vùng của Windows, chờ ảnh vào clipboard tối đa 60 giây (người dùng huỷ thì None). Máy không có thì chụp cả màn hình.
pub fn chup() -> Option<Vec<u8>> {
    let truoc = so_clip();
    if !mo_bang_windows(w!("ms-screenclip:")) { return chup_het() }
    let bat_dau = Instant::now();
    let mut da_xem = truoc;
    while bat_dau.elapsed() < Duration::from_secs(60) {
        thread::sleep(Duration::from_millis(300));
        let nay = so_clip();
        if nay != da_xem {
            da_xem = nay;
            thread::sleep(Duration::from_millis(200));
            if let Some(png) = anh_copy() { return Some(png) }
        }
    }
    None
}

fn chup_het() -> Option<Vec<u8>> {
    unsafe {
        let so = |ma| GetSystemMetrics(ma);
        let (x, y, r, c) = (so(SM_XVIRTUALSCREEN), so(SM_YVIRTUALSCREEN), so(SM_CXVIRTUALSCREEN), so(SM_CYVIRTUALSCREEN));
        let man = GetDC(None);
        let (dc, hb) = (CreateCompatibleDC(Some(man)), CreateCompatibleBitmap(man, r, c));
        let cu = SelectObject(dc, hb.into());
        let duoc = BitBlt(dc, 0, 0, r, c, Some(man), x, y, SRCCOPY | CAPTUREBLT);
        SelectObject(dc, cu);
        let png = duoc.and_then(|_| ra_png(hb)).ok();
        let _ = DeleteObject(hb.into());
        let _ = DeleteDC(dc);
        ReleaseDC(None, man);
        png
    }
}

fn mo_bang_windows(gi: PCWSTR) -> bool {
    unsafe { ShellExecuteW(None, w!("open"), gi, None, None, SW_SHOWNORMAL) }.0 as isize > 32
}

pub fn mo_tep(tep: &Path) -> bool { let ten = HSTRING::from(tep); mo_bang_windows(PCWSTR(ten.as_ptr())) }

/// Bật nhập giọng nói của Windows vào ô đang có con trỏ.
pub fn win_h() {
    let phim = |vk, nha: bool| INPUT { r#type: INPUT_KEYBOARD, Anonymous: INPUT_0 { ki: KEYBDINPUT {
        wVk: vk, dwFlags: if nha { KEYEVENTF_KEYUP } else { KEYBD_EVENT_FLAGS(0) }, ..Default::default() } } };
    unsafe { SendInput(&[phim(VK_LWIN, false), phim(VK_H, false), phim(VK_H, true), phim(VK_LWIN, true)], size_of::<INPUT>() as i32) };
}

/// Tên tệp chạy (chữ thường) của mọi chương trình đang mở.
pub fn dang_mo() -> HashSet<String> {
    let mut ra = HashSet::new();
    unsafe {
        let Ok(anh) = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0) else { return ra };
        let mut p = PROCESSENTRY32W { dwSize: size_of::<PROCESSENTRY32W>() as u32, ..Default::default() };
        let mut con = Process32FirstW(anh, &mut p).is_ok();
        while con {
            ra.insert(String::from_utf16_lossy(p.szExeFile.split(|c| *c == 0).next().unwrap_or_default()).to_lowercase());
            con = Process32NextW(anh, &mut p).is_ok();
        }
        let _ = CloseHandle(anh);
    }
    ra
}

pub fn thang_nam() -> (u16, u16) { let t = unsafe { GetLocalTime() }; (t.wMonth, t.wYear) }

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn anh_windows_ra_png() {
        unsafe {
            let _ = CoInitializeEx(None, COINIT_APARTMENTTHREADED);
            let mau: Vec<u32> = vec![0x00FF8000; 12];                 // 4 x 3, cam, alpha 0: không được thành trong suốt
            let hb = CreateBitmap(4, 3, 1, 32, Some(mau.as_ptr() as _));
            let png = ra_png(hb).unwrap();
            assert_eq!((&png[..8], &png[16..26]), (&b"\x89PNG\r\n\x1a\n"[..], &[0, 0, 0, 4, 0, 0, 0, 3, 8, 2][..]));    // 4 x 3, 8 bit, RGB không alpha
            let _ = DeleteObject(hb.into());
        }
    }

    #[test]
    fn thay_chinh_minh_dang_mo() {
        let toi = std::env::current_exe().unwrap().file_name().unwrap().to_string_lossy().to_lowercase();
        assert!(dang_mo().contains(&toi));
    }
}
