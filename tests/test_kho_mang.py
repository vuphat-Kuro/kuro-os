"""Chặn cứng xóa tệp trên kho mạng công ty. Chạy: .venv\\Scripts\\python -m unittest tests.test_kho_mang"""
import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TMP = tempfile.mkdtemp()
os.environ["KURO_STATE_DIR"] = TMP
os.environ["KURO_BRAINS_DIR"] = TMP
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))

import agy_chan_xoa  # noqa: E402
import config  # noqa: E402
import engine  # noqa: E402

KHO = r"\\phuongthanhtranconsin.data.com\12.KỸ THUẬT THI CÔNG\Cau A"


def chan(tool: str, cwd: str | None = None, **vao) -> bool:
    out = asyncio.run(engine.chan_xoa_kho_mang({"tool_name": tool, "tool_input": vao, "cwd": cwd}, None, None))
    return out.get("hookSpecificOutput", {}).get("permissionDecision") == "deny"


class ChanXoaKhoMang(unittest.TestCase):
    def test_lenh_xoa_tren_kho_bi_chan(self):
        self.assertTrue(chan("Bash", command=f'Remove-Item -Recurse "{KHO}\\old"'))
        self.assertTrue(chan("Bash", command=f'cd "{KHO}"\nrm -rf tam'))
        self.assertTrue(chan("Bash", cwd=KHO, command="rm -rf tam"))                     # đường dẫn tương đối, đang đứng trên kho
        self.assertTrue(chan("mcp__kuro__tinh_python", cwd=KHO, code='import shutil; shutil.rmtree("tam")'))
        self.assertTrue(chan("PowerShell", command=f'robocopy D:\\1 "{KHO}" /MIR'))
        self.assertTrue(chan("mcp__kuro__tinh_python", code=f'import shutil; shutil.rmtree(r"{KHO}")'))
        self.assertTrue(chan("Write", file_path=r"D:\1\don.py", content=f'import os; os.remove(r"{KHO}\\a.xlsx")'))

    def test_viec_hop_le_khong_bi_chan(self):
        self.assertFalse(chan("Bash", command=r'Remove-Item D:\1\tam.xlsx'))            # xóa trên máy: được
        self.assertFalse(chan("Bash", cwd=TMP, command="rm -rf tam"))                    # đường dẫn tương đối trên máy: được
        self.assertFalse(chan("mcp__kuro__ghi_nho", cwd=KHO, noi_dung="nhớ delete bản nháp"))  # không phải tool chạy lệnh
        self.assertFalse(chan("Bash", command=f'Get-ChildItem "{KHO}"'))                 # đọc kho: được
        self.assertFalse(chan("Read", file_path=f"{KHO}\\del.xlsx"))                     # tool đọc: bỏ qua
        self.assertFalse(chan("Write", file_path=r"D:\1\bao-cao.md", content=f"Cần delete {KHO}"))  # báo cáo, không phải script

    def test_la_kho_mang(self):
        self.assertTrue(config.la_kho_mang(KHO + r"\x.xlsx"))
        self.assertFalse(config.la_kho_mang(Path(TMP)))

    def test_cli_nhac_luat_moi_luot(self):   # hội thoại agy/codex cũ cũng phải nhận luật kho mạng + quy tắc thư mục
        ws = Path(tempfile.mkdtemp())
        (ws / "QUY_TAC_LAM_VIEC.md").write_text("# QUY TẮC LÀM VIỆC\n- Kết quả lưu vào XUAT/\n", encoding="utf-8")
        p = engine.cli_prompt("dọn dẹp thư mục", first=False, ws_dir=str(ws))
        self.assertIn("CẤM XÓA", p)
        self.assertIn("XUAT/", p)
        self.assertTrue(p.endswith("dọn dẹp thư mục"))

    def test_doi_unc_sang_o_map(self):
        bmap = {"X:\\": r"\\phuongthanhtranconsin.data.com\Public"}
        self.assertEqual(
            config.doi_unc_sang_o_map(r"\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG", bmap),
            r"X:\KY THUAT THI CONG",
        )
        self.assertEqual(
            config.doi_unc_sang_o_map(r"\\phuongthanhtranconsin.data.com\Public", bmap),
            "X:\\",
        )
        # Không khớp tiền tố giả
        self.assertEqual(
            config.doi_unc_sang_o_map(r"\\phuongthanhtranconsin.data.com\Public2\a", bmap),
            r"\\phuongthanhtranconsin.data.com\Public2\a",
        )
        self.assertEqual(
            config.doi_unc_sang_o_map(r"\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG", {}),
            r"\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG",
        )

    def test_options_co_add_dirs_kho_mang(self):
        fake_dir = Path(tempfile.mkdtemp())
        sub = fake_dir / "KY THUAT THI CONG"
        sub.mkdir()
        bmap = {f"{fake_dir}\\": r"\\phuongthanhtranconsin.data.com\Public"}
        cu = config.DATA_PUBLIC_KTTC
        config.DATA_PUBLIC_KTTC = r"\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG"
        engine._KHO_MANG_TAM["khoa"] = None   # bỏ kết quả dò ổ mạng nhớ tạm của test khác
        try:
            with mock.patch.object(config, "_o_mang_da_map", return_value=bmap):
                opts = engine.options(None, cwd=TMP, provider="claude")
            self.assertEqual(opts.add_dirs, [str(sub)])
        finally:
            config.DATA_PUBLIC_KTTC = cu
            engine._KHO_MANG_TAM["khoa"] = None   # không để ổ giả lọt sang test sau

    def test_ngoai_le_nghia_duoc_phep(self):
        nghia_unc = r"\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\NGHIA"
        bmap = {
            "X:\\": r"\\phuongthanhtranconsin.data.com\Public",
            "Y:\\": r"\\phuongthanhtranconsin.data.com\12.KỸ THUẬT THI CÔNG",
        }
        with mock.patch.object(config, "_o_mang_da_map", return_value=bmap):
            self.assertFalse(chan("Bash", command=f'Remove-Item -Recurse "{nghia_unc}\\tam"'))
            self.assertFalse(chan("Bash", command='rm -rf "//phuongthanhtranconsin.data.com/Public/KY THUAT THI CONG/NGHIA/a.txt"'))
            self.assertFalse(chan("Bash", command=r'Remove-Item "X:\KY THUAT THI CONG\NGHIA\sub\a.txt"'))
            self.assertFalse(chan("Bash", command='rm -rf "/x/KY THUAT THI CONG/NGHIA/sub/a.txt"'))
            self.assertFalse(chan("mcp__kuro__tinh_python", code=f'import os; os.remove(r"{nghia_unc}\\a.txt")'))
            self.assertFalse(chan("Write", file_path=r"D:\1\don.py", content=f'import os; os.remove("{nghia_unc.replace(chr(92), chr(92)*2)}\\\\a.txt")'))
            # Lệnh thực tế L578 & L630: script dùng /x/.../NGHIA/... kèm .replace('/x/', 'X:\\') hoặc 'X:' + bs
            self.assertFalse(chan(
                "Bash",
                command=(
                    'T = "/x/KY THUAT THI CONG/NGHIA/01_THU_VIEN"\n'
                    'def mv(s, d): os.rename(s, d)\n'
                    'out = f.replace(\'/x/\', \'X:\\\\\').replace(\'/\', \'\\\\\')'
                ),
                description="Chuyển tệp trên ổ X: trong NGHIA",
            ))
            self.assertFalse(chan(
                "Bash",
                command=(
                    'bs = chr(92)\n'
                    'T = "/x/KY THUAT THI CONG/NGHIA/01_THU_VIEN"\n'
                    'def mv(s, d): os.rename(s, d)\n'
                    "out = f.replace('/x/', 'X:' + bs).replace('/', bs)\n"
                    "out2 = f.replace('/x/', f'X:{bs}')\n"
                    "out3 = f.replace('/x/', 'X:' + os.sep)"
                ),
            ))
            self.assertFalse(chan("Bash", command=r"xcopy /Y D:\1\a D:\1\b"))
            self.assertFalse(chan("Bash", command=r"del /F D:\1\a.txt"))
        self.assertTrue(config.duoc_phep_tren_kho_mang(nghia_unc, bmap))
        self.assertTrue(config.duoc_phep_tren_kho_mang(r"X:\KY THUAT THI CONG\NGHIA\sub\a.txt", bmap))
        self.assertFalse(config.la_kho_mang(f"{nghia_unc}\\sub\\a.txt"))

    def test_ngoai_le_khong_lam_ho_vung_cam(self):
        nghia_unc = r"\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\NGHIA"
        bmap = {
            "X:\\": r"\\phuongthanhtranconsin.data.com\Public",
            "Y:\\": r"\\phuongthanhtranconsin.data.com\12.KỸ THUẬT THI CÔNG",
        }
        la_goc = config.la_kho_mang

        def fake_la_kho_mang(p):
            s = str(p).strip()
            if s.upper().startswith(("X:", "Y:")):
                return not config.duoc_phep_tren_kho_mang(s, bmap)
            return la_goc(p)

        with mock.patch.object(config, "_o_mang_da_map", return_value=bmap), \
             mock.patch.object(config, "la_kho_mang", side_effect=fake_la_kho_mang):
            self.assertTrue(chan("Bash", command=f'Remove-Item -Recurse "{KHO}\\old"'))
            self.assertTrue(chan("Bash", command=r'Remove-Item "X:\KY THUAT THI CONG\BCSL HANG THANG\a.xlsx"'))
            self.assertTrue(chan("Bash", command=r'Remove-Item "X:\KY THUAT THI CONG\NGHIA2\a.xlsx"'))
            self.assertTrue(chan("Bash", command=f'Remove-Item "{nghia_unc}\\..\\BCSL\\a.xlsx"'))
            self.assertTrue(chan("Bash", command=r'cd "X:\KY THUAT THI CONG\NGHIA" && rm -rf ..\BCSL\a.xlsx'))
            self.assertTrue(chan("Bash", command=r'mv "X:\KY THUAT THI CONG\BCSL\a.xlsx" "X:\KY THUAT THI CONG\NGHIA\a.xlsx"'))
            self.assertTrue(chan("Bash", command=r'cd "X:\KY THUAT THI CONG\NGHIA" && rm -rf "Y:\Cau A\a.xlsx"'))
            self.assertTrue(chan("Bash", command='rm -rf "/x/KY THUAT THI CONG/BCSL HANG THANG/a.xlsx"'))
            self.assertTrue(chan("Bash", command=r'''os.remove("/x/KY THUAT THI CONG/BCSL/a.xlsx".replace('/x/', 'X:\\'))'''))
            self.assertTrue(chan("Bash", command=r'''T="/x/KY THUAT THI CONG/NGHIA/a"; os.remove("/x/KY THUAT THI CONG/BCSL/a.xlsx".replace('/x/', 'X:\\'))'''))
            self.assertTrue(chan("Bash", command=r'''T="/x/KY THUAT THI CONG/NGHIA/a"; p = "X:" + chr(92) + "BCSL"; os.remove(p)'''))
        self.assertFalse(config.duoc_phep_tren_kho_mang(r"X:\KY THUAT THI CONG\NGHIA2\a.md", bmap))
        self.assertTrue(config.la_kho_mang(r"\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\NGHIA2\a.md"))
        self.assertTrue(config.la_kho_mang(r"\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\BCSL HANG THANG\a.md"))

    def test_prompt_co_ngoai_le_nghia(self):
        opts = engine.options(None, cwd=TMP, provider="claude")
        app_txt = opts.system_prompt["append"]
        self.assertIn(r"KY THUAT THI CONG\NGHIA", app_txt)
        self.assertIn("NGOẠI LỆ KHO MẠNG ĐƯỢC PHÉP ĐỦ QUYỀN", app_txt)
        self.assertIn("TRỪ THƯ MỤC NGOẠI LỆ", app_txt)

    def test_claude_resume_cap_nhat_quy_tac(self):
        sid = "sess-cu-test"
        engine._QUY_TAC_DA_GUI.pop(f"claude:{sid}", None)
        p_moi, _ = engine._claude_turn_prompt("xóa Z_Cho_xoa", None, TMP)
        self.assertNotIn("<cap_nhat_quy_tac_kuro>", p_moi)

        p_res, rules_cur = engine._claude_turn_prompt("xóa Z_Cho_xoa", sid, TMP)
        self.assertIn("<cap_nhat_quy_tac_kuro>", p_res)
        self.assertIn("NGOẠI LỆ KHO MẠNG ĐƯỢC PHÉP ĐỦ QUYỀN", p_res)
        self.assertIn(r"KY THUAT THI CONG\NGHIA", p_res)
        self.assertTrue(p_res.endswith("xóa Z_Cho_xoa"))

        engine._QUY_TAC_DA_GUI[f"claude:{sid}"] = rules_cur
        p_lan2, _ = engine._claude_turn_prompt("lượt kế", sid, TMP)
        self.assertNotIn("<cap_nhat_quy_tac_kuro>", p_lan2)

        cu = list(config.KHO_MANG_DUOC_PHEP)
        try:
            config.KHO_MANG_DUOC_PHEP = cu + [r"\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\KHAC"]
            p_doi, _ = engine._claude_turn_prompt("lượt đổi", sid, TMP)
            self.assertIn("<cap_nhat_quy_tac_kuro>", p_doi)
            self.assertIn(r"KY THUAT THI CONG\KHAC", p_doi)
        finally:
            config.KHO_MANG_DUOC_PHEP = cu
            engine._QUY_TAC_DA_GUI.pop(f"claude:{sid}", None)


def chan_agy(ten: str, **args) -> bool:
    return agy_chan_xoa.quyet_dinh({"name": ten, "args": args}).get("decision") == "deny"


class ChanXoaAgy(unittest.TestCase):
    def test_chan(self):
        self.assertTrue(chan_agy("run_command", CommandLine=f'Remove-Item -LiteralPath "{KHO}\\a.pdf"', Cwd=r"d:\1"))
        self.assertTrue(chan_agy("delete_directory", DirectoryPath=KHO))
        self.assertTrue(chan_agy("write_to_file", TargetFile=r"D:\1\x.py", CodeContent=f'import os; os.remove(r"{KHO}\\a")'))

    def test_luon_tra_decision(self):   # agy coi đầu ra thiếu "decision" là từ chối, chặn mọi tool (lỗi bản 8ebf487)
        import subprocess
        hook = Path(__file__).resolve().parent.parent / "server" / "agy_chan_xoa.py"
        inp = '{"toolCall": {"name": "view_file", "args": {"AbsolutePath": "D:\\\\1\\\\a.xlsx"}}}'
        for flag, mong in (("1", "allow"), ("", "ask")):
            r = subprocess.run([sys.executable, str(hook)], input=inp.encode(), capture_output=True,
                               env={**os.environ, "KURO_AGY": flag})
            self.assertEqual(json.loads(r.stdout)["decision"], mong)

    def test_go_hook_cu(self):
        import cli_engines
        f = Path(TMP) / "hooks.json"
        f.write_text('{"kuro-chan-xoa-kho-mang": {}, "cua-nguoi-dung": {"enabled": true}}', encoding="utf-8")
        cu, cli_engines.HOOK_AGY = cli_engines.HOOK_AGY, f
        try:
            cli_engines.go_hook_agy()
        finally:
            cli_engines.HOOK_AGY = cu
        self.assertEqual(json.loads(f.read_text(encoding="utf-8")), {"cua-nguoi-dung": {"enabled": True}})

    def test_khong_chan(self):
        self.assertFalse(chan_agy("run_command", CommandLine=r"Remove-Item D:\1\a.pdf", Cwd=r"d:\1"))
        self.assertFalse(chan_agy("view_file", AbsolutePath=f"{KHO}\\del.pdf"))
        self.assertFalse(chan_agy("write_to_file", TargetFile=r"D:\1\bao-cao.md", CodeContent=f"delete {KHO}"))

    def test_ngoai_le_nghia(self):
        nghia_unc = r"\\phuongthanhtranconsin.data.com\Public\KY THUAT THI CONG\NGHIA"
        bmap = {"X:\\": r"\\phuongthanhtranconsin.data.com\Public"}
        with mock.patch.object(config, "_o_mang_da_map", return_value=bmap):
            self.assertFalse(chan_agy("delete_directory", DirectoryPath=f"{nghia_unc}\\tam"))
            self.assertFalse(chan_agy("run_command", CommandLine=r'Remove-Item "X:\KY THUAT THI CONG\NGHIA\a.txt"', Cwd=r"d:\1"))
            self.assertTrue(chan_agy("delete_directory", DirectoryPath=f"{nghia_unc}2\\tam"))


if __name__ == "__main__":
    unittest.main()
