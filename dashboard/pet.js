// Kuro pet (specs/004): vẽ sẵn các khung hình của pet từ hình vector rồi gửi cho app_desktop.py.
// Python hiện chúng trên một cửa sổ phân lớp của Windows (UpdateLayeredWindow): trong suốt từng điểm ảnh, viền mượt,
// chỗ trong suốt tự cho chuột bấm xuyên qua. Không dùng cửa sổ WebView2 cho pet: đo 2026-11-30, WebView2 vẽ bằng
// DirectComposition, Windows không cắt lớp đó theo SetWindowRgn nên luôn còn khung tối quanh pet.
(function () {
  const SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 140">
  <defs>
    <linearGradient id="mu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe169"/><stop offset=".6" stop-color="#f7bb12"/><stop offset="1" stop-color="#e09a00"/></linearGradient>
    <linearGradient id="vanh" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f7bb12"/><stop offset="1" stop-color="#c98200"/></linearGradient>
    <linearGradient id="vo" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".7" stop-color="#eef3fa"/><stop offset="1" stop-color="#c9d5e6"/></linearGradient>
    <linearGradient id="kinh" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#22386a"/><stop offset="1" stop-color="#091228"/></linearGradient>
    <radialGradient id="tai" cx=".4" cy=".35" r=".7"><stop offset="0" stop-color="#5aa2ff"/><stop offset="1" stop-color="#1a4fb8"/></radialGradient>
    <linearGradient id="bang" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2b4f92"/><stop offset="1" stop-color="#14264d"/></linearGradient>
    <filter id="sang" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  </defs>
  <g stroke="#0f1a33" stroke-width="3" stroke-linejoin="round">
    <rect x="41" y="122" width="16" height="12" rx="5" fill="#2f7de1"/>
    <rect x="63" y="122" width="16" height="12" rx="5" fill="#2f7de1"/>
    <rect x="34" y="96" width="52" height="32" rx="13" fill="url(#vo)"/>
    <path d="M38 108 C30 110 26 112 24 112" fill="none" stroke-width="9" stroke-linecap="round"/>
    <path d="M38 108 C30 110 26 112 24 112" fill="none" stroke="#e8eef7" stroke-width="5" stroke-linecap="round"/>
    <rect x="8" y="98" width="20" height="20" rx="7" fill="url(#vo)"/>
    <rect x="11" y="83" width="9" height="19" rx="4.5" fill="url(#vo)"/>
    <g transform="rotate(-8 98 114)">
      <rect x="82" y="96" width="32" height="30" rx="5" fill="url(#bang)"/>
      <rect x="86" y="100" width="24" height="20" rx="2" fill="#1d3c78" stroke="none"/>
    </g>
    <rect x="78" y="108" width="12" height="17" rx="6" fill="url(#vo)"/>
    <path d="M80 114 L88 114 M80 119 L88 119" stroke-width="1.6" stroke-linecap="round" fill="none"/>
    <circle cx="15" cy="70" r="12" fill="url(#tai)"/>
    <circle cx="105" cy="70" r="12" fill="url(#tai)"/>
    <rect x="15" y="42" width="90" height="58" rx="24" fill="url(#vo)"/>
    <path d="M17 46 C17 20 36 6 60 6 C84 6 103 20 103 46 Z" fill="url(#mu)"/>
    <rect x="8" y="41" width="104" height="10" rx="5" fill="url(#vanh)"/>
  </g>
  <path d="M54 8.5 C55 20 55 32 54.5 43 L65.5 43 C65 32 65 20 66 8.5 C62 7.6 58 7.6 54 8.5 Z" fill="#ffe680" opacity=".85"/>
  <path d="M27 38 C28 25 36 16 46 12" fill="none" stroke="#fff6c4" stroke-width="3.5" stroke-linecap="round" opacity=".9"/>
  <circle class="den-tai" cx="15" cy="70" r="5.5" fill="#bfe6ff"/>
  <circle class="den-tai" cx="105" cy="70" r="5.5" fill="#bfe6ff"/>
  <circle cx="60" cy="110" r="6" fill="#2f7de1" stroke="#0f1a33" stroke-width="2"/>
  <circle class="den-nguc" cx="60" cy="110" r="3.4" fill="#bfe6ff" filter="url(#sang)"/>
  <rect x="24" y="52" width="72" height="40" rx="17" fill="url(#kinh)" stroke="#0f1a33" stroke-width="2.5"/>
  <path d="M33 58 C39 55 46 54 52 54" fill="none" stroke="#ffffff" stroke-width="2.4" stroke-linecap="round" opacity=".28"/>
  <g filter="url(#sang)" fill="#62e3ff">
    <g class="nhom g-thuong"><rect x="41" y="61" width="10" height="15" rx="5"/><rect x="69" y="61" width="10" height="15" rx="5"/></g>
    <g class="nhom g-nhay"><rect x="41" y="61" width="10" height="15" rx="5"/><path d="M67 71 L74 64.5 L81 71" fill="none" stroke="#62e3ff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></g>
    <g class="nhom g-nghi"><rect x="42" y="64" width="9" height="12" rx="4.5"/><rect x="69" y="64" width="9" height="12" rx="4.5"/></g>
    <g class="nhom g-lam"><rect x="40" y="64" width="11" height="6" rx="3"/><rect x="68" y="64" width="11" height="6" rx="3"/></g>
    <path class="nhom g-cuoi" d="M53 81 Q60 87 67 81" fill="none" stroke="#62e3ff" stroke-width="3.2" stroke-linecap="round"/>
    <g class="nhom g-ba-cham"><circle cx="51" cy="84" r="2.3"/><circle cx="60" cy="84" r="2.3"/><circle cx="69" cy="84" r="2.3"/></g>
    <path class="nhom g-mieng-thang" d="M55 84 L65 84" fill="none" stroke="#62e3ff" stroke-width="3.2" stroke-linecap="round"/>
    <ellipse class="nhom g-noi" cx="60" cy="84" rx="5" ry="3.2"/>
  </g>
  <g class="nhom g-dong" transform="rotate(-8 98 114)" fill="#9fe3ff">
    <rect x="89" y="104" width="16" height="2.6" rx="1.2"/>
    <rect x="89" y="109" width="11" height="2.6" rx="1.2"/>
    <rect x="89" y="114" width="14" height="2.6" rx="1.2"/>
  </g>
</svg>`;

  // Khung hình từng trạng thái: ms = thời gian hiện, hien = nhóm hiện, mat = dời mắt [x, y], cham = chấm sáng thứ mấy,
  // dong = độ dài 3 dòng chữ trên bảng (0-1), noi = co giãn miệng [x, y], chop = nhắm mắt, tai/nguc = độ sáng đèn.
  const T = ["g-thuong", "g-cuoi"];
  const KHUNG = {
    ranh: [
      { ms: 1500, hien: T, tai: 1 }, { ms: 1500, hien: T, tai: 0.5 }, { ms: 1100, hien: T, tai: 1 },
      { ms: 140, hien: T, tai: 1, chop: true },
    ],
    tin_moi: [{ ms: 800, hien: ["g-nhay", "g-cuoi"], tai: 1 }, { ms: 800, hien: ["g-nhay", "g-cuoi"], tai: 0.45 }],
    nghi: [[-5, -4, 0], [-5, -4, 1], [5, -5, 2], [5, -5, 0], [1, -7, 1], [1, -7, 2]].map(([x, y, c], i) =>
      ({ ms: 420, hien: ["g-nghi", "g-ba-cham"], mat: [x, y], cham: c, tai: i % 2 ? 0.6 : 1 })),
    lam: [[0.4, 0, 0], [1, 0, 0], [1, 0.5, 0], [1, 1, 0], [1, 1, 0.6], [1, 1, 1]].map((d, i) =>
      ({ ms: 300, hien: ["g-lam", "g-dong", "g-mieng-thang"], mat: i % 3 === 2 ? [7, 6] : [5, 5], dong: d,
         nguc: i % 2 ? 0.25 : 1, tai: i % 2 ? 0.5 : 1 })),
    viet: [[1, 0.35], [0.85, 1], [0.7, 0.6]].map((n, i) =>
      ({ ms: 170, hien: ["g-thuong", "g-noi"], noi: n, tai: i === 1 ? 0.6 : 1 })),
  };

  function dungKhung(goc, k) {
    const s = goc.cloneNode(true);
    s.querySelectorAll(".nhom").forEach((g) => {
      if (!k.hien.some((c) => g.classList.contains(c))) g.remove();
    });
    s.querySelectorAll(".den-tai").forEach((e) => e.setAttribute("opacity", k.tai ?? 1));
    s.querySelectorAll(".den-nguc").forEach((e) => e.setAttribute("opacity", k.nguc ?? 1));
    if (k.chop) s.querySelectorAll(".g-thuong").forEach((g) => g.setAttribute("transform", "translate(0 69) scale(1 .12) translate(0 -69)"));
    if (k.mat) s.querySelectorAll(".g-nghi, .g-lam").forEach((g) => g.setAttribute("transform", `translate(${k.mat[0]} ${k.mat[1]})`));
    if (k.cham !== undefined) s.querySelectorAll(".g-ba-cham circle").forEach((c, i) => c.setAttribute("opacity", i === k.cham ? 1 : 0.25));
    if (k.dong) s.querySelectorAll(".g-dong rect").forEach((r, i) => r.setAttribute("width", (+r.getAttribute("width") * k.dong[i]).toFixed(2)));
    if (k.noi) s.querySelectorAll(".g-noi").forEach((e) => { e.setAttribute("rx", 5 * k.noi[0]); e.setAttribute("ry", 3.2 * k.noi[1]); });
    return s;
  }

  async function veMot(svg, w, h) {
    svg.setAttribute("width", w);
    svg.setAttribute("height", h);
    const img = new Image();
    img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(svg));
    await img.decode();
    const c = document.createElement("canvas");
    c.width = w; c.height = h;
    c.getContext("2d").drawImage(img, 0, 0, w, h);
    return c.toDataURL("image/png").split(",")[1];
  }

  // Python gọi khi tạo pet và khi phóng to/thu nhỏ: w, h là điểm ảnh thật của cửa sổ pet
  window.__petVeKhung = async function (w, h) {
    const a = window.pywebview && window.pywebview.api;
    if (!a || typeof a.pet_khung !== "function") return false;
    const goc = new DOMParser().parseFromString(SVG, "image/svg+xml").documentElement;
    const ra = {};
    for (const [tt, ds] of Object.entries(KHUNG)) {
      ra[tt] = [];
      for (const k of ds) ra[tt].push({ ms: k.ms, png: await veMot(dungKhung(goc, k), w, h) });
    }
    await a.pet_khung(w, h, ra);
    return true;
  };
})();
