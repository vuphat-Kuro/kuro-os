"""Nạp muộn mô-đun nặng (specs/021): máy chủ trả lời sớm hơn, main._nap_engine nạp nốt ở luồng nền ngay sau khi lên."""
import importlib


class Muon:
    """Đứng thay một mô-đun: chỉ import thật khi dùng thuộc tính đầu tiên. Gán và xoá thuộc tính (mock.patch trong test)
    đi thẳng vào mô-đun thật. Không dùng importlib.util.LazyLoader: câu `import x` thứ hai đã làm nó nạp ngay."""

    def __init__(self, ten: str):
        object.__setattr__(self, "_ten", ten)

    def _that(self):
        return importlib.import_module(object.__getattribute__(self, "_ten"))

    def __getattr__(self, thuoc_tinh):
        return getattr(self._that(), thuoc_tinh)

    def __setattr__(self, thuoc_tinh, gia_tri):
        setattr(self._that(), thuoc_tinh, gia_tri)

    def __delattr__(self, thuoc_tinh):
        delattr(self._that(), thuoc_tinh)
