//! `kuro-vo.exe mcp [cổng]`: đường ống giữa Codex/Antigravity (MCP qua stdio) và máy chủ Kuro đang chạy (POST /api/mcp).
//! Không biết gì về công cụ hay lệnh cấm: mọi quyết định nằm ở server/kuro_mcp.py. Máy chủ không nghe thì bật chính tệp đó.

use crate::may_chu;
use serde_json::{json, Value};
use std::{
    env, io::{self, BufRead, BufReader, Read, Write}, net::{SocketAddr, TcpStream}, os::windows::process::CommandExt, path::Path,
    process::{Child, ChildStdin, Command, Stdio}, thread::{self, JoinHandle}, time::Duration,
};

enum Hong {
    ChuaNhan,      // máy chủ chưa hề nhận việc: giao cho Python an toàn
    DoDang,        // đã gửi mà không có câu trả lời: việc có thể đã chạy, không được tự gọi lại
}

struct Python { vao: ChildStdin, con: Child, ong: JoinHandle<()> }

pub fn chay(goc: &Path, cong: Option<u16>) {
    let cong = cong.unwrap_or_else(|| may_chu::cong(goc));
    let noi = env::current_dir().map(|d| d.to_string_lossy().into_owned()).unwrap_or_default();
    let mut chao: Vec<String> = Vec::new();        // lời chào đã qua máy chủ, phải nói lại nếu đổi sang Python giữa chừng
    let mut python: Option<Python> = None;
    for dong in io::stdin().lock().lines() {
        let Ok(dong) = dong else { break };
        if dong.trim().is_empty() {
            continue;
        }
        if python.is_none() {
            let tin: Value = serde_json::from_str(&dong).unwrap_or_default();
            let viec = tin["method"].as_str().unwrap_or_default();
            match gui(cong, &noi, &dong, viec == "tools/call") {
                Ok(tra) => {
                    if tra != "null" && !noi_ra(&tra) {
                        break;
                    }
                    if matches!(viec, "initialize" | "notifications/initialized") {
                        chao.push(dong);
                    }
                    continue;
                }
                Err(Hong::DoDang) => {
                    let loi = "Kuro không trả lời giữa chừng. Lệnh có thể đã chạy: kiểm tra kết quả trước khi gọi lại.";
                    if !noi_ra(&json!({"jsonrpc": "2.0", "id": tin["id"], "error": {"code": -32603, "message": loi}}).to_string()) {
                        break;
                    }
                    continue;
                }
                Err(Hong::ChuaNhan) => python = bat_python(goc, &chao).ok(),
            }
        }
        let Some(p) = &mut python else { std::process::exit(1) };
        if writeln!(p.vao, "{dong}").is_err() {
            break;
        }
    }
    if let Some(Python { vao, mut con, ong }) = python {
        drop(vao);     // hết đầu vào: Python làm nốt rồi tự thoát
        let _ = con.wait();
        let _ = ong.join();
    }
}

fn noi_ra(dong: &str) -> bool {
    let mut ra = io::stdout().lock();
    writeln!(ra, "{dong}").and_then(|_| ra.flush()).is_ok()
}

fn gui(cong: u16, noi: &str, dong: &str, la_goi: bool) -> Result<String, Hong> {
    let mut s = TcpStream::connect_timeout(&SocketAddr::from(([127, 0, 0, 1], cong)), Duration::from_millis(300)).map_err(|_| Hong::ChuaNhan)?;
    // Công cụ có hạn giờ riêng ở máy chủ. Việc còn lại phải xong ngay, và hỏi lại Python cũng không hại gì
    let _ = s.set_read_timeout((!la_goi).then_some(Duration::from_secs(15)));
    let hong = |_| if la_goi { Hong::DoDang } else { Hong::ChuaNhan };
    let than = format!("{{\"thu_muc\":{},\"tin\":{dong}}}", json!(noi));
    write!(s, "POST /api/mcp HTTP/1.0\r\nHost: 127.0.0.1:{cong}\r\nContent-Type: application/json\r\nContent-Length: {}\r\n\r\n{than}", than.len())
        .map_err(hong)?;
    let mut tra = Vec::new();
    s.read_to_end(&mut tra).map_err(hong)?;
    tach(&tra, la_goi)
}

fn tach(tra: &[u8], la_goi: bool) -> Result<String, Hong> {
    let tra = String::from_utf8_lossy(tra);
    let (dau, than) = tra.split_once("\r\n\r\n").unwrap_or((&tra, ""));
    let dai = dau.lines().filter_map(|d| d.split_once(':')).find(|(k, _)| k.eq_ignore_ascii_case("content-length")).and_then(|(_, v)| v.trim().parse().ok());
    match dau.split(' ').nth(1) {
        Some("200") if dai == Some(than.len()) => Ok(than.to_string()),
        Some(ma) if ma.starts_with('4') => Err(Hong::ChuaNhan),    // bản Kuro cũ chưa có /api/mcp, hoặc từ chối: chưa chạy gì
        _ => Err(if la_goi { Hong::DoDang } else { Hong::ChuaNhan }),
    }
}

fn bat_python(goc: &Path, chao: &[String]) -> io::Result<Python> {
    let mut con = Command::new(goc.join(".venv/Scripts/python.exe")).arg(goc.join("server/kuro_mcp.py"))
        .stdin(Stdio::piped()).stdout(Stdio::piped()).creation_flags(0x0800_0000)   // CREATE_NO_WINDOW
        .spawn()?;
    let (mut vao, ra) = (con.stdin.take().unwrap(), con.stdout.take().unwrap());
    let mut ra = BufReader::new(ra);
    for (i, d) in chao.iter().enumerate() {
        writeln!(vao, "{d}")?;
        if i == 0 {
            ra.read_line(&mut String::new())?;     // câu chào lại của Python: AI đã nhận câu của máy chủ rồi
        }
    }
    let ong = thread::spawn(move || {
        let _ = io::copy(&mut ra, &mut io::stdout());
    });
    Ok(Python { vao, con, ong })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn doc_cau_tra_loi() {
        assert!(matches!(tach(b"HTTP/1.1 200 OK\r\ncontent-length: 2\r\n\r\n{}", true), Ok(t) if t == "{}"));
        assert!(matches!(tach(b"HTTP/1.1 200 OK\r\ncontent-length: 9\r\n\r\n{}", true), Err(Hong::DoDang)));     // đứt giữa chừng
        assert!(matches!(tach(b"HTTP/1.1 404 Not Found\r\n\r\n", true), Err(Hong::ChuaNhan)));
        assert!(matches!(tach(b"HTTP/1.1 500 Internal\r\n\r\n", true), Err(Hong::DoDang)));
        assert!(matches!(tach(b"", true), Err(Hong::DoDang)));
        assert!(matches!(tach(b"", false), Err(Hong::ChuaNhan)));
    }
}
