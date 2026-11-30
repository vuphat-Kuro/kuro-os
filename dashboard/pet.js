// Kuro pet (specs/004, 005): dựng sẵn khung hình của pet rồi gửi cho app_desktop.py. Python hiện chúng trên cửa sổ
// phân lớp của Windows (UpdateLayeredWindow): trong suốt từng điểm ảnh, viền mượt, chỗ trong suốt cho chuột bấm xuyên.
// Không dùng cửa sổ WebView2 cho pet: đo 2026-11-30, WebView2 vẽ bằng DirectComposition, Windows không cắt lớp đó
// theo SetWindowRgn nên luôn còn khung tối quanh pet.
// Hình: bộ 9 trạng thái anh Nghĩa vẽ (kuro_os_pet_assets, 512x512 nền trong suốt) chép vào dashboard/pet/<trạng thái>.webp.
(function () {
  const GOC = 150;   // = PET_W = PET_H trong app_desktop.py (px CSS, cỡ mức 3); cử động dưới đây tính theo đơn vị này

  // Trạng thái pet (app_desktop.py) -> hình
  const ANH = {
    ranh: "idle", nghi: "thinking", lam: "working", viet: "replying", tin_moi: "success", lo: "error",
    ngu: "sleeping", nghe: "connecting", keo: "idle", an: "updating",
    vay: "replying", nhay: "success", ngo: "idle", yeu: "replying",   // động tác một lần khi rảnh lâu
    noi: "connecting",                                                // đang điều khiển AutoCAD/Revit (specs/006)
    nhac: "idle", cap_nhat: "updating", ket_noi: "connecting",        // nhắc việc (đồng hồ), có bản mới, kiểm tra kết nối
  };
  // Cử động: mỗi khung [dx, dy, góc (độ), co giãn], ms mỗi khung
  const DONG = {
    ranh: { ms: 360, f: [[0, 0], [0, -1], [0, -2], [0, -1.2], [0, 0], [0, 0, 0, 1.01]] },
    ngu: { ms: 800, f: [[0, 0], [0, 0.8], [0, 1.4], [0, 0.8]] },
    nghi: { ms: 420, f: [[0, 0, -2], [0, -1, 0], [0, 0, 2], [0, -1, 0]] },
    lam: { ms: 240, f: [[0, 0], [0, -0.9], [0, 0], [0, -0.9]] },
    viet: { ms: 260, f: [[0, 0, 0, 1], [0, -1, 0, 1.015], [0, 0, 0, 1], [0, -1, 0, 1.015]] },
    tin_moi: { ms: 300, f: [[0, 0], [0, -2.5], [0, 0], [0, -1.2]] },
    lo: { ms: 110, f: [[-1.5, 0], [1.5, 0], [-1.5, 0], [1.5, 0], [0, 0], [0, 0], [0, 0], [0, 0]] },
    nghe: { ms: 320, f: [[0, 0, -1], [0, -1, 0], [0, 0, 1], [0, -1, 0]] },
    keo: { ms: 110, f: [[-2, 0, -5], [2, 0, 5]] },
    an: { ms: 200, f: [[0, 0, 0, 1], [0, 0, 0, 1.06], [0, 0, 0, 0.97], [0, 0, 0, 1.04], [0, -2], [0, 0]] },
    vay: { ms: 170, f: [[0, 0, -3], [0, -1, 3], [0, 0, -3], [0, -1, 3], [0, 0, -3], [0, 0, 0]] },
    nhay: { ms: 130, f: [[0, 1, 0, 0.97], [0, -7], [0, -12], [0, -7], [0, 1, 0, 0.97], [0, 0]] },
    ngo: { ms: 340, f: [[-2, 0, -3], [-2, 0, -3], [0, 0, 0], [2, 0, 3], [2, 0, 3], [0, 0, 0]] },
    yeu: { ms: 260, f: [[0, 0, 0, 1], [0, -1, 0, 1.04], [0, 0, 0, 1], [0, -1, 0, 1.04]] },
    noi: { ms: 300, f: [[0, 0, -1], [0, -1, 0], [0, 0, 1], [0, -1, 0]] },
    nhac: { ms: 120, f: [[0, -4, -4], [0, -6, 4], [0, -4, -4], [0, -6, 4], [0, -2, -3], [0, -3, 3], [0, 0, 0], [0, 0, 0],
                         [0, -4, -4], [0, -6, 4], [0, -4, -4], [0, -6, 4], [0, 0, 0]] },
    cap_nhat: { ms: 260, f: [[0, 0], [0, -2], [0, 0, 0, 1.03], [0, -2], [0, 0], [0, -2], [0, 0, 0, 1.03], [0, 0]] },
    ket_noi: { ms: 260, f: [[0, 0, -1], [0, -1, 0], [0, 0, 1], [0, -1, 0], [0, 0, -1], [0, 0, 0]] },
  };

  async function taiAnh() {
    const ra = {};
    await Promise.all([...new Set(Object.values(ANH))].map(async (ten) => {
      const img = new Image();
      img.src = `/pet/${ten}.webp?v=1`;
      try { await img.decode(); ra[ten] = img; } catch (_) { /* thiếu tệp: dùng idle */ }
    }));
    return ra.idle ? ra : null;
  }

  function sangPng(c) {
    return c.toDataURL("image/png").split(",")[1];
  }

  function dungKhung(anh, w, h) {
    const ra = {}, k = w / GOC;
    for (const [tt, ten] of Object.entries(ANH)) {
      const img = anh[ten] || anh.idle, d = DONG[tt] || DONG.ranh;
      const s = (Math.min(w, h) * 0.94) / Math.max(img.width, img.height);   // chừa lề cho nhún, nghiêng
      ra[tt] = d.f.map(([dx, dy, goc = 0, cg = 1]) => {
        const c = document.createElement("canvas");
        c.width = w; c.height = h;
        const g = c.getContext("2d");
        g.imageSmoothingQuality = "high";
        g.translate(w / 2 + dx * k, h / 2 + dy * k);
        g.rotate((goc * Math.PI) / 180);
        g.scale(s * cg, s * cg);
        g.drawImage(img, -img.width / 2, -img.height / 2);
        return { ms: d.ms, png: sangPng(c) };
      });
    }
    return ra;
  }

  const api = () => window.pywebview && window.pywebview.api;

  // Python gọi khi tạo pet và khi phóng to/thu nhỏ: w, h là điểm ảnh thật của cửa sổ pet
  window.__petVeKhung = async function (w, h) {
    const a = api();
    if (!a || typeof a.pet_khung !== "function") return false;
    const anh = await taiAnh();
    if (!anh) return false;   // không tải được hình: không có pet, Kuro vẫn chạy
    await a.pet_khung(w, h, dungKhung(anh, w, h));
    return true;
  };

  // Bong bóng chữ cạnh pet (khi cửa sổ Kuro không được chọn): vẽ ra PNG, Python hiện trên cửa sổ phân lớp thứ hai
  // hanhDong: hàm chạy ở cửa sổ chính khi người dùng bấm bong bóng (mở phiên, gắn tệp, cập nhật...)
  window.__petBongBong = async function (chu, loai = "xong", ms = 8000, hanhDong = null) {
    const a = api();
    if (!a || typeof a.pet_bong_bong !== "function" || !chu) return false;
    window.__petBamBongBong = hanhDong;
    const k = window.devicePixelRatio || 1, toiDa = 250, dong = [];
    const c = document.createElement("canvas"), g = c.getContext("2d");
    const font = `600 ${13 * k}px "Segoe UI", Arial, sans-serif`;
    g.font = font;
    let cur = "";
    for (const tu of String(chu).replace(/\s+/g, " ").trim().split(" ")) {
      const thu = cur ? cur + " " + tu : tu;
      if (g.measureText(thu).width > toiDa * k && cur) { dong.push(cur); cur = tu; } else cur = thu;
      if (dong.length === 3) break;
    }
    if (dong.length < 3 && cur) dong.push(cur);
    if (dong.length === 3 && String(chu).length > dong.join(" ").length) dong[2] = dong[2].replace(/.{0,2}$/, "…");
    const dem = 10 * k, cao = 18 * k, duoi = 12 * k;
    const rong = Math.ceil(Math.max(...dong.map((d) => g.measureText(d).width)) + dem * 2 + 6 * k);
    c.width = rong + 4 * k; c.height = Math.ceil(dong.length * cao + dem * 2 + duoi + 4 * k);
    const vien = { xong: "#22c55e", loi: "#ef4444", canh: "#f59e0b" }[loai] || "#3d8bff";
    g.font = font;
    const x0 = 2 * k, y0 = 2 * k, w0 = rong, h0 = c.height - duoi - 4 * k, r = 12 * k;
    g.beginPath();
    g.roundRect(x0, y0, w0, h0, r);
    g.moveTo(w0 - 34 * k, y0 + h0); g.lineTo(w0 - 18 * k, y0 + h0 + duoi); g.lineTo(w0 - 20 * k, y0 + h0);
    g.fillStyle = "#ffffff"; g.fill();
    g.lineWidth = 2 * k; g.strokeStyle = vien; g.stroke();
    g.fillStyle = "#13203f"; g.textBaseline = "top";
    dong.forEach((d, i) => g.fillText(d, x0 + dem, y0 + dem + i * cao));
    return !!(await a.pet_bong_bong(sangPng(c), c.width, c.height, ms));   // false: pet chưa sẵn sàng hoặc đang ẩn
  };
})();
