//! Vỏ cửa sổ của Kuro OS (specs/016-vo-rust): hiện cửa sổ ngay, bật máy chủ Python phía sau, sẵn sàng thì mở trang.
//! Dựng lại bằng `python vo/dung.py`. Người dùng mở bằng `kuro-vo.exe mo` (mo.rs) hoặc qua app_desktop.py (server/chon_vo.py).
#![windows_subsystem = "windows"]
mod api;
mod cau_mcp;
mod cau_noi;
mod chat_nho;
mod cua_so;
mod doc_excel;
mod doc_token;
mod loi_tat;
mod may_chu;
mod mo;
mod moc;
mod pet;
mod pet_may;
mod pet_viec;
mod sua;
mod tinh;
mod tra_trang;
mod ve_pdf;
mod xep_phien;

use cau_noi::Lenh;
use chat_nho::{CaiDat, LON, NHO};
use pet::{Pet, Ra, Vao};
use serde_json::json;
use std::{fs, io::Write, path::{Path, PathBuf}, sync::{atomic::{AtomicBool, Ordering}, Arc}, thread, time::{Duration, Instant, SystemTime, UNIX_EPOCH}};
use tao::{
    dpi::{LogicalSize, PhysicalPosition},
    event::{Event, WindowEvent},
    event_loop::{ControlFlow, EventLoop, EventLoopBuilder, EventLoopProxy},
    platform::windows::{IconExtWindows, WindowBuilderExtWindows, WindowExtWindows},
    window::{Icon, ResizeDirection, Window, WindowBuilder},
};
use windows::Win32::Foundation::HANDLE;
use wry::{NewWindowResponse, PageLoadEvent, WebContext, WebViewBuilder, WebViewBuilderExtWindows};

/// Mã của mã nguồn lúc dựng: tests/test_vo.py tìm chuỗi này trong tệp chạy để biết đã dựng lại hay chưa.
const MA_NGUON: &str = match option_env!("KURO_MA_NGUON") { Some(m) => m, None => "chua-co-ma" };

const RONG: f64 = LON.1.0;
const CAO: f64 = LON.1.1;
/// Nút trên màn hình lỗi. Tên miền .invalid không bao giờ có thật; vỏ chặn lại trước khi tải.
const KHOI_DONG_LAI: &str = "https://kuro.invalid/khoi-dong-lai";
const SUA: &str = "https://kuro.invalid/sua";

enum Tin {
    Len(u32),            // máy chủ lần bật thứ n đã trả lời
    Chet(u32),           // máy chủ lần bật thứ n đã tắt
    Trang(u32, Lenh),    // trang gọi lệnh
    Js(String),          // chạy trong trang
    BatLai,              // nút Khởi động lại
    Sua,                 // nút Cập nhật và sửa Kuro trên màn hình lỗi
    SuaBuoc(String),     // việc sửa đang làm tới đâu
    SuaXong(Result<String, String>),
    GoCua,               // người dùng mở Kuro lần nữa
    AltK,
    TrangXong,           // trang Kuro tải xong
    SachSw(bool),        // đã xoá xong service worker cũ (true: được)
    Pet(Ra),
}

#[derive(PartialEq)]
enum Luc { DangMo, Chay, Hong }

/// Thư mục Kuro: đi ngược từ chỗ đặt tệp chạy tới khi gặp app_desktop.py.
fn tim_goc(tu: &Path) -> Option<PathBuf> {
    tu.ancestors().find(|d| d.join("app_desktop.py").is_file()).map(Path::to_path_buf)
}

fn doc_mau(goc: &Path) -> &'static str {
    match fs::read_to_string(goc.join("state/ui_theme.txt")) {
        Ok(m) if m.trim() == "dark" => "dark",
        _ => "light",
    }
}

fn man_hinh_cho(mau: &str, noi_dung: &str) -> String {
    include_str!("../cho.html").replace("__MAU__", mau).replace("__NOI_DUNG__", noi_dung)
}

fn man_hinh_loi(mau: &str, tieu_de: &str, goi_y: &str, chi_tiet: &str) -> String {
    let sach = |c: &str| c.replace('&', "&amp;").replace('<', "&lt;");
    let chi_tiet = if chi_tiet.is_empty() { String::new() } else { format!("<pre>{}</pre>", sach(chi_tiet)) };
    man_hinh_cho(mau, &format!("<h1>{tieu_de}</h1><p>{goi_y}</p>{chi_tiet}<div><a href=\"{KHOI_DONG_LAI}\">Khởi động lại</a> <a class=\"phu\" href=\"{SUA}\">Cập nhật và sửa Kuro</a></div>"))
}

/// Cửa sổ chính đổi qua lại giữa cỡ lớn và chat nhỏ (không viền, luôn nổi, tự mờ). Nhớ vị trí riêng của từng cỡ.
struct ChatNho { cai: CaiDat, nho: bool, ro: u8 }

impl ChatNho {
    fn nho_vi_tri(&mut self, cua_so: &Window) {
        if !cua_so.is_minimized() && !cua_so.is_maximized() {
            self.cai.dat_khung(self.nho, cua_so::khung(cua_so.hwnd()));
        }
    }

    fn doi(&mut self, cua_so: &Window, nho: bool, toi: bool) {
        self.nho_vi_tri(cua_so);
        self.nho = nho;
        self.ro = 255;
        let h = cua_so.hwnd();
        cua_so::do_ro(h, None);
        cua_so.set_minimized(false);
        cua_so.set_maximized(false);
        let (it_nhat, _) = if nho { NHO } else { LON };
        cua_so.set_min_inner_size(Some(LogicalSize::new(it_nhat.0, it_nhat.1)));
        cua_so.set_decorations(!nho);
        cua_so.set_always_on_top(nho);
        let da_nho = self.cai.khung(nho);
        let vung = cua_so::vung_man_hinh(da_nho.unwrap_or(cua_so::khung(h)));
        cua_so::dat_khung(h, chat_nho::dat_o(nho, da_nho, vung, cua_so.scale_factor()), nho);
        cua_so::mau_tieu_de(h, toi);
    }

    /// Một nhịp tự mờ: rời chuột và không gõ thì mờ dần, đưa chuột vào thì rõ lại.
    fn nhip_mo(&mut self, h: isize) {
        let dich = if !self.cai.tu_mo() || cua_so::dang_dung(h) { 255 } else { (255.0 * self.cai.do_ro()).round() as u8 };
        if self.ro != dich {
            self.ro = chat_nho::buoc_mo(self.ro, dich);
            cua_so::do_ro(h, Some(self.ro));
        }
    }

    fn trang_thai(&self) -> serde_json::Value {
        json!({"mode": if self.nho { "mini" } else { "full" }, "auto_dim": self.cai.tu_mo(), "dim_opacity": self.cai.do_ro()})
    }
}

/// Bật máy chủ và theo nó ở luồng riêng. Trả Job đang giữ nó.
fn bat_may_chu(goc: &Path, cong: u16, lan: u32, bao: &EventLoopProxy<Tin>) -> std::io::Result<HANDLE> {
    let (con, job) = may_chu::bat(goc)?;
    let (len, chet) = (bao.clone(), bao.clone());
    thread::spawn(move || may_chu::canh(con, cong,
        || { let _ = len.send_event(Tin::Len(lan)); }, || { let _ = chet.send_event(Tin::Chet(lan)); }));
    Ok(job)
}

fn main() {
    if std::env::args().nth(1).as_deref() == Some("doc-token") {
        return doc_token::chay();
    }
    if std::env::args().nth(1).as_deref() == Some("doc-excel") {
        let (tep, trang) = (std::env::args().nth(2).unwrap_or_default(), std::env::args().nth(3));
        if let Err(e) = doc_excel::chay(&tep, trang.as_deref()) {
            eprintln!("{e}");
            std::process::exit(1);
        }
        return;
    }
    if std::env::args().nth(1).as_deref() == Some("tinh") {
        return tinh::chay().expect("không tính được");
    }
    if std::env::args().nth(1).as_deref() == Some("xep-phien") {
        return xep_phien::chay().expect("không xếp được phiên");
    }
    if std::env::args().nth(1).as_deref() == Some("ve-pdf") {
        if let Err(e) = ve_pdf::chay(&std::env::args().skip(2).collect::<Vec<_>>()) {
            eprintln!("{e}");
            std::process::exit(1);
        }
        return;
    }
    let goc = std::env::current_exe().ok().and_then(|p| tim_goc(&p)).expect("không tìm thấy thư mục Kuro");
    if std::env::args().nth(1).as_deref() == Some("mcp") {
        return cau_mcp::chay(&goc, std::env::args().nth(2).and_then(|c| c.parse().ok()));
    }
    if std::env::args().nth(1).as_deref() == Some("mo") {
        return mo::chay(&goc);
    }
    if std::env::args().nth(1).as_deref() == Some("sua") {      // cập nhật và sửa Kuro không cần Python; thư mục khác chỉ để kiểm thử
        std::process::exit(sua::lenh(&std::env::args().nth(2).map(PathBuf::from).unwrap_or(goc)));
    }
    if std::env::args().nth(1).as_deref() == Some("api") {      // kuro-vo.exe api <thư mục Kuro> <đường dẫn?tham số>: để kiểm thử so với Python
        std::process::exit(api::chay(&std::env::args().skip(2).collect::<Vec<_>>()));
    }
    let cong = may_chu::cong(&goc);
    let mut moc = moc::Moc::bat_dau(may_chu::thu_muc_state(&goc).join("vo-khoi-dong.log"));
    let Some(mot) = cua_so::MotKuro::giu_cho(cong).expect("không tạo được khoá một Kuro") else { return };
    cua_so::dat_ma_ung_dung();
    let mau = doc_mau(&goc);

    let vong: EventLoop<Tin> = EventLoopBuilder::with_user_event().build();
    let bao = vong.create_proxy();
    let (mut lan, mut luc) = (1u32, Luc::DangMo);
    let mut job = bat_may_chu(&goc, cong, lan, &bao);
    if job.is_err() {
        let _ = bao.send_event(Tin::Chet(lan));
    }
    let go = bao.clone();
    mot.nghe(move || { let _ = go.send_event(Tin::GoCua); });
    let phim = bao.clone();
    cua_so::nghe_alt_k(move || { let _ = phim.send_event(Tin::AltK); });

    let hinh = Icon::from_path(goc.join("kuro_logo.ico"), None).ok();
    let mut khung = WindowBuilder::new()
        .with_title("Kuro OS - Trợ lý Kỹ sư Hạ tầng")
        .with_inner_size(LogicalSize::new(RONG, CAO))
        .with_min_inner_size(LogicalSize::new(LON.0.0, LON.0.1))
        .with_background_color(if mau == "dark" { (28, 28, 28, 255) } else { (223, 230, 240, 255) })
        .with_window_icon(hinh.clone())
        .with_taskbar_icon(hinh);
    if let Some(m) = vong.primary_monitor() {     // giữa màn hình như vỏ Python
        let giua = |goc: i32, het: u32, can: f64| goc + ((het as f64 - can * m.scale_factor()) / 2.0).max(0.0) as i32;
        khung = khung.with_position(PhysicalPosition::new(giua(m.position().x, m.size().width, RONG), giua(m.position().y, m.size().height, CAO)));
    }
    let cua_so = khung.build(&vong).expect("không tạo được cửa sổ");
    let tay_cam = cua_so.hwnd();
    cua_so::mau_tieu_de(tay_cam, mau == "dark");

    let (tu_trang, dieu_huong, tai_xong) = (bao.clone(), bao.clone(), bao.clone());
    let mut nho = WebContext::new(Some(may_chu::thu_muc_state(&goc).join("webview")));   // trang nhớ cài đặt ở đây
    let trang = WebViewBuilder::new_with_web_context(&mut nho)
        .with_html(man_hinh_cho(mau, "<i></i><span>Kuro đang mở...</span>"))
        .with_initialization_script(cau_noi::kich_ban(cong))
        .with_ipc_handler(move |yeu_cau| {
            if !cau_noi::cua_kuro(&yeu_cau.uri().to_string(), cong) { return }
            if let Some((so, lenh)) = cau_noi::doc(yeu_cau.body()) {
                let _ = tu_trang.send_event(Tin::Trang(so, lenh));
            }
        })
        .with_on_page_load_handler(move |buoc, trang| {
            if matches!(buoc, PageLoadEvent::Finished) && cau_noi::cua_kuro(&trang, cong) { let _ = tai_xong.send_event(Tin::TrangXong); }
        })
        .with_navigation_handler(move |toi| {
            if toi == KHOI_DONG_LAI || toi == SUA {
                let _ = dieu_huong.send_event(if toi == SUA { Tin::Sua } else { Tin::BatLai });
                return false;
            }
            let trong_kuro = cau_noi::cua_kuro(&toi, cong) || ["about:", "data:", "blob:"].iter().any(|d| toi.starts_with(d));
            if !trong_kuro { cua_so::mo_ngoai(&toi) }
            trong_kuro
        })
        .with_new_window_req_handler(|toi, _| { cua_so::mo_ngoai(&toi); NewWindowResponse::Deny })
        .with_hotkeys_zoom(true)
        .with_browser_accelerator_keys(false)    // F5, Ctrl+R do trang tự xử lý, như vỏ Python
        .with_default_context_menus(false)
        .build(&cua_so)
        .expect("không tạo được WebView2");
    let _ = writeln!(std::io::stdout(), "HIEN {MA_NGUON}");     // mo.rs và server/chon_vo.py chờ dòng này
    moc.cua_so = Some(moc.qua());

    let dia_chi = move |goc: &Path| format!("http://127.0.0.1:{cong}/?theme={}", doc_mau(goc));
    // Tải trang sớm (specs/021): vỏ tự trả tệp của trang nên không phải chờ Python. Chỉ làm khi đã chặn được yêu cầu của
    // trang VÀ hồ sơ không còn service worker của bản cũ; thiếu một trong hai thì giữ cách cũ (Python lên rồi mới tải).
    let len = Arc::new(AtomicBool::new(false));
    let dau_sw = may_chu::thu_muc_state(&goc).join("webview/da-bo-sw.txt");
    let cho = tra_trang::gan(&trang, &goc, cong, len.clone()).ok();
    let chan_duoc = cho.is_some();
    let mut som = chan_duoc && dau_sw.is_file();
    if chan_duoc && !som {
        let xong = bao.clone();
        let _ = tra_trang::bo_sw(&trang, move |duoc| { let _ = xong.send_event(Tin::SachSw(duoc)); });
    }
    let (mut da_tai, mut trang_xong) = (som && job.is_ok(), false);     // da_tai: trang Kuro đã được tải cho lần bật này
    let mut dang_sua = false;       // đang chạy sua::chay ở luồng khác
    if da_tai {
        let _ = trang.load_url(&dia_chi(&goc));
    }
    let mut chat = ChatNho { cai: CaiDat::doc(goc.join("state/floating_window.json")), nho: false, ro: 255 };
    let mut pet: Option<Pet> = None;
    vong.run(move |su_kien, _, dieu_khien| {
        let tra = |so: u32, gt: serde_json::Value| { let _ = trang.evaluate_script(&cau_noi::tra(so, gt)); };
        let la_toi = || doc_mau(&goc) == "dark";
        let mo = |chat: &mut ChatNho, nho: bool, js: &str| {
            if chat.nho != nho { chat.doi(&cua_so, nho, la_toi()) }
            cua_so.set_minimized(false);
            cua_so.set_focus();
            let _ = trang.focus();
            let _ = trang.evaluate_script(&format!(
                "window.__applyKuroFloatingMode && window.__applyKuroFloatingMode('{}', {nho}); {js}", if nho { "mini" } else { "full" }));
        };
        let pet_hien = pet.as_ref().filter(|p| p.san_sang()).map(|_| chat.cai.pet().hien);     // None: chưa có pet
        match su_kien {
            Event::NewEvents(_) if chat.nho => chat.nhip_mo(tay_cam),
            Event::UserEvent(Tin::SachSw(true)) => {
                let _ = fs::write(&dau_sw, "");
                som = true;
                if luc == Luc::DangMo && !da_tai && job.is_ok() {
                    da_tai = true;
                    let _ = trang.load_url(&dia_chi(&goc));
                }
            }
            Event::UserEvent(Tin::Len(n)) if n == lan => {
                luc = Luc::Chay;
                len.store(true, Ordering::Relaxed);     // trang đang chờ (cau_noi::kich_ban) hỏi lại là thấy
                if let Some(c) = &cho { c.tha() }
                moc.python.get_or_insert(moc.qua());
                moc.som = da_tai;
                moc.ghi(false);
                if !da_tai {
                    da_tai = true;
                    let _ = trang.load_url(&dia_chi(&goc));
                } else if trang_xong {
                    let _ = bao.send_event(Tin::TrangXong);     // trang xong trước máy chủ: giờ mới làm phần sau khi trang xong
                }
            }
            Event::UserEvent(Tin::Chet(n)) if n == lan => {
                let tieu_de = if luc == Luc::Chay { "Máy chủ Kuro đã dừng" } else { "Kuro chưa khởi động được" };
                luc = Luc::Hong;
                len.store(false, Ordering::Relaxed);
                if let Some(c) = &cho { c.tha() }       // Python không lên: thả cho yêu cầu tự báo lỗi, không treo
                (da_tai, trang_xong) = (false, false);
                moc.ghi(true);
                mot.may_chu_chet(true);
                if let Some(p) = &pet { p.gui(Vao::CoTrang(false)) }
                if chat.nho { chat.doi(&cua_so, false, la_toi()) }    // màn hình lỗi không có nút phóng to
                let (chi_tiet, goi_y) = match &job {
                    Ok(_) => may_chu::ly_do(&goc),
                    Err(e) => (e.to_string(), "Không chạy được Python của Kuro: chạy setup.bat rồi mở lại."),
                };
                let _ = trang.load_html(&man_hinh_loi(doc_mau(&goc), tieu_de, goi_y, &chi_tiet));
            }
            Event::UserEvent(Tin::BatLai) if luc == Luc::Hong => {
                if let Ok(cu) = job { may_chu::tat(cu) }
                lan += 1;
                luc = Luc::DangMo;
                mot.may_chu_chet(false);
                job = bat_may_chu(&goc, cong, lan, &bao);
                if job.is_err() {
                    let _ = bao.send_event(Tin::Chet(lan));
                }
                da_tai = som && job.is_ok();
                let _ = if da_tai { trang.load_url(&dia_chi(&goc)) } else { trang.load_html(&man_hinh_cho(doc_mau(&goc), "<i></i><span>Kuro đang mở...</span>")) };
            }
            // Sửa Kuro không cần Python (sua.rs): tắt hẳn máy chủ cũ để pip ghi đè được tệp, sửa xong thì bật lại.
            Event::UserEvent(Tin::Sua) if luc == Luc::Hong && !dang_sua => {
                dang_sua = true;
                if let Ok(cu) = job { may_chu::tat(cu) }
                job = Err(std::io::Error::other("đang sửa Kuro"));
                let (o, xong, buoc) = (goc.clone(), bao.clone(), bao.clone());
                thread::spawn(move || {
                    let kq = sua::chay(&o, &move |dong| { let _ = buoc.send_event(Tin::SuaBuoc(dong.into())); });
                    let _ = xong.send_event(Tin::SuaXong(kq));
                });
                let _ = trang.load_html(&man_hinh_cho(doc_mau(&goc), "<i></i><span>Đang cập nhật và sửa Kuro...</span>"));
            }
            Event::UserEvent(Tin::SuaBuoc(dong)) if dang_sua => {
                let _ = trang.load_html(&man_hinh_cho(doc_mau(&goc), &format!("<i></i><span>{}</span>", dong.replace('&', "&amp;").replace('<', "&lt;"))));
            }
            Event::UserEvent(Tin::SuaXong(kq)) => {
                dang_sua = false;
                let _ = match kq {
                    Ok(_) => bao.send_event(Tin::BatLai).is_ok(),
                    Err(loi) => trang.load_html(&man_hinh_loi(doc_mau(&goc), "Chưa sửa được Kuro", &loi, "")).is_ok(),
                };
            }
            Event::UserEvent(Tin::Trang(so, lenh)) => match lenh {
                Lenh::Mau(m) => {
                    let toi = m.trim().eq_ignore_ascii_case("dark");
                    let _ = fs::write(goc.join("state/ui_theme.txt"), if toi { "dark" } else { "light" });
                    cua_so::mau_tieu_de(tay_cam, toi);
                    tra(so, json!(true));
                }
                Lenh::CheDo { nho, go } => {
                    chat.doi(&cua_so, nho, la_toi());
                    if go || !nho { cua_so.set_focus() }
                    tra(so, json!({"ok": true, "mode": if nho { "mini" } else { "full" }}));
                }
                Lenh::HoiCheDo => tra(so, chat.trang_thai()),
                Lenh::Keo => tra(so, json!(chat.nho && cua_so.drag_window().is_ok())),
                Lenh::DoiCo(canh) => {
                    let huong = match canh.as_str() {
                        "left" => ResizeDirection::West, "right" => ResizeDirection::East,
                        "top" => ResizeDirection::North, "bottom" => ResizeDirection::South,
                        "top-left" => ResizeDirection::NorthWest, "top-right" => ResizeDirection::NorthEast,
                        "bottom-left" => ResizeDirection::SouthWest, _ => ResizeDirection::SouthEast,
                    };
                    tra(so, json!(chat.nho && cua_so.drag_resize_window(huong).is_ok()));
                }
                Lenh::TuMo(bat, do_ro) => {
                    chat.cai.dat_mo(bat, do_ro);
                    tra(so, chat.trang_thai());
                }
                Lenh::ChonThuMuc(bat_dau) => {
                    let bao = bao.clone();
                    thread::spawn(move || {
                        let _ = bao.send_event(Tin::Js(cau_noi::tra(so, cua_so::chon_thu_muc(tay_cam, &bat_dau).into())));
                    });
                }
                Lenh::PetTrangThai(t) => {
                    if let Some(p) = &pet { p.gui(Vao::TrangThai(t)) }
                    tra(so, json!(pet.is_some()));
                }
                Lenh::PetKhung(w, h, ra) => {
                    if let Some(p) = &pet { p.gui(Vao::Khung(w, h, ra)) }
                    tra(so, json!(pet.is_some()));
                }
                Lenh::PetDongTac(t) => {
                    let duoc = pet_viec::la_dong_tac(&t) && pet_hien.is_some();
                    if let (true, Some(p)) = (duoc, &pet) { p.gui(Vao::DongTac(t)) }
                    tra(so, json!(duoc));
                }
                Lenh::PetBongBong { png, w, h, ms } => {      // false: trang biết là chưa báo được
                    let duoc = pet_hien == Some(true);
                    if let (true, Some(p)) = (duoc, &pet) { p.gui(Vao::BongBong { png, w, h, ms }) }
                    tra(so, json!(duoc));
                }
                Lenh::PetHien(bat) => {                       // null: máy không có pet, trang ẩn nút
                    if let (Some(bat), Some(p)) = (bat.filter(|_| pet_hien.is_some()), &pet) {
                        chat.cai.dat_pet(&pet_viec::CaiPet { hien: bat, ..chat.cai.pet() });
                        p.gui(Vao::Hien(bat));
                    }
                    tra(so, json!(pet_hien.map(|cu| bat.unwrap_or(cu))));
                }
                Lenh::TaiLai(cung) => {
                    let ms = SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |t| t.as_millis());
                    let _ = trang.load_url(&(dia_chi(&goc) + &if cung { format!("&_r={ms}") } else { String::new() }));
                }
            },
            Event::UserEvent(Tin::TrangXong) => {
                trang_xong = true;
                moc.trang.get_or_insert(moc.qua());
                moc.ghi(false);
                match &pet {     // tạo sau khi trang xong và máy chủ lên: không làm chậm lúc mở
                    _ if luc != Luc::Chay => {}
                    Some(p) => p.gui(Vao::CoTrang(true)),
                    None => {
                        let bao = bao.clone();
                        pet = Some(Pet::tao(chat.cai.pet(), goc.clone(), may_chu::thu_muc_state(&goc).join("vo-pet.log"), move |r| { let _ = bao.send_event(Tin::Pet(r)); }));
                        if may_chu::thu_muc_state(&goc) == goc.join("state") {     // state khác mặc định là bản chạy thử: không đụng biểu tượng
                            let goc = goc.clone();
                            thread::spawn(move || if let Ok(n @ 1..) = loi_tat::sua(&goc) {
                                mo::ghi(&goc, &format!("đã sửa {n} biểu tượng Kuro OS sang chạy thẳng vo\\kuro-vo.exe mo"));
                            });
                        }
                    }
                }
            }
            Event::UserEvent(Tin::Pet(r)) => match r {
                Ra::Luu(c) => chat.cai.dat_pet(&c),
                Ra::Js(ma) => { let _ = trang.evaluate_script(&ma); }
                Ra::MoKuro { nho, js } if luc == Luc::Chay => mo(&mut chat, nho, &format!("window.__petMoKuro && window.__petMoKuro(); {js}")),
                Ra::MoKuro { .. } => {}
            },
            Event::UserEvent(Tin::Js(ma)) => { let _ = trang.evaluate_script(&ma); }
            Event::UserEvent(Tin::AltK) if luc == Luc::Chay => {
                let nho = !chat.nho;
                mo(&mut chat, nho, "");
            }
            Event::UserEvent(Tin::GoCua) if luc == Luc::Hong => {     // nhường chỗ cho vỏ mới
                chat.nho_vi_tri(&cua_so);
                *dieu_khien = ControlFlow::Exit;
                return;
            }
            Event::UserEvent(Tin::GoCua) => {
                cua_so.set_minimized(false);
                cua_so.set_focus();
            }
            Event::WindowEvent { event: WindowEvent::CloseRequested, .. } => {
                chat.nho_vi_tri(&cua_so);
                cua_so.set_visible(false);
                *dieu_khien = ControlFlow::Exit;
                return;
            }
            _ => {}
        }
        *dieu_khien = if chat.nho { ControlFlow::WaitUntil(Instant::now() + Duration::from_millis(50)) } else { ControlFlow::Wait };
    });
}
