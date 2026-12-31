"""Dựng vỏ Rust ra vo/kuro-vo.exe: python vo/dung.py (cần Rust và Visual Studio Build Tools; máy người dùng không cần)."""
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

VO = Path(__file__).resolve().parent


def ma_nguon() -> str:
    """Mã của mọi tệp ảnh hưởng tới tệp chạy. Bỏ \\r vì git đổi kiểu xuống dòng tuỳ máy."""
    h = hashlib.sha256()
    for tep in [VO / "Cargo.toml", VO / "Cargo.lock", VO / "cho.html", *sorted((VO / "src").glob("*.rs"))]:
        h.update(tep.name.encode() + b"\0" + tep.read_bytes().replace(b"\r", b"") + b"\0")
    return h.hexdigest()


if __name__ == "__main__":
    for lenh in ("test", "build"):     # test trước: hỏng thì không thay tệp chạy. Cargo.lock có thể đổi nên tính mã sau
        ma = subprocess.run(["cargo", lenh, "--release"], cwd=VO, env={**os.environ, "KURO_MA_NGUON": ma_nguon()}).returncode
        if ma:
            sys.exit(ma)
    shutil.copyfile(VO / "target/release/kuro-vo.exe", VO / "kuro-vo.exe")
    print("Xong:", (VO / "kuro-vo.exe").stat().st_size // 1024, "KB")
    if "--giu" not in sys.argv:
        shutil.rmtree(VO / "target")   # gần 400 MB
