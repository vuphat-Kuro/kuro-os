//! Kuro pet: cửa sổ phân lớp luôn nổi, không lấy tiêu điểm, chỗ trong suốt cho chuột bấm xuyên. Khung hình và bong bóng do
//! dashboard/pet.js vẽ. Pet ở luồng riêng, chỉ nhắn tin với luồng chính, và chỉ luồng chính ghi tệp cài đặt.
//! KHÔNG dùng unwrap/expect ở đây: vỏ dựng với panic = "abort", một lỗi của pet sẽ tắt cả Kuro.
use crate::{chat_nho::O, cua_so::{khung, vung_man_hinh}, pet_may::{self, Copy}, pet_viec::*};
use serde_json::{json, Value};
use std::{
    cell::RefCell, collections::HashMap, fs, path::PathBuf, thread, time::{Duration, Instant, SystemTime, UNIX_EPOCH},
    sync::{atomic::{AtomicBool, AtomicIsize, Ordering::SeqCst}, mpsc::{channel, Receiver, Sender}, Arc},
};
use windows::{
    core::{w, Error, Result, HSTRING, PCWSTR},
    Win32::{
        Foundation::*, Graphics::{Gdi::*, Imaging::*}, System::{Com::*, LibraryLoader::GetModuleHandleW},
        UI::{HiDpi::GetDpiForWindow, Input::KeyboardAndMouse::{DragDetect, ReleaseCapture}, Shell::{DragAcceptFiles, DragFinish, HDROP}, WindowsAndMessaging::*},
    },
};

const CO_TIN: u32 = WM_APP + 1;
const VUA_DONG: Duration = Duration::from_millis(150);     // bấm vào pet để đóng menu thì không mở lại ngay

/// Luồng chính nhắn cho pet.
pub enum Vao {
    TrangThai(String), DongTac(String), Hien(bool),
    Khung(i32, i32, Value),
    BongBong { png: String, w: i32, h: i32, ms: u32 },
    ChoChup(bool),
    CoTrang(bool),      // máy chủ dừng thì ẩn pet: mọi mục menu đều cần trang
}

/// Pet nhắn cho luồng chính.
pub enum Ra { Luu(CaiPet), MoKuro { nho: bool, js: String }, Js(String) }

#[derive(Clone)]
pub struct Pet { gui: Sender<Vao>, cua_so: Arc<AtomicIsize>, san_sang: Arc<AtomicBool> }

impl Pet {
    pub fn tao(cai: CaiPet, goc: PathBuf, nhat_ky: PathBuf, bao: impl Fn(Ra) + Send + Sync + 'static) -> Pet {
        let (gui, nhan) = channel();
        let (cua_so, san_sang) = (Arc::new(AtomicIsize::new(0)), Arc::new(AtomicBool::new(false)));
        let pet = Pet { gui, cua_so, san_sang };
        let (h, s) = (pet.cua_so.clone(), pet.san_sang.clone());
        let viec = Viec { pet: pet.clone(), bao: Arc::new(bao), goc };
        thread::spawn(move || {
            if let Err(e) = chay(cai, nhan, viec, &h) {
                let _ = fs::write(nhat_ky, format!("Không tạo được Kuro pet: {e}\n"));
            }
            s.store(false, SeqCst);
            h.store(0, SeqCst);
        });
        pet
    }

    /// Đã có hình để hiện.
    pub fn san_sang(&self) -> bool { self.san_sang.load(SeqCst) }

    pub fn gui(&self, v: Vao) {
        let _ = self.gui.send(v);
        let h = self.cua_so.load(SeqCst);     // 0: pet chưa dựng xong, dựng xong nó tự đọc hàng chờ
        if h != 0 { let _ = unsafe { PostMessageW(Some(HWND(h as _)), CO_TIN, WPARAM(0), LPARAM(0)) }; }
    }
}

/// Các việc phải chờ (clipboard, chụp màn hình) chạy ở luồng riêng để pet không đứng hình.
#[derive(Clone)]
struct Viec { pet: Pet, bao: Arc<dyn Fn(Ra) + Send + Sync>, goc: PathBuf }

impl Viec {
    fn lam(&self, f: impl FnOnce(&Viec) + Send + 'static) {
        let v = self.clone();
        thread::spawn(move || {
            let _ = unsafe { CoInitializeEx(None, COINIT_APARTMENTTHREADED) };
            f(&v);
        });
    }

    fn mo_kuro(&self, nho: bool, js: &str) { (self.bao)(Ra::MoKuro { nho, js: js.into() }) }

    /// Mở chat nhỏ rồi đưa `gt` vào ô chat; người dùng tự gõ và gửi.
    fn dua(&self, ham: &str, gt: Value) { self.mo_kuro(true, &format!("window.{ham} && window.{ham}({gt})")) }

    fn bao_bong(&self, chu: &str, loai: &str, ms: u32) {
        (self.bao)(Ra::Js(format!("window.__petBongBong && window.__petBongBong({}, '{loai}', {ms})", json!(chu))));
    }

    fn vua_copy(&self) {
        match pet_may::vua_copy() {
            Copy::Tep(t) => self.dua("__petGanTep", json!(t)),
            Copy::Anh(png) => self.dua("__petGanAnh", json!(ma_b64(&png))),
            Copy::Chu(c) => self.dua("__petHoiDoan", json!(cat(&c))),
            Copy::Trong => self.bao_bong("Clipboard đang trống: copy chữ, ảnh hoặc tệp rồi bấm lại.", "canh", 5000),
        }
    }

    fn chup(&self) {
        self.pet.gui(Vao::ChoChup(true));
        let png = pet_may::chup();
        self.pet.gui(Vao::ChoChup(false));
        if let Some(png) = png { self.dua("__petGanAnh", json!(ma_b64(&png))) }
    }

    fn noi(&self) {
        self.mo_kuro(true, "");
        thread::sleep(Duration::from_millis(800));     // chờ con trỏ vào ô chat
        pet_may::win_h();
    }

    fn ket_noi(&self) {
        self.pet.gui(Vao::DongTac("ket_noi".into()));
        self.bao_bong(&cau_ket_noi(&pet_may::dang_mo()), "xong", 8000);
    }

    fn tep_lenh(&self) -> PathBuf { self.goc.join("state/pet-lenh-nhanh.txt") }

    /// Chưa có tệp thì tạo từ mẫu, chung với vỏ Python.
    fn lenh_nhanh(&self) -> Vec<(String, String)> {
        let tep = self.tep_lenh();
        if !tep.exists() { let _ = fs::copy(self.goc.join("vo/lenh-nhanh-mau.txt"), &tep); }
        doc_lenh_nhanh(&String::from_utf8_lossy(&fs::read(&tep).unwrap_or_default()))
    }
}

struct Anh { hb: HBITMAP, w: i32, h: i32 }
impl Drop for Anh { fn drop(&mut self) { let _ = unsafe { DeleteObject(self.hb.into()) }; } }

struct Trong {
    than: HWND, bong: HWND, dc: HDC, wic: IWICImagingFactory,
    nhan: Receiver<Vao>, viec: Viec,
    cai: CaiPet, dien: Dien, khung: HashMap<String, Vec<(Anh, u32)>>, co: i32,
    co_trang: bool, menu_dong: Option<Instant>, phai_vua_dong: bool,
}

thread_local! { static PET: RefCell<Option<Trong>> = const { RefCell::new(None) }; }

/// Mượn pet trong chốc lát. KHÔNG gọi menu, kéo, hay SendMessage bên trong: Windows sẽ gọi lại `xu_ly` khi đang mượn.
fn voi<T>(f: impl FnOnce(&mut Trong) -> T) -> Option<T> {
    PET.with(|p| p.try_borrow_mut().ok()?.as_mut().map(f))
}

fn chay(cai: CaiPet, nhan: Receiver<Vao>, viec: Viec, tay_cam: &AtomicIsize) -> Result<()> {
    unsafe {
        CoInitializeEx(None, COINIT_APARTMENTTHREADED).ok()?;
        let (lop, may) = (w!("KuroPet"), GetModuleHandleW(None)?.into());
        let kieu = WNDCLASSEXW { cbSize: size_of::<WNDCLASSEXW>() as u32, lpfnWndProc: Some(xu_ly), hInstance: may, lpszClassName: lop,
                                 hCursor: LoadCursorW(None, IDC_HAND)?, ..Default::default() };
        if RegisterClassExW(&kieu) == 0 { return Err(Error::from_thread()) }
        let (x, y) = cai.cho.unwrap_or_default();      // dựng đúng màn hình cũ để lấy đúng tỉ lệ của màn hình đó
        let tao = |ten: PCWSTR| CreateWindowExW(WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE, lop, ten, WS_POPUP,
                                                x, y, 1, 1, None, None, Some(may), None);
        let (than, bong) = (tao(w!("Kuro pet"))?, tao(w!("Kuro pet - bong bóng"))?);
        DragAcceptFiles(than, true);
        let wic = CoCreateInstance(&CLSID_WICImagingFactory, None, CLSCTX_INPROC_SERVER)?;
        let pet = Trong { than, bong, dc: CreateCompatibleDC(None), wic, nhan, viec, cai, dien: Dien::moi(Instant::now()),
                          khung: HashMap::new(), co: 0, co_trang: true, menu_dong: None, phai_vua_dong: false };
        pet.xin_khung();
        PET.with(|p| p.replace(Some(pet)));
        tay_cam.store(than.0 as isize, SeqCst);
        voi(Trong::doc_hang_cho);
        let mut tin = MSG::default();
        while GetMessageW(&mut tin, None, 0, 0).0 > 0 {
            let _ = TranslateMessage(&tin);
            DispatchMessageW(&tin);
        }
        Ok(())
    }
}

unsafe extern "system" fn xu_ly(h: HWND, tin: u32, wp: WPARAM, lp: LPARAM) -> LRESULT {
    let la_bong = voi(|p| p.bong == h).unwrap_or(false);
    match tin {
        CO_TIN => { voi(Trong::doc_hang_cho); }
        WM_TIMER if wp.0 == 1 => { voi(Trong::nhip); }
        WM_TIMER => { voi(|p| p.an_bong()); }
        WM_MOUSEACTIVATE => return LRESULT(MA_NOACTIVATE as isize),     // bấm pet không lấy tiêu điểm của AutoCAD
        WM_LBUTTONDOWN if la_bong => {
            voi(|p| { p.an_bong(); p.mo_kuro(true, "window.__petBamBongBong && window.__petBamBongBong()") });
        }
        WM_LBUTTONDOWN => {
            let vua_dong = voi(|p| p.menu_vua_dong()).unwrap_or(false);
            let mut cho = POINT::default();
            let _ = GetCursorPos(&mut cho);
            if DragDetect(h, cho).as_bool() { keo(h) } else if !vua_dong { menu(h) }
        }
        WM_DROPFILES => {
            let goi = HDROP(wp.0 as _);
            let tep = pet_may::ten_tep(goi);
            DragFinish(goi);
            if !tep.is_empty() {
                voi(|p| { p.dong_tac("an"); p.dien.thuc(Instant::now()); p.viec.dua("__petGanTep", json!(tep)) });
            }
        }
        WM_RBUTTONDOWN if !la_bong => { voi(|p| p.phai_vua_dong = p.menu_vua_dong()); }
        WM_RBUTTONUP if !la_bong => {
            if !voi(|p| std::mem::take(&mut p.phai_vua_dong)).unwrap_or(false) { menu(h) }
        }
        _ => return DefWindowProcW(h, tin, wp, lp),
    }
    LRESULT(0)
}

/// Kéo bằng vòng kéo của Windows, chặn tới khi thả chuột. Pet giật mình khi bị kéo.
unsafe fn keo(h: HWND) {
    voi(|p| { p.an_bong(); p.dien.keo = true; p.dien.i = 0; p.dien.thuc(Instant::now()); p.ve() });
    let _ = ReleaseCapture();
    SendMessageW(h, WM_NCLBUTTONDOWN, Some(WPARAM(HTCAPTION as usize)), None);
    voi(|p| {
        let o = khung(h.0 as isize);
        p.cai.cho = Some((o.x, o.y));
        p.luu();
        p.dien.keo = false;
        p.ve();
        if canh_px(p.cai.co, GetDpiForWindow(h)) != p.co { p.xin_khung() }     // sang màn hình có tỉ lệ khác
    });
}

/// Bảng tuỳ chọn ở con trỏ chuột. Bấm ra ngoài hoặc Esc thì Windows tự đóng.
unsafe fn menu(h: HWND) {
    let Some(co) = voi(|p| { p.dien.thuc(Instant::now()); (p.cai.doi_co(1) != p.cai.co, p.cai.doi_co(-1) != p.cai.co, !p.dien.cho_chup, p.viec.lenh_nhanh()) }) else { return };
    let (Ok(m), Ok(nhanh)) = (CreatePopupMenu(), CreatePopupMenu()) else { return };
    let them_vao = |m: HMENU, ma: usize, chu: &str, bat: bool| { let _ = AppendMenuW(m, if bat { MF_STRING } else { MF_STRING | MF_GRAYED }, ma, &HSTRING::from(chu)); };
    let them = |ma, chu: &str, bat| them_vao(m, ma, chu, bat);
    let ke = |m| { let _ = AppendMenuW(m, MF_SEPARATOR, 0, None); };
    them(1, "🖥  Mở Kuro", true);
    let _ = SetMenuDefaultItem(m, 1, 0);       // in đậm
    them(2, "💬  Mở chat nhỏ", true);
    them(3, "🔔  Lịch sử thông báo", true);
    them(7, "🎤  Nói câu hỏi (giọng nói Windows)", true);
    ke(m);
    for (i, (ten, _)) in co.3.iter().enumerate() { them_vao(nhanh, 100 + i, &ten.replace('&', "&&"), true) }
    ke(nhanh);
    them_vao(nhanh, 8, "✏️  Sửa danh sách lệnh nhanh (Notepad)", true);
    let _ = AppendMenuW(m, MF_POPUP, nhanh.0 as usize, w!("⚡  Lệnh nhanh"));     // menu con tự huỷ theo menu mẹ
    them(9, "📷  Chụp màn hình hỏi Kuro", co.2);
    them(10, "📋  Hỏi về thứ vừa copy (chữ, ảnh, tệp)", true);
    them(11, "🔌  Kiểm tra AutoCAD / Revit", true);
    ke(m);
    them(4, "➕  Phóng to", co.0);
    them(5, "➖  Thu nhỏ", co.1);
    them(6, "🙈  Ẩn Kuro pet (bật lại bằng nút Pet trên thanh trên cùng)", true);

    let (truoc, mut cho) = (GetForegroundWindow(), POINT::default());
    let _ = GetCursorPos(&mut cho);
    let _ = SetForegroundWindow(h);            // thiếu bước này thì bấm ra ngoài menu không đóng
    let chon = TrackPopupMenu(m, TPM_RETURNCMD | TPM_NONOTIFY | TPM_RIGHTBUTTON, cho.x, cho.y, None, h, None).0;
    let _ = DestroyMenu(m);
    if matches!(chon, 0 | 4..=6 | 11) && GetForegroundWindow() == h { let _ = SetForegroundWindow(truoc); }     // trả con trỏ về AutoCAD
    voi(|p| {
        p.menu_dong = Some(Instant::now());
        match chon {
            1 => p.mo_kuro(false, ""),
            2 => p.mo_kuro(true, ""),
            3 => p.mo_kuro(false, "window.__moLichSuThongBao && window.__moLichSuThongBao()"),
            4 | 5 => {
                p.cai.co = p.cai.doi_co(if chon == 4 { 1 } else { -1 });
                p.luu();
                p.xin_khung();
            }
            6 => { p.cai.hien = false; p.luu(); p.hien_an() }
            7 => p.viec.lam(Viec::noi),
            8 => { pet_may::mo_tep(&p.viec.tep_lenh()); }
            9 => p.viec.lam(Viec::chup),
            10 => p.viec.lam(Viec::vua_copy),
            11 => p.viec.lam(Viec::ket_noi),
            n => if let Some((_, mau)) = usize::try_from(n - 100).ok().and_then(|i| co.3.get(i)) {
                let mau = mau.clone();
                p.viec.lam(move |v| v.dua("__petDien", json!(dien_mau(&mau, &pet_may::chu_copy(), pet_may::thang_nam()))));
            },
        }
    });
}

/// Cả màn hình ảo, gồm mọi màn hình.
fn man_hinh_ao() -> O {
    let so = |ma| unsafe { GetSystemMetrics(ma) };
    O { x: so(SM_XVIRTUALSCREEN), y: so(SM_YVIRTUALSCREEN), w: so(SM_CXVIRTUALSCREEN), h: so(SM_CYVIRTUALSCREEN) }
}

impl Trong {
    fn doc_hang_cho(&mut self) {
        while let Ok(v) = self.nhan.try_recv() {
            let nay = Instant::now();
            match v {
                Vao::TrangThai(t) => if self.dien.doi_trang_thai(&t, nay) { self.ve() },
                Vao::DongTac(t) => self.dong_tac(&t),
                Vao::ChoChup(cho) => { self.dien.cho_chup = cho; self.dien.i = 0; self.ve() }
                Vao::Khung(w, h, ra) => self.nhan_khung(w, h, &ra),
                Vao::BongBong { png, w, h, ms } => self.hien_bong(&png, w, h, ms),
                Vao::Hien(bat) => { self.cai.hien = bat; self.hien_an() }
                Vao::CoTrang(co) => {
                    self.co_trang = co;
                    if co && self.khung.is_empty() { self.xin_khung() }
                    self.hien_an();
                }
            }
        }
    }

    fn dong_tac(&mut self, ten: &str) {
        if self.khung.contains_key(ten) && self.dien.dong_tac(ten, Instant::now()) { self.ve() }
    }

    fn luu(&self) { (self.viec.bao)(Ra::Luu(self.cai.clone())) }

    fn mo_kuro(&mut self, nho: bool, js: &str) {
        self.dien.thuc(Instant::now());
        self.viec.mo_kuro(nho, js);
    }

    fn menu_vua_dong(&self) -> bool { self.menu_dong.is_some_and(|t| t.elapsed() < VUA_DONG) }

    /// Nhờ trang vẽ khung hình đúng cỡ.
    fn xin_khung(&self) {
        let c = canh_px(self.cai.co, unsafe { GetDpiForWindow(self.than) }.max(96));
        (self.viec.bao)(Ra::Js(format!("window.__petVeKhung && window.__petVeKhung({c}, {c})")));
    }

    fn nhan_khung(&mut self, w: i32, h: i32, ra: &Value) {
        let Some(bo) = doc_khung(w, h, ra) else { return };
        let mut moi = HashMap::new();
        for (ten, ds) in bo {
            let ds: Result<Vec<_>> = ds.into_iter().map(|(png, ms)| Ok((self.anh(&png, w, h)?, ms))).collect();
            let Ok(ds) = ds else { return };
            moi.insert(ten, ds);
        }
        let (x, y) = match self.cai.cho {
            Some((x, y)) if self.co > 0 => (x + (self.co - w) / 2, y + self.co - h),     // đổi cỡ: giữ chân pet
            Some(cho) => cho,
            None => { let v = vung_man_hinh(O { x: 0, y: 0, w: 1, h: 1 }); (v.x + v.w - w - 24, v.y + v.h - h - 6) }
        };
        let cho = kep(O { x, y, w, h }, man_hinh_ao());
        (self.khung, self.co, self.cai.cho, self.dien.i) = (moi, w, Some(cho), 0);
        let _ = unsafe { SetWindowPos(self.than, None, cho.0, cho.1, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE) };
        self.ve();
        self.viec.pet.san_sang.store(true, SeqCst);
        self.hien_an();
    }

    /// PNG -> bitmap BGRA nhân trước alpha, dạng UpdateLayeredWindow cần.
    fn anh(&self, png: &[u8], w: i32, h: i32) -> Result<Anh> {
        unsafe {
            let dong = self.wic.CreateStream()?;
            dong.InitializeFromMemory(png)?;
            let doc = self.wic.CreateDecoderFromStream(&dong, std::ptr::null(), WICDecodeMetadataCacheOnDemand)?;
            let doi = self.wic.CreateFormatConverter()?;
            doi.Initialize(&doc.GetFrame(0)?, &GUID_WICPixelFormat32bppPBGRA, WICBitmapDitherTypeNone, None, 0.0, WICBitmapPaletteTypeCustom)?;
            let (mut rw, mut rh) = (0, 0);
            doi.GetSize(&mut rw, &mut rh)?;
            if (rw as i32, rh as i32) != (w, h) { return Err(E_INVALIDARG.into()) }
            let kieu = BITMAPINFO { bmiHeader: BITMAPINFOHEADER { biSize: size_of::<BITMAPINFOHEADER>() as u32, biWidth: w, biHeight: -h,
                                                                  biPlanes: 1, biBitCount: 32, ..Default::default() }, ..Default::default() };
            let mut diem = std::ptr::null_mut();
            let anh = Anh { hb: CreateDIBSection(None, &kieu, DIB_RGB_COLORS, &mut diem, None, 0)?, w, h };
            doi.CopyPixels(std::ptr::null(), rw * 4, std::slice::from_raw_parts_mut(diem as *mut u8, (rw * rh * 4) as usize))?;
            Ok(anh)
        }
    }

    fn day_len(&self, h: HWND, anh: &Anh) {
        unsafe {
            let cu = SelectObject(self.dc, anh.hb.into());
            let tron = BLENDFUNCTION { BlendOp: AC_SRC_OVER as u8, BlendFlags: 0, SourceConstantAlpha: 255, AlphaFormat: AC_SRC_ALPHA as u8 };
            let _ = UpdateLayeredWindow(h, None, None, Some(&SIZE { cx: anh.w, cy: anh.h }), Some(self.dc), Some(&POINT::default()),
                                        COLORREF(0), Some(&tron), ULW_ALPHA);
            SelectObject(self.dc, cu);
        }
    }

    fn nhip(&mut self) {
        let may = SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |t| (t.subsec_nanos() / 100) as usize);
        let khung = &self.khung;
        self.dien.buoc(Instant::now(), may, |t| khung.get(t).map_or(0, Vec::len));
        self.ve();
    }

    fn ve(&self) {
        let ten = self.dien.dang_hien(Instant::now(), |t| self.khung.contains_key(t));
        let Some(ds) = self.khung.get(ten).or_else(|| self.khung.get("ranh")) else { return };
        let (anh, ms) = &ds[self.dien.i % ds.len()];
        self.day_len(self.than, anh);
        unsafe { SetTimer(Some(self.than), 1, *ms, None) };
    }

    /// Hiện hoặc ẩn theo cài đặt. Đang ẩn thì không vẽ, khỏi tốn máy.
    fn hien_an(&mut self) {
        let hien = self.cai.hien && self.co_trang && !self.khung.is_empty();
        if hien { self.ve() } else { let _ = unsafe { KillTimer(Some(self.than), 1) }; self.an_bong() }
        let _ = unsafe { ShowWindow(self.than, if hien { SW_SHOWNOACTIVATE } else { SW_HIDE }) };
    }

    /// Bong bóng ở trên-trái đầu pet, đuôi chỉ xuống pet.
    fn hien_bong(&mut self, png: &str, w: i32, h: i32, ms: u32) {
        let (Some((x, y)), true) = (self.cai.cho, self.cai.hien && self.co_trang && (1..=4096).contains(&w) && (1..=4096).contains(&h)) else { return };
        let Some(Ok(anh)) = giai_b64(png).map(|p| self.anh(&p, w, h)) else { return };
        let c = self.co as f64;
        let cho = kep(O { x: x + (c * 0.62) as i32 - w, y: y + (c * 0.06) as i32 - h, w, h }, man_hinh_ao());
        self.day_len(self.bong, &anh);
        unsafe {
            let _ = SetWindowPos(self.bong, Some(HWND_TOPMOST), cho.0, cho.1, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW);
            SetTimer(Some(self.than), 3, ms.max(2000), None);
        }
    }

    fn an_bong(&self) {
        unsafe {
            let _ = KillTimer(Some(self.than), 3);
            let _ = ShowWindow(self.bong, SW_HIDE);
        }
    }
}
