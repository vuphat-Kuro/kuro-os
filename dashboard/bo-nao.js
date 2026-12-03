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
              chon: null, xoay: true, nghiXoay: 0, raf: 0, goc: 0 };
  try { B.ba = localStorage.getItem("kuroBoNao2D") === "1" ? false : null; } catch (_) {}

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
    let nut = a.ghi_chu.map((g) => ({ id: g.path, ten: g.ten, cum: g.cum, bac: g.bac, moi: moi.has(g.path), kho: g.kho }));
    let canh = a.canh.map((c) => ({ source: c.tu, target: c.den })).concat(a.ngam.map((c) => ({ source: c.tu, target: c.den, ngam: 1, cheo: c.cheo ? 1 : 0 })));
    for (const m of a.mo) {
      const id = "?" + m.dich.toLowerCase();
      if (!nut.some((n) => n.id === id)) nut.push({ id, ten: m.dich, cum: -2, bac: 0, mo: 1 });
      canh.push({ source: m.tu, target: id });
    }
    if (B.loc != null) {
      nut = nut.filter((n) => n.cum === B.loc);
      const co = new Set(nut.map((n) => n.id));
      canh = canh.filter((c) => co.has(c.source) && co.has(c.target));
    }
    return { nodes: nut, links: canh };
  }
  // gộp nhiều kho: tô theo kho (chú thích màu ở danh sách kho); một kho: tô theo cụm
  const mauNut = (n) => (n.id === B.chon ? "#ffffff" : n.moi ? "#f5b942" : n.mo ? "#3a3f4a" : n.kho ? mauKho(n.kho) : n.bac >= 4 ? "#f3f4f6" : mauCum(n.cum));

  async function veMang() {
    const hop = el("bn-mang");
    if (B.ba == null) B.ba = coWebGL();
    try { await nap(B.ba ? FG3 : FG2, B.ba ? "ForceGraph3D" : "ForceGraph"); } catch (e) { el("bn-lenh").textContent = "> " + e.message; return; }
    if (B.g && B.g._ba !== B.ba) { B.g._destructor && B.g._destructor(); hop.innerHTML = ""; B.g = null; }
    if (!B.g) {
      const g = B.ba ? ForceGraph3D({ controlType: "orbit" })(hop) : ForceGraph()(hop);
      g._ba = B.ba;
      g.backgroundColor("#050608").nodeId("id").nodeLabel(() => "")
        .nodeVal((n) => (n.mo ? 0.5 : 1 + n.bac * 0.8)).nodeRelSize(3).cooldownTicks(160)

        .linkColor((l) => (l.cheo ? "rgba(245,185,66,0.75)" : l.ngam ? "rgba(255,255,255,0.10)" : "rgba(255,77,109,0.45)"))
        .onNodeHover((n) => { the(n); if (n && !n.mo) { B.chon = n.id; veO3(); } hop.style.cursor = n ? "pointer" : ""; })
        .onNodeClick((n) => { if (!n.mo) { B.chon = n.id; veO3(); moGhiChu(n.id); } });
      if (B.ba) {
        g.nodeOpacity(0.95).nodeResolution(14).linkOpacity(0.5).showNavInfo(false)
          .linkDirectionalParticles((l) => (l.ngam ? 0 : 1)).linkDirectionalParticleWidth(1.2).linkDirectionalParticleSpeed(0.004)
          .linkDirectionalParticleColor(() => "#ff8fa3");
        hop.addEventListener("pointerdown", () => { B.nghiXoay = Date.now(); });
        hop.addEventListener("wheel", () => { B.nghiXoay = Date.now(); }, { passive: true });
      } else {
        g.linkLineDash((l) => (l.ngam ? [2, 3] : null)).nodeRelSize(4);
      }
      B.g = g;
    }
    const dl = duLieu();
    B.g.width(hop.clientWidth).height(hop.clientHeight).nodeColor(mauNut).graphData(dl);
    if (B.ba) B.g.cameraPosition({ x: 0, y: 0, z: 70 + 14 * Math.sqrt(dl.nodes.length) });   // vừa mạng, không quá gần
    vongNhan();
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
      const ds = B.g.graphData().nodes;
      const top = ds.filter((n) => !n.mo).sort((x, y) => y.bac - x.bac).slice(0, 14);
      const hien = [...new Set([...top, ...ds.filter((n) => n.moi || n.id === B.chon)])];
      nhanHop.innerHTML = hien.map((n) => {
        if (n.x == null) return "";
        const p = B.ba ? B.g.graph2ScreenCoords(n.x, n.y, n.z) : B.g.graph2ScreenCoords(n.x, n.y);
        const ten = n.id.split("/").pop();
        return `<span class="${n.moi ? "moi" : ""}" style="left:${p.x}px;top:${p.y}px">${esc(n.moi ? ten + " / GHI NHỚ" : ten)}</span>`;
      }).join("");
      const t = el("bn-the");
      if (!t.hidden) { const hp = el("bn-mang-hop").getBoundingClientRect(); t.style.left = Math.min(hp.width - 330, (B.chuot?.x || 20) + 14) + "px"; t.style.top = ((B.chuot?.y || 20) + 14) + "px"; }
      if (B.ba && B.xoay && Date.now() - B.nghiXoay > 8000 && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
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
    veDau(); veO(); await veMang();
  }

  async function moBoNao() {
    el("bo-nao").showModal();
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

  el("btn-bo-nao")?.addEventListener("click", moBoNao);
  el("bn-dong").addEventListener("click", () => el("bo-nao").close());
  el("bo-nao").addEventListener("close", () => cancelAnimationFrame(B.raf));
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
