"""Kiem thu kenh thong bao tu dong 00_THONG_BAO (Pha 2) trong server/giao_viec.py."""

import os
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

for _k in ("KURO_STATE_DIR", "KURO_BRAINS_DIR"):   # không đụng dữ liệu thật
    os.environ[_k] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
import giao_viec


def test_quet_thong_bao_tach_kenh_va_nhac_khi_mo(tmp_path, monkeypatch):
    cv_dir = tmp_path / "00_CHUYEN_VIEC"
    tb_dir = tmp_path / "00_THONG_BAO" / "Nghia_Kieu"
    cv_dir.mkdir(parents=True)
    tb_dir.mkdir(parents=True)

    monkeypatch.setenv("KURO_GIAO_VIEC_DIR", str(cv_dir))
    monkeypatch.setenv("KURO_TEN", "Nghia Kieu")
    monkeypatch.setattr(giao_viec, "DA_BAO_TB", tmp_path / "thong-bao-da-bao.json")
    monkeypatch.setattr(giao_viec, "_TB_KHOI_DONG_DA_BAO", False)

    today = datetime.now().strftime("%Y-%m-%d")
    f = tb_dir / "BAO_CAO_SANG_DCKL.md"
    f.write_text(
        f"---\nid: bc-dckl-sang\ntieu_de: Bao cao DCKL sang\nnguon: DCKL\nmuc_do: canh\n"
        f"nhac_khi_mo: true\ncap_nhat: {today} 08:15\ntom_tat: 8 qua han\nlenh_goi_y: Xem bao cao\n---\n# Body\n",
        encoding="utf-8",
    )

    # 1. Lan dau sau khi mo Kuro: bao ngay
    r1 = giao_viec.quet_thong_bao()
    assert len(r1) == 1 and r1[0]["id"] == "bc-dckl-sang" and r1[0]["muc_do"] == "canh"

    # 2. Lan 2 trong cung phien (file chua doi): khong spam
    assert giao_viec.quet_thong_bao() == []

    # 3. Mo lai Kuro (reset co khoi dong): nhac_khi_mo=true + hom nay -> bao 1 lan
    monkeypatch.setattr(giao_viec, "_TB_KHOI_DONG_DA_BAO", False)
    assert len(giao_viec.quet_thong_bao()) == 1

    # 4. Cap nhat file luc 08:15 trong cung phien -> mtime_ns doi -> bao ngay
    time.sleep(0.05)
    f.write_text(f.read_text(encoding="utf-8") + "\nupdate\n", encoding="utf-8")
    assert len(giao_viec.quet_thong_bao()) == 1

    # 5. File rac khong co frontmatter khong lam hong vong quet
    (tb_dir / "rac.md").write_text("khong co frontmatter", encoding="utf-8")
    assert giao_viec.quet_thong_bao() == []

    # 6. Hop 00_CHUYEN_VIEC hoan toan sach
    assert list(cv_dir.rglob("*.md")) == []


def test_lich_su_va_chi_tiet_thong_bao(tmp_path, monkeypatch):
    cv_dir = tmp_path / "00_CHUYEN_VIEC"
    tb_dir = tmp_path / "00_THONG_BAO" / "Nghia_Kieu"
    cv_dir.mkdir(parents=True)
    tb_dir.mkdir(parents=True)

    monkeypatch.setenv("KURO_GIAO_VIEC_DIR", str(cv_dir))
    monkeypatch.setenv("KURO_TEN", "Nghia Kieu")
    monkeypatch.setattr(giao_viec, "LICH_SU_TB", tmp_path / "lich-su-thong-bao.jsonl")

    f = tb_dir / "BAO_CAO_SANG_DCKL.md"
    f.write_text(
        "---\nid: bc-dckl-sang\ntieu_de: Bao cao sang\nnguon: DCKL\nmuc_do: canh\n"
        "cap_nhat: 2026-12-09 08:15\ntom_tat: 2 qua han\n---\n\n# Chi tiet\n\n| Goi | Ton |\n|---|---|\n| CLLS | 5 |\n",
        encoding="utf-8",
    )

    # 1. Tu dong bo tu 00_THONG_BAO vao lich su
    ds1 = giao_viec.danh_sach_thong_bao()
    assert len(ds1["ds"]) == 1 and ds1["chua_doc"] == 1
    uid = ds1["ds"][0]["uid"]

    # 2. Doc chi tiet -> tra Markdown khong dinh frontmatter va danh dau da doc
    ct = giao_viec.chi_tiet_thong_bao(uid)
    assert ct is not None and "# Chi tiet" in ct["noi_dung_md"] and "muc_do:" not in ct["noi_dung_md"]
    assert ct["da_doc"] is True
    assert giao_viec.danh_sach_thong_bao()["chua_doc"] == 0

    # 3. Ghi them 1 nhac viec -> chua_doc = 1 -> danh_dau_da_doc("all") -> 0
    giao_viec.ghi_lich_su_thong_bao({"loai": "nhac", "tieu_de": "Nhac BCSL", "noi_dung": "Lap BCSL thang 12"})
    assert giao_viec.danh_sach_thong_bao()["chua_doc"] == 1
    assert giao_viec.danh_dau_da_doc("all") == 0


def test_anh_xa_nhan_su_va_chong_trung_ten(tmp_path, monkeypatch):
    # Cau truc gia lap <NGHIA>/99_TEMP/00_CHUYEN_VIEC va <NGHIA>/00_QUY_TAC_CHUNG/NHAN_SU_PHONG_KTTC/NHAN_SU_KTTC.csv
    cv_dir = tmp_path / "99_TEMP" / "00_CHUYEN_VIEC"
    ns_dir = tmp_path / "00_QUY_TAC_CHUNG" / "NHAN_SU_PHONG_KTTC"
    cv_dir.mkdir(parents=True)
    ns_dir.mkdir(parents=True)
    (ns_dir / "NHAN_SU_KTTC.csv").write_text(
        "\ufeffma_nv,thu_muc_kuro,ho_ten,chuc_danh,to_chuyen_mon,trang_thai\n"
        "PT1166,Nghia_Kieu,Kiều Linh Nghĩa,PHO_PHONG,LANH_DAO_PHONG,DANG_LAM\n"
        "PT2572,Nguyen_Cong_Dong,Nguyễn Công Đông,TRUONG_NHOM,NHOM_KHAO_SAT,DANG_LAM\n"
        "PT2936,Le_Van_Dong,Lê Văn Đông,CHUYEN_VIEN,NHOM_DU_AN,DANG_LAM\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("KURO_GIAO_VIEC_DIR", str(cv_dir))

    # 1. Khop theo ma_nv, ho_ten co dau, dao ho ten
    assert giao_viec.anh_xa_nhan_su("PT1166")["thu_muc_chuan"] == "Nghia_Kieu"
    assert giao_viec.anh_xa_nhan_su("Kiều Linh Nghĩa")["thu_muc_chuan"] == "Nghia_Kieu"
    assert giao_viec.anh_xa_nhan_su("Nghia Kieu")["thu_muc_chuan"] == "Nghia_Kieu"

    # 2. Ten ngan trung 2 nguoi -> bao trung, KHONG tao thu muc sai
    res_dup = giao_viec.anh_xa_nhan_su("Đông")
    assert res_dup["trang_thai"] == "trung" and len(res_dup["ung_vien"]) == 2
    monkeypatch.setenv("KURO_TEN", "Đông")
    assert giao_viec.dang_ky() is None
    assert not (cv_dir / "Dong").exists()

    # 3. Nhap du ho ten -> tu tao dung thu muc chuan trong 00_CHUYEN_VIEC va 00_THONG_BAO
    monkeypatch.setenv("KURO_TEN", "Kiều Linh Nghĩa")
    p = giao_viec.dang_ky()
    assert p is not None and p.name == "Nghia_Kieu"
    assert (tmp_path / "99_TEMP" / "00_THONG_BAO" / "Nghia_Kieu").is_dir()
