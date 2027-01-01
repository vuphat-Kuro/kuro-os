//! `kuro-vo.exe ve-pdf <pdfium.dll> <pdf> <thư mục> <số trang> <tỉ lệ>`: xuất trang_001.png... nhiều trang cùng lúc (specs/020-doc-pdf-nhanh),
//! kèm trang_001.chu... là chữ của trang (specs/022): các đoạn `[tên font, chữ]`, server/doc_pdf.py đọc lại và đổi font TCVN3.
//! Dùng chính pdfium.dll đi kèm pypdfium2 nên ảnh giống bản Python từng điểm. pdfium không chạy đa luồng được, vì vậy chia trang
//! cho nhiều tiến trình. Trang nào hỏng thì bỏ qua: server/doc_pdf.py tự vẽ nốt trang còn thiếu bằng Python.

use std::{error::Error, ffi::{c_char, c_int, c_void, CString}, fmt::Write as _, fs, io::{BufWriter, Write}, os::windows::process::CommandExt, path::Path, process::Command};
use windows::{core::{HSTRING, PCSTR}, Win32::{Foundation::HMODULE, System::LibraryLoader::{GetProcAddress, LoadLibraryW}}};

type Tro = *mut c_void;
type Kq<T> = Result<T, Box<dyn Error>>;
const DIEM_TOI_DA: i64 = 40_000_000;   // A0 ở 144 dpi là 32 triệu điểm. Trang dài hơn (trắc dọc) để Python vẽ lần lượt, khỏi tốn RAM gấp 8

pub fn chay(ds: &[String]) -> Kq<()> {
    let [dll, pdf, noi, so_trang, ti_le, thu @ ..] = ds else { return Err("thiếu tham số".into()) };
    let (so_trang, ti_le): (usize, f32) = (so_trang.parse()?, ti_le.parse()?);
    if let [k, n] = thu {
        return ve(dll, pdf, Path::new(noi), (k.parse()?..so_trang).step_by(n.parse()?), ti_le);
    }
    let n = std::thread::available_parallelism().map_or(2, |x| x.get() / 2).clamp(1, 8).min(so_trang);
    let toi = std::env::current_exe()?;
    let con: Vec<_> = (0..n).map(|k| Command::new(&toi).arg("ve-pdf").args(&ds[..5]).args([k.to_string(), n.to_string()])
        .creation_flags(0x0800_0000).spawn()).collect();   // CREATE_NO_WINDOW
    for c in con.into_iter().flatten() {
        let _ = { c }.wait();
    }
    Ok(())
}

fn ve(dll: &str, pdf: &str, noi: &Path, trang: impl Iterator<Item = usize>, ti_le: f32) -> Kq<()> {
    // An toàn: kiểu hàm chép theo fpdfview.h của pdfium; con trỏ chỉ dùng trong hàm này, trước khi giải phóng.
    unsafe {
        let thu_vien: HMODULE = LoadLibraryW(&HSTRING::from(dll))?;
        macro_rules! ham {
            ($ten:literal, fn($($t:ty),*) $(-> $r:ty)?) => {
                std::mem::transmute::<_, unsafe extern "system" fn($($t),*) $(-> $r)?>(
                    GetProcAddress(thu_vien, PCSTR(concat!($ten, "\0").as_ptr())).ok_or(concat!("pdfium thiếu ", $ten))?)
            };
        }
        let mo_trang = ham!("FPDF_LoadPage", fn(Tro, c_int) -> Tro);
        let dong_trang = ham!("FPDF_ClosePage", fn(Tro));
        let rong = ham!("FPDF_GetPageWidthF", fn(Tro) -> f32);
        let cao = ham!("FPDF_GetPageHeightF", fn(Tro) -> f32);
        let tao_anh = ham!("FPDFBitmap_CreateEx", fn(c_int, c_int, c_int, Tro, c_int) -> Tro);
        let to_nen = ham!("FPDFBitmap_FillRect", fn(Tro, c_int, c_int, c_int, c_int, u32) -> c_int);
        let ve_trang = ham!("FPDF_RenderPageBitmap", fn(Tro, Tro, c_int, c_int, c_int, c_int, c_int, c_int));
        let diem = ham!("FPDFBitmap_GetBuffer", fn(Tro) -> *const u8);
        let buoc = ham!("FPDFBitmap_GetStride", fn(Tro) -> c_int);
        let bo_anh = ham!("FPDFBitmap_Destroy", fn(Tro));
        let mo_chu = ham!("FPDFText_LoadPage", fn(Tro) -> Tro);
        let dong_chu = ham!("FPDFText_ClosePage", fn(Tro));
        let dem_chu = ham!("FPDFText_CountChars", fn(Tro) -> c_int);
        let ky_tu = ham!("FPDFText_GetUnicode", fn(Tro, c_int) -> u32);
        let font = ham!("FPDFText_GetFontInfo", fn(Tro, c_int, *mut u8, u32, *mut c_int) -> u32);

        ham!("FPDF_InitLibrary", fn())();
        // canonicalize đổi sang dạng \\?\ : hồ sơ dự án hay có đường dẫn quá 260 ký tự, pdfium mở thẳng thì hỏng
        let day_du = fs::canonicalize(pdf).ok().and_then(|p| p.to_str().map(String::from)).unwrap_or_else(|| pdf.into());
        let ten = CString::new(day_du)?;
        let tai_lieu = ham!("FPDF_LoadDocument", fn(*const c_char, *const c_char) -> Tro)(ten.as_ptr(), std::ptr::null());
        if tai_lieu.is_null() {
            return Err("pdfium không mở được tệp".into());
        }
        for i in trang {
            let tep = noi.join(format!("trang_{:03}.png", i + 1));
            let tep_chu = tep.with_extension("chu");
            if tep.is_file() && tep_chu.is_file() {
                continue;
            }
            let t = mo_trang(tai_lieu, i as c_int);
            if t.is_null() {
                continue;
            }
            let chu = if tep_chu.is_file() { std::ptr::null_mut() } else { mo_chu(t) };
            if !chu.is_null() {
                // Như _chu_trang của doc_pdf.py: MỘT vùng đệm 128 byte cho cả trang. Tên font dài hơn thì pdfium không ghi gì,
                // vùng đệm còn tên của ký tự trước; giữ đúng thế để chữ ra giống hệt bản Python.
                let (mut dem, mut co, mut doan) = ([0u8; 128], 0 as c_int, DoanChu::default());
                for k in 0..dem_chu(chu) {
                    let c = ky_tu(chu, k);
                    let dai = font(chu, k, dem.as_mut_ptr(), 128, &mut co);
                    doan.them(if dai == 0 { &[] } else { &dem[..dem.iter().position(|b| *b == 0).unwrap_or(128)] }, c);
                }
                dong_chu(chu);
                let tam = tep_chu.with_extension(format!("chu.{}.tmp", std::process::id()));
                if fs::write(&tam, doan.xong()).and_then(|_| fs::rename(&tam, &tep_chu)).is_err() {
                    let _ = fs::remove_file(&tam);
                }
            }
            if tep.is_file() {
                dong_trang(t);
                continue;
            }
            let (w, h) = ((rong(t) * ti_le).ceil() as i64, (cao(t) * ti_le).ceil() as i64);
            let anh = if w > 0 && h > 0 && w * h <= DIEM_TOI_DA { tao_anh(w as c_int, h as c_int, 2, std::ptr::null_mut(), 0) } else { std::ptr::null_mut() };   // 2 = 3 byte một điểm
            if !anh.is_null() {
                to_nen(anh, 0, 0, w as c_int, h as c_int, 0xFFFF_FFFF);
                ve_trang(anh, t, 0, 0, w as c_int, h as c_int, 0, 0x11);   // 1 = vẽ cả chú thích như pypdfium2, 0x10 = xuất RGB thay vì BGR
                let dong = buoc(anh) as usize;
                let tam = tep.with_extension(format!("{}.tmp", std::process::id()));
                if ghi_png(&tam, std::slice::from_raw_parts(diem(anh), dong * h as usize), dong, w as u32, h as u32)
                    .and_then(|_| Ok(fs::rename(&tam, &tep)?)).is_err() {
                    let _ = fs::remove_file(&tam);
                }
                bo_anh(anh);
            }
            dong_trang(t);
        }
    }
    Ok(())
}

/// Chữ của một trang gom thành JSON `[["tên font","chữ"],...]`: các ký tự liền nhau cùng font vào một đoạn.
/// Tên font là byte latin-1, chữ là mã pdfium trả về (có thể là nửa cặp thay thế UTF-16) nên tự ghi `\uXXXX`, không qua String.
#[derive(Default)]
struct DoanChu { ra: String, font: Option<Vec<u8>> }

impl DoanChu {
    fn ma(ra: &mut String, c: u32) {
        match c {
            0x22 => ra.push_str("\\\""),
            0x5C => ra.push_str("\\\\"),
            0x20..=0x7E => ra.push(c as u8 as char),
            0..=0xFFFF => { let _ = write!(ra, "\\u{c:04x}"); }
            _ => { let c = c - 0x1_0000; let _ = write!(ra, "\\u{:04x}\\u{:04x}", 0xD800 + (c >> 10), 0xDC00 + (c & 0x3FF)); }
        }
    }

    fn them(&mut self, font: &[u8], c: u32) {
        if self.font.as_deref() != Some(font) {
            self.ra.push_str(if self.font.is_some() { "\"],[\"" } else { "[[\"" });
            font.iter().for_each(|b| Self::ma(&mut self.ra, *b as u32));
            self.ra.push_str("\",\"");
            self.font = Some(font.to_vec());
        }
        Self::ma(&mut self.ra, c);
    }

    fn xong(self) -> String {
        if self.font.is_some() { self.ra + "\"]]" } else { "[]".into() }
    }
}

/// Ghi ảnh RGB (mỗi dòng dài `buoc` byte, có thể thừa ở cuối) thành PNG, nén nhanh.
fn ghi_png(tep: &Path, diem: &[u8], buoc: usize, w: u32, h: u32) -> Kq<()> {
    let mut ra = BufWriter::new(fs::File::create(tep)?);
    let mut png = png::Encoder::new(&mut ra, w, h);
    png.set_color(png::ColorType::Rgb);
    png.set_compression(png::Compression::Fast);
    let mut dau = png.write_header()?;
    let dong: Vec<&[u8]> = diem.chunks_exact(buoc).map(|d| &d[..w as usize * 3]).collect();
    dau.write_image_data(&dong.concat())?;   // ghi một lần cả ảnh: đường nén nhanh của png chỉ có ở đây
    dau.finish()?;
    Ok(ra.flush()?)
}

#[cfg(test)]
mod tests {
    #[test]
    fn chu_trang_thanh_json() {
        let mut d = super::DoanChu::default();
        for (f, c) in [("A+.VnTime", 0x58), ("A+.VnTime", 0xAD), ("Arial", 0x22), ("Arial", 0x5C), ("Arial", 0x0A), ("", 0x1F600), ("", 0xD83D), ("x", 0x7F)] {
            d.them(f.as_bytes(), c);
        }
        let ra = d.xong();
        assert_eq!(ra, r#"[["A+.VnTime","X\u00ad"],["Arial","\"\\\u000a"],["","\ud83d\ude00\ud83d"],["x","\u007f"]]"#);
        assert!(serde_json::from_str::<serde_json::Value>(&ra.replace("\\ud83d\"]", "\"]")).is_ok());   // nửa cặp lẻ: Python đọc được, serde thì không
        assert_eq!(super::DoanChu::default().xong(), "[]");
    }

    #[test]
    fn png_bo_byte_thua_cuoi_dong() {
        let tep = std::env::temp_dir().join(format!("kuro-ve-pdf-{}.png", std::process::id()));
        // 2 x 2 điểm, mỗi dòng thừa 2 byte
        super::ghi_png(&tep, &[1, 2, 3, 4, 5, 6, 0, 0, 7, 8, 9, 10, 11, 12, 0, 0], 8, 2, 2).unwrap();
        let mut doc = png::Decoder::new(std::io::BufReader::new(std::fs::File::open(&tep).unwrap())).read_info().unwrap();
        let mut ra = vec![0; doc.output_buffer_size().unwrap()];
        doc.next_frame(&mut ra).unwrap();
        std::fs::remove_file(&tep).unwrap();
        assert_eq!(ra, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]);
    }
}
