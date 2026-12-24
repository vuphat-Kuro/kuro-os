"""Cài, xem trạng thái, gỡ plugin PKTTC.NenDuong.bundle cho AutoCAD (thư mục ApplicationPlugins của người dùng, không cần quyền quản trị).
  python cai_plugin.py status | install | uninstall [--target <thư mục ApplicationPlugins>]
Khi cài, ghi Contents/pldd.cfg: python = Python của Kuro (có ezdxf, shapely, openpyxl, reportlab), cli = pldd_cli.py của skill
(ưu tiên bản trong thư mục skills/ của Kuro để luôn dùng lõi mới nhất sau mỗi lần cập nhật). AutoCAD nạp plugin ở lần mở sau."""
import os, sys, shutil, argparse, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
NGUON = HERE / 'payload' / 'PKTTC.NenDuong.bundle'
TEN = 'PKTTC.NenDuong.bundle'


def mac_dinh_target():
    return Path(os.environ.get('APPDATA', '')) / 'Autodesk' / 'ApplicationPlugins'


def tim_kuro():
    """Thư mục gốc Kuro (chứa .venv) đi ngược từ skill; None nếu không thấy."""
    for p in HERE.parents:
        if (p / '.venv' / 'Scripts' / 'python.exe').is_file():
            return p
    return None


def tim_python_cli():
    goc = tim_kuro()
    py = str(goc / '.venv' / 'Scripts' / 'python.exe') if goc else sys.executable
    cli = None
    if goc and (goc / 'skills' / 'phan-lop-dat-dap' / 'scripts' / 'pldd_cli.py').is_file():
        cli = goc / 'skills' / 'phan-lop-dat-dap' / 'scripts' / 'pldd_cli.py'
    if cli is None:
        cli = HERE.parent / 'scripts' / 'pldd_cli.py'
    return py, str(cli)


def phien_ban(b):
    f = Path(b) / 'VERSION'
    return f.read_text(encoding='utf-8').strip() if f.is_file() else None


def bi_khoa(b):
    for d in (Path(b) / 'Contents').glob('Win_*/Pkttc.NenDuong.dll'):
        try:
            with open(d, 'r+b'):
                pass
        except OSError:
            return True
    return False


def status(target):
    dst = target / TEN
    py, cli = tim_python_cli()
    kq = {'goi': phien_ban(NGUON), 'da_cai': phien_ban(dst), 'thu_muc': str(dst), 'python': py, 'cli': cli}
    cfg = dst / 'Contents' / 'pldd.cfg'
    kq['pldd_cfg'] = cfg.read_text(encoding='utf-8') if cfg.is_file() else None
    try:
        r = subprocess.run([py, '-X', 'utf8', cli, 'moi-truong'], capture_output=True, text=True, encoding='utf-8', timeout=120)
        kq['moi_truong'] = 'ĐẠT' if r.returncode == 0 else 'THIẾU: ' + r.stdout[-400:]
    except Exception as e:
        kq['moi_truong'] = 'LỖI: %s' % e
    return kq


def install(target):
    if not (NGUON / 'Contents' / 'Win_net48' / 'Pkttc.NenDuong.dll').is_file():
        return 'Gói chưa có DLL. Chạy build_plugin.py trước.'
    dst = target / TEN
    if dst.exists():
        if bi_khoa(dst):
            return 'AutoCAD đang mở và đang nạp plugin cũ. Đóng AutoCAD rồi cài lại.'
        shutil.rmtree(dst)   # thư mục plugin của chính gói này trong ApplicationPlugins của người dùng
    target.mkdir(parents=True, exist_ok=True)
    shutil.copytree(NGUON, dst)
    py, cli = tim_python_cli()
    (dst / 'Contents' / 'pldd.cfg').write_text('python=%s\ncli=%s\n' % (py, cli), encoding='utf-8')
    return 'Đã cài %s %s vào %s. Mở lại AutoCAD; gõ PKPL_THIETLAP để bắt đầu.' % (TEN, phien_ban(dst), dst)


def uninstall(target):
    dst = target / TEN
    if not dst.exists():
        return 'Chưa cài.'
    if bi_khoa(dst):
        return 'AutoCAD đang mở và đang nạp plugin. Đóng AutoCAD rồi gỡ.'
    shutil.rmtree(dst)   # chỉ thư mục PKTTC.NenDuong.bundle
    return 'Đã gỡ ' + str(dst)


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('lenh', choices=['status', 'install', 'uninstall'])
    ap.add_argument('--target', type=Path, default=mac_dinh_target())
    a = ap.parse_args()
    if a.lenh == 'status':
        for k, v in status(a.target).items():
            print('%-11s %s' % (k, v))
    else:
        print({'install': install, 'uninstall': uninstall}[a.lenh](a.target))
