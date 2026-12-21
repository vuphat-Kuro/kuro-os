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
let session, busy, selectedAgent = "kuro", runningSessions;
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
        kq = _node("""
let selectedAgent = "x", session = "s1", currentSessions = [{ id: "s1" }], currentWorkspace = {};
let traVe, doiAgent = false, veLai = 0;
function renderSessionList() { veLai++; }
async function openSession() {}
function newSession() {}
async function loadSessionContext() {}
async function fetch() { if (doiAgent) selectedAgent = "y"; return traVe; }
""" + _ham("async function loadSessions(agentSlug) {") + """
(async () => {
  const out = {};
  traVe = { ok: false, json: async () => ({ detail: "loi" }) };
  await loadSessions("x"); out.loi = [Array.isArray(currentSessions), currentSessions.length, veLai];
  traVe = { ok: true, json: async () => [{ id: "cu1" }, { id: "cu2" }] }; doiAgent = true;
  await loadSessions("x"); out.doiAgent = [currentSessions.length, veLai];
  doiAgent = false; selectedAgent = "x";
  await loadSessions("x"); out.thuong = [currentSessions.length, veLai];
  console.log(JSON.stringify(out));
})();
""")
        self.assertEqual(kq["loi"], [True, 1, 0])
        self.assertEqual(kq["doiAgent"], [1, 0])
        self.assertEqual(kq["thuong"], [2, 1])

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


if __name__ == "__main__":
    unittest.main()
