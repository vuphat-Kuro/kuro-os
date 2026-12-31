//! `kuro-vo.exe xep-phien`: luật chuyển phiên vào nhóm (specs/019-gom-nhom-phien). Nhóm là một phiên thường có phiên con.
//! Vào (stdin): `{"phien": [[mã, mã phiên mẹ, thư mục dự án], ...], "chuyen": [mã, ...], "vao": mã hoặc ""}`; "" = ra ngoài thành phiên rời.
//! Ra: `{"doi": [mã, ...]}` là các phiên cần đổi phiên mẹ, hoặc `{"loi": lý do}`. Không đụng cơ sở dữ liệu. Bên gọi: server/phien_con.py.

use serde::Deserialize;
use serde_json::json;
use std::{collections::{HashMap, HashSet}, io::Read};

#[derive(Deserialize)]
struct Vao { phien: Vec<(String, String, String)>, chuyen: Vec<String>, vao: String }

/// Cùng thư mục dù viết hoa, gạch chéo khác nhau (như khoaDuAn trong dashboard/app.js).
fn khoa(duong_dan: &str) -> String {
    duong_dan.replace('\\', "/").trim_end_matches('/').to_lowercase()
}

fn xep(v: &Vao) -> Result<Vec<&str>, String> {
    let cay: HashMap<&str, (&str, &str)> = v.phien.iter().map(|(ma, me, da)| (ma.as_str(), (me.as_str(), da.as_str()))).collect();
    // Các phiên đứng trên một phiên. Dữ liệu cũ lỡ có vòng thì dừng khi gặp lại
    let tren = |ma: &str| {
        let (mut ds, mut nay) = (HashSet::new(), ma);
        while let Some((me, _)) = cay.get(nay) {
            if me.is_empty() || !ds.insert(*me) {
                break;
            }
            nay = me;
        }
        ds
    };
    let chon: HashSet<&str> = v.chuyen.iter().map(String::as_str).collect();
    if chon.iter().any(|m| !cay.contains_key(m)) || !(v.vao.is_empty() || cay.contains_key(v.vao.as_str())) {
        return Err("Phiên không còn, tải lại danh sách rồi thử lại.".into());
    }
    if chon.contains(v.vao.as_str()) {
        return Err("Không chuyển một phiên vào chính nó được.".into());
    }
    if tren(&v.vao).iter().any(|m| chon.contains(m)) {
        return Err("Không chuyển phiên mẹ vào phiên con của nó được.".into());
    }
    let du_an = cay.get(v.vao.as_str()).map(|(_, da)| khoa(da));
    let mut doi = Vec::new();
    for ma in &v.chuyen {
        let (me, da) = cay[ma.as_str()];
        if du_an.as_ref().is_some_and(|d| *d != khoa(da)) {
            return Err("Chỉ gom được các phiên trong cùng một dự án.".into());
        }
        // Chọn cả mẹ lẫn con: chỉ chuyển mẹ, con đi theo
        if me != v.vao && !doi.contains(&ma.as_str()) && !tren(ma).iter().any(|m| m != ma && chon.contains(m)) {
            doi.push(ma.as_str());
        }
    }
    Ok(doi)
}

pub fn chay() -> Result<(), Box<dyn std::error::Error>> {
    let mut chu = String::new();
    std::io::stdin().read_to_string(&mut chu)?;
    let v: Vao = serde_json::from_str(&chu)?;
    println!("{}", match xep(&v) { Ok(doi) => json!({ "doi": doi }), Err(loi) => json!({ "loi": loi }) });
    Ok(())
}

#[cfg(test)]
mod kiem {
    use super::*;

    /// Cây: a > b > c; d, e rời; x ở dự án khác; v1 <-> v2 là vòng hỏng có sẵn.
    fn thu(chuyen: &[&str], vao: &str) -> String {
        let p = |m: &str, me: &str, da: &str| (m.to_string(), me.to_string(), da.to_string());
        let v = Vao {
            phien: vec![p("a", "", "D:\\Du An"), p("b", "a", "D:\\Du An"), p("c", "b", "D:\\Du An"), p("d", "", "d:/du an/"), p("e", "", "D:\\Du An"),
                        p("x", "", "D:\\Khac"), p("v1", "v2", "D:\\Du An"), p("v2", "v1", "D:\\Du An")],
            chuyen: chuyen.iter().map(|m| m.to_string()).collect(), vao: vao.into(),
        };
        xep(&v).map_or_else(|e| e, |d| d.join(","))
    }

    #[test]
    fn luat_xep() {
        for (chuyen, vao, dung) in [
            (&["d", "e"][..], "a", "d,e"), (&["c"], "", "c"), (&["c"], "a", "c"), (&["b"], "a", ""), (&["d"], "", ""), (&["b", "c"], "d", "b"), (&["c", "b"], "", "b"),
            (&["d", "d"], "a", "d"), (&["e"], "v1", "e"), (&["v1"], "", "v1"), (&[], "a", ""),
        ] {
            assert_eq!(thu(chuyen, vao), dung, "{chuyen:?} -> {vao}");
        }
        for (chuyen, vao, chu) in [(&["a"][..], "a", "chính nó"), (&["a"], "c", "phiên con của nó"), (&["d", "a"], "b", "phiên con của nó"), (&["x"], "a", "cùng một dự án"),
                                   (&["mat"], "a", "không còn"), (&["a"], "mat", "không còn"), (&["v1"], "v2", "phiên con của nó")] {
            assert!(thu(chuyen, vao).contains(chu), "{chuyen:?} -> {vao}: {}", thu(chuyen, vao));
        }
    }
}
