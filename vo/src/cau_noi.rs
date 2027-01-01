//! Cầu nối trang - vỏ: trang gọi `window.pywebview.api.<lệnh>()` y như ở vỏ Python nên không phải sửa trang.
//! `get_clipboard_files` KHÔNG khai báo: trang tự hỏi máy chủ `/api/clipboard/files`, cùng một hàm Python.

use serde_json::Value;

#[derive(Debug, PartialEq)]
pub enum Lenh {
    Mau(String), ChonThuMuc(String), TaiLai(bool),
    CheDo { nho: bool, go: bool }, HoiCheDo, Keo, DoiCo(String), TuMo(bool, Option<f64>),
    PetTrangThai(String), PetKhung(i32, i32, Value), PetDongTac(String), PetHien(Option<bool>),
    PetBongBong { png: String, w: i32, h: i32, ms: u32 },
}

/// Địa chỉ này có thuộc đúng máy chủ Kuro không (so cả cổng, không so tiền tố suông).
pub fn cua_kuro(dia_chi: &str, cong: u16) -> bool {
    dia_chi.strip_prefix(&format!("http://127.0.0.1:{cong}")).is_some_and(|d| d.is_empty() || d.starts_with(['/', '?', '#']))
}

/// Tin từ trang: JSON [số, tên lệnh, tham số...]. Thiếu tham số thì lấy mặc định như hàm cùng tên trong app_desktop.py.
pub fn doc(tin: &str) -> Option<(u32, Lenh)> {
    let mut t: Value = serde_json::from_str(tin).ok()?;
    let khung = if t[1] == "pet_khung" { t.get_mut(4).map(Value::take).unwrap_or_default() } else { Value::Null };     // tới 14 MB: chuyển, không chép
    let chu = |i: usize, mac: &str| t[i].as_str().unwrap_or(mac).to_string();
    let so = |i: usize| t[i].as_i64().and_then(|n| i32::try_from(n).ok()).unwrap_or(0);
    let dung = |i: usize, mac: bool| t[i].as_bool().unwrap_or(mac);
    Some((t[0].as_u64()?.try_into().ok()?, match t[1].as_str()? {
        "set_titlebar_theme" => Lenh::Mau(chu(2, "light")),
        "choose_folder" => Lenh::ChonThuMuc(chu(2, "")),
        "reload_app" => Lenh::TaiLai(dung(2, true)),
        "set_floating_mode" => Lenh::CheDo { nho: match chu(2, "full").as_str() { "mini" => true, "full" => false, _ => return None }, go: dung(3, false) },
        "get_floating_state" => Lenh::HoiCheDo,
        "start_window_drag" => Lenh::Keo,
        "start_window_resize" => Lenh::DoiCo(chu(2, "bottom-right")),
        "set_floating_auto_dim" => Lenh::TuMo(dung(2, true), t[3].as_f64()),
        "pet_trang_thai" => Lenh::PetTrangThai(chu(2, "ranh")),
        "pet_khung" => Lenh::PetKhung(so(2), so(3), khung),
        "pet_dong_tac" => Lenh::PetDongTac(chu(2, "")),
        "pet_bong_bong" => Lenh::PetBongBong { png: chu(2, ""), w: so(3), h: so(4), ms: t[5].as_f64().unwrap_or(8000.0) as u32 },
        "pet_hien" => Lenh::PetHien(t[2].as_bool()),
        _ => return None,
    }))
}

pub fn tra(so: u32, gt: Value) -> String {
    format!("window.__kuroTra({so},{gt})")
}

pub fn kich_ban(cong: u16) -> String {
    r##"(() => {
  if (location.origin !== "http://127.0.0.1:__CONG__") return;
  const cho = new Map(); let so = 0;
  const lenh = (ten) => (...gt) => new Promise((xong) => {
    cho.set(++so, xong);
    window.ipc.postMessage(JSON.stringify([so, ten, ...gt]));
  });
  window.__kuroTra = (n, gt) => { cho.get(n)?.(gt); cho.delete(n); };
  window.pywebview = { api: Object.fromEntries(["set_titlebar_theme", "choose_folder", "reload_app",
    "set_floating_mode", "get_floating_state", "start_window_drag", "start_window_resize", "set_floating_auto_dim",
    "pet_trang_thai", "pet_khung", "pet_dong_tac", "pet_bong_bong", "pet_hien",
  ].map((t) => [t, lenh(t)])) };
  addEventListener("load", () => dispatchEvent(new CustomEvent("pywebviewready")));
  // Vỏ tự trả trang (tra_trang.rs) nên trang có thể chạy trước khi máy chủ Python lên. Yêu cầu tới máy chủ thì vỏ tự
  // giữ lại rồi thả; riêng kết nối WebSocket trang phải tự chờ lời hứa này (app.js). Vỏ trả "1" là Python đã lên.
  // Vỏ không chặn được (Python trả 404) hay hỏi lỗi: coi như đã lên, để trang không bao giờ treo.
  window.__kuroCho = new Promise((xong) => {
    const thu = () => fetch("__HOI__", { cache: "no-store" }).then((r) => r.text(), () => "1")
      .then((t) => (t === "0" ? setTimeout(thu, 50) : xong()));
    thu();
  });
  const nhan = setTimeout(() => {
    const o = document.createElement("div");
    o.id = "kuro-cho-may-chu";
    o.textContent = "Kuro đang nạp dữ liệu...";
    o.style.cssText = "position:fixed;left:50%;top:14px;transform:translateX(-50%);z-index:99999;padding:8px 16px;" +
      "border-radius:999px;background:rgba(32,32,32,.92);color:white;font:13px 'Segoe UI',sans-serif;box-shadow:0 4px 16px rgba(0,0,0,.25)";
    (document.body || document.documentElement).appendChild(o);
  }, 1500);     // máy ấm thì Python lên trong khoảng 1 giây: không cần nháy nhãn
  window.__kuroCho.then(() => { clearTimeout(nhan); document.getElementById("kuro-cho-may-chu")?.remove(); });
})();"##.replace("__CONG__", &cong.to_string()).replace("__HOI__", crate::tra_trang::HOI_SAN_SANG)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn chi_nhan_trang_kuro() {
        for tot in ["http://127.0.0.1:7788", "http://127.0.0.1:7788/?theme=dark", "http://127.0.0.1:7788/api/x"] {
            assert!(cua_kuro(tot, 7788), "{tot}");
        }
        for xau in ["http://127.0.0.1:77880/", "http://127.0.0.1:7788.evil.com/", "http://127.0.0.1:7788@evil.com/",
                    "https://127.0.0.1:7788/", "http://localhost:7788/", "about:blank", "data:text/html,x"] {
            assert!(!cua_kuro(xau, 7788), "{xau}");
        }
    }

    #[test]
    fn doc_tin_cua_trang() {
        assert_eq!(doc(r#"[3,"choose_folder","D:\\Dự án"]"#), Some((3, Lenh::ChonThuMuc("D:\\Dự án".into()))));
        assert_eq!(doc(r#"[4,"reload_app"]"#), Some((4, Lenh::TaiLai(true))));
        assert_eq!(doc(r#"[5,"reload_app",false]"#), Some((5, Lenh::TaiLai(false))));
        assert_eq!(doc(r#"[6,"set_floating_mode","mini",true]"#), Some((6, Lenh::CheDo { nho: true, go: true })));
        assert_eq!(doc(r#"[7,"set_floating_auto_dim",false,1]"#), Some((7, Lenh::TuMo(false, Some(1.0)))));
        assert_eq!(doc(r#"[8,"pet_khung",90,90,{"ranh":[]}]"#), Some((8, Lenh::PetKhung(90, 90, serde_json::json!({"ranh": []})))));
        assert_eq!(doc(r#"[9,"pet_khung"]"#), Some((9, Lenh::PetKhung(0, 0, Value::Null))));
        assert_eq!(doc(r#"[10,"pet_bong_bong","AA",5,6]"#), Some((10, Lenh::PetBongBong { png: "AA".into(), w: 5, h: 6, ms: 8000 })));
        assert_eq!((doc(r#"[11,"pet_hien",null]"#), doc(r#"[12,"pet_hien",false]"#)), (Some((11, Lenh::PetHien(None))), Some((12, Lenh::PetHien(Some(false))))));
        for xau in ["", "x", "{}", r#"["1","reload_app"]"#, r#"[1,"xoa_het"]"#, r#"[1]"#, r#"[1,"set_floating_mode","lạ"]"#] {
            assert_eq!(doc(xau), None, "{xau:?}");
        }
    }

    #[test]
    fn chu_tra_ve_la_chuoi_js() {
        assert_eq!(tra(1, "D:\\Dự \"A\"\n".into()), r#"window.__kuroTra(1,"D:\\Dự \"A\"\n")"#);
    }
}
