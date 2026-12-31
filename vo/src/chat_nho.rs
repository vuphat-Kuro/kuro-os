//! Chat nhỏ: phần tính toán và tệp cài đặt, không gọi Windows. Dùng chung state/floating_window.json với vỏ Python.
use crate::pet_viec::CaiPet;
use serde_json::{json, Value};
use std::{fs, path::PathBuf};

/// Khung cửa sổ tính cả viền, đơn vị điểm ảnh thật.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct O { pub x: i32, pub y: i32, pub w: i32, pub h: i32 }

/// Cỡ nhỏ nhất và cỡ mặc định (điểm ảnh ở màn hình 100%, nơi dùng tự nhân theo tỉ lệ màn hình).
pub const LON: ((f64, f64), (f64, f64)) = ((960.0, 620.0), (1340.0, 880.0));
pub const NHO: ((f64, f64), (f64, f64)) = ((310.0, 340.0), (370.0, 510.0));

pub struct CaiDat { tep: PathBuf, du: Value }

impl CaiDat {
    pub fn doc(tep: PathBuf) -> CaiDat {
        let du = fs::read(&tep).ok().and_then(|b| serde_json::from_slice(&b).ok()).filter(Value::is_object).unwrap_or_else(|| json!({}));
        CaiDat { tep, du }
    }

    /// Ghi cả tệp từ bản đang giữ: mục nào không đổi thì còn nguyên.
    fn ghi(&self) {
        let _ = fs::write(&self.tep, serde_json::to_vec_pretty(&self.du).unwrap_or_default());
    }

    pub fn khung(&self, nho: bool) -> Option<O> {
        let k = &self.du[ten(nho)];
        let so = |t: &str| k[t].as_i64().and_then(|v| i32::try_from(v).ok());
        Some(O { x: so("x")?, y: so("y")?, w: so("w")?, h: so("h")? })
    }

    pub fn dat_khung(&mut self, nho: bool, o: O) {
        self.du[ten(nho)] = json!({"x": o.x, "y": o.y, "w": o.w, "h": o.h});
        self.ghi();
    }

    pub fn pet(&self) -> CaiPet { CaiPet::doc(&self.du["pet"]) }

    pub fn dat_pet(&mut self, c: &CaiPet) {
        self.du["pet"] = c.ghi();
        self.ghi();
    }

    pub fn tu_mo(&self) -> bool { self.du["auto_dim"].as_bool().unwrap_or(true) }
    pub fn do_ro(&self) -> f64 { self.du["dim_opacity"].as_f64().unwrap_or(0.72).clamp(0.45, 1.0) }

    pub fn dat_mo(&mut self, bat: bool, do_ro: Option<f64>) {
        self.du["auto_dim"] = json!(bat);
        self.du["dim_opacity"] = json!(do_ro.map_or(self.do_ro(), |d| d.clamp(0.45, 1.0)));
        self.ghi();
    }
}

fn ten(nho: bool) -> &'static str { if nho { "mini" } else { "full" } }

/// Khung sẽ dùng: theo vị trí đã nhớ, chưa có thì chat nhỏ ở góc phải dưới, cửa sổ lớn ở giữa. `vung`: màn hình trừ thanh tác vụ.
pub fn dat_o(nho: bool, da_nho: Option<O>, vung: O, ti_le: f64) -> O {
    let ((nw, nh), (mw, mh)) = if nho { NHO } else { LON };
    let px = |v: f64| (v * ti_le).round() as i32;
    let o = da_nho.unwrap_or_else(|| {
        let (w, h, le) = (px(mw), px(mh), px(24.0));
        if nho { O { x: vung.x + vung.w - w - le, y: vung.y + vung.h - h - le, w, h } }
        else { O { x: vung.x + (vung.w - w) / 2, y: vung.y + (vung.h - h) / 2, w, h } }
    });
    let (w, h) = (o.w.max(px(nw)).min(vung.w), o.h.max(px(nh)).min(vung.h));
    O { x: o.x.min(vung.x + vung.w - w).max(vung.x), y: o.y.min(vung.y + vung.h - h).max(vung.y), w, h }
}

/// Độ rõ (0 - 255) ở nhịp kế tiếp: đi dần tới đích cho mượt.
pub fn buoc_mo(nay: u8, dich: u8) -> u8 {
    if nay.abs_diff(dich) <= 24 { dich } else if dich > nay { nay + 24 } else { nay - 24 }
}

#[cfg(test)]
mod tests {
    use super::*;
    const VUNG: O = O { x: 0, y: 0, w: 1920, h: 1040 };

    #[test]
    fn doc_ghi_chung_tep_voi_vo_python() {
        let tep = std::env::temp_dir().join(format!("kuro-chat-nho-{}.json", std::process::id()));
        fs::write(&tep, r#"{"full":{"x":659,"y":-5,"w":2010,"h":1320},"auto_dim":false,"dim_opacity":0.55,"pet":{"x":2415,"co":1}}"#).unwrap();
        let mut c = CaiDat::doc(tep.clone());
        assert_eq!(c.khung(false), Some(O { x: 659, y: -5, w: 2010, h: 1320 }));
        assert_eq!((c.khung(true), c.tu_mo(), c.do_ro()), (None, false, 0.55));
        c.dat_khung(true, O { x: 1, y: 2, w: 3, h: 4 });
        c.dat_mo(true, Some(0.1));
        let c = CaiDat::doc(tep.clone());
        assert_eq!((c.khung(true), c.tu_mo(), c.do_ro()), (Some(O { x: 1, y: 2, w: 3, h: 4 }), true, 0.45));
        assert_eq!(c.du["pet"], json!({"x": 2415, "co": 1}));     // không làm mất cài đặt của pet
        let mut c = c;
        c.dat_pet(&CaiPet { cho: Some((7, 8)), ..c.pet() });
        let c = CaiDat::doc(tep.clone());
        assert_eq!((c.pet(), c.khung(true)), (CaiPet { cho: Some((7, 8)), co: 1, hien: true }, Some(O { x: 1, y: 2, w: 3, h: 4 })));
        fs::write(&tep, "hỏng").unwrap();
        assert_eq!((CaiDat::doc(tep.clone()).khung(false), CaiDat::doc(tep.clone()).do_ro()), (None, 0.72));
        let _ = fs::remove_file(tep);
    }

    #[test]
    fn dat_o_trong_man_hinh() {
        assert_eq!(dat_o(true, None, VUNG, 1.0), O { x: 1526, y: 506, w: 370, h: 510 });
        assert_eq!(dat_o(false, None, VUNG, 1.0), O { x: 290, y: 80, w: 1340, h: 880 });
        // vị trí cũ ở màn hình phụ đã rút, và cỡ bé hơn mức nhỏ nhất
        assert_eq!(dat_o(true, Some(O { x: 5000, y: -900, w: 100, h: 600 }), VUNG, 1.0), O { x: 1610, y: 0, w: 310, h: 600 });
        // màn hình phụ bên trái (toạ độ âm), cửa sổ lớn hơn màn hình
        let trai = O { x: -1280, y: 0, w: 1280, h: 984 };
        assert_eq!(dat_o(false, Some(O { x: -2000, y: 50, w: 2010, h: 1320 }), trai, 1.0), O { x: -1280, y: 0, w: 1280, h: 984 });
        assert_eq!(dat_o(true, None, VUNG, 1.5).w, 555);
    }

    #[test]
    fn mo_dan() {
        assert_eq!((buoc_mo(255, 140), buoc_mo(150, 140), buoc_mo(140, 255), buoc_mo(250, 255)), (231, 140, 164, 255));
    }
}
