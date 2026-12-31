//! `kuro-vo.exe doc-excel <tệp> [trang tính]`: đọc giá trị đã tính sẵn trong tệp Excel, không ghi gì. Bên gọi: server/doc_excel.py.
//! Không có trang tính: mỗi trang một dòng `[tên, dòng đầu, cột đầu, dòng cuối, cột cuối, số ô có dữ liệu]`.
//! Có trang tính: mỗi dòng Excel một dòng `[số dòng, [[số cột, kiểu, giá trị], ...]]`. Hỏng kiểu gì cũng thoát mã khác 0.

use calamine::{open_workbook_auto_from_rs, Data, ExcelDateTime, ExcelDateTimeType, Range, Reader};
use serde_json::{json, Value};
use std::{fs, io::{self, BufWriter, Cursor, Write}, sync::Arc};

pub fn chay(tep: &str, trang: Option<&str>) -> Result<(), Box<dyn std::error::Error>> {
    // Nhận dạng theo ruột tệp, không theo đuôi: hay gặp tệp .xls mà ruột là xlsx
    let mut so = open_workbook_auto_from_rs(Cursor::new(Arc::<[u8]>::from(fs::read(tep)?)))?;
    let mut ra = BufWriter::new(io::stdout().lock());
    if let Some(ten) = trang {
        let bang = so.worksheet_range(ten)?;
        let (dong0, cot0) = bang.start().unwrap_or_default();
        for (i, dong) in bang.rows().enumerate() {
            let o: Vec<Value> = dong.iter().enumerate().filter_map(|(j, v)| gia_tri(v).map(|(k, v)| json!([cot0 as usize + j + 1, k, v]))).collect();
            if !o.is_empty() {
                writeln!(ra, "{}", json!([dong0 as usize + i + 1, o]))?;
            }
        }
    } else {
        for ten in so.sheet_names() {
            // Trang chỉ có biểu đồ thì không có ô nào
            let bang = so.worksheet_range(&ten).unwrap_or_else(|_| Range::empty());
            let (dau, cuoi) = (bang.start().unwrap_or_default(), bang.end().unwrap_or_default());
            let dem = bang.used_cells().filter(|(_, _, v)| gia_tri(v).is_some()).count();
            writeln!(ra, "{}", json!([ten, dau.0 + 1, dau.1 + 1, cuoi.0 + 1, cuoi.1 + 1, dem]))?;
        }
    }
    Ok(ra.flush()?)
}

/// Kiểu: "" giữ nguyên, "d" ngày giờ, "t" khoảng thời gian (số của Excel, hệ 1900), "i" ngày dạng chữ ISO.
fn gia_tri(v: &Data) -> Option<(&'static str, Value)> {
    Some(match v {
        Data::Empty => return None,
        Data::String(s) if s.is_empty() => return None,
        Data::String(s) => ("", json!(s.replace("\r\n", "\n"))),     // như openpyxl
        Data::Bool(b) => ("", json!(b)),
        Data::Int(n) => ("", json!(n)),
        Data::Float(n) if n.fract() == 0.0 && n.abs() < 1e15 => ("", json!(*n as i64)),
        Data::Float(n) => ("", json!(n)),
        Data::Error(e) => ("", json!(e.to_string())),
        Data::DateTime(n) if n.is_duration() => ("t", json!(n.as_f64())),
        Data::DateTime(n) => {
            // Tệp hệ 1904 (Excel cho Mac cũ): đổi về hệ 1900. Dưới 1 là giờ trong ngày, không có phần ngày để đổi
            let he_1904 = n.as_datetime() != ExcelDateTime::new(n.as_f64(), ExcelDateTimeType::DateTime, false).as_datetime();
            ("d", json!(n.as_f64() + if he_1904 && n.as_f64() >= 1.0 { 1462.0 } else { 0.0 }))
        }
        Data::DateTimeIso(s) | Data::DurationIso(s) => ("i", json!(s)),
    })
}
