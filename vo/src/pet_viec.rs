//! Kuro pet: phần tính toán, không gọi Windows. Cùng cách làm với PetController trong app_desktop.py.
use crate::chat_nho::O;
use serde_json::{json, Value};
use std::{collections::HashSet, time::{Duration, Instant}};

const GOC: f64 = 150.0;                                  // = GOC trong dashboard/pet.js
const CO: [f64; 5] = [0.6, 0.8, 1.0, 1.2, 1.4];
pub const TRANG_THAI: [&str; 7] = ["ranh", "nghi", "lam", "viet", "tin_moi", "lo", "noi"];
const DONG_TAC: [&str; 6] = ["nhac", "cap_nhat", "an", "ket_noi", "yeu", "vay"];     // trang được gọi
const LUC_RANH: [&str; 4] = ["vay", "nhay", "ngo", "yeu"];
const NGU_SAU: Duration = Duration::from_secs(300);
const NGHI_GIUA: Duration = Duration::from_secs(25);

/// Mục `pet` trong state/floating_window.json, dùng chung với vỏ Python.
#[derive(Clone, Debug, PartialEq)]
pub struct CaiPet { pub cho: Option<(i32, i32)>, pub co: usize, pub hien: bool }

impl CaiPet {
    /// Giá trị lạ thì về mặc định.
    pub fn doc(v: &Value) -> CaiPet {
        let so = |t: &str| v[t].as_i64().and_then(|n| i32::try_from(n).ok());
        CaiPet {
            cho: so("x").zip(so("y")),
            co: v["co"].as_u64().map(|c| c as usize).filter(|c| (1..=CO.len()).contains(c)).unwrap_or(3),
            hien: v["hien"].as_bool().unwrap_or(true),
        }
    }

    pub fn ghi(&self) -> Value {
        json!({"x": self.cho.map(|c| c.0), "y": self.cho.map(|c| c.1), "co": self.co, "hien": self.hien})
    }

    pub fn doi_co(&self, buoc: isize) -> usize { self.co.saturating_add_signed(buoc).clamp(1, CO.len()) }
}

/// Cạnh pet (điểm ảnh thật) theo cỡ và tỉ lệ màn hình.
pub fn canh_px(co: usize, dpi: u32) -> i32 {
    (GOC * CO[co.clamp(1, CO.len()) - 1] * dpi as f64 / 96.0).round() as i32
}

/// Kéo ô vào trong `vung` (cả màn hình ảo, gồm mọi màn hình).
pub fn kep(o: O, vung: O) -> (i32, i32) {
    (o.x.min(vung.x + vung.w - o.w).max(vung.x), o.y.min(vung.y + vung.h - o.h).max(vung.y))
}

/// Pet đang diễn gì: bị kéo > động tác một lần > chờ chụp màn hình > ngủ (rảnh lâu) > trạng thái Kuro báo.
pub struct Dien { pub keo: bool, pub cho_chup: bool, pub i: usize, trang_thai: &'static str, phu: Option<&'static str>, phu_luc: Instant, ranh_tu: Instant }

impl Dien {
    pub fn moi(nay: Instant) -> Dien {
        Dien { keo: false, cho_chup: false, i: 0, trang_thai: "ranh", phu: None, phu_luc: nay, ranh_tu: nay }
    }

    pub fn dang_hien(&self, nay: Instant, co: impl Fn(&str) -> bool) -> &'static str {
        if self.keo { return "keo" }
        if let Some(p) = self.phu { return p }
        if self.cho_chup { return "nghe" }
        if self.trang_thai == "ranh" && nay - self.ranh_tu > NGU_SAU && co("ngu") { "ngu" } else { self.trang_thai }
    }

    /// Sang khung kế tiếp. `so_khung`: số khung của một động tác, 0 là không có. `may`: số ngẫu nhiên.
    pub fn buoc(&mut self, nay: Instant, may: usize, so_khung: impl Fn(&str) -> usize) {
        let ten = self.dang_hien(nay, |t| so_khung(t) > 0);
        let n = match so_khung(ten) { 0 => so_khung("ranh"), n => n }.max(1);
        self.i += 1;
        if self.phu.is_some() && !self.keo && self.i >= n {
            (self.phu, self.i) = (None, 0);
        } else if ten == "ranh" && self.i % n == 0 && nay - self.phu_luc > NGHI_GIUA && may % 100 < 35 {
            let co: Vec<_> = LUC_RANH.into_iter().filter(|t| so_khung(t) > 0).collect();
            if !co.is_empty() { (self.phu, self.phu_luc, self.i) = (Some(co[may / 100 % co.len()]), nay, 0) }
        }
    }

    /// Trạng thái lạ hoặc không đổi thì false.
    pub fn doi_trang_thai(&mut self, ten: &str, nay: Instant) -> bool {
        match TRANG_THAI.into_iter().find(|t| *t == ten) {
            Some(t) if t != self.trang_thai => { (self.trang_thai, self.ranh_tu, self.i) = (t, nay, 0); true }
            _ => false,
        }
    }

    pub fn dong_tac(&mut self, ten: &str, nay: Instant) -> bool {
        let Some(t) = DONG_TAC.into_iter().find(|t| *t == ten) else { return false };
        (self.phu, self.phu_luc, self.ranh_tu, self.i) = (Some(t), nay, nay, 0);
        true
    }

    pub fn thuc(&mut self, nay: Instant) { self.ranh_tu = nay }
}

pub fn la_dong_tac(ten: &str) -> bool { DONG_TAC.contains(&ten) }

/// Khung hình trang gửi: tên động tác -> [(PNG, số mili giây)].
pub type BoKhung = Vec<(String, Vec<(Vec<u8>, u32)>)>;

/// None khi thiếu, hỏng hoặc quá lớn: giữ bộ khung đang có.
pub fn doc_khung(w: i32, h: i32, ra: &Value) -> Option<BoKhung> {
    let ra = ra.as_object()?;
    let so: usize = ra.values().filter_map(Value::as_array).map(Vec::len).sum();
    if !(1..=1024).contains(&w) || !(1..=1024).contains(&h) || so * (w * h * 4) as usize > 256 << 20 { return None }
    let mut bo = Vec::new();
    for (ten, ds) in ra {
        let khung = ds.as_array()?.iter()
            .map(|k| Some((giai_b64(k["png"].as_str()?)?, k["ms"].as_f64().unwrap_or(300.0).clamp(60.0, 10_000.0) as u32)))
            .collect::<Option<Vec<_>>>()?;
        if !khung.is_empty() { bo.push((ten.clone(), khung)) }
    }
    bo.iter().any(|(t, _)| t == "ranh").then_some(bo)
}

pub fn giai_b64(chu: &str) -> Option<Vec<u8>> {
    let (mut ra, mut o, mut n) = (Vec::with_capacity(chu.len() / 4 * 3), 0u32, 0);
    for c in chu.trim_end_matches('=').bytes() {
        let v = match c { b'A'..=b'Z' => c - 65, b'a'..=b'z' => c - 71, b'0'..=b'9' => c + 4, b'+' => 62, b'/' => 63, _ => return None };
        o = o << 6 | v as u32;
        n += 6;
        if n >= 8 { n -= 8; ra.push((o >> n) as u8) }
    }
    Some(ra)
}

pub fn ma_b64(b: &[u8]) -> String {
    const CHU: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut ra = String::with_capacity(b.len().div_ceil(3) * 4);
    for c in b.chunks(3) {
        let n = c.iter().fold(0u32, |n, v| n << 8 | *v as u32) << (8 * (3 - c.len()));
        for i in 0..4 { ra.push(if i > c.len() { '=' } else { CHU[(n >> (18 - 6 * i)) as usize & 63] as char }) }
    }
    ra
}

/// (tên, câu hỏi mẫu) trong state/pet-lenh-nhanh.txt, tối đa 20 dòng.
pub fn doc_lenh_nhanh(chu: &str) -> Vec<(String, String)> {
    chu.trim_start_matches('\u{feff}').lines().filter(|d| !d.trim_start().starts_with('#'))
        .filter_map(|d| d.split_once('|')).map(|(t, m)| (t.trim().to_string(), m.trim().to_string()))
        .filter(|(t, m)| !t.is_empty() && !m.is_empty()).take(20).collect()
}

pub fn cat(chu: &str) -> String { chu.chars().take(6000).collect() }

/// `{copy}` điền sau cùng: chữ người dùng copy có `{nam}` thì để nguyên.
pub fn dien_mau(mau: &str, copy: &str, (thang, nam): (u16, u16)) -> String {
    mau.replace("{thang}", &format!("{thang:02}")).replace("{nam}", &nam.to_string()).replace("{copy}", &cat(copy))
}

/// Kuro chỉ điều khiển được phần mềm đang mở. `dang_mo`: tên tệp chạy, chữ thường.
pub fn cau_ket_noi(dang_mo: &HashSet<String>) -> String {
    let (mo, chua): (Vec<_>, Vec<_>) = [("AutoCAD / Civil 3D", "acad.exe"), ("Revit", "revit.exe"), ("Tekla", "teklastructures.exe"),
        ("Navisworks", "roamer.exe")].into_iter().partition(|(_, exe)| dang_mo.contains(*exe));
    let ten = |ds: Vec<(&str, &str)>| ds.into_iter().map(|d| d.0).collect::<Vec<_>>().join(", ");
    if mo.is_empty() { return "🔌 Chưa mở AutoCAD/Revit/Tekla/Navisworks.".into() }
    let duoi = if chua.is_empty() { String::new() } else { format!(" Chưa mở: {}.", ten(chua)) };
    format!("🔌 Đang mở: {}. Kuro điều khiển được.{duoi}", ten(mo))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn lenh_nhanh() {
        let chu = "\u{feff}# ghi chú | x\r\nA | hỏi {thang}/{nam}: {copy} | nữa\r\nhỏng không có gạch\r\n | trống tên\r\nB|\r\n";
        assert_eq!(doc_lenh_nhanh(chu), vec![("A".into(), "hỏi {thang}/{nam}: {copy} | nữa".into())]);
        assert_eq!(doc_lenh_nhanh(&"a|b\n".repeat(30)).len(), 20);
        assert_eq!(dien_mau("hỏi {thang}/{nam}: {copy}", "x {nam}", (3, 2026)), "hỏi 03/2026: x {nam}");
        assert_eq!(dien_mau("{copy}", &"ế".repeat(7000), (1, 2026)).chars().count(), 6000);
        let mau = doc_lenh_nhanh(include_str!("../lenh-nhanh-mau.txt"));
        assert_eq!((mau.len(), mau[0].0.as_str()), (6, "Bóc khối lượng bản vẽ PDF"));
    }

    #[test]
    fn b64_di_ve() {
        for (b, c) in [(&b""[..], ""), (b"K", "Sw=="), (b"Ku", "S3U="), (b"Kur", "S3Vy"), (b"\xff\xfe\xfd\xfc", "//79/A==")] {
            assert_eq!((ma_b64(b), giai_b64(c)), (c.into(), Some(b.to_vec())));
        }
    }

    #[test]
    fn bao_ket_noi() {
        let co = |t: &[&str]| cau_ket_noi(&t.iter().map(|s| s.to_string()).collect());
        assert_eq!(co(&["explorer.exe"]), "🔌 Chưa mở AutoCAD/Revit/Tekla/Navisworks.");
        assert_eq!(co(&["acad.exe", "roamer.exe"]), "🔌 Đang mở: AutoCAD / Civil 3D, Navisworks. Kuro điều khiển được. Chưa mở: Revit, Tekla.");
        assert_eq!(co(&["acad.exe", "roamer.exe", "revit.exe", "teklastructures.exe"]), "🔌 Đang mở: AutoCAD / Civil 3D, Revit, Tekla, Navisworks. Kuro điều khiển được.");
    }

    #[test]
    fn cai_dat_la_thi_ve_mac_dinh() {
        let mac_dinh = CaiPet { cho: None, co: 3, hien: true };
        for xau in [json!(null), json!([]), json!({"x": 5}), json!({"x": "a", "y": 1, "co": 9, "hien": "co"}), json!({"co": 0}), json!({"co": true})] {
            assert_eq!(CaiPet::doc(&xau), mac_dinh, "{xau}");
        }
        let c = CaiPet { cho: Some((-1200, 40)), co: 1, hien: false };     // màn hình phụ bên trái: toạ độ âm
        assert_eq!(CaiPet::doc(&c.ghi()), c);
        assert_eq!((c.doi_co(-1), c.doi_co(1), CaiPet { co: 5, ..c }.doi_co(1)), (1, 2, 5));
        assert_eq!((canh_px(1, 96), canh_px(3, 96), canh_px(5, 144)), (90, 150, 315));
    }

    #[test]
    fn kep_vao_man_hinh_ao() {
        let ao = O { x: -1920, y: 0, w: 4480, h: 1440 };
        let o = |x, y| O { x, y, w: 150, h: 150 };
        assert_eq!(kep(o(100, 100), ao), (100, 100));
        assert_eq!(kep(o(-5000, -50), ao), (-1920, 0));
        assert_eq!(kep(o(9000, 9000), ao), (2410, 1290));
    }

    #[test]
    fn bieu_cam_uu_tien() {
        let t0 = Instant::now();
        let co = |_: &str| true;
        let mut d = Dien::moi(t0);
        assert_eq!(d.dang_hien(t0, co), "ranh");
        let lau = t0 + Duration::from_secs(400);
        assert_eq!((d.dang_hien(lau, co), d.dang_hien(lau, |_| false)), ("ngu", "ranh"));
        assert!(d.doi_trang_thai("lam", t0) && !d.doi_trang_thai("lam", t0) && !d.doi_trang_thai("bậy", t0));
        assert_eq!(d.dang_hien(lau, co), "lam");              // đang làm thì không ngủ
        d.cho_chup = true;
        assert_eq!(d.dang_hien(lau, co), "nghe");
        assert!(d.dong_tac("an", t0) && !d.dong_tac("nhay", t0));
        assert_eq!(d.dang_hien(lau, co), "an");
        d.keo = true;
        assert_eq!(d.dang_hien(lau, co), "keo");
    }

    #[test]
    fn dong_tac_mot_lan_roi_thoi() {
        let t0 = Instant::now();
        let so = |t: &str| if t == "ngo" { 0 } else { 3 };
        let mut d = Dien::moi(t0);
        d.dong_tac("vay", t0);
        for _ in 0..3 { d.buoc(t0, 0, so) }
        assert_eq!((d.dang_hien(t0, |_| true), d.i), ("ranh", 0));
        for _ in 0..3 { d.buoc(t0, 0, so) }
        assert_eq!(d.dang_hien(t0, |_| true), "ranh");        // vừa diễn xong, chưa đủ 25 giây
        let sau = t0 + Duration::from_secs(30);
        for _ in 0..3 { d.buoc(sau, 50, so) }
        assert_eq!(d.dang_hien(sau, |_| true), "ranh");       // không trúng 35%
        for _ in 0..3 { d.buoc(sau, 200, so) }
        assert_eq!(d.dang_hien(sau, |_| true), "yeu");        // bỏ qua "ngo" vì không có khung
        Dien::moi(t0).buoc(sau, 0, |_| 0);                    // không có khung nào cũng không được hỏng
    }

    #[test]
    fn khung_hinh_hong_thi_tu_choi() {
        let tot = json!({"ranh": [{"ms": 360, "png": "S3Vybw=="}, {"ms": 5, "png": "S3Vy"}], "ngu": []});
        assert_eq!(doc_khung(90, 90, &tot), Some(vec![("ranh".into(), vec![(b"Kuro".to_vec(), 360), (b"Kur".to_vec(), 60)])]));
        for (w, xau) in [(90, json!(null)), (90, json!({})), (90, json!({"ngu": [{"png": "AAAA"}]})), (90, json!({"ranh": [{"png": "?"}]})),
                         (90, json!({"ranh": [{}]})), (90, json!({"ranh": 1})), (0, tot.clone()), (-5, tot.clone()), (99999, tot.clone())] {
            assert_eq!(doc_khung(w, 90, &xau), None, "{w} {xau}");
        }
        assert_eq!(doc_khung(1024, 1024, &json!({"ranh": vec![json!({"png": ""}); 65]})), None);     // quá 256 MB
    }
}
