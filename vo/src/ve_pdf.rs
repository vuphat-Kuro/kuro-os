//! `kuro-vo.exe ve-pdf <pdfium.dll> <pdf> <thư mục> <số trang> <tỉ lệ>`: xuất trang_001.png... nhiều trang cùng lúc (specs/020-doc-pdf-nhanh).
//! Dùng chính pdfium.dll đi kèm pypdfium2 nên ảnh giống bản Python từng điểm. pdfium không chạy đa luồng được, vì vậy chia trang
//! cho nhiều tiến trình. Trang nào hỏng thì bỏ qua: server/doc_pdf.py tự vẽ nốt trang còn thiếu bằng Python.

use std::{error::Error, ffi::{c_char, c_int, c_void, CString}, fs, io::{BufWriter, Write}, os::windows::process::CommandExt, path::Path, process::Command};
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
            if tep.is_file() {
                continue;
            }
            let t = mo_trang(tai_lieu, i as c_int);
            if t.is_null() {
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
