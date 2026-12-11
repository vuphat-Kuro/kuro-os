// App Bộ não (specs/009): HUD tối kiểu "Knowledge Engine" - mạng tri thức 3D/2D, 8 ô số liệu THẬT của não Kuro.
// Dữ liệu: /api/bo-nao/{kho hoặc kho1,kho2}/phan-tich (server/bo_nao.py) + /api/bo-nao/nhat-ky. Đọc/sửa ghi chú: so-tay.js (__soTayMo).
(() => {
  const el = (id) => document.getElementById(id);
  const FG3 = "https://cdn.jsdelivr.net/npm/3d-force-graph@1.80.2/dist/3d-force-graph.min.js";   // MIT, ghim bản
  const FG2 = "https://cdn.jsdelivr.net/npm/force-graph@1.52.0/dist/force-graph.min.js";
  const MAU = ["#ff4d6d", "#22d3ee", "#f5b942", "#a78bfa", "#34d399", "#f472b6", "#60a5fa", "#fb923c"];
  const NHAN = { ghi_nho: "GHI NHỚ", tu_hoc: "TỰ HỌC", sua: "SỬA", bo: "BỎ" };
  // B.kho: một id ("nao") hoặc nhiều id cách dấu phẩy -> một mạng gộp; khi gộp, id nút là "<kho>:<path>"
  const B = { kho: localStorage.getItem("kuroBoNaoKho") || "nao", ds: [], a: null, nk: [], g: null, ba: null, loc: null,
              chon: null, xoay: true, nghiXoay: 0, raf: 0, goc: 0,
              // sinh động: nút sáng (id -> hết hạn ms), đệm nút giữ vị trí khi lọc thời gian, mốc thời gian đang xem
              sang: new Map(), sangNhan: new Map(), cache: new Map(), tl: null, tlChay: 0, songTu: null, canVua: false, traLoi: "", henTraLoi: 0 };
  try { B.ba = localStorage.getItem("kuroBoNao2D") === "1" ? false : null; } catch (_) {}
  const yenTinh = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  window.__boNao = B;   // soát lỗi từ DevTools

  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const so = (n) => (n >= 1e6 ? (n / 1e6).toFixed(1) + "M" : n >= 1e3 ? (n / 1e3).toFixed(1) + "k" : String(n));
  const gio = (ts) => { const d = new Date(ts * 1000); return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`; };
  const truoc = (ts) => { const s = Date.now() / 1000 - ts; return s < 3600 ? `${Math.max(1, Math.round(s / 60))}p` : s < 86400 ? `${Math.round(s / 3600)}h` : `${Math.round(s / 86400)}d`; };
  const api = async (u, o) => {
    const r = await fetch(u, o);
    const d = await r.json().catch(() => null);
    // 404/405 chữ mặc định Starlette = máy chủ Python còn chạy mã cũ (chưa khởi động lại sau cập nhật), xem so-tay.js
    const cu = (r.status === 404 || r.status === 405) && (!d || d.detail === "Not Found" || d.detail === "Method Not Allowed");
    if (!r.ok) throw new Error(cu ? window.KURO_CAN_KHOI_DONG_LAI : (d && d.detail) || `Lỗi ${r.status}`);
    return d || {};
  };
  const coWebGL = () => { try { return !!document.createElement("canvas").getContext("webgl"); } catch (_) { return false; } };
  const nap = (src, ten) => (window[ten] ? Promise.resolve() : new Promise((ok, loi) => {
    const s = document.createElement("script"); s.src = src; s.onload = ok;
    s.onerror = () => loi(new Error("Không tải được thư viện mạng (cần mạng lần đầu)."));
    document.head.appendChild(s);
  }));

  function mauCum(c) { return c >= 0 ? MAU[c % MAU.length] : "#8b93a1"; }
  const gop = () => B.kho.includes(",");
  const tach = (id) => { const i = gop() ? String(id).indexOf(":") : -1; return i < 0 ? [B.kho, id] : [id.slice(0, i), id.slice(i + 1)]; };
  const idNao = (path, kho) => (gop() ? `${kho || "nao"}:${path}` : path);   // đường dẫn của não -> id nút trong mạng đang xem
  const mauKho = (k) => MAU[Math.max(0, B.ds.findIndex((x) => x.id === k)) % MAU.length];
  const moGhiChu = (id) => { if (!window.__soTayMo) return; const [k, p] = id ? tach(id) : [B.kho.split(",")[0], null]; window.__soTayMo(k, p); };

  // ---------- đầu + ống quy trình ----------
  function veDau() {
    const a = B.a, homNay = new Date().setHours(0, 0, 0, 0) / 1000;
    const nho = B.nk.filter((x) => x.loai === "ghi_nho" && x.t >= homNay).length;
    el("bn-phu").textContent = `${a.goc} · ${a.ghi_chu.length} GHI CHÚ · ${a.canh.length + a.ngam.length} LIÊN KẾT`;
    const o = [["GHI CHÚ", a.ghi_chu.length], ["LIÊN KẾT", a.canh.length], ["NGẦM", a.ngam.length],
               ...(gop() ? [["CHÉO KHO", a.ngam.filter((x) => x.cheo).length, "vang"]] : []), ["CỤM", a.cum.length],
               ["NHỚ HÔM NAY", nho, "vang"], [gop() ? "CẢ MẠNG" : "CẢ NÃO", "~" + so(a.token.ca_nao) + " tk"],
               ["NẠP / LƯỢT", a.token.nap_nguyen ? "~" + so(a.token.memory_md) + " tk" : "≤" + so(a.token.theo_cau_hoi) + " tk"]];
    el("bn-so").innerHTML = o.map(([t, v, c]) => `<div><small>${t}</small><b class="${c || ""}">${esc(v)}</b></div>`).join("");
    el("bn-buoc-nho").textContent = `${B.nk.filter((x) => x.loai === "ghi_nho").length} lần`;
    el("bn-buoc-hoc").textContent = a.tu_hoc.gio && a.tu_hoc.gio !== "0" ? a.tu_hoc.gio : "tắt";
    const cuoi = B.nk[B.nk.length - 1];
    document.querySelectorAll(".bn-buoc").forEach((s) => s.classList.toggle("on",
      cuoi ? (s.dataset.b === cuoi.loai || (s.dataset.b === "ghi_nho" && ["sua", "bo"].includes(cuoi.loai))) : s.dataset.b === "doc"));
    if (a.bo_qua && a.bo_qua.length) { el("bn-lenh").textContent = "> bỏ qua: " + a.bo_qua.map((x) => x.ly_do).join(" · "); }
    else el("bn-lenh").textContent = cuoi ? `> ${cuoi.loai} ${cuoi.path || (cuoi.loai === "tu_hoc" ? `${cuoi.ngay} · ${cuoi.ky_uc || 0} ký ức, ${cuoi.bai_hoc || 0} bài học` : "")}`
                                     : "> sẵn sàng · chưa có hoạt động";
    el("bn-goc-trai").textContent = `${(B.ba ? "3D" : "2D")} · ${a.ghi_chu.length} NÚT · ${a.canh.length + a.ngam.length} CẠNH${B.loc != null ? " · LỌC CỤM " + (B.loc + 1) : ""}`;
  }

  // ---------- 8 ô ----------
  function dong(t, l, p, path) {
    return `<div class="bn-dong"${path ? ` data-p="${esc(path)}"` : ""}><span class="t">${esc(t)}</span>${l ? `<span class="l ${esc(l)}">${esc(NHAN[l] || l)}</span>` : ""}<span class="p">${esc(p)}</span></div>`;
  }
  function veO() {
    const a = B.a, ten = Object.fromEntries(a.ghi_chu.map((g) => [g.path, g]));
    el("bn-p1").innerHTML = B.nk.slice(-12).reverse().map((x) => dong(gio(x.t), x.loai,
      x.chu_de || x.path || (x.loai === "tu_hoc" ? `${x.ky_uc || 0} ký ức · ${x.bai_hoc || 0} bài học` : ""), x.path && x.loai !== "bo" ? idNao(x.path, x.kho) : null)).join("")
      || `<small>Chưa có hoạt động. AI gọi ghi_nho hoặc tự học 17:00 sẽ hiện ở đây.</small>`;
    const kyUc = a.ghi_chu.filter((g) => tach(g.path)[0] === "nao" && tach(g.path)[1].startsWith("memory/facts/")).sort((x, y) => y.sua - x.sua);
    el("bn-p2-so").textContent = `${kyUc.length} KÝ ỨC`;
    el("bn-p2").innerHTML = kyUc.slice(0, 10).map((g) => dong(truoc(g.sua), null, g.ten, g.path)).join("") || "<small>Trống.</small>";
    veO3();
    const bac = a.ghi_chu.map((g) => g.bac), max = Math.max(1, ...bac), dem = Array(Math.min(max, 12) + 1).fill(0);
    bac.forEach((b) => dem[Math.min(b, 12)]++);
    const dm = Math.max(...dem);
    el("bn-p4").innerHTML = `<div style="display:flex;gap:18px"><div><small>TRANG</small><div class="bn-lon">${a.ghi_chu.length}</div></div>
      <div><small>LIÊN KẾT</small><div class="bn-lon">${a.canh.length}</div></div><div><small>NGẦM</small><div class="bn-lon">${a.ngam.length}</div></div>
      <div><small>MỒ CÔI</small><div class="bn-lon">${a.mo_coi.length}</div></div></div>
      <div class="bn-cot" title="Phân bố số liên kết mỗi ghi chú (0 -> ${Math.min(max, 12)}+)">${dem.map((d) => `<i style="height:${Math.round(100 * d / dm)}%"></i>`).join("")}</div>`;
    el("bn-p5").innerHTML = a.nguon.length ? a.nguon.map((x) => dong(x.kb + "KB", null, "sources/" + x.path)).join("")
      : `<small>sources/ trống. Thả tài liệu gốc (PDF, tiêu chuẩn) vào brains/.../sources để Kuro đọc.</small>`;
    el("bn-p6").innerHTML = [...a.ghi_chu].sort((x, y) => y.sua - x.sua).slice(0, 10).map((g) => dong(truoc(g.sua), null, g.path, g.path)).join("");
    const tong = a.ghi_chu.length || 1;
    el("bn-p7").innerHTML = a.cum.map((c) => `<div class="bn-thanh${B.loc != null && B.loc !== c.id ? " tat" : ""}" data-cum="${c.id}" title="${esc(c.tam)}">
      <span class="bn-dong"><span class="p" style="color:${mauCum(c.id)}">● ${esc(c.ten)}</span></span>
      <i style="width:${Math.max(4, Math.round(70 * c.so / tong))}px;background:${mauCum(c.id)}"></i><span>${c.so}</span></div>`).join("")
      || "<small>Chưa đủ liên kết để chia cụm.</small>";
    const th = a.tu_hoc;
    el("bn-p8-trang").textContent = th.gio && th.gio !== "0" ? `HẰNG NGÀY ${th.gio}` : "ĐANG TẮT";
    el("bn-p8").innerHTML = th.ngay
      ? `${dong("LẦN CUỐI", null, `${th.ngay} ${th.luc || ""}`)}${dong("ĐÃ QUÉT", null, `${th.da_quet || 0} phiên chat`)}
         ${dong("ĐÃ GHI", null, `${th.ky_uc || 0} ký ức · ${th.bai_hoc || 0} bài học`)}${th.ngay ? dong("BÀI HỌC", null, `wiki/hoc/${th.ngay}.md`, idNao(`wiki/hoc/${th.ngay}.md`)) : ""}`
      : `<small>Chưa chạy lần nào. Kuro tự học lúc ${esc(th.gio || "17:00")} mỗi ngày có chat, hoặc bấm "Tự học ngay".</small>`;
  }
  function veO3() {
    const g = B.a && B.a.ghi_chu.find((x) => x.path === B.chon);
    if (!g) { el("bn-p3").innerHTML = "<small>Rê chuột hoặc bấm một chấm trên mạng.</small>"; return; }
    const ra = B.a.canh.filter((c) => c.tu === g.path).length, vao = B.a.canh.filter((c) => c.den === g.path).length;
    el("bn-p3").innerHTML = `<div class="bn-dong" style="color:#fff;font-weight:600">${esc(g.ten)}</div>${dong("PATH", null, g.path)}
      ${dong("CỤM", null, g.cum >= 0 ? (B.a.cum[g.cum] || {}).ten : "rời rạc")}${dong("LIÊN KẾT", null, `${vao} vào · ${ra} ra`)}
      ${dong("SỬA", null, new Date(g.sua * 1000).toLocaleString("vi-VN"))}${g.the.length ? dong("THẺ", null, g.the.map((t) => "#" + t).join(" ")) : ""}
      <div class="bn-dong" data-p="${esc(g.path)}" style="color:#f5b942">▸ Mở ghi chú</div>`;
  }

  // ---------- mạng ----------
  function duLieu() {
    const a = B.a, homNay = Date.now() / 1000 - 86400;
    const moi = new Set(B.nk.filter((x) => x.loai === "ghi_nho" && x.t >= homNay).map((x) => idNao(x.path, x.kho)));
    // đệm theo id: lọc thời gian / lọc cụm vẫn giữ đúng vị trí cũ, nút mới mọc ra từ mạng đang có
    const nutCua = (id, f) => { const o = B.cache.get(id) || { id }; Object.assign(o, f); B.cache.set(id, o); return o; };
    let nut = a.ghi_chu.map((g) => nutCua(g.path, { ten: g.ten, cum: g.cum, bac: g.bac, moi: moi.has(g.path), kho: g.kho, tao: g.tao || g.sua, mo: 0 }));
    let canh = a.canh.map((c) => ({ source: c.tu, target: c.den })).concat(a.ngam.map((c) => ({ source: c.tu, target: c.den, ngam: 1, cheo: c.cheo ? 1 : 0 })));
    for (const m of a.mo) {
      const id = "?" + m.dich.toLowerCase();
      if (!nut.some((n) => n.id === id)) nut.push(nutCua(id, { ten: m.dich, cum: -2, bac: 0, mo: 1 }));
      canh.push({ source: m.tu, target: id });
    }
    if (B.loc != null) nut = nut.filter((n) => n.cum === B.loc);
    if (B.tl != null) nut = nut.filter((n) => n.mo || n.tao <= B.tl);
    const co = new Set(nut.filter((n) => !n.mo).map((n) => n.id));
    canh = canh.filter((c) => co.has(c.source));   // nguồn luôn là ghi chú thật
    const moCon = new Set(canh.map((c) => c.target));
    nut = nut.filter((n) => !n.mo || moCon.has(n.id));
    const ids = new Set(nut.map((n) => n.id));
    canh = canh.filter((c) => ids.has(c.target));   // thiếu đầu cạnh thì force-graph báo lỗi
    const bac = Object.fromEntries(nut.map((n) => [n.id, n.bac || 0]));
    canh.forEach((c) => { c.manh = (bac[c.source] || 0) + (bac[c.target] || 0); c.cum = (B.cache.get(c.source) || {}).cum; });
    return { nodes: nut, links: canh };
  }
  // gộp nhiều kho: tô theo kho (chú thích màu ở danh sách kho); một kho: tô theo cụm
  const dangSang = (n) => (B.sang.get(n.id) || 0) > Date.now();
  const mauNut = (n) => (n.id === B.chon ? "#ffffff" : dangSang(n) ? "#fff3c4" : n.moi ? "#f5b942" : n.mo ? "#3a3f4a" : n.kho ? mauKho(n.kho) : n.bac >= 4 ? "#f3f4f6" : mauCum(n.cum));

  async function veMang() {
    const hop = el("bn-mang");
    if (B.ba == null) B.ba = coWebGL();
    try { await nap(B.ba ? FG3 : FG2, B.ba ? "ForceGraph3D" : "ForceGraph"); } catch (e) { el("bn-lenh").textContent = "> " + e.message; return; }
    if (B.g && B.g._ba !== B.ba) { B.g._destructor && B.g._destructor(); hop.innerHTML = ""; B.g = null; }
    if (!B.g) {
      const g = B.ba ? ForceGraph3D({ controlType: "orbit" })(hop) : ForceGraph()(hop);
      g._ba = B.ba;
      B.daDatCam = false;
      // nền trong suốt: lớp sao + tinh vân CSS (.bn-sao) nằm phía sau
      g.backgroundColor("rgba(0,0,0,0)").nodeId("id").nodeLabel(() => "")
        .nodeVal((n) => (n.mo ? 0.5 : 1 + n.bac * 0.8)).nodeRelSize(3).cooldownTicks(160)

        .linkColor((l) => (l.cheo ? "rgba(245,185,66,0.75)" : l.ngam ? "rgba(255,255,255,0.10)" : "rgba(255,77,109,0.45)"))
        // liên kết càng mạnh (hai đầu nhiều liên kết) càng nhiều hạt sáng chạy, màu theo cụm
        .linkDirectionalParticles((l) => (l.ngam ? (l.cheo ? 1 : 0) : 1 + Math.min(3, Math.floor((l.manh || 0) / 5))))
        .linkDirectionalParticleSpeed((l) => 0.003 + Math.min(0.004, (l.manh || 0) * 0.0003))
        .linkDirectionalParticleColor((l) => (l.cheo ? "#f5b942" : l.cum >= 0 ? mauCum(l.cum) : "#ff8fa3"))
        .onNodeHover((n) => { the(n); if (n && !n.mo) { B.chon = n.id; veO3(); } hop.style.cursor = n ? "pointer" : ""; })
        .onNodeClick((n) => { if (!n.mo) { B.chon = n.id; veO3(); moGhiChu(n.id); } })
        .onEngineStop(() => {   // mạng đứng yên mới thu vừa khung (thu khi đang bung thì lệch); tạm dừng xoay cho khỏi giằng
          if (!B.canVua || B.tlChay) return;
          B.canVua = false; B.nghiXoay = Date.now() - 6000;
          vuaKhung(800);
        });
      if (B.ba) {
        g.nodeOpacity(0.95).nodeResolution(14).linkOpacity(0.5).showNavInfo(false).linkDirectionalParticleWidth(1.6);
        hop.addEventListener("pointerdown", () => { B.nghiXoay = Date.now(); });
        hop.addEventListener("wheel", () => { B.nghiXoay = Date.now(); }, { passive: true });
      } else {
        g.linkLineDash((l) => (l.ngam ? [2, 3] : null)).nodeRelSize(4).linkDirectionalParticleWidth(2).autoPauseRedraw(false)
          .nodeCanvasObjectMode(() => "before").nodeCanvasObject(quang2D);
      }
      // lực đẩy chỉ trong tầm 140: nút mồ côi không trôi ra xa làm mạng chính bé tí
      const ch = g.d3Force("charge");
      if (ch && ch.distanceMax) ch.distanceMax(140);
      B.g = g;
    }
    const dl = duLieu();
    B.hang = new Map(dl.nodes.filter((n) => !n.mo).sort((x, y) => y.bac - x.bac).map((n, i) => [n.id, i]));
    B.canVua = true;
    B.g.width(hop.clientWidth).height(hop.clientHeight).nodeColor(mauNut).graphData(dl);
    if (B.ba && !B.daDatCam) { B.daDatCam = true; B.g.cameraPosition({ x: 0, y: 0, z: 70 + 14 * Math.sqrt(dl.nodes.length) }); }
    vongNhan();
  }

  // thu vừa khung theo phần mạng có liên kết (nút mồ côi ở rìa không kéo camera ra xa)
  function vuaKhung(ms) {
    if (!B.g) return;
    const noi = new Set();
    B.g.graphData().links.forEach((l) => { noi.add(l.source.id ?? l.source); noi.add(l.target.id ?? l.target); });
    B.nghiXoay = Date.now() - 6000;
    B.g.zoomToFit(ms, 40, noi.size >= 3 ? (n) => noi.has(n.id) : () => true);
  }

  // ---------- sinh động: quầng sáng, nhịp đập ----------
  const nhip = (n, t, hang) => {   // hệ số phóng của nút lúc t (ms): sáng > ghi nhớ mới > trung tâm thở chậm
    const s = B.sang.get(n.id) || 0;
    if (s > t) return 1.25 + 0.45 * Math.min(1, (s - t) / 2500) * (0.6 + 0.4 * Math.sin(t / 110));
    if (yenTinh()) return 1;
    if (n.moi) return 1.1 + 0.18 * (0.5 + 0.5 * Math.sin(t / 260));
    if (hang < 8) return 1 + 0.07 * Math.sin(t / 700 + hang * 1.7);
    return 1;
  };
  function quang2D(n, ctx, k) {   // 2D: vòng sáng mờ dưới chấm (vẽ "before" để chấm gốc nằm trên)
    const t = Date.now(), r = Math.sqrt(Math.max(0, n.mo ? 0.5 : 1 + n.bac * 0.8)) * 4, f = nhip(n, t, B.hang?.get(n.id) ?? 99);
    const R = r * (f > 1.2 ? 4.2 : 3) * f, mau = mauNut(n);
    const gr = ctx.createRadialGradient(n.x, n.y, r * 0.6, n.x, n.y, R);
    gr.addColorStop(0, mau + (f > 1.2 ? "aa" : "55")); gr.addColorStop(1, mau + "00");
    ctx.fillStyle = gr; ctx.beginPath(); ctx.arc(n.x, n.y, R, 0, 2 * Math.PI); ctx.fill();
  }
  function quang3D(t) {   // 3D: hai lớp vỏ cộng sáng quanh mỗi cầu (không cần THREE toàn cục: dựng từ chính lớp của nút)
    for (const n of B.g.graphData().nodes) {
      const o = n.__threeObj;
      if (!o || !o.material || !o.geometry) continue;
      if (!o.__hao) {
        o.__hao = [[1.55, 0.16], [2.3, 0.05]].map(([s, a]) => {
          const m = o.material.clone();
          Object.assign(m, { transparent: true, opacity: a, depthWrite: false, blending: 2 });   // 2 = AdditiveBlending
          const h = new o.constructor(o.geometry, m);
          h.scale.setScalar(s); h.userData.a = a; h.raycast = () => {};   // vỏ không chặn rê chuột
          o.add(h); return h;
        });
      }
      if (o.material.emissive && !o.material.__tuSang) { o.material.emissive.copy(o.material.color).multiplyScalar(0.35); o.material.__tuSang = 1; }
      const f = nhip(n, t, B.hang?.get(n.id) ?? 99), sang = f > 1.2;
      o.scale.setScalar(f);
      for (const h of o.__hao) { h.material.color.copy(o.material.color); h.material.opacity = h.userData.a * (sang ? 2.4 : 1); }
    }
  }

  // làm sáng một nhóm ghi chú (Kuro vừa tra / vừa nhớ / vừa mọc ra trên thanh thời gian) + bắn hạt dọc liên kết của chúng
  function lamSang(ids, ms = 6000, ban = true, nhan = "ĐANG TRA") {
    if (!B.g || !ids.length) return;
    const het = Date.now() + ms, co = new Set(ids);
    ids.forEach((id) => { B.sang.set(id, het); B.sangNhan.set(id, nhan); });
    B.g.nodeColor(mauNut);
    if (ban && B.g.emitParticle) {
      const ds = B.g.graphData().links.filter((l) => co.has(l.source.id ?? l.source) || co.has(l.target.id ?? l.target)).slice(0, 40);
      [0, 350, 700].forEach((tre) => setTimeout(() => ds.forEach((l) => { try { B.g.emitParticle(l); } catch (_) {} }), tre));
    }
    clearTimeout(B.henTat); B.henTat = setTimeout(() => B.g && B.g.nodeColor(mauNut), ms + 50);   // hết sáng thì trả màu cũ
  }

  function the(n) {
    const t = el("bn-the");
    if (!n) { t.hidden = true; return; }
    const g = B.a.ghi_chu.find((x) => x.path === n.id);
    t.innerHTML = n.mo ? `<b>${esc(n.ten)}</b><small>CHƯA CÓ GHI CHÚ · LIÊN KẾT MỜ</small>`
      : `<b>${esc(n.id)}</b>${esc(n.ten)}<small>CỤM</small>${esc(g && g.cum >= 0 ? B.a.cum[g.cum].ten : "rời rạc")}
         <small>LIÊN KẾT · SỬA LẦN CUỐI</small>${n.bac} · ${g ? new Date(g.sua * 1000).toLocaleDateString("vi-VN") : ""}`;
    t.hidden = false;
  }

  // nhãn ghi chú trung tâm + ghi chú vừa nhớ bám theo chấm (như video), camera tự xoay chậm khi không đụng chuột
  function vongNhan() {
    cancelAnimationFrame(B.raf);
    const nhanHop = el("bn-nhan");
    const buoc = () => {
      if (!el("bo-nao").open || !B.g) return;
      const t = Date.now();
      if (B.ba) quang3D(t);
      const ds = B.g.graphData().nodes, W = nhanHop.clientWidth, H = nhanHop.clientHeight;
      // nhãn ưu tiên: đang chọn > đang sáng > ghi nhớ mới > trung tâm; nhãn đè lên nhãn đã đặt thì bỏ
      const uu = (n) => (n.id === B.chon ? 0 : dangSang(n) ? 1 : n.moi ? 2 : 3);
      const ung = ds.filter((n) => !n.mo && (uu(n) < 3 || (B.hang.get(n.id) ?? 99) < 16)).sort((x, y) => uu(x) - uu(y) || y.bac - x.bac);
      const da = [], html = [];
      for (const n of ung) {
        if (n.x == null) continue;
        const p = B.ba ? B.g.graph2ScreenCoords(n.x, n.y, n.z) : B.g.graph2ScreenCoords(n.x, n.y);
        const ten = n.id.split("/").pop().replace(/\.md$/i, ""), chu = n.moi ? ten + " / GHI NHỚ" : dangSang(n) ? ten + " / " + (B.sangNhan.get(n.id) || "ĐANG TRA") : ten;
        const r = { x: p.x + 10, y: p.y - 8, w: chu.length * 6.7 + 4, h: 16 };
        if (r.x < 0 || r.y < 0 || r.x > W - 20 || r.y > H - 16) continue;
        if (da.some((o) => r.x < o.x + o.w && o.x < r.x + r.w && r.y < o.y + o.h && o.y < r.y + r.h)) continue;
        da.push(r);
        html.push(`<span class="${n.moi ? "moi" : ""}${dangSang(n) ? " sang" : ""}" style="left:${p.x}px;top:${p.y}px">${esc(chu)}</span>`);
      }
      nhanHop.innerHTML = html.join("");
      const the_ = el("bn-the");
      if (!the_.hidden) { const hp = el("bn-mang-hop").getBoundingClientRect(); the_.style.left = Math.min(hp.width - 330, (B.chuot?.x || 20) + 14) + "px"; the_.style.top = ((B.chuot?.y || 20) + 14) + "px"; }
      if (B.ba && B.xoay && Date.now() - B.nghiXoay > 8000 && !yenTinh()) {
        const cam = B.g.cameraPosition(), r = Math.hypot(cam.x, cam.z) || 300;
        B.goc = Math.atan2(cam.x, cam.z) + 0.0018;
        B.g.cameraPosition({ x: r * Math.sin(B.goc), y: cam.y, z: r * Math.cos(B.goc) });
      }
      B.raf = requestAnimationFrame(buoc);
    };
    B.raf = requestAnimationFrame(buoc);
  }

  // ---------- tải + mở ----------
  async function tai() {
    el("bn-phu").textContent = "ĐANG ĐỌC...";
    try {
      [B.a, B.nk] = await Promise.all([api(`/api/bo-nao/${encodeURIComponent(B.kho)}/phan-tich`), api("/api/bo-nao/nhat-ky?n=200")]);
    } catch (e) { el("bn-phu").textContent = "LỖI: " + e.message; return; }
    if (B.loc != null && !B.a.cum.some((c) => c.id === B.loc)) B.loc = null;
    if (B.ba == null) B.ba = coWebGL();
    el("bn-che-do").textContent = B.ba ? "3D" : "2D";
    veDau(); veO(); await veMang(); veTL();
  }

  async function moBoNao() {
    el("bo-nao").showModal();
    B.songTu = null;   // mở lại: không làm sáng chuyện đã qua
    try {
      B.ds = await api("/api/so-tay/kho");
      B.kho = B.kho.split(",").filter((k) => B.ds.some((x) => x.id === k)).join(",") || "nao";
      veKho();
    } catch (_) {}
    await tai();
  }

  function veKho() {
    const chon = B.kho.split(",");
    el("bn-kho-ds").innerHTML = B.ds.map((k) => `<label title="${esc(k.goc)}"><input type="checkbox" value="${esc(k.id)}"${chon.includes(k.id) ? " checked" : ""}>`
      + `<i style="background:${chon.length > 1 && chon.includes(k.id) ? mauKho(k.id) : "transparent"}"></i>${esc(k.ten)}<small>${esc(k.goc)}</small></label>`).join("");
    const ten = (k) => (B.ds.find((x) => x.id === k) || { ten: k }).ten;
    el("bn-kho-ten").textContent = chon.length > 1 ? `${chon.length} kho: ${chon.map(ten).join(" + ")}` : ten(chon[0]);
  }
  let henKho = null;
  el("bn-kho-ds").addEventListener("change", (e) => {
    const chon = [...el("bn-kho-ds").querySelectorAll("input:checked")].map((x) => x.value);
    if (!chon.length) { e.target.checked = true; return; }   // luôn giữ ít nhất một kho
    B.kho = chon.join(","); B.loc = null; B.chon = null;
    try { localStorage.setItem("kuroBoNaoKho", B.kho); } catch (_) {}
    veKho();
    clearTimeout(henKho); henKho = setTimeout(tai, 500);   // tích liền nhiều ô chỉ đọc lại một lần
  });
  document.addEventListener("click", (e) => { const d = el("bn-kho"); if (d.open && !d.contains(e.target)) d.open = false; });

  let henCapNhat = null;
  window.__boNaoCapNhat = () => {   // app.js gọi khi có ghi_nho / tu_hoc / Bỏ
    if (!el("bo-nao").open) return;
    clearTimeout(henCapNhat);
    henCapNhat = setTimeout(tai, 600);
  };

  // ---------- não sống: Kuro đang nghĩ / vừa tra ghi chú nào (mọi bộ não, cả Codex MCP ở tiến trình khác) ----------
  async function hoiSong() {
    if (!el("bo-nao").open || !B.a) return;
    try {
      const d = await api(`/api/bo-nao/song?tu=${B.songTu ?? 0}`);
      const lanDau = B.songTu == null;
      B.songTu = d.t;
      if (lanDau) return;   // lần đầu chỉ lấy mốc giờ máy chủ, không làm sáng chuyện cũ
      for (const s of d.song) {
        const ids = s.paths.map((p) => idNao(p, "nao"));
        lamSang([...new Set(ids)], 7000, true, s.nguon === "tra_nao" ? "ĐANG TRA" : "NẠP KÝ ỨC");
        el("bn-lenh").textContent = `> ${s.nguon === "tra_nao" ? "tra_nao" : "nạp ký ức"} · ${new Set(s.paths).size} ghi chú: ${[...new Set(s.paths)].map((p) => p.split("/").pop()).join(", ")}`;
      }
      if (d.nhat_ky.length && window.__boNaoCapNhat) window.__boNaoCapNhat();
    } catch (_) {}
  }
  setInterval(hoiSong, 1500);

  window.__boNaoSuKien = (m) => {   // app.js chuyển sự kiện chat sang khi Bộ não đang mở
    if (!el("bo-nao").open) return;
    const hop = el("bn-mang-hop"), tl = el("bn-tra-loi");
    if (m.type === "tool" || m.type === "text") hop.classList.add("nghi");
    if (m.type === "tool" && m.name) el("bn-lenh").textContent = `> ${m.name.replace(/^mcp__kuro__/, "")} ...`;
    if (m.type === "text") {
      B.traLoi += m.text || "";
      tl.textContent = B.traLoi.length > 600 ? "…" + B.traLoi.slice(-600) : B.traLoi;
      tl.hidden = !B.traLoi.trim();
    }
    if (/^turn_/.test(m.type)) {
      hop.classList.remove("nghi");
      el("bn-lenh").textContent = m.type === "turn_complete" ? "> xong lượt · đóng Bộ não để đọc đủ câu trả lời" : "> lượt dừng / lỗi";
      clearTimeout(B.henTraLoi); B.henTraLoi = setTimeout(() => { tl.hidden = true; }, 45000);
      B.traLoi = "";   // lượt sau bắt đầu từ chuỗi rỗng, không nối vào chữ lượt này
    }
  };
  el("bn-hoi").addEventListener("submit", (e) => {
    e.preventDefault();
    const o = el("bn-hoi-o"), t = o.value.trim();
    if (!t || !window.__kuroHoi) return;
    if (!window.__kuroHoi(t)) { el("bn-lenh").textContent = "> Kuro đang trả lời câu trước, đợi xong rồi hỏi tiếp"; return; }
    o.value = ""; B.traLoi = ""; clearTimeout(B.henTraLoi);
    el("bn-tra-loi").textContent = "Bạn: " + t; el("bn-tra-loi").hidden = false;
    el("bn-mang-hop").classList.add("nghi"); el("bn-lenh").textContent = "> đang nghĩ...";
    B.traLoi = "Bạn: " + t + "\n\nKuro: ";
  });

  // ---------- thanh thời gian: phát lại não lớn dần theo ngày sinh ghi chú ----------
  const tlMoc = () => { const ts = (B.a?.ghi_chu || []).map((g) => g.tao || g.sua).filter(Boolean); return [Math.min(...ts), Date.now() / 1000]; };
  const ngayVN = (s) => new Date(s * 1000).toLocaleDateString("vi-VN");
  function veTL() {
    if (!B.a || !B.a.ghi_chu.length) { el("bn-tl").hidden = true; return; }
    el("bn-tl").hidden = false;
    const [a, b] = tlMoc(), t = B.tl ?? b;
    el("bn-tl-thanh").value = Math.round(1000 * (t - a) / Math.max(1, b - a));
    const so = B.a.ghi_chu.filter((g) => (g.tao || g.sua) <= t).length;
    el("bn-tl-nhan").textContent = `${B.tl == null ? "HÔM NAY" : ngayVN(t)} · ${so}/${B.a.ghi_chu.length} GHI CHÚ`;
    el("bn-tl-chay").textContent = B.tlChay ? "❚❚" : "▶";
  }
  function datTL(t, sangMoi) {
    const [, b] = tlMoc(), cu = new Set(B.g ? B.g.graphData().nodes.map((n) => n.id) : []);
    B.tl = t >= b - 60 ? null : t;
    veMang().then(() => {
      if (sangMoi && B.g) lamSang(B.g.graphData().nodes.filter((n) => !n.mo && !cu.has(n.id)).map((n) => n.id), 1600, false, "MỚI");
    });
    veTL(); veDau();
  }
  el("bn-tl-thanh").addEventListener("input", (e) => { const [a, b] = tlMoc(); dungTL(); datTL(a + (b - a) * e.target.value / 1000, false); });
  function dungTL() { clearInterval(B.tlChay); B.tlChay = 0; veTL(); }
  el("bn-tl-chay").addEventListener("click", () => {
    if (B.tlChay) { dungTL(); return; }
    const [a, b] = tlMoc(), BUOC = 48;   // ~12 giây cho cả đời não
    let i = 0;
    B.tlChay = setInterval(() => {
      i++;
      datTL(a + (b - a) * i / BUOC, true);
      if (i >= BUOC) { dungTL(); vuaKhung(800); }
    }, 250);
    veTL();
  });

  // ---------- mạng to: ẩn 8 ô để mạng chiếm cả màn hình ----------
  function datTo(to) {
    el("bo-nao").classList.toggle("to", to);
    el("bn-phong").textContent = to ? "⤡ Thu" : "⤢ Mạng to";
    try { localStorage.setItem("kuroBoNaoTo", to ? "1" : "0"); } catch (_) {}
    requestAnimationFrame(() => { if (B.g) { B.g.width(el("bn-mang").clientWidth).height(el("bn-mang").clientHeight); vuaKhung(600); } });
  }
  el("bn-phong").addEventListener("click", () => datTo(!el("bo-nao").classList.contains("to")));
  try { if (localStorage.getItem("kuroBoNaoTo") === "1") datTo(true); } catch (_) {}

  el("btn-bo-nao")?.addEventListener("click", moBoNao);
  el("bn-dong").addEventListener("click", () => el("bo-nao").close());
  el("bo-nao").addEventListener("close", () => { cancelAnimationFrame(B.raf); dungTL(); el("bn-mang-hop").classList.remove("nghi"); });
  el("bn-ghi-chu").addEventListener("click", () => moGhiChu(B.chon));
  el("bn-che-do").addEventListener("click", () => {
    B.ba = !B.ba;
    if (B.ba && !coWebGL()) { B.ba = false; el("bn-lenh").textContent = "> máy không có WebGL: dùng 2D"; }
    el("bn-che-do").textContent = B.ba ? "3D" : "2D";
    try { localStorage.setItem("kuroBoNao2D", B.ba ? "0" : "1"); } catch (_) {}
    veMang(); veDau();
  });
  el("bn-tu-hoc-ngay").addEventListener("click", async () => {
    const b = el("bn-tu-hoc-ngay");
    b.disabled = true; el("bn-lenh").textContent = "> tu_hoc · đang đọc chat hôm nay...";
    try {
      const kq = await api("/api/bo-nao/tu-hoc", { method: "POST" });
      el("bn-lenh").textContent = kq.loi ? "> tu_hoc lỗi: " + kq.loi : `> tu_hoc xong · ${kq.ky_uc || 0} ký ức · ${kq.bai_hoc || 0} bài học`;
      await tai();
    } catch (e) { el("bn-lenh").textContent = "> tu_hoc lỗi: " + e.message; }
    b.disabled = false;
  });
  el("bn-mang-hop").addEventListener("mousemove", (e) => { const r = el("bn-mang-hop").getBoundingClientRect(); B.chuot = { x: e.clientX - r.left, y: e.clientY - r.top }; });
  el("bo-nao").addEventListener("click", (e) => {
    const c = e.target.closest("[data-cum]");
    if (c) { const id = Number(c.dataset.cum); B.loc = B.loc === id ? null : id; veO(); veMang(); veDau(); return; }
    const d = e.target.closest(".bn-o [data-p]");
    if (d) moGhiChu(d.dataset.p);
  });
  setInterval(() => { const g = el("bn-gio"); if (g && el("bo-nao").open) g.textContent = new Date().toLocaleTimeString("vi-VN"); }, 1000);
  window.addEventListener("resize", () => { if (B.g && el("bo-nao").open) B.g.width(el("bn-mang").clientWidth).height(el("bn-mang").clientHeight); });
})();
