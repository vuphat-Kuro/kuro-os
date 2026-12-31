//! `kuro-vo.exe tinh`: tính các dòng `tên = biểu thức  # đơn vị` đọc từ stdin, cú pháp như Python (specs/018-rust-trong-kuro).
//! Không đọc ghi tệp, không vòng lặp. Mỗi dòng tính ra: `[số dòng, tên hoặc null, kết quả, chỉ là số liệu]`; lỗi: `[số dòng, "loi", lý do]`
//! rồi dừng. Bên gọi: server/calc.py tinh_nhanh.

use serde_json::json;
use std::{collections::HashMap, io::Read, thread};

const SAU: u32 = 100;            // ngoặc lồng nhau tối đa
const GAN: f64 = 1e-12;          // 0.1 + 0.2 so với 0.3 là bằng nhau: sai số máy không được đổi ĐẠT thành KHÔNG ĐẠT
const TU_RIENG: [&str; 9] = ["if", "else", "and", "or", "not", "True", "False", "pi", "in"];

#[derive(Clone, Debug, PartialEq)]
enum Tu { So(f64), Chu(String), Dau(&'static str) }

#[derive(Debug)]
enum Nut {
    So(f64),
    Dung(bool),
    Ten(String),
    Goi(String, Vec<Nut>),
    Bang(Vec<Nut>),
    Am(Box<Nut>),
    Khong(Box<Nut>),
    Hai(&'static str, Box<Nut>, Box<Nut>),
    Neu(Box<Nut>, Box<Nut>, Box<Nut>),
}

#[derive(Clone, Debug, PartialEq)]
enum GiaTri { So(f64), Dung(bool), Bang(Vec<f64>) }
use GiaTri::{Bang, Dung, So};

type Kq<T> = Result<T, String>;

/// Tách một dòng thành từ; phần sau `#` là ghi chú, bỏ qua.
fn tach(dong: &str) -> Kq<Vec<Tu>> {
    const DAU: [&str; 22] = ["**", "//", "==", "!=", "<=", ">=", "+", "-", "*", "/", "%", "^", "(", ")", "[", "]", ",", "<", ">", "=", ";", ":"];
    let mut ra = Vec::new();
    let mut con = dong.trim_start();
    while let Some(c) = con.chars().next() {
        if c == '#' {
            break;
        }
        let dai = if c.is_ascii_digit() || (c == '.' && con[1..].starts_with(|k: char| k.is_ascii_digit())) {
            let b = con.as_bytes();
            let mut i = 0;
            while i < b.len() && (b[i].is_ascii_digit() || b[i] == b'.' || b[i] == b'_') { i += 1; }
            if i < b.len() && (b[i] | 32) == b'e' {
                let j = i + 1 + usize::from(matches!(b.get(i + 1), Some(b'+' | b'-')));
                if b.get(j).is_some_and(u8::is_ascii_digit) {
                    i = j;
                    while i < b.len() && b[i].is_ascii_digit() { i += 1; }
                }
            }
            let so = con[..i].replace('_', "").parse::<f64>().ok().filter(|x| x.is_finite());
            ra.push(Tu::So(so.ok_or(format!("số '{}' viết sai (dấu chấm chỉ dùng cho phần thập phân: 1234.5)", &con[..i]))?));
            if con[i..].starts_with(|k: char| k.is_alphabetic()) {
                return Err(format!("'{}' dính liền chữ phía sau: thiếu dấu * hoặc đơn vị phải để sau #", &con[..i]));
            }
            i
        } else if c.is_alphabetic() || c == '_' {
            let chu = |k: char| k.is_alphanumeric() || k == '_' || ('\u{300}'..='\u{36f}').contains(&k);
            let i = con.find(|k| !chu(k)).unwrap_or(con.len());
            ra.push(Tu::Chu(con[..i].to_string()));
            i
        } else {
            let d = DAU.iter().find(|d| con.starts_with(**d)).ok_or(format!("ký tự '{c}' không dùng được trong phép tính"))?;
            ra.push(Tu::Dau(if *d == "^" { "**" } else { d }));
            d.len()
        };
        con = con[dai..].trim_start();
    }
    Ok(ra)
}

struct Doc<'a> { tu: &'a [Tu], i: usize, sau: u32 }

impl Doc<'_> {
    fn dau(&mut self, ds: &[&'static str]) -> Option<&'static str> {
        match self.tu.get(self.i) {
            Some(Tu::Dau(d)) if ds.contains(d) => { self.i += 1; Some(d) }
            _ => None,
        }
    }

    fn chu(&mut self, c: &str) -> bool {
        let co = matches!(self.tu.get(self.i), Some(Tu::Chu(x)) if x == c);
        self.i += usize::from(co);
        co
    }

    fn can(&mut self, d: &'static str) -> Kq<()> {
        self.dau(&[d]).map(|_| ()).ok_or(format!("thiếu dấu '{d}'"))
    }

    fn bieu_thuc(&mut self) -> Kq<Nut> {
        self.sau += 1;
        if self.sau > SAU {
            return Err("biểu thức lồng quá sâu, tách ra nhiều dòng".into());
        }
        let a = self.hoac()?;
        let kq = if self.chu("if") {
            let dk = self.hoac()?;
            if !self.chu("else") {
                return Err("thiếu else (viết: a if điều_kiện else b)".into());
            }
            Nut::Neu(Box::new(dk), Box::new(a), Box::new(self.bieu_thuc()?))
        } else { a };
        self.sau -= 1;
        Ok(kq)
    }

    fn hoac(&mut self) -> Kq<Nut> {
        let mut a = self.va()?;
        while self.chu("or") { a = Nut::Hai("or", Box::new(a), Box::new(self.va()?)); }
        Ok(a)
    }

    fn va(&mut self) -> Kq<Nut> {
        let mut a = self.khong()?;
        while self.chu("and") { a = Nut::Hai("and", Box::new(a), Box::new(self.khong()?)); }
        Ok(a)
    }

    fn khong(&mut self) -> Kq<Nut> {
        if !self.chu("not") {
            return self.so_sanh();
        }
        if self.chu("not") {
            return Err("bỏ bớt not".into());
        }
        Ok(Nut::Khong(Box::new(self.so_sanh()?)))
    }

    fn so_sanh(&mut self) -> Kq<Nut> {
        const D: [&str; 6] = ["<", "<=", ">", ">=", "==", "!="];
        let a = self.cong()?;
        let Some(d) = self.dau(&D) else { return Ok(a) };
        let kq = Nut::Hai(d, Box::new(a), Box::new(self.cong()?));
        if self.dau(&D).is_some() {
            return Err("so sánh nối tiếp a < b < c: viết a < b and b < c".into());
        }
        Ok(kq)
    }

    fn cong(&mut self) -> Kq<Nut> {
        let mut a = self.nhan()?;
        while let Some(d) = self.dau(&["+", "-"]) { a = Nut::Hai(d, Box::new(a), Box::new(self.nhan()?)); }
        Ok(a)
    }

    fn nhan(&mut self) -> Kq<Nut> {
        let mut a = self.dau_am()?;
        while let Some(d) = self.dau(&["*", "/", "//", "%"]) { a = Nut::Hai(d, Box::new(a), Box::new(self.dau_am()?)); }
        Ok(a)
    }

    fn dau_am(&mut self) -> Kq<Nut> {
        self.sau += 1;
        if self.sau > SAU {
            return Err("biểu thức lồng quá sâu, tách ra nhiều dòng".into());
        }
        let kq = match self.dau(&["-", "+"]) {
            Some("-") => Nut::Am(Box::new(self.dau_am()?)),
            Some(_) => self.dau_am()?,
            None => {
                let a = self.goc()?;
                // Như Python: -2**2 = -4, 2**3**2 = 2**9
                if self.dau(&["**"]).is_some() { Nut::Hai("**", Box::new(a), Box::new(self.dau_am()?)) } else { a }
            }
        };
        self.sau -= 1;
        Ok(kq)
    }

    fn danh_sach(&mut self, dong: &'static str) -> Kq<Vec<Nut>> {
        let mut ds = Vec::new();
        while self.dau(&[dong]).is_none() {
            if !ds.is_empty() {
                self.can(",")?;
                if self.dau(&[dong]).is_some() {
                    break;
                }
            }
            ds.push(self.bieu_thuc()?);
        }
        Ok(ds)
    }

    fn goc(&mut self) -> Kq<Nut> {
        let tu = self.tu.get(self.i).cloned().ok_or("biểu thức chưa viết hết")?;
        self.i += 1;
        Ok(match tu {
            Tu::So(x) => Nut::So(x),
            Tu::Dau("(") => {
                let a = self.bieu_thuc()?;
                self.can(")")?;
                a
            }
            Tu::Dau("[") => Nut::Bang(self.danh_sach("]")?),
            Tu::Dau(d) => return Err(format!("dấu '{d}' đặt sai chỗ")),
            Tu::Chu(c) => match c.as_str() {
                "pi" => Nut::So(std::f64::consts::PI),
                "True" => Nut::Dung(true),
                "False" => Nut::Dung(false),
                _ if TU_RIENG.contains(&c.as_str()) => return Err(format!("chữ '{c}' đặt sai chỗ")),
                _ if self.dau(&["("]).is_some() => Nut::Goi(c, self.danh_sach(")")?),
                _ => Nut::Ten(c),
            },
        })
    }
}

fn huu_han(x: f64, ly_do: &str) -> Kq<f64> {
    if x.is_finite() { Ok(x) } else { Err(ly_do.to_string()) }
}

fn hai_so(d: &str, a: f64, b: f64) -> Kq<f64> {
    if b == 0.0 && matches!(d, "/" | "//" | "%") {
        return Err("chia cho 0".into());
    }
    huu_han(match d {
        "+" => a + b,
        "-" => a - b,
        "*" => a * b,
        "/" => a / b,
        "//" => (a / b).floor(),
        "%" => { let r = a % b; if r != 0.0 && (r < 0.0) != (b < 0.0) { r + b } else { r } }
        _ => a.powf(b),
    }, if d == "**" { "luỹ thừa ra số vô hạn hoặc không xác định (cơ số âm, hoặc 0 mũ âm)" } else { "kết quả quá lớn" })
}

fn hai(d: &'static str, a: GiaTri, b: GiaTri) -> Kq<GiaTri> {
    if matches!(d, "<" | "<=" | ">" | ">=" | "==" | "!=") {
        let (So(a), So(b)) = (a, b) else { return Err("chỉ so sánh được hai số (danh sách thì so min(...) hoặc max(...))".into()) };
        let bang = (a - b).abs() <= GAN * a.abs().max(b.abs());
        return Ok(Dung(match d {
            "<" => a < b && !bang,
            "<=" => a < b || bang,
            ">" => a > b && !bang,
            ">=" => a > b || bang,
            "==" => bang,
            _ => !bang,
        }));
    }
    match (a, b) {
        (So(a), So(b)) => hai_so(d, a, b).map(So),
        (Bang(a), So(b)) => a.iter().map(|x| hai_so(d, *x, b)).collect::<Kq<_>>().map(Bang),
        (So(a), Bang(b)) => b.iter().map(|x| hai_so(d, a, *x)).collect::<Kq<_>>().map(Bang),
        (Bang(a), Bang(b)) if a.len() == b.len() => a.iter().zip(&b).map(|(x, y)| hai_so(d, *x, *y)).collect::<Kq<_>>().map(Bang),
        (Bang(a), Bang(b)) => Err(format!("hai danh sách dài khác nhau: {} và {} số", a.len(), b.len())),
        _ => Err("đúng/sai không cộng trừ nhân chia được".into()),
    }
}

/// Làm tròn như Python: đúng nửa thì về số chẵn, xét trên giá trị thật của số.
fn lam_tron(x: f64, n: f64) -> Kq<f64> {
    if n.fract() != 0.0 || !(-15.0..=15.0).contains(&n) {
        return Err("round(x, n): n là số nguyên từ -15 đến 15".into());
    }
    if n >= 0.0 {
        return format!("{x:.*}", n as usize).parse().map_err(|_| "không làm tròn được".into());
    }
    let p = 10f64.powi(-n as i32);
    Ok((x / p).round_ties_even() * p)
}

fn goi(ten: &str, vao: Vec<GiaTri>) -> Kq<GiaTri> {
    let sai = |can: &str| Err(format!("{ten}: cần {can}"));
    match ten {
        "min" | "max" | "sum" | "len" => {
            let mut ds = Vec::new();
            for v in vao {
                match v {
                    So(x) => ds.push(x),
                    Bang(b) => ds.extend(b),
                    Dung(_) => return sai("số hoặc danh sách số"),
                }
            }
            return match ten {
                "len" => Ok(So(ds.len() as f64)),
                "sum" => huu_han(ds.iter().sum(), "kết quả quá lớn").map(|x| So(x + 0.0)),
                _ if ds.is_empty() => sai("ít nhất một số"),
                "min" => Ok(So(ds.into_iter().fold(f64::INFINITY, f64::min))),
                _ => Ok(So(ds.into_iter().fold(f64::NEG_INFINITY, f64::max))),
            };
        }
        _ => {}
    }
    let hai_cho = match ten {
        "round" | "log" => vao.len() == 2,
        "atan2" | "hypot" => {
            if vao.len() != 2 {
                return sai("2 số");
            }
            true
        }
        "sqrt" | "abs" | "floor" | "ceil" | "exp" | "log10" | "sin" | "cos" | "tan" | "asin" | "acos" | "atan" | "radians" | "degrees" => false,
        _ => return Err(format!("không có hàm '{ten}'. Có: sqrt abs round floor ceil exp log log10 sin cos tan asin acos atan atan2 hypot radians degrees min max sum len; việc khác dùng tinh_python")),
    };
    if !hai_cho && vao.len() != 1 {
        return sai("1 số");
    }
    let mut vao = vao.into_iter();
    let (x, y) = (vao.next(), vao.next());
    let y = match y {
        Some(So(y)) => y,
        None => 0.0,
        _ => return sai("số ở vị trí thứ hai"),
    };
    let mot = |x: f64| -> Kq<f64> {
        let kq = match ten {
            "sqrt" if x < 0.0 => return Err(format!("căn của số âm ({})", viet(x))),
            "log" | "log10" if x <= 0.0 => return Err(format!("log của số không dương ({})", viet(x))),
            "sqrt" => x.sqrt(),
            "abs" => x.abs(),
            "round" => lam_tron(x, y)?,
            "floor" => x.floor(),
            "ceil" => x.ceil(),
            "exp" => x.exp(),
            "log" if hai_cho => x.ln() / y.ln(),
            "log" => x.ln(),
            "log10" => x.log10(),
            "sin" => x.sin(),
            "cos" => x.cos(),
            "tan" => x.tan(),
            "asin" => x.asin(),
            "acos" => x.acos(),
            "atan" => x.atan(),
            "atan2" => x.atan2(y),
            "hypot" => x.hypot(y),
            "radians" => x.to_radians(),
            _ => x.to_degrees(),
        };
        huu_han(kq, &format!("{ten}({}) không xác định", viet(x)))
    };
    match x {
        Some(So(x)) => mot(x).map(So),
        Some(Bang(b)) => b.into_iter().map(mot).collect::<Kq<_>>().map(Bang),
        _ => sai("số hoặc danh sách số"),
    }
}

fn tinh(n: &Nut, bien: &HashMap<String, GiaTri>) -> Kq<GiaTri> {
    let dung = |n: &Nut| match tinh(n, bien)? {
        Dung(b) => Ok(b),
        _ => Err("điều kiện phải là phép so sánh (vd a > b)".to_string()),
    };
    Ok(match n {
        Nut::So(x) => So(*x),
        Nut::Dung(b) => Dung(*b),
        Nut::Ten(t) => bien.get(t).cloned().ok_or(format!("chưa có '{t}' ở các dòng trên"))?,
        Nut::Goi(t, vao) => goi(t, vao.iter().map(|v| tinh(v, bien)).collect::<Kq<_>>()?)?,
        Nut::Bang(ds) => Bang(ds.iter().map(|v| match tinh(v, bien)? {
            So(x) => Ok(x),
            _ => Err("danh sách chỉ chứa số".to_string()),
        }).collect::<Kq<_>>()?),
        Nut::Am(a) => hai("*", So(-1.0), tinh(a, bien)?)?,
        Nut::Khong(a) => Dung(!dung(a)?),
        Nut::Hai("and", a, b) => Dung(dung(a)? && dung(b)?),
        Nut::Hai("or", a, b) => Dung(dung(a)? || dung(b)?),
        Nut::Hai(d, a, b) => hai(d, tinh(a, bien)?, tinh(b, bien)?)?,
        Nut::Neu(dk, a, b) => tinh(if dung(dk)? { a } else { b }, bien)?,
    })
}

/// 12 chữ số có nghĩa: 0.1 + 0.2 ra 0.3. Từ 1e12 tới 1e15 viết đủ hàng đơn vị (tiền đồng).
fn viet(x: f64) -> String {
    let a = x.abs();
    if a == 0.0 {
        return "0".into();
    }
    let bot = |s: &str| if s.contains('.') { s.trim_end_matches('0').trim_end_matches('.').to_string() } else { s.to_string() };
    if !(1e-4..1e15).contains(&a) {
        let s = format!("{x:.11e}");
        let (so, mu) = s.split_once('e').unwrap_or((&s, "0"));
        return format!("{}e{mu}", bot(so));
    }
    bot(&format!("{x:.*}", (11 - a.log10().floor() as i32).max(0) as usize))
}

fn viet_gia_tri(v: &GiaTri) -> String {
    match v {
        So(x) => viet(*x),
        Dung(b) => if *b { "ĐÚNG" } else { "SAI" }.into(),
        Bang(b) => format!("[{}]", b.iter().map(|x| viet(*x)).collect::<Vec<_>>().join(", ")),
    }
}

fn la_so_lieu(n: &Nut) -> bool {
    match n {
        Nut::So(_) | Nut::Dung(_) => true,
        Nut::Am(a) => la_so_lieu(a),
        Nut::Bang(ds) => ds.iter().all(la_so_lieu),
        _ => false,
    }
}

fn mot_cau(tu: &[Tu], bien: &mut HashMap<String, GiaTri>) -> Kq<(Option<String>, String, bool)> {
    let (ten, tu) = match tu {
        [Tu::Chu(t), Tu::Dau("="), con @ ..] => {
            if TU_RIENG.contains(&t.as_str()) {
                return Err(format!("'{t}' là tên riêng, đặt tên khác"));
            }
            (Some(t.clone()), con)
        }
        _ => (None, tu),
    };
    let mut doc = Doc { tu, i: 0, sau: 0 };
    let nut = doc.bieu_thuc()?;
    match &tu[doc.i..] {
        [] => {}
        [Tu::Dau(","), ..] => return Err("thừa dấu phẩy: phần thập phân viết bằng dấu chấm (1.5), danh sách để trong [ ]".into()),
        [Tu::Dau("="), ..] => return Err("bên trái dấu = phải là một tên (chữ, số, gạch dưới); so sánh bằng thì viết ==".into()),
        [Tu::Dau(d), ..] => return Err(format!("dấu '{d}' đặt sai chỗ")),
        [Tu::Chu(c), ..] => return Err(format!("chữ '{c}' đặt sai chỗ (thiếu dấu phép tính, hoặc đơn vị phải để sau #)")),
        [Tu::So(x), ..] => return Err(format!("số {} đặt sai chỗ (thiếu dấu phép tính)", viet(*x))),
    }
    let v = tinh(&nut, bien)?;
    let ra = (ten.clone(), viet_gia_tri(&v), la_so_lieu(&nut));
    if let Some(t) = ten {
        bien.insert(t, v);
    }
    Ok(ra)
}

/// Mỗi phần tử là một dòng kết quả. Ngoặc còn mở thì nối tiếp dòng sau; số dòng là dòng cuối của câu.
fn ca_bai(bai: &str) -> Vec<serde_json::Value> {
    let (mut ra, mut bien, mut tu, mut mo, mut dau) = (Vec::new(), HashMap::new(), Vec::new(), 0i32, 0);
    for (i, dong) in bai.trim_start_matches('\u{feff}').lines().enumerate() {
        let moi = match tach(dong) {
            Ok(m) => m,
            Err(e) => { ra.push(json!([i + 1, "loi", e])); return ra; }
        };
        if tu.is_empty() {
            dau = i + 1;
        }
        mo += moi.iter().map(|t| match t { Tu::Dau("(" | "[") => 1, Tu::Dau(")" | "]") => -1, _ => 0 }).sum::<i32>();
        tu.extend(moi);
        if mo > 0 || tu.is_empty() {
            continue;
        }
        match mot_cau(&tu, &mut bien) {
            Ok((ten, kq, so_lieu)) => ra.push(json!([i + 1, ten, kq, so_lieu])),
            Err(e) => { ra.push(json!([i + 1, "loi", e])); return ra; }
        }
        tu.clear();
        mo = 0;
    }
    if !tu.is_empty() {
        ra.push(json!([dau, "loi", "ngoặc mở ở dòng này chưa đóng"]));
    }
    ra
}

pub fn chay() -> std::io::Result<()> {
    let mut bai = String::new();
    std::io::stdin().read_to_string(&mut bai)?;
    // Tổng vài nghìn số hạng trên một dòng tạo cây sâu, ngăn xếp 1 MB mặc định không đủ
    let ra = thread::Builder::new().stack_size(256 << 20).spawn(move || ca_bai(&bai))?.join().map_err(|_| std::io::Error::other("hỏng khi tính"))?;
    for d in ra {
        println!("{d}");
    }
    Ok(())
}

#[cfg(test)]
mod kiem {
    use super::*;

    fn kq(bai: &str) -> String {
        ca_bai(bai).last().map(|d| d[2].as_str().unwrap().to_string()).unwrap_or_default()
    }

    #[test]
    fn tinh_dung() {
        for (bai, dung) in [
            ("5/2", "2.5"), ("0.1+0.2", "0.3"), ("-2**2", "-4"), ("2**3**2", "512"), ("2**-1", "0.5"), ("2^3", "8"), ("-7//2", "-4"), ("-7%3", "2"), ("7%-3", "-2"),
            ("q = 12 # kN/m\nL = 8\nM = q*L**2/8 # kNm", "96"), ("b = 0.3\nChiều_cao = 0.6\nb*Chiều_cao**3/12", "0.0054"),
            ("kl = [12.5, 8,\n  3]  # m3\ngia = [100, 200, 300]\nsum(kl*gia)", "3750"), ("[1,2]*3+1", "[4, 7]"), ("max([1,5],3)", "5"),
            ("0.1+0.2 <= 0.3", "ĐÚNG"), ("1 < 2 and not 3 < 2", "ĐÚNG"), ("x = 0\n1 if x == 0 else 1/x", "1"), ("sqrt(16)+abs(-2)", "6"),
            ("round(2.675, 2)", "2.67"), ("round(2.5)", "2"), ("round(123456, -3)", "123000"), ("sin(radians(30))", "0.5"), ("log(8, 2)", "3"),
            ("1_250_000*1.08", "1350000"), ("1234567890123.4*1", "1234567890123"), ("1e-9*3", "3e-9"), ("1e20", "1e20"), ("-0.0", "0"), ("sum([])", "0"), ("", ""),
        ] {
            assert_eq!(kq(bai), dung, "{bai}");
        }
        assert_eq!(ca_bai("a = -3 # m\n\n# đề mục\na*2").iter().map(ToString::to_string).collect::<Vec<_>>(), [r#"[1,"a","-3",true]"#, r#"[4,null,"-6",false]"#]);
    }

    #[test]
    fn bao_loi_dung_dong_va_dung_lai() {
        for (bai, dong, chu) in [
            ("a = 1\nb = a/0\nc = 2", 2, "chia cho 0"), ("a = 1,5", 1, "dấu phẩy"), ("x = 1.000.000", 1, "viết sai"), ("a = b", 1, "chưa có 'b'"), ("5 kN", 1, "đơn vị"),
            ("5kN", 1, "đơn vị"), ("a = (1+2\nb = 3", 1, "chưa đóng"), ("sqrt(-1)", 1, "số âm"), ("(-8)**0.5", 1, "luỹ thừa"), ("[1,2]+[1,2,3]", 1, "dài khác nhau"), ("open(1)", 1, "không có hàm"),
            ("1 < 2 < 3", 1, "nối tiếp"), ("a b = 3", 1, "đặt sai chỗ"), ("pi = 3", 1, "tên riêng"), ("1+", 1, "chưa viết hết"), ("(1 < 2)*3", 1, "đúng/sai"), ("1e308*10", 1, "quá lớn"), ("a; b", 1, ""), ("1)", 1, "sai chỗ"),
        ] {
            let ds = ca_bai(bai);
            let l = ds.last().unwrap();
            assert!(l[0] == dong && l[1] == "loi" && l[2].as_str().unwrap().contains(chu), "{bai}: {l}");
        }
        assert!(ca_bai(&"(".repeat(5000)).last().unwrap()[1] == "loi");
        assert!(kq(&(("(".repeat(5000)) + &")".repeat(5000))).contains("lồng quá sâu"));
    }

    #[test]
    fn tong_rat_dai() {
        let bai = vec!["1"; 20_000].join("+");
        assert_eq!(thread::Builder::new().stack_size(256 << 20).spawn(move || kq(&bai)).unwrap().join().unwrap(), "20000");
    }
}
