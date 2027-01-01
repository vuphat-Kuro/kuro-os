//! Các câu hỏi chỉ-đọc mà trang hỏi ngay lúc mở (dự án, cộng sự, nhóm, danh sách phiên, tin nhắn, cây tệp, phiên bản):
//! vỏ tự trả khi máy chủ Python chưa lên, để thanh bên hiện ngay (specs/021, GĐ 2).
//!
//! Luật của tệp này: trả ĐÚNG như Python (server/main.py) hoặc không trả gì. Gặp bất cứ thứ gì Python sẽ phải GHI
//! (tạo dự án mặc định, chuyển bản cũ), sẽ báo lỗi, hoặc ta không chắc Python hiểu giống (YAML lạ, đường dẫn phải dò)
//! thì trả None: yêu cầu chờ Python. tests/test_vo_api.py so từng câu trả lời với Python trên cùng dữ liệu.
//! Luật cấm xoá trên kho mạng KHÔNG nằm ở đây: mọi việc ghi, xoá vẫn chỉ Python làm.
use crate::may_chu;
use rusqlite::{types::ValueRef, Connection, OpenFlags};
use serde_json::{json, Map, Value};
use std::{fs, path::{Path, PathBuf}, time::Duration};
use yaml_rust2::{parser::{Event, MarkedEventReceiver, Parser}, scanner::{Marker, TScalarStyle}};

const RULES_FILE: &str = "QUY_TAC_LAM_VIEC.md";     // như server/workspace_rules.py
const OLD_RULES_FILE: &str = "QUY_TAC_RIENG.md";
const STANDARD_DIRS: [&str; 3] = ["01_TAI_LIEU", "02_KURO_XU_LY", "03_KET_QUA"];
const GITHUB_REPO: &str = "vuphat-Kuro/kuro-os";    // như server/update.py

/// Các thư mục của Kuro, tính như server/config.py.
pub struct Noi { pub goc: PathBuf, pub state: PathBuf, pub nao: PathBuf }

impl Noi {
    pub fn cua(goc: &Path) -> Option<Noi> {
        let goc = PathBuf::from(chuan(goc)?);       // ROOT = Path(__file__).resolve()...
        let duong = |ten: &str, mac: &str| {
            let p = PathBuf::from(may_chu::cai_dat(&goc, ten).unwrap_or_else(|| mac.into()));
            if p.is_absolute() { p } else { goc.join(p) }
        };
        let nao = duong("KURO_BRAINS_DIR", "brains").join(may_chu::cai_dat(&goc, "KURO_BRAIN").unwrap_or_else(|| "Brain Default".into()));
        Some(Noi { state: duong("KURO_STATE_DIR", "state"), nao, goc })
    }
}

/// Câu trả lời cho GET `duong`?`hoi`, hoặc None = để Python trả.
pub fn tra(noi: &Noi, duong: &str, hoi: &str) -> Option<Value> {
    let q = tham_so(hoi)?;
    let lay = |ten: &str| q.iter().find(|(k, _)| k == ten).map(|(_, v)| v.as_str());
    match duong {
        "/api/groups" => nhom(noi),
        "/api/version" => phien_ban(noi, lay("check")),
        "/api/workspaces" => du_an(noi),
        "/api/agents" => cong_su(noi),
        "/api/fs/tree" => cay_tep(noi, lay("sub"), lay("show_hidden")),
        "/api/sessions" => ds_phien(noi, lay("agent"), lay("workspace"), lay("limit")),
        _ => {
            let ma = duong.strip_prefix("/api/sessions/")?;
            let (ma, thong_tin) = ma.strip_suffix("/info").map_or((ma, false), |m| (m, true));
            let ma = giai_ma(ma, false).filter(|m| !m.is_empty() && !m.contains('/'))?;
            if thong_tin { phien(noi, &ma) } else { tin_nhan(noi, &ma) }
        }
    }
}

// ---------- địa chỉ ----------

/// Bỏ mã hoá %XX (và `+` thành dấu cách trong phần ?...). None: mã hoá hỏng.
fn giai_ma(c: &str, cong_la_cach: bool) -> Option<String> {
    let (b, mut ra, mut i) = (c.as_bytes(), Vec::with_capacity(c.len()), 0);
    while i < b.len() {
        match b[i] {
            b'%' => {
                ra.push(u8::from_str_radix(c.get(i + 1..i + 3)?, 16).ok()?);
                i += 2;
            }
            b'+' if cong_la_cach => ra.push(b' '),
            k => ra.push(k),
        }
        i += 1;
    }
    String::from_utf8(ra).ok()
}

/// Tham số sau dấu `?`. Một tên xuất hiện hai lần thì thôi (None), khỏi phải đoán Python lấy cái nào.
fn tham_so(hoi: &str) -> Option<Vec<(String, String)>> {
    let mut ra: Vec<(String, String)> = Vec::new();
    for cap in hoi.split('&').filter(|c| !c.is_empty()) {
        let (k, v) = cap.split_once('=').unwrap_or((cap, ""));
        let k = giai_ma(k, true)?;
        if ra.iter().any(|(co, _)| *co == k) { return None }
        ra.push((k, giai_ma(v, true)?));
    }
    Some(ra)
}

// ---------- tệp và đường dẫn ----------

/// Đường dẫn thật của một thư mục/tệp CÓ THẬT, viết như str(Path(p).resolve()) của Python.
fn chuan(p: &Path) -> Option<String> {
    let day_du = fs::canonicalize(p).ok()?;
    let c = day_du.to_str()?;
    Some(match c.strip_prefix(r"\\?\UNC\") {
        Some(mang) => format!(r"\\{mang}"),
        None => c.strip_prefix(r"\\?\").unwrap_or(c).to_string(),
    })
}

fn ten(p: &Path) -> String {
    p.file_name().map(|t| t.to_string_lossy().into_owned()).unwrap_or_default()
}

/// Đuôi tệp như Path.suffix của Python: "a.tar.gz" -> ".gz", ".env" và "a." -> "".
fn duoi(ten: &str) -> &str {
    match ten.rfind('.') {
        Some(i) if i > 0 && i < ten.len() - 1 => &ten[i..],
        _ => "",
    }
}

fn doc_json(tep: &Path) -> Option<Value> {
    serde_json::from_str(&fs::read_to_string(tep).ok()?).ok()
}

/// Giá trị "có" hay "không" theo cách Python xét (`x or mặc_định`, `bool(x)`).
fn co(v: &Value) -> bool {
    match v {
        Value::Null => false,
        Value::Bool(b) => *b,
        Value::Number(n) => n.as_f64() != Some(0.0),
        Value::String(s) => !s.is_empty(),
        Value::Array(a) => !a.is_empty(),
        Value::Object(o) => !o.is_empty(),
    }
}

// ---------- nhóm, phiên bản ----------

fn nhom(noi: &Noi) -> Option<Value> {
    let tep = noi.state.join("groups.json");
    if tep.is_file() { doc_json(&tep) } else { Some(json!({})) }
}

/// Trạng thái cập nhật lúc máy chủ vừa bật, chưa hỏi GitHub (update.STATUS). check=1 là bắt Python đi hỏi.
fn phien_ban(noi: &Noi, check: Option<&str>) -> Option<Value> {
    if !matches!(check, None | Some("0") | Some("false")) { return None }
    let tep = noi.goc.join("VERSION");
    let so = if tep.exists() { fs::read_to_string(tep).ok()?.trim().to_string() } else { "1.0.0".into() };
    Some(json!({"current": so, "latest": so, "behind": 0, "update_available": false, "notes": [], "repo": GITHUB_REPO,
                "branch": "main", "last_checked": null, "error": null}))
}

// ---------- dự án đang mở ----------

struct DuAn { cau_hinh: Map<String, Value>, dang_mo: String }

/// engine.active_workspace_dir() khi nó không phải ghi gì: đã có dự án mặc định, cấu hình trỏ tới một thư mục có thật.
fn du_an_dang_mo(noi: &Noi) -> Option<DuAn> {
    if !noi.nao.join("DuAn_KhoiTao").is_dir() { return None }       // Python sẽ tạo, hoặc chuyển bản cũ từ projects/ sang
    let Value::Object(cau_hinh) = doc_json(&noi.state.join("workspaces.json"))? else { return None };
    let dang_mo = match cau_hinh.get("active") { Some(Value::String(c)) => c.trim().to_string(), _ => return None };
    if dang_mo.is_empty() || !Path::new(&dang_mo).is_dir() { return None }
    Some(DuAn { dang_mo: chuan(Path::new(&dang_mo))?, cau_hinh })
}

fn du_an(noi: &Noi) -> Option<Value> {
    let d = du_an_dang_mo(noi)?;
    let gan_day = match d.cau_hinh.get("recent") {
        Some(Value::Array(a)) => a.clone(),
        Some(v) if co(v) => return None,
        _ => vec![],
    };
    let mut co_dang_mo = false;
    for r in &gan_day {
        match r.as_object()?.get("path") {
            Some(Value::String(p)) if !p.is_empty() => {
                co_dang_mo |= Path::new(p).exists() && chuan(Path::new(p))?.to_lowercase() == d.dang_mo.to_lowercase();
            }
            Some(v) if co(v) => return None,
            _ => {}
        }
    }
    if !co_dang_mo { return None }      // Python thêm dự án đang mở vào danh sách rồi ghi tệp
    let ws = Path::new(&d.dang_mo);
    Some(json!({"active": d.dang_mo, "name": ten(ws), "recent": gan_day, "projects_root": noi.goc.join("projects").to_str()?,
                "rules": quy_tac(&d)?}))
}

/// workspace_rules.inspect_workspace_rules() khi không phải chuyển tệp quy tắc kiểu cũ.
fn quy_tac(d: &DuAn) -> Option<Value> {
    let ws = Path::new(&d.dang_mo);
    let da_chon = match d.cau_hinh.get("rules") {
        Some(Value::Object(o)) => o.get(&d.dang_mo.replace('\\', "/").to_lowercase()),
        Some(v) if co(v) => return None,
        _ => None,
    };
    let (moi, cu) = (ws.join(RULES_FILE), ws.join(OLD_RULES_FILE));
    if !moi.exists() && (da_chon == Some(&json!("standard")) || cu.is_file()) { return None }    // Python viết lại tệp quy tắc
    let co_quy_tac = moi.is_file();
    let da_co: Vec<&str> = STANDARD_DIRS.into_iter().filter(|t| ws.join(t).is_dir()).collect();
    let che_do = if co_quy_tac { "rules" } else if da_chon == Some(&json!("none")) { "none" } else { "unset" };
    Some(json!({"workspace": d.dang_mo, "workspace_name": ten(ws), "mode": che_do, "has_rules": co_quy_tac,
                "has_standard_dirs": da_co.len() == STANDARD_DIRS.len(), "existing_standard_dirs": da_co,
                "rules_file": RULES_FILE, "rules_path": moi.to_str()?, "needs_prompt": che_do == "unset"}))
}

// ---------- cây tệp ----------

/// Mục ngay trong thư mục dự án (sub rỗng). Thư mục con thì người dùng bấm mới mở, lúc đó Python đã lên.
fn cay_tep(noi: &Noi, sub: Option<&str>, hien_an: Option<&str>) -> Option<Value> {
    let hien_an = match hien_an { None | Some("false") => false, Some("true") => true, _ => return None };
    if !matches!(sub, None | Some("")) { return None }
    let d = du_an_dang_mo(noi)?;
    let goc = Path::new(&d.dang_mo);
    let mut muc = Vec::new();
    for m in fs::read_dir(goc).ok()? {
        let p = m.ok()?.path();
        let t = p.file_name()?.to_str()?.to_string();
        let bo = !hien_an && ([".git", ".venv", "__pycache__", ".pytest_cache"].contains(&t.as_str())
            || (t.starts_with('.') && ![".claude", ".env", ".gitignore"].contains(&t.as_str())));
        if !bo {
            muc.push((!p.is_dir(), t.to_lowercase(), t, p));
        }
    }
    muc.sort_by(|a, b| (a.0, &a.1).cmp(&(b.0, &b.1)));
    let muc: Vec<Value> = muc.into_iter().map(|(tep, _, t, p)| {
        let lon = if tep { fs::metadata(&p).ok().map(|m| m.len()) } else { None };
        json!({"name": t, "path": t, "is_dir": !tep, "ext": if tep { duoi(&t).to_lowercase() } else { String::new() }, "size": lon})
    }).collect();
    Some(json!({"path": "", "name": ten(goc), "workspace_name": ten(goc), "workspace_path": d.dang_mo, "items": muc}))
}

// ---------- phiên trong kuro.db ----------

fn mo_db(noi: &Noi) -> Option<Connection> {
    let db = Connection::open_with_flags(noi.state.join("kuro.db"), OpenFlags::SQLITE_OPEN_READ_ONLY | OpenFlags::SQLITE_OPEN_NO_MUTEX).ok()?;
    db.busy_timeout(Duration::from_millis(300)).ok()?;      // Python vừa bật có thể đang nâng cấp bảng
    Some(db)
}

/// Một giá trị SQLite thành JSON như sqlite3 + json của Python. BLOB, chữ hỏng, số vô hạn: thôi.
fn gia_tri(v: ValueRef) -> Option<Value> {
    Some(match v {
        ValueRef::Null => Value::Null,
        ValueRef::Integer(n) => json!(n),
        ValueRef::Real(x) => Value::Number(serde_json::Number::from_f64(x)?),
        ValueRef::Text(c) => json!(std::str::from_utf8(c).ok()?),
        ValueRef::Blob(_) => return None,
    })
}

/// Mọi dòng của câu hỏi, mỗi dòng là {tên cột: giá trị} theo đúng thứ tự cột.
fn hoi(db: &Connection, sql: &str, tham_so: &[&dyn rusqlite::ToSql]) -> Option<Vec<Map<String, Value>>> {
    let mut cau = db.prepare(sql).ok()?;
    let cot: Vec<String> = cau.column_names().into_iter().map(String::from).collect();
    let mut dong = cau.query(tham_so).ok()?;
    let mut ra = Vec::new();
    while let Some(d) = dong.next().ok()? {
        let mut m = Map::new();
        for (i, c) in cot.iter().enumerate() {
            m.insert(c.clone(), gia_tri(d.get_ref(i).ok()?)?);
        }
        ra.push(m);
    }
    Some(ra)
}

/// store.session_provider(): cột provider, không có thì suy từ tiền tố của claude_id. Sửa ngay trong dòng.
fn dien_nha_cung_cap(p: &mut Map<String, Value>) -> Option<()> {
    if p.get("provider").is_some_and(co) { return Some(()) }
    let nha = match p.get("claude_id") {
        Some(Value::String(ma)) if !ma.is_empty() => match ma.split_once(':') {
            None => "claude",
            Some(("codex", _)) => "chatgpt",
            Some(("agy", _)) => "antigravity",
            Some((chu, _)) => chu,
        }.to_string(),
        Some(v) if co(v) => return None,
        _ => String::new(),
    };
    p.insert("provider".into(), json!(nha));
    Some(())
}

const COT_PHIEN: &str = "id,title,updated,agent,agent_tay,parent,workspace,model,provider,claude_id";

fn ds_phien(noi: &Noi, cong_su: Option<&str>, du_an: Option<&str>, gioi_han: Option<&str>) -> Option<Value> {
    let gioi_han = gioi_han.map_or(Some(100), |g| g.parse::<i64>().ok())?.clamp(1, 500);
    // thiếu workspace = chỉ dự án đang mở; tên một dự án khác thì Python phải dò đường dẫn
    let du_an = match du_an {
        Some("all") | Some("") => None,
        None => Some(du_an_dang_mo(noi)?.dang_mo.replace('\\', "/").to_lowercase()),
        Some(_) => return None,
    };
    let cong_su = cong_su.filter(|c| !c.is_empty() && *c != "all");
    let (mut dk, mut ts): (Vec<&str>, Vec<&dyn rusqlite::ToSql>) = (vec![], vec![]);
    if let Some(c) = &cong_su { dk.push("agent=?"); ts.push(c) }
    if let Some(d) = &du_an { dk.push("workspace=?"); ts.push(d) }
    ts.push(&gioi_han);
    let loc = if dk.is_empty() { String::new() } else { format!("WHERE {}", dk.join(" AND ")) };
    let db = mo_db(noi)?;
    let mut dong = hoi(&db, &format!("SELECT {COT_PHIEN} FROM sessions {loc} ORDER BY updated DESC LIMIT ?"), &ts)?;
    // Phiên mẹ lâu không dùng nằm ngoài giới hạn thì cả nhóm vỡ ra: lấy thêm các phiên mẹ còn thiếu (như store.sessions)
    let chu = |d: &Map<String, Value>, k: &str| d.get(k).and_then(Value::as_str).filter(|c| !c.is_empty()).map(String::from);
    let mut da_co: std::collections::HashSet<String> = dong.iter().filter_map(|d| chu(d, "id")).collect();
    while dk.is_empty() {
        let mut thieu: Vec<String> = dong.iter().filter_map(|d| chu(d, "parent")).filter(|m| !da_co.contains(m)).collect();
        thieu.sort();
        thieu.dedup();
        thieu.truncate(500);
        if thieu.is_empty() { break }
        let ts: Vec<&dyn rusqlite::ToSql> = thieu.iter().map(|m| m as &dyn rusqlite::ToSql).collect();
        dong.extend(hoi(&db, &format!("SELECT {COT_PHIEN} FROM sessions WHERE id IN ({})", vec!["?"; thieu.len()].join(",")), &ts)?);
        da_co.extend(thieu);
    }
    for d in &mut dong {
        dien_nha_cung_cap(d)?;
        d.remove("claude_id");
    }
    Some(json!(dong))
}

fn tin_nhan(noi: &Noi, ma: &str) -> Option<Value> {
    let mut dong = hoi(&mo_db(noi)?, "SELECT role,text,ts,provider,meta FROM messages WHERE session_id=? ORDER BY id", &[&ma as &dyn rusqlite::ToSql])?;
    for d in &mut dong {
        let meta = match d.get("meta") {
            Some(Value::String(c)) if !c.is_empty() => serde_json::from_str::<Value>(c).ok()?,     // JSON lạ (NaN...): để Python xử
            Some(v) if co(v) => return None,
            _ => json!({}),
        };
        d.insert("meta".into(), meta);
    }
    Some(json!(dong))
}

/// Một phiên. Không thấy thì để Python báo 404. "running" luôn false: máy chủ chưa lên thì chưa lượt nào chạy.
fn phien(noi: &Noi, ma: &str) -> Option<Value> {
    let mut p = hoi(&mo_db(noi)?, "SELECT * FROM sessions WHERE id=?", &[&ma as &dyn rusqlite::ToSql])?.into_iter().next()?;
    dien_nha_cung_cap(&mut p)?;
    p.insert("running".into(), json!(false));
    Some(Value::Object(p))
}

// ---------- cộng sự (agents/*.md) ----------

/// Giá trị YAML như PyYAML (safe_load) hiểu. `La`: chỗ ta không chắc PyYAML hiểu ra gì (ngày tháng, số thực, thẻ, bí danh).
#[derive(Debug, Clone, PartialEq)]
enum Y { La, Rong, Dung(bool), So(i64), Chu(String), Day(Vec<Y>), Bang(Vec<(Y, Y)>) }

/// Chữ trần (không nháy) theo luật YAML 1.1 của PyYAML.
fn chu_tran(c: &str) -> Y {
    match c {
        "" | "~" | "null" | "Null" | "NULL" => return Y::Rong,
        "yes" | "Yes" | "YES" | "true" | "True" | "TRUE" | "on" | "On" | "ON" => return Y::Dung(true),
        "no" | "No" | "NO" | "false" | "False" | "FALSE" | "off" | "Off" | "OFF" => return Y::Dung(false),
        "=" | "<<" => return Y::La,
        _ => {}
    }
    let so = c.strip_prefix(['-', '+']).unwrap_or(c);
    if so == "0" || (!so.starts_with('0') && !so.is_empty() && so.bytes().all(|b| b.is_ascii_digit())) {
        return c.strip_prefix('+').unwrap_or(c).parse().map_or(Y::La, Y::So);
    }
    // Bắt đầu như số mà chỉ gồm ký tự của số, ngày giờ: có thể là số thực, hệ 8, hệ 60, ngày tháng. Không đoán.
    let nhu_so = c.starts_with(|k: char| k.is_ascii_digit() || "+-.".contains(k))
        && c.chars().all(|k| k.is_ascii_hexdigit() || "+-._:xXoOtTzZ iInN".contains(k));
    if nhu_so { Y::La } else { Y::Chu(c.to_string()) }
}

#[derive(Default)]
struct DocYaml { chong: Vec<(bool, bool, Vec<Y>)>, tai_lieu: Vec<Y> }     // chồng: (là bảng?, có thẻ?, các phần tử đã đọc)

impl DocYaml {
    fn them(&mut self, y: Y) {
        match self.chong.last_mut() {
            Some((_, _, muc)) => muc.push(y),
            None => self.tai_lieu.push(y),
        }
    }
}

impl MarkedEventReceiver for DocYaml {
    fn on_event(&mut self, su_kien: Event, _: Marker) {
        match su_kien {
            Event::Scalar(c, TScalarStyle::Plain, _, None) => self.them(chu_tran(&c)),
            Event::Scalar(c, _, _, None) => self.them(Y::Chu(c)),
            Event::Scalar(..) | Event::Alias(_) => self.them(Y::La),
            Event::SequenceStart(_, the) => self.chong.push((false, the.is_some(), vec![])),
            Event::MappingStart(_, the) => self.chong.push((true, the.is_some(), vec![])),
            Event::SequenceEnd | Event::MappingEnd => {
                let Some((la_bang, co_the, muc)) = self.chong.pop() else { return };
                let y = if co_the {
                    Y::La
                } else if la_bang {
                    let mut cap = muc.into_iter();
                    let mut bang = Vec::new();
                    while let (Some(k), Some(v)) = (cap.next(), cap.next()) { bang.push((k, v)) }
                    Y::Bang(bang)
                } else {
                    Y::Day(muc)
                };
                self.them(y);
            }
            _ => {}
        }
    }
}

/// yaml.safe_load(chữ) khi kết quả là một bảng (hoặc rỗng = bảng rỗng). None: lỗi, nhiều tài liệu, không phải bảng,
/// có khoá gộp `<<`: những chỗ PyYAML có thể làm khác.
fn doc_yaml(chu: &str) -> Option<Vec<(Y, Y)>> {
    let mut doc = DocYaml::default();
    Parser::new_from_str(chu).load(&mut doc, true).ok()?;
    if doc.tai_lieu.len() > 1 { return None }
    match doc.tai_lieu.pop() {
        None | Some(Y::Rong) => Some(vec![]),
        Some(Y::Bang(b)) if !b.iter().any(|(k, _)| *k == Y::La) => Some(b),
        _ => None,
    }
}

/// Y thành JSON. None: có chỗ `La`, hoặc khoá của bảng không phải chữ.
fn y_json(y: &Y) -> Option<Value> {
    Some(match y {
        Y::La => return None,
        Y::Rong => Value::Null,
        Y::Dung(b) => json!(b),
        Y::So(n) => json!(n),
        Y::Chu(c) => json!(c),
        Y::Day(d) => Value::Array(d.iter().map(y_json).collect::<Option<_>>()?),
        Y::Bang(b) => {
            let mut m = Map::new();
            for (k, v) in b {
                let Y::Chu(k) = k else { return None };
                m.insert(k.clone(), y_json(v)?);
            }
            Value::Object(m)
        }
    })
}

/// engine.agent_persona(slug)[0]: phần đầu tệp <slug>.md, tìm ở bộ não trước rồi tới agents/ của Kuro.
fn ho_so(noi: &Noi, ma: &str) -> Option<Vec<(Y, Y)>> {
    for thu_muc in [noi.nao.join("agents"), noi.goc.join("agents")] {
        let tep = thu_muc.join(format!("{ma}.md"));
        if !tep.is_file() { continue }
        let chu = fs::read_to_string(tep).ok()?.replace("\r\n", "\n");
        if !chu.starts_with("---\n") { return Some(vec![]) }
        let mut phan = chu.splitn(3, "---\n");
        return match (phan.next(), phan.next(), phan.next()) {
            (Some(_), Some(dau), Some(_)) => doc_yaml(dau),
            _ => Some(vec![]),
        };
    }
    Some(vec![])
}

fn co_huong_dan(noi: &Noi, ma: &str) -> bool {
    !ma.is_empty() && ma.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_' || b == b'-')
        && [noi.nao.join("agents"), noi.goc.join("agents")].iter().any(|d| {
            [d.join("quy-trinh").join(format!("{ma}.html")), d.join(format!("{ma}.quy-trinh.html")), d.join(format!("{ma}.html"))].iter().any(|t| t.is_file())
        })
}

/// engine.list_agents_info().
fn cong_su(noi: &Noi) -> Option<Value> {
    let mut ra = vec![json!({"slug": "kuro-core", "name": "Kuro Core",
        "role": "Trợ lý kỹ sư hạ tầng: điều phối chung, kết nối dữ liệu và giải quyết tổng thể dự án.",
        "group": "Hệ thống", "badge": "Hệ thống", "icon": "kuro", "members": [], "provider": "", "model": "",
        "is_team": false, "is_core": true, "pinned": true, "chuan_pkttc": false, "has_workflow_guide": co_huong_dan(noi, "kuro-core")})];
    let mut da_co = vec!["kuro-core".to_string()];
    for thu_muc in [noi.nao.join("agents"), noi.goc.join("agents")] {
        if !thu_muc.is_dir() { continue }
        let mut tep: Vec<String> = Vec::new();
        for m in fs::read_dir(&thu_muc).ok()? {
            let t = m.ok()?.file_name().to_str()?.to_string();
            if t.to_lowercase().ends_with(".md") { tep.push(t) }
        }
        tep.sort_by_key(|t| t.to_lowercase());
        for t in tep {
            let ma = t[..t.len() - duoi(&t).len()].to_string();
            if da_co.contains(&ma) { continue }
            let meta = ho_so(noi, &ma)?;
            let lay = |khoa: &str| meta.iter().rev().find(|(k, _)| matches!(k, Y::Chu(c) if c == khoa)).map(|(_, v)| y_json(v));
            // `meta.get(k) or mặc_định` của Python; có chỗ không chắc thì cả danh sách chờ Python
            let hoac = |khoa: &str, mac: Value| -> Option<Value> {
                Some(match lay(khoa) { Some(v) => Some(v?).filter(co).unwrap_or(mac), None => mac })
            };
            let chu_gon = |khoa: &str| -> Option<Value> {       // (meta.get(k) or "").strip()
                match hoac(khoa, json!(""))? { Value::String(c) => Some(json!(c.trim())), _ => None }
            };
            let (nhom, thanh_vien) = (hoac("group", json!("Chuyên môn"))?, hoac("members", json!([]))?);
            let la_doi = co(&thanh_vien);
            let goi_y = match hoac("goi_y", json!([]))? {
                Value::Array(a) if a.iter().all(Value::is_string) => a.into_iter().take(4).collect::<Vec<_>>(),
                _ => return None,
            };
            ra.push(json!({"slug": ma, "name": hoac("name", json!(ma))?, "role": hoac("role", json!(""))?, "group": nhom,
                "badge": if la_doi { json!("Điều phối") } else { nhom.clone() }, "skills": hoac("skills", json!([]))?, "goi_y": goi_y,
                "members": thanh_vien, "provider": chu_gon("provider")?, "model": chu_gon("model")?, "is_team": la_doi,
                "icon": if la_doi { "team" } else { ma.as_str() }, "is_core": false, "pinned": true,
                "chuan_pkttc": co(&hoac("chuan_pkttc", json!(false))?), "has_workflow_guide": co_huong_dan(noi, &ma)}));
            da_co.push(ma);
        }
    }
    Some(json!(ra))
}

/// `kuro-vo.exe api <thư mục Kuro> <đường dẫn?tham số>`: in câu trả lời, hoặc thoát mã 3 nếu để Python trả.
/// Dùng cho tests/test_vo_api.py so với Python.
pub fn chay(tham_so: &[String]) -> i32 {
    let (Some(goc), Some(dia_chi)) = (tham_so.first(), tham_so.get(1)) else { return 2 };
    let (duong, hoi) = dia_chi.split_once('?').unwrap_or((dia_chi, ""));
    match Noi::cua(Path::new(goc)).and_then(|noi| tra(&noi, duong, hoi)) {
        Some(v) => { println!("{v}"); 0 }
        None => 3,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn dia_chi() {
        assert_eq!(giai_ma("a%20b+c", true).as_deref(), Some("a b c"));
        assert_eq!(giai_ma("nh%C3%B3m+1", false).as_deref(), Some("nhóm+1"));
        assert_eq!((giai_ma("%zz", true), giai_ma("%4", true), giai_ma("%ff", true)), (None, None, None));
        assert_eq!(tham_so("agent=all&workspace=&limit=300"), Some(vec![("agent".into(), "all".into()), ("workspace".into(), "".into()), ("limit".into(), "300".into())]));
        assert_eq!(tham_so("a=1&a=2"), None);
        assert_eq!(tham_so(""), Some(vec![]));
    }

    #[test]
    fn duoi_tep_nhu_python() {
        for (t, d) in [("a.tar.gz", ".gz"), (".env", ""), ("a.", ""), ("a", ""), ("..a", ".a"), ("Báo cáo.XLSX", ".XLSX")] {
            assert_eq!(duoi(t), d, "{t}");
        }
    }

    #[test]
    fn chu_tran_nhu_pyyaml() {
        for (c, y) in [("", Y::Rong), ("~", Y::Rong), ("yes", Y::Dung(true)), ("Off", Y::Dung(false)), ("12", Y::So(12)), ("-3", Y::So(-3)),
                       ("0", Y::So(0)), ("2026-12-08", Y::La), ("1.5", Y::La), ("012", Y::La), ("0x1F", Y::La), ("1:30", Y::La), (".inf", Y::La),
                       ("<<", Y::La), ("5 tầng", Y::Chu("5 tầng".into())), ("-gạch", Y::Chu("-gạch".into())), ("Kỹ sư QS", Y::Chu("Kỹ sư QS".into())),
                       ("y", Y::Chu("y".into())), ("nULL", Y::Chu("nULL".into()))] {
            assert_eq!(chu_tran(c), y, "{c}");
        }
    }

    #[test]
    fn doc_phan_dau_tep_cong_su() {
        let b = doc_yaml("name: Kỹ sư QS\nskills: [a, b]\ngoi_y:\n  - \"Việc: 1\"\nupdated: 2026-12-08\nmodel: \"\"\nchuan_pkttc: true\n").unwrap();
        let lay = |k: &str| b.iter().find(|(a, _)| *a == Y::Chu(k.into())).map(|(_, v)| v.clone()).unwrap();
        assert_eq!(lay("name"), Y::Chu("Kỹ sư QS".into()));
        assert_eq!(y_json(&lay("skills")), Some(json!(["a", "b"])));
        assert_eq!(y_json(&lay("goi_y")), Some(json!(["Việc: 1"])));
        assert_eq!((lay("updated"), y_json(&lay("updated"))), (Y::La, None));
        assert_eq!((lay("model"), lay("chuan_pkttc")), (Y::Chu(String::new()), Y::Dung(true)));
        assert_eq!(doc_yaml(""), Some(vec![]));
        for xau in ["- a\n- b\n", "chỉ là chữ", "a: 1\n---\nb: 2\n", "<<: *x\na: 1\n", "a: [1, 2\n"] {
            assert_eq!(doc_yaml(xau), None, "{xau}");
        }
        assert_eq!(y_json(&doc_yaml("a: &x 1\nb: *x\nc: !!str 5\n").unwrap()[1].1), None);
    }

    #[test]
    fn co_hay_khong_nhu_python() {
        for (v, c) in [(json!(null), false), (json!(0), false), (json!(0.0), false), (json!(""), false), (json!([]), false), (json!({}), false),
                       (json!(1), true), (json!("0"), true), (json!([0]), true), (json!(false), false)] {
            assert_eq!(co(&v), c, "{v}");
        }
    }
}
