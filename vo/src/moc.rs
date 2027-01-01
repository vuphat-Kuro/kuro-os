//! Mốc thời gian của mỗi lần mở Kuro, ghi một dòng vào state/vo-khoi-dong.log để biết chậm ở đâu (specs/021, Y7).
use std::{fs, path::PathBuf, time::{SystemTime, UNIX_EPOCH}};
use windows::Win32::System::SystemInformation::GetLocalTime;

const GIU: usize = 200;     // số lần mở gần nhất còn giữ trong tệp

pub fn ms() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |t| t.as_millis() as u64)
}

/// Ngày giờ của máy, để ghi nhật ký.
pub fn luc() -> String {
    let g = unsafe { GetLocalTime() };
    format!("{:04}-{:02}-{:02} {:02}:{:02}:{:02}", g.wYear, g.wMonth, g.wDay, g.wHour, g.wMinute, g.wSecond)
}

/// Mọi mốc là số mili giây tính từ `goc`: lúc bấm biểu tượng (`kuro-vo.exe mo` đặt KURO_T0), không có thì lúc vỏ chạy.
pub struct Moc {
    tep: PathBuf, goc: u64, tu_bam: bool, vo: u64,
    pub cua_so: Option<u64>, pub trang: Option<u64>, pub python: Option<u64>,
    pub som: bool, da_ghi: bool,
}

impl Moc {
    pub fn bat_dau(tep: PathBuf) -> Moc {
        let nay = ms();
        let bam = std::env::var("KURO_T0").ok().and_then(|v| v.parse::<u64>().ok()).filter(|b| *b <= nay && nay - b < 60_000);
        Moc { tep, goc: bam.unwrap_or(nay), tu_bam: bam.is_some(), vo: nay - bam.unwrap_or(nay), cua_so: None, trang: None, python: None, som: false, da_ghi: false }
    }

    pub fn qua(&self) -> u64 {
        ms().saturating_sub(self.goc)
    }

    /// Ghi dòng của lần mở này, một lần: khi đã có cả trang lẫn Python, hoặc khi máy chủ hỏng (`hong`).
    pub fn ghi(&mut self, hong: bool) {
        if self.da_ghi || !(hong || (self.trang.is_some() && self.python.is_some())) { return }
        self.da_ghi = true;
        let cu = fs::read_to_string(&self.tep).unwrap_or_default();
        let mut dong: Vec<&str> = cu.lines().collect();
        let moi = self.dong(&luc(), hong);
        dong.push(&moi);
        let _ = fs::write(&self.tep, dong[dong.len().saturating_sub(GIU)..].join("\n") + "\n");
    }

    fn dong(&self, luc: &str, hong: bool) -> String {
        let so = |m: Option<u64>| m.map_or("chưa".to_string(), |v| v.to_string());
        let dung = match (self.trang, self.python) { (Some(t), Some(p)) if !hong => t.max(p).to_string(), _ => "HỎNG".into() };
        format!("{luc} | vỏ chạy {} | cửa sổ {} | trang xong {} | Python lên {} | dùng được {dung} (ms, tính từ {}) | {}",
            self.vo, so(self.cua_so), so(self.trang), so(self.python),
            if self.tu_bam { "lúc bấm biểu tượng" } else { "lúc vỏ chạy" },
            if self.som { "vỏ tự trả trang" } else { "chờ Python rồi mới tải trang" })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn moc(trang: Option<u64>, python: Option<u64>) -> Moc {
        Moc { tep: PathBuf::new(), goc: 0, tu_bam: true, vo: 40, cua_so: Some(300), trang, python, som: true, da_ghi: false }
    }

    #[test]
    fn dong_nhat_ky() {
        assert_eq!(moc(Some(700), Some(9000)).dong("2027-01-01 08:00:00", false),
            "2027-01-01 08:00:00 | vỏ chạy 40 | cửa sổ 300 | trang xong 700 | Python lên 9000 | dùng được 9000 (ms, tính từ lúc bấm biểu tượng) | vỏ tự trả trang");
        let hong = moc(Some(700), None).dong("x", true);
        assert!(hong.contains("Python lên chưa") && hong.contains("dùng được HỎNG"), "{hong}");
    }

    #[test]
    fn chi_giu_cac_lan_gan_nhat() {
        let tep = std::env::temp_dir().join(format!("kuro-moc-{}.log", std::process::id()));
        fs::write(&tep, "cu\n".repeat(GIU + 50)).unwrap();
        let mut m = Moc { tep: tep.clone(), ..moc(Some(1), Some(2)) };
        m.ghi(false);
        m.ghi(false);      // lần hai không ghi thêm
        let chu = fs::read_to_string(&tep).unwrap();
        assert_eq!(chu.lines().count(), GIU);
        assert!(chu.lines().last().unwrap().contains("dùng được 2"));
        let _ = fs::remove_file(tep);
    }
}
