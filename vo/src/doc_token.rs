//! `kuro-vo.exe doc-token`: đọc nhật ký của Claude Code và Codex, đếm token theo ngày.
//! Vào (stdin): mỗi dòng "claude<TAB>đường dẫn" hoặc "codex<TAB>đường dẫn". Ra: mỗi tệp một dòng JSON, đúng thứ tự vào,
//! cùng nội dung với `_doc_claude` / `_doc_codex` trong server/token_stats.py (tests/test_doc_token.py so hai bên).
//! Gặp gì không chắc thì trả `null`: bên Python tự đọc lại tệp đó.

use memchr::memmem::find;
use serde::{Deserialize, Serialize};
use serde_json::value::RawValue;
use std::{
    collections::{BTreeMap, HashSet}, fs::{self, File}, io::{self, BufRead, BufReader, Read, Write},
    sync::{atomic::{AtomicUsize, Ordering}, Mutex}, thread,
};
use windows::Win32::{Foundation::SYSTEMTIME, System::Time::SystemTimeToTzSpecificLocalTime};

#[derive(Serialize, Default)]
struct KetQua {
    nguon: Option<String>,
    max_ctx: i64,
    cuoi: String,
    dau: String,
    theo_ngay: BTreeMap<String, [i64; 6]>,     // ngày -> [mới, ghi, đọc, ra, số lần gọi, ghi loại 1 giờ]
    #[serde(skip_serializing_if = "Option::is_none")]
    model: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    cwd: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    ctx_cuoi: Option<i64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    codex: Option<bool>,
    #[serde(skip_serializing_if = "Option::is_none")]
    du_an: Option<String>,
}

impl KetQua {
    fn cong(&mut self, luc: Option<String>, so: [i64; 6], ctx: i64) -> Option<()> {
        let luc = luc?;
        let ngay = self.theo_ngay.entry(ngay_may(&luc)?).or_default();
        for (a, b) in ngay.iter_mut().zip(so) {
            *a += b;
        }
        self.max_ctx = self.max_ctx.max(ctx);
        self.ctx_cuoi = Some(ctx);
        if luc > self.cuoi {
            self.cuoi = luc;
        }
        Some(())
    }
}

#[derive(Deserialize)]
struct CauHoi { message: Option<NoiDung> }
#[derive(Deserialize)]
struct NoiDung { content: Option<serde_json::Value> }

#[derive(Deserialize)]
struct TraLoi<'a> {
    r#type: Option<String>,
    timestamp: Option<String>,
    entrypoint: Option<String>,
    cwd: Option<String>,
    #[serde(borrow)]
    message: Option<Tin<'a>>,
}
#[derive(Deserialize)]
struct Tin<'a> {
    id: Option<String>,
    model: Option<String>,
    #[serde(borrow)]
    usage: Option<&'a RawValue>,
}
#[derive(Deserialize)]
struct Dung {
    #[serde(default)] input_tokens: i64,
    #[serde(default)] cache_creation_input_tokens: i64,
    #[serde(default)] cache_read_input_tokens: i64,
    #[serde(default)] output_tokens: i64,
    cache_creation: Option<LoaiGhi>,
}
#[derive(Deserialize)]
struct LoaiGhi { #[serde(default)] ephemeral_1h_input_tokens: i64 }

#[derive(Deserialize)]
struct SuKien<'a> { timestamp: Option<String>, #[serde(borrow)] payload: Option<Goi<'a>> }
#[derive(Deserialize, Default)]
struct Goi<'a> {
    originator: Option<String>,
    cwd: Option<String>,
    model: Option<String>,
    #[serde(borrow)]
    info: Option<TinToken<'a>>,
}
#[derive(Deserialize)]
struct TinToken<'a> { #[serde(borrow)] last_token_usage: Option<&'a RawValue> }
#[derive(Deserialize)]
struct DungCodex {
    #[serde(default)] input_tokens: i64,
    #[serde(default)] cached_input_tokens: i64,
    #[serde(default)] cache_write_input_tokens: i64,
    #[serde(default)] output_tokens: i64,
}

/// Dòng hỏng hẳn (ghi dở, không phải JSON) thì bỏ qua như Python: Some(None). Trông đủ mà không đọc được thì None: để Python đọc.
fn doc_dong<'a, T: Deserialize<'a>>(dong: &'a [u8]) -> Option<Option<T>> {
    match serde_json::from_slice(dong) {
        Ok(x) => Some(Some(x)),
        Err(_) if dong.trim_ascii_end().ends_with(b"}") => None,
        Err(_) => Some(None),
    }
}

/// Khối token; `{}` coi như không có.
fn khoi<'a, T: Deserialize<'a>>(tho: Option<&'a RawValue>) -> Option<Option<T>> {
    match tho.map(RawValue::get) {
        None => Some(None),
        Some(s) if s.bytes().filter(|b| !b.is_ascii_whitespace()).eq(*b"{}") => Some(None),
        Some(s) => serde_json::from_str(s).ok().map(Some),
    }
}

/// "2026-12-01T17:00:00.123Z" -> ngày theo giờ của máy. Dạng khác thì None.
fn ngay_may(luc: &str) -> Option<String> {
    let b = luc.as_bytes();
    let dung_dang = b.len() >= 20 && b[4] == b'-' && b[7] == b'-' && b[10] == b'T' && b[13] == b':' && b[16] == b':' && b.ends_with(b"Z")
        && (b.len() == 20 || b[19] == b'.' && b[20..b.len() - 1].iter().all(u8::is_ascii_digit));
    if !dung_dang {
        return None;
    }
    let so = |i: usize, n: usize| luc.get(i..i + n).filter(|s| s.bytes().all(|c| c.is_ascii_digit()))?.parse::<u16>().ok();
    let gmt = SYSTEMTIME {
        wYear: so(0, 4)?, wMonth: so(5, 2)?, wDay: so(8, 2)?, wHour: so(11, 2)?, wMinute: so(14, 2)?, wSecond: so(17, 2)?, ..Default::default()
    };
    let mut may = SYSTEMTIME::default();
    unsafe { SystemTimeToTzSpecificLocalTime(None, &gmt, &mut may) }.ok()?;
    Some(format!("{:04}-{:02}-{:02}", may.wYear, may.wMonth, may.wDay))
}

fn co(s: &Option<String>) -> bool {
    s.as_ref().is_some_and(|s| !s.is_empty())
}

/// Gọi `lam` cho từng dòng. Đọc từng dòng vì có nhật ký nặng hơn 1 GB.
fn tung_dong(tep: &str, mut lam: impl FnMut(usize, &[u8]) -> Option<()>) -> Option<()> {
    let mut doc = BufReader::with_capacity(1 << 20, File::open(tep).ok()?);
    let mut dong = Vec::new();
    for i in 0.. {
        dong.clear();
        if doc.read_until(b'\n', &mut dong).ok()? == 0 {
            break;
        }
        lam(i, &dong)?;
    }
    Some(())
}

fn doc_claude(tep: &str) -> Option<KetQua> {
    let mut ra = KetQua::default();
    let mut da_thay = HashSet::new();
    tung_dong(tep, |_, dong| {
        if ra.dau.is_empty() && find(dong, b"\"user\"").is_some() && find(dong, b"\"content\":\"").is_some() {
            let cau = doc_dong::<CauHoi>(dong)?.and_then(|e| e.message).and_then(|m| m.content);
            if let Some(c) = cau.as_ref().and_then(|c| c.as_str()).filter(|c| !c.starts_with(['<', '('])) {
                ra.dau = c.chars().take(90).map(|k| if k == '\n' { ' ' } else { k }).collect();
            }
        }
        if find(dong, b"\"usage\"").is_none() || find(dong, b"\"assistant\"").is_none() {
            return Some(());
        }
        let Some(e) = doc_dong::<TraLoi>(dong)? else { return Some(()) };
        let Some(m) = e.message.filter(|_| e.r#type.as_deref() == Some("assistant")) else { return Some(()) };
        let Some(u) = khoi::<Dung>(m.usage)? else { return Some(()) };
        if m.model.as_deref() == Some("<synthetic>") || !da_thay.insert(m.id) {
            return Some(());
        }
        if !co(&ra.nguon) {
            ra.nguon = e.entrypoint;
        }
        if co(&m.model) {
            ra.model = m.model;
        }
        if co(&e.cwd) {
            ra.cwd = e.cwd;
        }
        let (moi, ghi, doc) = (u.input_tokens, u.cache_creation_input_tokens, u.cache_read_input_tokens);
        let ghi_1h = u.cache_creation.map_or(0, |c| c.ephemeral_1h_input_tokens);
        ra.cong(e.timestamp, [moi, ghi, doc, u.output_tokens, 1, ghi_1h], moi + ghi + doc)
    })?;
    Some(ra)
}

fn doc_codex(tep: &str) -> Option<KetQua> {
    let mut ra = KetQua { codex: Some(true), ..Default::default() };
    tung_dong(tep, |i, dong| {
        let (doi_model, dem) = (find(dong, b"\"turn_context\"").is_some(), find(dong, b"\"token_count\"").is_some());
        if i > 0 && !doi_model && !dem {
            return Some(());
        }
        let Some(e) = doc_dong::<SuKien>(dong)? else { return Some(()) };
        let p = e.payload.unwrap_or_default();
        if doi_model && co(&p.model) {
            ra.model = p.model;
        }
        if i == 0 {
            ra.nguon = Some(if p.originator.as_deref() == Some("codex_exec") { "Kuro (Codex)" } else { "Codex trực tiếp" }.into());
            ra.du_an = Some(p.cwd.unwrap_or_default());
        }
        if !dem {
            return Some(());
        }
        let Some(u) = khoi::<DungCodex>(p.info.and_then(|t| t.last_token_usage))? else { return Some(()) };
        let doc = u.cached_input_tokens;
        ra.cong(e.timestamp, [(u.input_tokens - doc).max(0), u.cache_write_input_tokens, doc, u.output_tokens, 1, 0], u.input_tokens)
    })?;
    Some(ra)
}

pub fn chay() {
    let mut vao = String::new();
    if io::stdin().read_to_string(&mut vao).is_err() {
        std::process::exit(1);
    }
    let viec: Vec<(&str, &str)> = vao.lines().map(|d| d.split_once('\t').unwrap_or(("", d))).collect();
    // Tệp lớn nhất đọc trước, kẻo cuối cùng cả nhóm ngồi chờ một tệp
    let mut thu_tu: Vec<usize> = (0..viec.len()).collect();
    thu_tu.sort_by_cached_key(|&i| std::cmp::Reverse(fs::metadata(viec[i].1).map_or(0, |m| m.len())));
    let (ke, ra) = (AtomicUsize::new(0), Mutex::new(vec![String::from("null"); viec.len()]));
    thread::scope(|s| {
        for _ in 0..thread::available_parallelism().map_or(4, |n| n.get()).min(8) {
            s.spawn(|| {
                while let Some(&i) = thu_tu.get(ke.fetch_add(1, Ordering::Relaxed)) {
                    let kq = match viec[i].0 {
                        "claude" => doc_claude(viec[i].1),
                        "codex" => doc_codex(viec[i].1),
                        _ => None,
                    };
                    if let Some(j) = kq.and_then(|k| serde_json::to_string(&k).ok()) {
                        ra.lock().unwrap()[i] = j;
                    }
                }
            });
        }
    });
    let ra = ra.into_inner().unwrap().join("\n") + "\n";
    if !viec.is_empty() && io::stdout().write_all(ra.as_bytes()).is_err() {
        std::process::exit(1);
    }
}
