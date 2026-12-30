"""Tự chọn cộng sự (specs/014). Chạy: .venv\\Scripts\\python -m unittest tests.test_chon_cong_su"""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

TMP = tempfile.mkdtemp()
os.environ.setdefault("KURO_STATE_DIR", TMP)
os.environ.setdefault("KURO_BRAINS_DIR", TMP)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))

import chon_cong_su  # noqa: E402
import config  # noqa: E402

MAU = {   # 30 câu của specs/014-giao-dien-gon/plan.md mục 5
    "Lập biện pháp thi công đào hố móng trụ T3": "ky-su-bien-phap",
    "Viết thuyết minh biện pháp thi công lao lắp dầm": "ky-su-bien-phap",
    "Kiểm toán vòng vây cọc ván thép hố móng sâu 6 m": "ky-su-kiem-toan-ho-mong-cvt",
    "Kiểm toán đà giáo đổ bê tông dầm hộp": "ky-su-kiem-toan-phu-tro",
    "Tính ván khuôn thành mố": "ky-su-kiem-toan-phu-tro",
    "Bình sai lưới khống chế mặt bằng": "ky-su-trac-dia",
    "Tính tọa độ cắm cọc tim tuyến": "ky-su-trac-dia",
    "Lập biện pháp an toàn làm việc trên cao": "ky-su-an-toan",
    "Soạn bài huấn luyện an toàn lao động cho công nhân mới": "ky-su-an-toan",
    "Bóc khối lượng bê tông mố M1 từ bản vẽ": "ky-su-qs",
    "Kiểm tra dự toán hạng mục cống hộp": "ky-su-qs",
    "Lập biên bản nghiệm thu cốt thép bệ trụ": "ky-su-qaqc",
    "Lập danh mục hồ sơ chất lượng hạng mục nền đường": "ky-su-qaqc",
    "Thiết kế cấp phối bê tông C30": "ky-su-vat-lieu",
    "Đánh giá kết quả nén mẫu bê tông 28 ngày": "ky-su-vat-lieu",
    "Kiểm tra va chạm mô hình IFC cầu": "dieu-phoi-bim",
    "Lập kế hoạch thực hiện BIM cho gói thầu": "dieu-phoi-bim",
    "Lập báo cáo sản lượng tháng 12": "ky-su-ke-hoach",
    "Lập tiến độ thi công tháng tới": "ky-su-ke-hoach",
    "Soạn công văn gửi tư vấn giám sát xin gia hạn": "soan-thao-cong-van",
    "Viết tờ trình xin tạm ứng": "soan-thao-cong-van",
    "Lập bảng xác nhận khối lượng thanh toán đợt 5 cho đội thi công": "xac-nhan-thanh-quyet-toan",
    "Bóc bảng thống kê cốt thép từ bản vẽ thành dữ liệu nguyên tử": "ky-su-boc-bang-nguyen-tu",
    "Thẩm định biện pháp thi công lao lắp dầm": "to-tham-dinh-bien-phap",
    "Soạn RFI hỏi tư vấn thiết kế về cao độ đáy bệ": "cq-chi-huy-truong-hien-truong",
    "Rà soát submittal thép dự ứng lực": "cq-qaqc-ban-giao",
    "Đánh giá bid/no-bid gói thầu cầu vượt": "cq-du-thau",
    "Chào em": "kuro-core",
    "Tóm tắt tệp PDF này giúp anh": "kuro-core",
    "Hôm nay thời tiết Hà Nội thế nào": "kuro-core",
}


class ChonCongSu(unittest.TestCase):
    def test_30_cau_mau(self):
        self.assertEqual(len(MAU), 30)
        sai = {c: chon_cong_su.chon(c) for c, mong in MAU.items() if chon_cong_su.chon(c) != mong}
        self.assertLessEqual(len(sai), 6, sai)                                    # TC1: đúng từ 24/30
        self.assertEqual({v for v in sai.values()} - {"kuro-core"}, set(), sai)   # câu sai phải về Kuro Core

    def test_khong_chac_thi_ve_kuro_core(self):
        self.assertEqual(chon_cong_su.chon(""), "kuro-core")
        self.assertEqual(chon_cong_su.chon("Nghiệm thu " + "x" * 700), "kuro-core")           # dán cả tài liệu
        self.assertEqual(chon_cong_su.chon("Tính hệ số an toàn ổn định mái dốc"), "kuro-core")  # không phải an toàn lao động

    def test_duoi_50_mili_giay(self):   # TC2
        chon_cong_su.chon("khởi động")
        t = time.perf_counter()
        for c in MAU:
            chon_cong_su.chon(c)
        self.assertLess((time.perf_counter() - t) / len(MAU), 0.05)

    def test_tat_bang_env(self):
        with mock.patch.dict(os.environ, {"KURO_TU_CHON_CONG_SU": "0"}):
            self.assertEqual(chon_cong_su.chon("Kiểm tra dự toán hạng mục cống hộp"), "kuro-core")

    def test_doi_giua_hoi_thoai(self):
        d = chon_cong_su.doi
        self.assertEqual(d("Kiểm tra dự toán hạng mục cống hộp", "kuro-core"), "ky-su-qs")      # từ Kuro chung sang chuyên môn
        self.assertEqual(d("Thế còn phần móng thì sao?", "ky-su-qs"), "ky-su-qs")              # câu nối tiếp: giữ
        self.assertEqual(d("Chào em", "ky-su-qs"), "ky-su-qs")                                 # không tự quay về kuro-core
        self.assertEqual(d("Lập tiến độ thi công tháng tới", "ky-su-qs"), "ky-su-ke-hoach")    # rõ là việc của người khác
        self.assertEqual(d("Tiến độ này ảnh hưởng dự toán thế nào", "ky-su-qs"), "ky-su-qs")   # còn chạm việc đang làm: giữ
        self.assertEqual(d("Kiểm tra dự toán cống hộp", "group:khong-co"), "ky-su-qs")
        with mock.patch.dict(os.environ, {"KURO_TU_DOI_CONG_SU": "0"}):
            self.assertEqual(d("Lập tiến độ thi công tháng tới", "ky-su-qs"), "ky-su-qs")

    def test_cong_su_khong_co_tren_may_va_tu_khoa_rieng(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "agents").mkdir()
            (Path(d) / "agents" / "tho-han.md").write_text(
                "---\nname: Thợ hàn\ntu_khoa: [mối hàn, que hàn]\n---\nBạn là thợ hàn.", encoding="utf-8")
            with mock.patch.object(config, "BRAIN", Path(d)), mock.patch.object(config, "ROOT", Path(d)):
                self.assertEqual(chon_cong_su.chon("Kiểm tra dự toán cống hộp"), "kuro-core")   # ky-su-qs không có trên máy
                self.assertEqual(chon_cong_su.chon("Kiểm tra mối hàn dầm thép"), "tho-han")


if __name__ == "__main__":
    unittest.main()
