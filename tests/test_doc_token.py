"""Đọc nhật ký token bằng Rust (specs/017, giai đoạn A): số phải giống hệt bản Python, Rust hỏng thì vẫn có số."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

GOC = Path(__file__).resolve().parent.parent
# Đặt TRƯỚC khi nạp mã Kuro: chạy chung bộ test, tệp nào nạp config trước thì mọi test sau dùng state và não của tệp đó
for _k in ("KURO_STATE_DIR", "KURO_BRAINS_DIR"):
    os.environ[_k] = tempfile.mkdtemp()
sys.path.insert(0, str(GOC / "server"))
import token_stats as T  # noqa: E402


def goi(ma, ts="2026-12-01T10:00:00.123Z", usage=None, model="claude-opus-5-6", **them):
    return {"type": "assistant", "timestamp": ts, "message": {"id": ma, "model": model, "content": [{"text": 'có "usage" và \\ "assistant"'}],
            "usage": usage or {"input_tokens": 3, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 5000, "output_tokens": 7,
                               "cache_creation": {"ephemeral_1h_input_tokens": 60}, "la": [1]}}, **them}


def codex(vao, doc, ra, ts="2026-12-01T18:00:00Z", **them):
    return {"timestamp": ts, "type": "event_msg", "payload": {"type": "token_count", "info": {
        "last_token_usage": {"input_tokens": vao, "cached_input_tokens": doc, "output_tokens": ra, **them}}}}


CLAUDE = [
    {"type": "user", "message": {"content": "<lệnh> bỏ qua"}},
    {"type": "user", "message": {"content": [{"type": "tool_result", "content": "không phải câu hỏi"}]}},
    {"type": "user", "message": {"content": "Tính khối lượng\nmố M1 " + "ấ" * 120}},
    {"type": "user", "message": {"content": "câu sau không lấy"}},
    goi("m1", entrypoint="sdk-py", cwd="D:\\Dự án\\Cầu A"), goi("m1"),                    # một lần gọi ghi hai dòng
    goi("m2", "2026-12-01T16:59:59Z"), goi("m3", "2026-12-01T17:00:00Z", entrypoint="cli"),   # hai phía nửa đêm giờ Việt Nam
    goi("m4", "2026-12-31T23:30:00Z", {"output_tokens": 9}),
    goi("m5", "2028-02-29T20:00:00Z"),
    goi("m6", model="<synthetic>"), {"type": "assistant", "message": {"id": "m7", "usage": {}}},
    {"type": "assistant", "message": {"id": "m8", "usage": None}}, {"type": "progress", "message": {"usage": {"output_tokens": 5}, "id": "assistant"}},
]
CODEX = [
    {"payload": {"originator": "codex_exec", "cwd": "E:/dự-án"}}, {"type": "turn_context", "payload": {"model": "gpt-6"}},
    codex(3000, 2000, 10), codex(100, 500, 1, cache_write_input_tokens=4),                # đọc lại nhiều hơn đầu vào: không âm
    {"timestamp": "2026-12-01T18:00:00Z", "payload": {"type": "token_count", "info": None}}, codex(9000, 1, 2),
]


@unittest.skipUnless(os.name == "nt", "kuro-vo.exe chỉ chạy trên Windows")
class DocTokenRust(unittest.TestCase):
    def setUp(self):
        tam = tempfile.TemporaryDirectory()
        self.addCleanup(tam.cleanup)
        self.tm = Path(tam.name) / "nhật ký"
        self.tm.mkdir()
        mock.patch.dict(T._cache, clear=True).start()
        self.addCleanup(mock.patch.stopall)

    def ghi(self, ten, ban_ghi, dau=b"", cuoi=b""):
        f = self.tm / ten
        f.write_bytes(dau + "\n".join(json.dumps(b, ensure_ascii=i % 2 == 0, separators=(",", ":")) for i, b in enumerate(ban_ghi)).encode() + cuoi)
        return str(f)

    def so(self, f, loai):
        sach = lambda d: {k: v for k, v in d.items() if v is not None}
        r = T._doc_rust([(f, loai)])
        self.assertIn(f, r, "Rust không đọc được tệp này")
        self.assertEqual(sach(r[f]), sach((T._doc_claude if loai == "claude" else T._doc_codex)(f)))
        return r[f]

    def test_claude_giong_python(self):
        r = self.so(self.ghi("a.jsonl", CLAUDE, cuoi=b'\n{"type":"assistant","message":{"usage":{"inp'), "claude")   # dòng cuối ghi dở
        self.assertEqual(sum(v[4] for v in r["theo_ngay"].values()), 5)
        self.so(self.ghi("b.jsonl", CLAUDE, dau=b"khong phai json \"usage\" \"assistant\"\r\n\xff\xfe\n"), "claude")
        self.so(self.ghi("rong.jsonl", []), "claude")

    def test_codex_giong_python(self):
        self.so(self.ghi("a.jsonl", CODEX), "codex")
        self.so(self.ghi("b.jsonl", [{"payload": {"originator": "vscode"}}, codex(5, 1, 1)]), "codex")
        self.so(self.ghi("hong.jsonl", CODEX[1:], dau=b"dong dau hong\n"), "codex")

    def test_gap_la_thi_de_python_doc(self):
        la = self.ghi("la.jsonl", [goi("m1", "2026-12-01T10:00:00+07:00")])     # giờ không phải UTC: Rust không đoán
        tot = self.ghi("tot.jsonl", CLAUDE)
        mat = str(self.tm / "khong-co.jsonl")
        with mock.patch.object(T.os, "stat", side_effect=lambda f, *a, **k: os.lstat(la if f == mat else f)):
            self.assertEqual(list(T._doc_rust([(la, "claude"), (mat, "claude"), (tot, "claude")])), [tot])

    def test_rust_hong_van_co_so(self):
        nha = self.tm / "nhà"
        p = nha / ".claude" / "projects" / "du-an"
        p.mkdir(parents=True)
        nay = T.dt.datetime.now(T.dt.timezone.utc).isoformat().replace("+00:00", "Z")
        (p / "s.jsonl").write_text(json.dumps(goi("m1", nay, entrypoint="cli")), encoding="utf-8")
        dung = T.thong_ke(1, home=nha)["nguon"]
        self.assertEqual(dung["Claude Code (terminal)"]["ra"], 7)
        for loi in (OSError("diệt virus chặn"), T.subprocess.TimeoutExpired("x", 1)):
            T._cache.clear()
            with mock.patch.object(T.chon_vo, "ban_sao", side_effect=loi):
                self.assertEqual(T.thong_ke(1, home=nha)["nguon"], dung)

    def test_nho_qua_lan_mo_sau(self):
        f = self.ghi("a.jsonl", CLAUDE)
        nho = self.tm / "nho.json"
        with mock.patch.object(T, "_NHO", nho), mock.patch.object(T, "_da_nap", False):
            T._doc_rust([(f, "claude")])
            cu = dict(T._cache)
            T._luu_nho()
            T._cache.clear()
            T._nap_nho()
            self.assertEqual(T._cache, cu)
            for hong in ("{", '{"ban":0,"tep":{}}', "[]", '{"ban":1,"tep":3}'):
                nho.write_text(hong, encoding="utf-8")
                T._cache.clear()
                T._da_nap = False
                T._nap_nho()
                self.assertEqual(T._cache, {})


if __name__ == "__main__":
    unittest.main()
