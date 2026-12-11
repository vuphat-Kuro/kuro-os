// Sổ tay kiểu Obsidian (specs/008): cây ghi chú, xem/sửa Markdown có [[liên kết]], liên kết ngược, bản đồ 2D.
// Dữ liệu từ /api/so-tay/* (server/so_tay.py). Markdown dựng bằng marked + lọc DOMPurify (cùng thư viện khung chat).
window.KURO_CAN_KHOI_DONG_LAI = "Máy chủ Kuro còn chạy bản cũ (vừa cập nhật nhưng chưa khởi động lại). Tắt hẳn Kuro "
  + "(cả biểu tượng ở khay hệ thống) rồi mở lại.";
(() => {
  const el = (id) => document.getElementById(id);
  const S = { kho: localStorage.getItem("kuroSoTayKho") || "nao", cm: null, path: null, mtime: null, lienKet: {},
              chiDoc: false, tuyetDoi: "", noiDung: "", graph: null };
  const FG = "https://cdn.jsdelivr.net/npm/force-graph@1.52.0/dist/force-graph.min.js";   // MIT, ghim bản

  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const bao = (t, loi = false) => { el("st-bao").textContent = t || ""; el("st-bao").classList.toggle("loi", loi); };
  const api = async (url, opt) => {
    const r = await fetch(url, opt);
    const d = await r.json().catch(() => null);
    if (!r.ok) {
      // 404/405 chữ mặc định của Starlette (API Kuro báo lỗi tiếng Việt) = máy chủ chưa có API này: giao diện đã là bản mới (đọc thẳng tệp) nhưng máy chủ Python
      // vẫn chạy mã cũ vì chưa khởi động lại sau khi cập nhật/git pull (gặp 02/12/2026 trên máy anh Nghĩa)
      const cu = (r.status === 404 || r.status === 405) && (!d || d.detail === "Not Found" || d.detail === "Method Not Allowed");
      const e = new Error(cu ? window.KURO_CAN_KHOI_DONG_LAI : (d && d.detail) || `Lỗi ${r.status}`);
      e.status = r.status;
      throw e;
    }
    return d || {};
  };
  const u = (duoi, q = {}) => `/api/so-tay/${encodeURIComponent(S.kho)}/${duoi}?` + new URLSearchParams(q);

  // [[đích#mục|chữ]] -> thẻ a bấm được; bỏ qua khối mã. Liên kết chưa có ghi chú tô mờ.
  function giaiWiki(src) {
    return src.split(/(```[\s\S]*?```|`[^`\n]*`)/).map((doan, i) => i % 2 ? doan : doan.replace(
      /!?\[\[([^\]|#\n]*)(#[^\]|\n]*)?(?:\|([^\]\n]*))?\]\]/g, (m, dich, muc, chu) => {
        const d = (dich || "").trim();
        if (!d) return m;
        const co = S.lienKet[d] != null;
        return `<a class="st-lk${co ? "" : " st-mo"}" data-wl="${esc(d)}" title="${esc(co ? S.lienKet[d] : "Chưa có ghi chú - bấm để tạo")}">${esc((chu || d + (muc || "")).trim())}</a>`;
      })).join("");
  }

  function veNoiDung() {
    const txt = S.noiDung.replace(/^---\n[\s\S]*?\n---\n?/, "");   // frontmatter hiện thành nhãn thẻ, không in thô
    // Không dùng md() của khung chat: nó đổi mọi đường dẫn .md thành nút "mở tệp", phá liên kết giữa các ghi chú
    el("st-xem").innerHTML = S.path ? DOMPurify.sanitize(marked.parse(giaiWiki(txt)))
                                    : `<p style="opacity:.6">Chọn một ghi chú ở cột trái.</p>`;
    el("st-duong").textContent = S.path ? `${S.path}${S.chiDoc ? " · chỉ đọc (kho mạng)" : ""}` : "";
    const the = (S.cm?.ghi_chu.find((g) => g.path === S.path) || {}).the || [];
    el("st-the").innerHTML = the.map((t) => `<span>#${esc(t)}</span>`).join("");
    el("st-sua").disabled = !S.path || S.chiDoc;
    el("st-hoi").disabled = !S.path;
  }

  function veCay() {
    const q = el("st-tim").value.trim();
    if (q) return;   // đang tìm: danh sách kết quả do timGhiChu vẽ
    const goc = {};
    for (const g of S.cm?.ghi_chu || []) {
      const phan = g.path.split("/");
      let n = goc;
      for (const p of phan.slice(0, -1)) n = (n[p + "/"] ||= {});
      n[phan.at(-1)] = g;
    }
    const ve = (n, sau) => Object.keys(n).sort((a, b) => (b.endsWith("/") - a.endsWith("/")) || a.localeCompare(b, "vi"))
      .map((k) => k.endsWith("/")
        ? `<details${sau < 1 || (S.path || "").includes(k) ? " open" : ""}><summary>${esc(k.slice(0, -1))}</summary><div>${ve(n[k], sau + 1)}</div></details>`
        : `<a data-p="${esc(n[k].path)}" class="${n[k].path === S.path ? "on" : ""}" title="${esc(n[k].path)}">${esc(n[k].ten)}</a>`)
      .join("");
    el("st-cay").innerHTML = ve(goc, 0) || `<small>Kho chưa có ghi chú .md nào.</small>`;
  }

  function veLienKet() {
    const canh = S.cm?.canh || [];
    const nguoc = canh.filter((c) => c.den === S.path);
    const ten = (p) => (S.cm.ghi_chu.find((g) => g.path === p) || { ten: p }).ten;
    el("st-nguoc").innerHTML = nguoc.length
      ? nguoc.map((c) => `<li><a data-p="${esc(c.tu)}">${esc(ten(c.tu))}<small>${esc(c.dong)}</small></a></li>`).join("")
      : `<li><small>Chưa ghi chú nào nhắc đến.</small></li>`;
    const di = [...new Set(canh.filter((c) => c.tu === S.path).map((c) => c.den))];
    const mo = (S.cm?.mo || []).filter((m) => m.tu === S.path);
    el("st-di").innerHTML = di.map((p) => `<li><a data-p="${esc(p)}">${esc(ten(p))}</a></li>`).join("")
      + mo.map((m) => `<li><a class="st-mo" data-wl="${esc(m.dich)}" title="Chưa có ghi chú - bấm để tạo">${esc(m.dich)}</a></li>`).join("")
      || `<li><small>Không có.</small></li>`;
  }

  async function taiChiMuc() {
    bao("Đang đọc kho...");
    try {
      S.cm = await api(u("chi-muc"));
      bao(S.cm.cat ? `Kho lớn: chỉ hiện ${S.cm.toi_da} ghi chú đầu tiên.` : `${S.cm.ghi_chu.length} ghi chú · ${S.cm.canh.length} liên kết`);
    } catch (e) {
      S.cm = { ghi_chu: [], canh: [], mo: [] };
      bao(e.message, true);
    }
    veCay();
  }

  async function moGhiChu(path, giuSua = false) {
    if (!giuSua && !boSua()) return;
    try {
      const d = await api(u("ghi-chu", { path }));
      Object.assign(S, { path: d.path, mtime: d.mtime, lienKet: d.lien_ket || {}, chiDoc: d.chi_doc, tuyetDoi: d.tuyet_doi, noiDung: d.noi_dung });
      try { localStorage.setItem(`kuroSoTay:${S.kho}`, d.path); } catch (_) {}
      thoatSua();
      veNoiDung(); veCay(); veLienKet(); veBanDo();
      el("st-xem").scrollTop = 0;
    } catch (e) { bao(e.message, true); }
  }

  async function taoGhiChu(ten) {
    const tu = S.path && S.path.includes("/") ? S.path.slice(0, S.path.lastIndexOf("/") + 1) : "";
    const path = /\.md$/i.test(ten) ? ten : `${tu}${ten}.md`;
    try {
      await api(u("ghi-chu"), { method: "POST", headers: { "Content-Type": "application/json" },
                               body: JSON.stringify({ path, noi_dung: `# ${ten.replace(/\.md$/i, "").split("/").at(-1)}\n\n`, mtime: null }) });
      await taiChiMuc();
      await moGhiChu(path);
      batSua();
    } catch (e) { bao(e.status === 409 ? "Ghi chú này đã có." : e.message, true); }
  }

  function batSua() {
    if (!S.path || S.chiDoc) return;
    el("st-soan").value = S.noiDung;
    el("st-soan").hidden = false; el("st-xem").hidden = true;
    el("st-sua").hidden = true; el("st-luu").hidden = false; el("st-huy").hidden = false;
    el("st-soan").focus();
  }
  function thoatSua() {
    el("st-soan").hidden = true; el("st-xem").hidden = false;
    el("st-sua").hidden = false; el("st-luu").hidden = true; el("st-huy").hidden = true;
  }
  // true = không có gì đang sửa dở, hoặc người dùng đồng ý bỏ
  const boSua = () => el("st-soan").hidden || el("st-soan").value === S.noiDung || confirm("Bỏ phần đang sửa chưa lưu?");
  async function luu() {
    try {
      const d = await api(u("ghi-chu"), { method: "POST", headers: { "Content-Type": "application/json" },
                                          body: JSON.stringify({ path: S.path, noi_dung: el("st-soan").value, mtime: S.mtime }) });
      S.mtime = d.mtime;
      await taiChiMuc();
      await moGhiChu(S.path, true);
      bao("Đã lưu. AI đọc bản mới từ lượt chat sau.");
    } catch (e) {
      bao(e.status === 409 ? "Ghi chú vừa bị đổi ở nơi khác (có thể AI vừa ghi). Chép phần bạn sửa ra ngoài, bấm Huỷ để xem bản mới." : e.message, true);
    }
  }

  // [[đích]]: có ghi chú thì mở, chưa có thì tạo. [chữ](a/b.md): tương đối với thư mục ghi chú đang mở.
  function bamLienKet(ev) {
    const a = ev.target.closest("a");
    if (!a) return;
    if (a.dataset.p) { ev.preventDefault(); moGhiChu(a.dataset.p); return; }
    if (a.dataset.wl) {
      ev.preventDefault();
      const p = S.lienKet[a.dataset.wl];
      p ? moGhiChu(p) : taoGhiChu(a.dataset.wl);
      return;
    }
    const href = a.getAttribute("href") || "";
    if (/\.md(#.*)?$/i.test(href) && !/^[a-z]+:/i.test(href)) {
      ev.preventDefault();
      const tu = (S.path || "").split("/").slice(0, -1);
      for (const p of decodeURIComponent(href.split("#")[0]).split("/")) {
        if (p === "..") tu.pop(); else if (p && p !== ".") tu.push(p);
      }
      moGhiChu(tu.join("/"));
    }
  }

  let henTim = null;
  function timGhiChu() {
    clearTimeout(henTim);
    const q = el("st-tim").value.trim();
    if (!q) { veCay(); return; }
    henTim = setTimeout(async () => {
      try {
        const ds = await api(u("tim", { q }));
        el("st-cay").innerHTML = ds.length
          ? ds.map((x) => `<a data-p="${esc(x.path)}">${esc(x.ten)}<small>${esc(x.dong || x.path)}</small></a>`).join("")
          : `<small>Không thấy "${esc(q)}".</small>`;
      } catch (e) { bao(e.message, true); }
    }, 250);
  }

  // ---- Bản đồ 2D (force-graph, nạp khi mở tab lần đầu) ----
  function napThuVien() {
    if (window.ForceGraph) return Promise.resolve();
    return new Promise((ok, loi) => {
      const s = document.createElement("script");
      s.src = FG; s.onload = ok; s.onerror = () => loi(new Error("Không tải được thư viện bản đồ (cần mạng lần đầu)."));
      document.head.appendChild(s);
    });
  }
  async function veBanDo() {
    if (el("st-tab-bd").hidden || !S.cm) return;
    try { await napThuVien(); } catch (e) { bao(e.message, true); return; }
    const quanh = el("st-bd-quanh").checked && S.path;
    let nut = S.cm.ghi_chu.map((g) => ({ id: g.path, ten: g.ten }));
    let canh = S.cm.canh.map((c) => ({ source: c.tu, target: c.den }));
    for (const m of S.cm.mo) {   // liên kết chưa có ghi chú: chấm mờ
      const id = "?" + m.dich.toLowerCase();
      if (!nut.some((n) => n.id === id)) nut.push({ id, ten: m.dich, mo: true });
      canh.push({ source: m.tu, target: id });
    }
    if (quanh) {
      const gan = new Set([S.path]);
      canh.forEach((c) => { if (c.source === S.path) gan.add(c.target); if (c.target === S.path) gan.add(c.source); });
      nut = nut.filter((n) => gan.has(n.id));
      canh = canh.filter((c) => gan.has(c.source) && gan.has(c.target));
    }
    const bac = {};
    canh.forEach((c) => { bac[c.source] = (bac[c.source] || 0) + 1; bac[c.target] = (bac[c.target] || 0) + 1; });
    const css = getComputedStyle(el("so-tay"));   // giao diện sáng đặt biến màu ở body, không ở :root
    const mau = { chu: css.getPropertyValue("--text").trim() || "#ddd", nhan: css.getPropertyValue("--accent").trim() || "#22d3ee",
                  mo: css.getPropertyValue("--muted").trim() || "#888", day: css.getPropertyValue("--line").trim() || "#444" };
    const hop = el("st-bd");
    if (!S.graph) {
      S.graph = ForceGraph()(hop)
        .nodeId("id").nodeLabel((n) => n.ten)
        .onNodeClick((n) => (n.mo ? taoGhiChu(n.ten) : moGhiChu(n.id)))
        .cooldownTicks(120);
    }
    S.graph.width(hop.clientWidth).height(hop.clientHeight)
      .nodeVal((n) => 1 + (bac[n.id] || 0))   // bac, mau tính lại mỗi lần vẽ nên đặt lại ở đây
      .linkColor(() => mau.day)
      .nodeColor((n) => (n.id === S.path ? mau.nhan : n.mo ? mau.mo : mau.chu))
      .nodeCanvasObjectMode(() => "after")
      .nodeCanvasObject((n, ctx, k) => {
        if (k < 1.4 && n.id !== S.path) return;   // xa thì chỉ chấm, gần mới hiện tên (như Obsidian)
        ctx.font = `${11 / k}px sans-serif`; ctx.textAlign = "center"; ctx.fillStyle = n.mo ? mau.mo : mau.chu;
        ctx.fillText(n.ten, n.x, n.y + 8 / k + 4);
      })
      .graphData({ nodes: nut, links: canh });
  }

  async function moSoTay() {
    el("so-tay").showModal();
    try {
      const ds = await api("/api/so-tay/kho");
      if (!ds.some((k) => k.id === S.kho)) S.kho = "nao";
      el("st-kho").innerHTML = ds.map((k) => `<option value="${esc(k.id)}" title="${esc(k.goc)}"${k.id === S.kho ? " selected" : ""}>${esc(k.ten)}</option>`).join("");
    } catch (e) { bao(e.message, true); }
    await taiChiMuc();
    let nho = null;
    try { nho = localStorage.getItem(`kuroSoTay:${S.kho}`); } catch (_) {}
    const ds = S.cm.ghi_chu.map((g) => g.path);
    const dau = [nho, "memory/MEMORY.md", "MEMORY.md", "README.md", "CLAUDE.md"].find((p) => p && ds.includes(p)) || ds[0];
    if (dau && !S.path) await moGhiChu(dau); else { veNoiDung(); veLienKet(); veBanDo(); }
  }

  // App Bộ não (bo-nao.js) mở chế độ đọc/sửa này, có thể kèm kho + ghi chú cần mở
  window.__soTayMo = async (kho, path) => {
    if (kho && kho !== S.kho) {
      if (!boSua()) { el("so-tay").showModal(); return; }   // hỏi TRƯỚC khi đổi kho; Huỷ thì mở lại phần đang sửa
      Object.assign(S, { kho, path: null, noiDung: "", lienKet: {} });
      thoatSua();
      try { localStorage.setItem("kuroSoTayKho", kho); } catch (_) {}
    }
    await moSoTay();
    if (path) await moGhiChu(path);
  };
  el("st-dong").addEventListener("click", () => el("so-tay").close());
  el("st-kho").addEventListener("change", async () => {
    if (!boSua()) { el("st-kho").value = S.kho; return; }
    S.kho = el("st-kho").value;
    try { localStorage.setItem("kuroSoTayKho", S.kho); } catch (_) {}
    Object.assign(S, { path: null, noiDung: "", lienKet: {} });
    thoatSua();
    await moSoTay();
  });
  el("st-tim").addEventListener("input", timGhiChu);
  el("st-moi").addEventListener("click", () => {
    const ten = (prompt("Tên ghi chú mới (có thể kèm thư mục, vd wiki/Thép CB400):") || "").trim();
    if (ten) taoGhiChu(ten);
  });
  for (const id of ["st-cay", "st-xem", "st-nguoc", "st-di"]) el(id).addEventListener("click", bamLienKet);
  el("st-sua").addEventListener("click", batSua);
  el("st-huy").addEventListener("click", () => moGhiChu(S.path, true));
  el("st-luu").addEventListener("click", luu);
  el("st-soan").addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); luu(); }
  });
  el("st-hoi").addEventListener("click", () => {
    const q = document.getElementById("q");
    if (!q) return;
    q.value = `Đọc ghi chú ${S.tuyetDoi} rồi `;
    q.dispatchEvent(new Event("input", { bubbles: true }));
    el("so-tay").close();
    q.focus();
  });
  document.querySelectorAll(".st-tabs button").forEach((b) => b.addEventListener("click", () => {
    document.querySelectorAll(".st-tabs button").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-selected", String(x === b)); });
    el("st-tab-lk").hidden = b.dataset.tab !== "lk";
    el("st-tab-bd").hidden = b.dataset.tab !== "bd";
    veBanDo();
  }));
  el("st-bd-quanh").addEventListener("change", veBanDo);
  window.addEventListener("resize", () => { if (S.graph && !el("st-tab-bd").hidden) S.graph.width(el("st-bd").clientWidth).height(el("st-bd").clientHeight); });
})();
