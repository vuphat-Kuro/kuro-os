"""Soát giao diện web (dashboard/app.js): trích đoạn mã thật rồi chạy bằng node với hàm giả.
Chạy: .venv\\Scripts\\python -m unittest discover -s tests -p test_soat_ui.py"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TMP = tempfile.mkdtemp()
os.environ["KURO_STATE_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
os.environ["KURO_BRAINS_DIR"] = TMP   # ghi de: Kuro nap .env (state that) vao moi truong cua lenh AI chay test
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))

APP_JS = (ROOT / "dashboard" / "app.js").read_text(encoding="utf-8")
NODE = shutil.which("node")


def _ham(dau: str) -> str:
    """Nguyên văn một hàm cấp ngoài cùng trong app.js (kết thúc ở dấu } đầu dòng)."""
    i = APP_JS.index(dau)
    return APP_JS[i:APP_JS.index("\n}\n", i) + 2]


def _doan(dau: str, cuoi: str) -> str:
    i = APP_JS.index(dau) + len(dau)
    return APP_JS[i:APP_JS.index(cuoi, i)]


def _node(ma: str):
    tep = Path(TMP) / "soat_ui.js"
    tep.write_text(ma, encoding="utf-8")
    kq = subprocess.run([NODE, str(tep)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if kq.returncode != 0:
        raise AssertionError(kq.stderr)
    return json.loads(kq.stdout.strip().splitlines()[-1])


def _cat(nguon: str, dau: str, cuoi: str) -> str:
    i = nguon.index(dau) + len(dau)
    return nguon[i:nguon.index(cuoi, i)]


class SoatTinh(unittest.TestCase):
    def test_alt_ten_tep_luon_qua_escapeHtml(self):
        # tên tệp chèn vào thuộc tính alt qua innerHTML phải thoát ký tự (chống chèn onerror)
        self.assertEqual(re.findall(r'alt="\$\{(?!escapeHtml\()[^}]*\}', APP_JS), [])

    def test_dong_bo_tu_may_khac_khong_phat_lai_sync(self):
        self.assertIn("if (!tuDongBo && ws && ws.readyState === WebSocket.OPEN)", APP_JS)
        self.assertIn("await openSession(m.session, true);", APP_JS)
        self.assertIn("await openSession(m.state.session, true);", APP_JS)

    def test_dot2_sua_tinh(self):
        # tên pha gửi vào setUpdateStepper phải có trong bảng phaseOrder (kẻo thanh tiến trình đứng ở bước 1)
        bang = set(re.findall(r"(\w+): \d", _doan("const phaseOrder = {", "};")))
        self.assertTrue(set(re.findall(r'setUpdateStepper\("(\w+)"\)', APP_JS)) <= bang)
        # xem trước tệp văn bản: thoát ký tự, không lọc HTML
        self.assertIn("<pre><code>${escapeHtml(content)}</code></pre>", APP_JS)
        # không còn đường dẫn cài đặt ghi cứng
        self.assertNotIn("Kuro-os", APP_JS)
        # đổi workspace thì bỏ lựa chọn và clipboard cũ; kết quả tìm về muộn bị bỏ
        self.assertIn("{ selectedFsItem = null; fsClipboard = null; }", APP_JS)
        self.assertIn('if ($("fs-search").value.trim() !== q) return;', APP_JS)
        # Sổ tay: hỏi trước khi đổi kho; Bộ não: xoá chữ lượt cũ khi xong lượt
        so_tay = (ROOT / "dashboard" / "so-tay.js").read_text(encoding="utf-8")
        self.assertEqual(so_tay.count("if (!boSua())"), 2)
        bo_nao = (ROOT / "dashboard" / "bo-nao.js").read_text(encoding="utf-8")
        self.assertIn('B.traLoi = "";', _cat(bo_nao, "if (/^turn_/.test(m.type)) {", "\n  };"))


@unittest.skipUnless(NODE, "máy không có node")
class SoatBangNode(unittest.TestCase):
    def test_su_kien_session_khong_keo_may_khac_doi_phien(self):
        khoi = _doan('if (m.type === "session") {', "if (m.provider !== undefined)")
        kq = _node("""
let session, busy, selectedAgent = "kuro", runningSessions, currentSessions = [{ id: "B" }];
function updateSendButtonState() {}
function xl(m) {""" + khoi + """ return "doi"; }
function thu(phien, khoa) {
  session = phien; busy = false; runningSessions = new Map(khoa.map(k => [k, { k }]));
  const r = xl({ id: "B" }) || "giu";
  return [r, session, [...runningSessions.keys()].sort().join(","), busy];
}
console.log(JSON.stringify({
  mayKhac: thu("A", ["A"]),              // máy khác tạo phiên B trong khi mình xem A đang chạy
  mayKhacTrong: thu(null, []),           // mình ở màn phiên trống, không gửi gì
  mayGuiMoi: thu(null, ["__pending__"]), // chính mình vừa gửi ở phiên mới
  guiRoiRoi: thu("C", ["__pending__"]),  // gửi phiên mới rồi kịp bấm sang phiên C
  mayGuiCu: thu("B", ["B"]),             // gửi tiếp ở phiên B đang xem
}));
""")
        self.assertEqual(kq["mayKhac"], ["giu", "A", "A,B", True])
        self.assertEqual(kq["mayKhacTrong"], ["giu", None, "B", True])
        self.assertEqual(kq["mayGuiMoi"], ["doi", "B", "B", False])
        self.assertEqual(kq["guiRoiRoi"], ["giu", "C", "B", True])   # __pending__ không bị rò
        self.assertEqual(kq["mayGuiCu"], ["doi", "B", "B", False])

    def test_loadSessions_bo_ket_qua_cu_va_loi_server(self):
        # specs/014: danh sách chung mọi cộng sự, mọi dự án; kết quả của lượt tải cũ bị bỏ khi đã có lượt mới hơn
        kq = _node("""
let session = "s1", currentSessions = [{ id: "s1" }], currentWorkspace = { path: "D:\\\\DuAn\\\\A" };
let traVe, chenLuot = false, veLai = 0, mo = [], goi = [];
const localStorage = { getItem: () => null };
function renderSessionList() { veLai++; }
function capNhatTheDeXuat() {}
async function openSession(id) { mo.push(id); session = id; }
function newSession() { mo.push("moi"); session = null; }
async function loadSessionContext() {}
async function fetch(u) { goi.push(u); if (chenLuot) luotTaiPhien++; return traVe; }
""" + _doan("// specs/014: cột trái hiện hội thoại của mọi cộng sự, gom theo dự án (thư mục làm việc)\n",
            "// Gom hội thoại theo dự án:") + """
(async () => {
  const out = {};
  traVe = { ok: false, json: async () => ({ detail: "loi" }) };
  await loadSessions(); out.loi = [Array.isArray(currentSessions), currentSessions.length, veLai];
  traVe = { ok: true, json: async () => [{ id: "cu1" }, { id: "cu2" }] }; chenLuot = true;
  await loadSessions(); out.luotCu = [currentSessions.length, veLai];
  chenLuot = false;
  traVe = { ok: true, json: async () => [{ id: "b1", workspace: "D:/DuAn/B" }, { id: "a1", workspace: "d:/duan/a/" }] };
  await loadSessions(); out.thuong = [currentSessions.length, veLai, mo.join(","), goi[0]];
  console.log(JSON.stringify({ ...out, khoa: [khoaDuAn("D:\\\\DuAn\\\\A\\\\"), tenDuAn("D:/DuAn/Cau Bach Dang/"), tenDuAn("")] }));
})();
""")
        self.assertEqual(kq["loi"], [True, 1, 0])
        self.assertEqual(kq["luotCu"], [1, 0])
        # phiên đang xem không còn: mở hội thoại mới nhất của ĐÚNG dự án đang mở, không nhảy sang dự án khác
        self.assertEqual(kq["thuong"], [2, 1, "a1", "/api/sessions?agent=all&workspace=all&limit=300"])
        self.assertEqual(kq["khoa"], ["d:/duan/a", "Cau Bach Dang", "Chưa gắn dự án"])

    def test_sendChatMessage_chan_gui_chong_va_tep_chua_tai_xong(self):
        kq = _node("""
const WebSocket = { OPEN: 1 }; let ws = { readyState: 1 }, session = "s1";
let ban = false, pendingAttachments = [], baoLoi = 0, khoa = 0;
function alert() { baoLoi++; }
function isCurrentSessionBusy() { return ban; }
function setBusy() { khoa++; throw new Error("dung o day"); }   // qua được 2 chốt chặn là đủ
""" + _ham("function sendChatMessage(displayText, promptToSend) {") + """
function thu(b, tep) {
  ban = b; pendingAttachments = tep; baoLoi = 0; khoa = 0;
  try { sendChatMessage("a", "a"); } catch (_) {}
  return [baoLoi, khoa, pendingAttachments.length];
}
console.log(JSON.stringify({
  ban: thu(true, []),
  dangTai: thu(false, [{ filename: "a.jpg", uploading: true }]),
  taiLoi: thu(false, [{ filename: "a.jpg", uploading: false, error: "Lỗi tải" }]),
  xong: thu(false, [{ filename: "a.jpg", path: "D:/a.jpg", uploading: false }]),
}));
""")
        self.assertEqual(kq["ban"], [0, 0, 0])
        self.assertEqual(kq["dangTai"], [1, 0, 1])   # báo người dùng, không gửi, giữ nguyên chip
        self.assertEqual(kq["taiLoi"], [1, 0, 1])
        self.assertEqual(kq["xong"], [0, 1, 1])

    def test_phim_tat_cay_thu_muc_chi_chay_trong_tab_thu_muc(self):
        khoi = _doan("// Phím tắt bàn phím khi chọn tệp trong cây thư mục\n", '\nif ($("btn-toggle-recent-ws"))')
        kq = _node("""
let xuLy, tab = true, hopThoai = null, boiDen = "", goi = [];
let selectedFsItem = { path: "a.txt", is_dir: false }, fsClipboard = null;
const document = { activeElement: { tagName: "DIV" }, addEventListener: (_, f) => { xuLy = f; }, querySelector: () => hopThoai };
const window = { getSelection: () => boiDen };
function isExplorerTabActive() { return tab; }
function promptRename() { goi.push("f2"); }
function confirmDelete() { goi.push("xoa"); }
function copyFsItem() { goi.push("chep"); }
function pasteFsItem() { goi.push("dan"); }
function openFileNative() { goi.push("mo"); }
""" + khoi + """
function thu(t, h, b) {
  tab = t; hopThoai = h; boiDen = b; goi = []; let chan = 0;
  for (const e of [{ key: "Delete" }, { key: "c", ctrlKey: true }, { key: "Enter" }, { key: "F2" }]) {
    e.preventDefault = () => { chan++; }; xuLy(e);
  }
  return [goi.join(","), chan];
}
console.log(JSON.stringify({
  dung: thu(true, null, ""),
  tabKhac: thu(false, null, ""),
  hopThoai: thu(true, {}, ""),
  boiDen: thu(true, null, "chu dang boi den"),
}));
""")
        self.assertEqual(kq["dung"], ["xoa,chep,mo,f2", 4])
        for ca in ("tabKhac", "hopThoai", "boiDen"):
            self.assertEqual(kq[ca], ["", 0], ca)   # không nuốt Ctrl+C/Enter/Delete ở nơi khác

    def test_kuroHoi_giu_ban_nhap_o_chat_chinh(self):
        than = _doan("window.__kuroHoi = function(text) {", "\n};")
        kq = _node("""
let busy = false, daGui = [], suKien = 0;
class Event { constructor(t) { this.type = t; } }
const o = { value: "", dispatchEvent: () => { suKien++; } };
const f = { requestSubmit: () => { daGui.push(o.value); o.value = ""; } };   // như handler submit: đọc ô rồi xoá
function $(id) { return id === "q" ? o : f; }
function hoi(text) {""" + than + """
}
function thu(nhap) { o.value = nhap; daGui = []; suKien = 0; const r = hoi("cau hoi nao"); return [r, daGui, o.value, suKien]; }
console.log(JSON.stringify({ coNhap: thu("dang go do"), trong: thu("") }));
""")
        self.assertEqual(kq["coNhap"], [True, ["cau hoi nao"], "dang go do", 1])
        self.assertEqual(kq["trong"], [True, ["cau hoi nao"], "", 0])

    def test_moChiTiet_bo_phan_hoi_ve_muon(self):
        than = _doan("  async function _moChiTiet(uid) {", "\n  }\n")
        kq = _node("""
const o = {}; function $(id) { return o[id] || (o[id] = {}); }
const md = (s) => s;
let _activeUid = null, _activeItem = null, cho = {};
let _ds = [{ uid: "A", da_doc: false }, { uid: "B", da_doc: false }];
function _setBadge() {} function _renderList() {}
function fetch(url) { return new Promise((xong) => { cho[decodeURIComponent(url.split("/").pop())] = xong; }); }
const tra = (uid, ok = true) => cho[uid]({ ok, json: async () => ({ uid, noi_dung_md: "noi dung " + uid, path: uid + ".md" }) });
async function _moChiTiet(uid) {""" + than + """
}
(async () => {
  const out = {};
  let a = _moChiTiet("A"), b = _moChiTiet("B");
  tra("B"); await b; tra("A"); await a;            // A về sau B
  out.muon = [_activeItem.uid, $("tb-detail-content").innerHTML, _ds.every((r) => r.da_doc)];
  a = _moChiTiet("A"); b = _moChiTiet("B");
  tra("B"); await b; tra("A", false); await a;     // lỗi của A không đè nội dung B
  out.loiMuon = [_activeItem.uid, $("tb-detail-content").innerHTML];
  console.log(JSON.stringify(out));
})();
""")
        self.assertEqual(kq["muon"], ["B", "noi dung B", True])
        self.assertEqual(kq["loiMuon"], ["B", "noi dung B"])


@unittest.skipUnless(NODE, "máy không có node")
class TuChonCongSu(unittest.TestCase):
    """specs/014: hội thoại mới gửi "auto", giao diện đi theo cộng sự máy chủ chọn, nút "đổi"."""

    def test_gui_auto_khi_phien_moi_chua_chon_tay(self):
        self.assertIn('agent: tuChon ? "auto" : selectedAgent,', _ham("function sendChatMessage(displayText, promptToSend) {"))
        i = APP_JS.index("function dangTuChon()")
        kq = _node("let session = null, agentTay = false;\n" + APP_JS[i:APP_JS.index("\n", i)] + """
const r = [dangTuChon()];
agentTay = true; r.push(dangTuChon());
agentTay = false; session = "s1"; r.push(dangTuChon());
console.log(JSON.stringify(r));
""")
        self.assertEqual(kq, [True, False, False])

    def test_giao_dien_theo_cong_su_duoc_chon(self):
        kq = _node("""
let selectedAgent = "kuro-core", ve = 0, dau = 0;
const bot = { a: {}, setAttribute(k, v) { this.a[k] = v; } };
const runningSessions = new Map([["B", { botEl: bot }]]);
function renderAgentList() { ve++; }
function updateActiveAgentUI() { dau++; }
function currentAgent() { return { name: "Kỹ sư " + selectedAgent }; }
""" + _ham("function nhanCongSuDuocChon(m) {") + """
nhanCongSuDuocChon({ id: "B", agent: "ky-su-qs" });
const lan1 = [selectedAgent, ve, dau, bot.a["data-sender"]];
nhanCongSuDuocChon({ id: "B", agent: "ky-su-qs" });   // cùng cộng sự: không vẽ lại danh sách
nhanCongSuDuocChon({ id: "khac" });                    // máy chủ cũ không gửi agent: giữ nguyên
console.log(JSON.stringify({ lan1, sau: [selectedAgent, ve, dau] }));
""")
        self.assertEqual(kq["lan1"], ["ky-su-qs", 1, 1, "KỸ SƯ KY-SU-QS"])
        self.assertEqual(kq["sau"], ["ky-su-qs", 1, 3])

    def test_doi_cong_su(self):
        kq = _node("""
let session = null, selectedAgent = "kuro-core", agentTay = false, phienGhim = false, goi = [], ok = true, tai = 0, bao = 0;
const localStorage = { setItem() {} };
function alert() { bao++; }
function renderAgentList() {} function updateActiveAgentUI() {} function veDoiCongSu() {}
async function loadSessions() { tai++; }
async function fetch(u, o) { goi.push(u + " " + o.body); return { ok, json: async () => ({ detail: "bận" }) }; }
""" + _ham("async function doiCongSu(slug) {") + """
(async () => {
  await doiCongSu("ky-su-qs");                       // phiên mới: chỉ chọn sẵn, không gọi máy chủ
  const moi = [selectedAgent, agentTay, goi.length, tai];
  await doiCongSu("auto");
  const veAuto = [selectedAgent, agentTay];
  session = "s 1"; await doiCongSu("ky-su-qaqc");    // phiên đã có: lưu ở máy chủ rồi tải lại danh sách
  const cu = [selectedAgent, agentTay, goi[0], tai];
  const ghim = phienGhim;
  await doiCongSu("auto");                           // phiên đã có: bỏ ghim ở máy chủ, giữ cộng sự đang có
  const boGhim = [selectedAgent, phienGhim, goi[1]];
  ok = false; await doiCongSu("ky-su-trac-dia");     // máy chủ từ chối (đang trả lời): giữ cộng sự cũ
  console.log(JSON.stringify({ moi, veAuto, cu, ghim, boGhim, loi: [selectedAgent, bao, tai, phienGhim] }));
})();
""")
        self.assertEqual(kq["moi"], ["ky-su-qs", True, 0, 0])
        self.assertEqual(kq["veAuto"], ["ky-su-qs", False])
        self.assertEqual(kq["cu"], ["ky-su-qaqc", True, '/api/sessions/s%201/agent {"agent":"ky-su-qaqc"}', 1])
        self.assertEqual(kq["ghim"], True)
        self.assertEqual(kq["boGhim"], ["ky-su-qaqc", False, '/api/sessions/s%201/agent {"agent":"auto"}'])
        self.assertEqual(kq["loi"], ["ky-su-qaqc", 1, 2, False])


class GiaoDienGon(unittest.TestCase):
    """specs/014 giai đoạn 2, 3: cột trái là hội thoại theo dự án, cộng sự ẩn, thanh trên ít nút."""
    HTML = (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8")

    def test_bo_cuc_tinh(self):
        h = self.HTML
        trai = _cat(h, '<aside id="agents-sidebar">', "</aside>")
        chats = _cat(trai, '<div id="view-chats" class="sidebar-view">', "VIEW 1: DANH SÁCH CỘNG SỰ")
        for can in ('id="btn-new-conv"', 'id="session-search"', 'id="sessions"'):
            self.assertIn(can, chats)
        self.assertIn('<div id="view-agents" class="sidebar-view" style="display:none;">', trai)   # cộng sự ẩn sẵn
        self.assertIn('id="tab-btn-agents" type="button" hidden', trai)
        self.assertIn('id="gear"', trai)                                                           # cài đặt vẫn ở chân cột
        self.assertNotIn('id="view-history"', h)
        self.assertNotIn('id="tab-btn-history"', h)
        self.assertIn('<aside id="history-sidebar" class="collapsed">', h)                         # bảng phải đóng sẵn
        tren = _cat(h, '<div class="header-controls">', "</header>")
        hien = [d for d in tren.split("<button ")[1:] if " hidden>" not in d.split("\n")[0]]
        self.assertLessEqual(len(hien), 5, [d[:40] for d in hien])                                 # TC5
        menu = _cat(h, '<div id="hdr-more-menu"', '<div id="sidebar-backdrop"')
        for nid in ("btn-hdr-agents", "btn-version-header", "btn-remote-header", "btn-floating-mini", "btn-bo-nao",
                    "btn-pet", "btn-thong-bao", "btn-token-stats", "btn-theme-toggle", "gear2"):
            self.assertEqual(h.count(f'<button id="{nid}"'), 1, nid)                               # nút cũ còn nguyên, không trùng
            self.assertIn(f'<button id="{nid}"', menu)

    @unittest.skipUnless(NODE, "máy không có node")
    def test_hoi_thoai_gom_theo_du_an(self):
        kq = _node("""
const kho = {};
const localStorage = { getItem: (k) => kho[k] || null, setItem: (k, v) => { kho[k] = v; } };
const hop = { innerHTML: "", con: [], appendChild(x) { this.con.push(x); } };
const tim = { value: "" };
function $(id) { return id === "sessions" ? hop : tim; }
Object.defineProperty(hop, "innerHTML", { set(v) { this.con = []; this._h = v; }, get() { return this._h; } });
const document = { createElement: () => ({ setAttribute(k, v) { this[k] = v; } }) };
function kuroIcon() { return ""; }
function escapeHtml(x) { return x; }
function createSessionItem(s) { return { phien: s.id }; }
let goiDoi = [], mo = [];
async function switchWorkspace(p, ten, tao) { goiDoi.push([p, ten, tao]); }
async function openSession(id) { mo.push(id); }
let currentWorkspace = { path: "D:\\\\DuAn\\\\A", name: "Dự Án A" }, recentWorkspaces = [{ path: "d:/duan/b", name: "Cầu B" }];
let currentSessions = [
  { id: "b1", title: "Mới nhất ở B", workspace: "d:/duan/b" },
  { id: "a1", title: "Dự toán cống", workspace: "d:/duan/a" },
  { id: "a2", title: "Tiến độ", workspace: "d:/duan/a" },
  { id: "k1", title: "Không gắn dự án", workspace: "" },
];
""" + _doan("// specs/014: cột trái hiện hội thoại của mọi cộng sự, gom theo dự án (thư mục làm việc)\n",
            "async function loadSessions(agentSlug) {")
            + _doan("// Gom hội thoại theo dự án: dự án đang mở đứng đầu và mở sẵn, dự án khác thu gọn; bấm tên dự án để thu/mở\n",
                    "function getProviderShort") .split("function createSessionItem(")[0] + """
const ve = () => hop.con.map((x) => x.phien || ("[" + x.innerHTML.replace(/<[^>]+>/g, " ").trim().replace(/\\s+/g, " ") + (x.className.includes("dong") ? " dong" : "") + "]"));
(async () => {
  const out = {};
  renderSessionList(); out.dau = ve();
  hop.con.find((x) => x.innerHTML && x.innerHTML.includes("Cầu B")).onclick(); out.moB = ve();
  out.nho = JSON.parse(kho.kuro_nhom_du_an_dong);
  tim.value = "tiến"; renderSessionList(); out.loc = ve();
  tim.value = "zzz"; renderSessionList(); out.rong = hop.innerHTML.includes("Không tìm thấy");
  await moPhien(currentSessions[1]); await moPhien(currentSessions[0]); await moPhien(currentSessions[3]);
  console.log(JSON.stringify({ ...out, goiDoi, mo }));
})();
""")
        # dự án đang mở đứng đầu và mở sẵn; dự án khác thu gọn, dùng tên thật trong danh sách dự án gần đây
        self.assertEqual(kq["dau"], ["[Dự Án A 2]", "a1", "a2", "[Cầu B 1 dong]", "[Chưa gắn dự án 1 dong]"])
        self.assertEqual(kq["moB"], ["[Dự Án A 2]", "a1", "a2", "[Cầu B 1]", "b1", "[Chưa gắn dự án 1 dong]"])
        self.assertEqual(kq["nho"], {"d:/duan/b": False})
        self.assertEqual(kq["loc"], ["[Dự Án A 1]", "a2"])
        self.assertTrue(kq["rong"])
        # chỉ chuyển thư mục khi hội thoại thuộc dự án khác, và không tự tạo thư mục đã mất
        self.assertEqual(kq["goiDoi"], [["d:/duan/b", "Cầu B", False]])
        self.assertEqual(kq["mo"], ["a1", "b1", "k1"])

    @unittest.skipUnless(NODE, "máy không có node")
    def test_cay_phien_con(self):
        """specs/015: phiên con nằm dưới phiên mẹ cùng dự án, gập được; mồ côi, khác dự án, đang tìm kiếm thì hiện phẳng."""
        kq = _node("""
const kho = {};
const localStorage = { getItem: (k) => kho[k] || null, setItem: (k, v) => { kho[k] = v; } };
const hop = { con: [], appendChild(x) { this.con.push(x); } };
Object.defineProperty(hop, "innerHTML", { set(v) { this.con = []; }, get() { return ""; } });
const tim = { value: "" };
function $(id) { return id === "sessions" ? hop : tim; }
const document = { createElement: () => ({ setAttribute() {} }) };
function kuroIcon() { return ""; }
function escapeHtml(x) { return x; }
function createSessionItem(s, cap, soCon) { return { phien: s.id + ":" + (cap || 0) + ":" + (soCon || 0) }; }
let currentWorkspace = { path: "d:/duan/a", name: "A" }, recentWorkspaces = [];
let currentSessions = [
  { id: "con2", title: "con hai", workspace: "d:/duan/a", parent: "me" },
  { id: "khac", title: "khác dự án", workspace: "d:/duan/b", parent: "me" },
  { id: "chat", title: "chắt", workspace: "d:/duan/a", parent: "chau" },
  { id: "me", title: "mẹ", workspace: "d:/duan/a", parent: "" },
  { id: "chau", title: "cháu", workspace: "d:/duan/a", parent: "con1" },
  { id: "moCoi", title: "mồ côi", workspace: "d:/duan/a", parent: "da-xoa" },
  { id: "con1", title: "con một", workspace: "d:/duan/a", parent: "me" },
  { id: "cu", title: "phiên cũ", workspace: "d:/duan/a" },
];
""" + _doan("// specs/014: cột trái hiện hội thoại của mọi cộng sự, gom theo dự án (thư mục làm việc)\n",
            "async function lamMoiDanhSachPhien() {")
            + _doan("// Gom hội thoại theo dự án: dự án đang mở đứng đầu và mở sẵn, dự án khác thu gọn; bấm tên dự án để thu/mở\n",
                    "// Mở hội thoại; hội thoại thuộc dự án khác") + """
const ve = () => hop.con.filter((x) => x.phien).map((x) => x.phien);
const out = {};
renderSessionList(); out.cay = ve();
phienConDong = { con1: true }; renderSessionList(); out.gap = ve();
phienConDong = {}; tim.value = "ch"; renderSessionList(); out.tim = ve();
tim.value = ""; currentSessions = [["c", "nhom"], ["roi", ""], ["nhom", ""], ["roi2", ""]].map(([id, parent]) => ({ id, parent, title: id, workspace: "d:/duan/a" }));
renderSessionList(); out.nhom = ve();
console.log(JSON.stringify(out));
""")
        # mẹ rồi các con theo thứ tự mới dùng trước; cấp 3 vẫn vẽ (giao diện tự giới hạn thụt 2 cấp); dự án B đang thu gọn
        self.assertEqual(kq["cay"], ["me:0:2", "con2:1:0", "con1:1:1", "chau:2:1", "chat:3:0", "moCoi:0:0", "cu:0:0"])
        self.assertEqual(kq["gap"], ["me:0:2", "con2:1:0", "con1:1:1", "moCoi:0:0", "cu:0:0"])
        self.assertEqual(kq["tim"], ["chat:0:0", "chau:0:0"])
        self.assertEqual(kq["nhom"], ["nhom:0:1", "c:1:0", "roi:0:0", "roi2:0:0"])   # specs/019: nhóm đứng theo phiên con mới dùng nhất
        # nút tách phiên con: không tạo phiên rỗng, câu hỏi đầu gửi kèm mã phiên mẹ rồi quên ngay
        self.assertIn("parent: session ? undefined : (phienMeCho || undefined)", _ham("function sendChatMessage(displayText, promptToSend) {"))
        self.assertIn('phienMeCho = "";', _ham("function newSession() {"))
        self.assertIn("btn-tach-phien", _ham("function createSessionItem(s, cap = 0, soCon = 0) {"))
        self.assertIn("body .session-item.cap-2 { margin-left: 28px; }", self.HTML)

    @unittest.skipUnless(NODE, "máy không có node")
    def test_cot_trai_ba_khung(self):
        kq = _node("""
const pt = {};
function $(id) { return pt[id] || (pt[id] = { id, hidden: false, style: {}, lop: new Set(), classList: { toggle: (c, b) => b ? pt[id].lop.add(c) : pt[id].lop.delete(c) } }); }
function syncExplorerWatchState() {} let fsRootData = null, lamMoi = 0; function refreshFsTree() { lamMoi++; }
""" + _ham("function switchSidebarTab(tabName) {") + """
const xem = () => ["chats", "explorer", "agents"].map((t) => $("view-" + t).style.display + ($("tab-btn-" + t).lop.has("active") ? "*" : "")).join(" ") + ($("tab-btn-agents").hidden ? " an" : " hien");
const out = {};
for (const t of ["chats", "explorer", "agents", "la-hoac"]) { switchSidebarTab(t); out[t] = xem(); }
console.log(JSON.stringify({ ...out, lamMoi }));
""")
        self.assertEqual(kq["chats"], "flex* none none an")
        self.assertEqual(kq["explorer"], "none flex* none an")
        self.assertEqual(kq["agents"], "none none flex* hien")       # tab Cộng sự chỉ hiện khi mở từ menu "..."
        self.assertEqual(kq["la-hoac"], "flex* none none an")
        self.assertEqual(kq["lamMoi"], 1)

    def test_the_goi_y_phien_con(self):
        """specs/015 giai đoạn 2: giấu khối đánh dấu lúc chữ đang chạy; thẻ có hai nút, thẻ đã mở dẫn sang phiên con."""
        ma = "\n".join(_ham(f"function {t}(") for t in ("escapeHtml", "anKhoiDeXuat", "nutDaMoHtml", "veDeXuat")) + """
const kuroIcon = () => "";
let currentSessions = [{ id: "c1", parent: "me", title: "Việc A" }, { id: "c2", parent: "khac", title: "Việc C" }];
let html = "";
const bot = { nextElementSibling: null, insertAdjacentHTML: (_, h) => { html = h; } };
veDeXuat(bot, [{ tieu_de: "Việc A", noi_dung: "nd <i>" }, { tieu_de: 'Việc "B"', noi_dung: "x" }, { tieu_de: "Việc C", noi_dung: "y" }], "me");
console.log(JSON.stringify({
  an: ["Xong.\\n<de_xuat_phien tieu_de=\\"A\\">nd", "Xong.<de_xu", "a < b", "Xong.<del>", ""].map(anKhoiDeXuat),
  daMo: (html.match(/data-sang-phien="c1"/g) || []).length,
  mo: (html.match(/data-mo-phien-con/g) || []).length,
  tai: (html.match(/data-lam-tai-day/g) || []).length,
  sach: html.includes("nd &lt;i&gt;") && !html.includes("<i>"),
  nhay: html.includes('data-tieu-de="Việc &quot;B&quot;"'),
}));
"""
        kq = _node(ma)
        self.assertEqual(kq["an"], ["Xong.\n", "Xong.", "a < b", "Xong.<del>", ""])
        self.assertEqual((kq["daMo"], kq["mo"], kq["tai"]), (1, 2, 2))   # Việc C là con của phiên khác: chưa mở ở đây
        self.assertTrue(kq["sach"] and kq["nhay"])
        self.assertIn('m.type === "de_xuat_phien"', APP_JS)
        self.assertIn("veDeXuat(bEl, td.de_xuat, id);", APP_JS)
        self.assertIn("veDeXuat(targetEl, sessData && sessData.deXuat, targetSid);", APP_JS)
        self.assertIn("md(anKhoiDeXuat(botText))", APP_JS)
        self.assertIn(".the-de-xuat", (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8"))

    def test_dong_bao_va_cham_chua_doc(self):
        """specs/015 giai đoạn 3: dòng báo "phiên con đã xong" có đường sang phiên con; thẻ tự ghi "đã mở" khi phiên con
        xuất hiện; chấm "xong, chưa đọc" được nhớ và gỡ khi mở phiên."""
        ma = "\n".join(_ham(f"function {t}(") for t in ("escapeHtml", "nutDaMoHtml", "capNhatTheDeXuat", "baoConHtml", "datChuaDoc")) + """
const kuroIcon = () => "";
const kho = {};
const localStorage = { setItem: (k, v) => { kho[k] = v; } };
let phienChuaDoc = {};
let currentSessions = [{ id: "c1", parent: "me", title: "Việc A" }];
const nut = (co) => ({ innerHTML: co ? "hai nút" : "" });
const the = (td, co) => { const n = nut(co); return { n, parentNode: { dataset: { me: "me" } }, dataset: { tieuDe: td },
  querySelector: (q) => q === ".dx-nut" ? n : (q === "[data-mo-phien-con]" && n.innerHTML === "hai nút" ? {} : null) }; };
const ds = [the("Việc A", true), the("Việc B", true)];
const document = { querySelectorAll: () => ds };
capNhatTheDeXuat();
datChuaDoc("p1", true); datChuaDoc("p2", true); datChuaDoc("p1", false); datChuaDoc("", true);
console.log(JSON.stringify({
  the: ds.map((t) => t.n.innerHTML.includes('data-sang-phien="c1"')),
  bao: baoConHtml({ id: "c<1" }, 'Phiên con "A" <b>'),
  baoKhongCon: baoConHtml({ id: "" }, "Chưa mở"),
  nho: kho.kuro_phien_chua_doc,
}));
"""
        kq = _node(ma)
        self.assertEqual(kq["the"], [True, False])
        self.assertIn('data-sang-phien="c&lt;1"', kq["bao"])
        self.assertIn("Phiên con &quot;A&quot; &lt;b&gt;", kq["bao"])
        self.assertNotIn("data-sang-phien", kq["baoKhongCon"])
        self.assertEqual(json.loads(kq["nho"]), {"p2": True})
        self.assertIn('m.type === "bao_phien_con"', APP_JS)
        self.assertIn("m.meta && m.meta.bao_con", APP_JS)
        self.assertIn("datChuaDoc(id, false);", APP_JS)
        self.assertIn(".cham-chua-doc", (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8"))

    def test_keo_rong_cot_trai(self):
        """Cột trái kéo rộng hẹp được nhưng không quá hẹp, không quá nửa cửa sổ; giao diện có thanh kéo."""
        kq = _node(_ham("function gioiHanCotTrai(") + """
console.log(JSON.stringify([gioiHanCotTrai(50, 1600), gioiHanCotTrai(333.4, 1600), gioiHanCotTrai(900, 1600), gioiHanCotTrai(500, 800)]));
""")
        self.assertEqual(kq, [220, 333, 520, 400])
        self.assertIn('id="keo-cot-trai"', (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
