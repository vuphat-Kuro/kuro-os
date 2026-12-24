"""Dựng PKTTC.NenDuong.bundle từ nguon/NenDuong.cs.
  - Win_net48: csc của .NET Framework 4.8, tham chiếu accoremgd.dll, acdbmgd.dll của AutoCAD 2020-2024 cài trên máy -> AutoCAD 2020-2024.
  - Win_net8 : dotnet build, NuGet AutoCAD.NET.Core/Model 25.0.0 -> AutoCAD 2025+. Thiếu dotnet thì bỏ qua (báo rõ).
Dùng: python build_plugin.py [--acad-sdk "C:/Program Files/Autodesk/AutoCAD 2020"] [--khong-net8]"""
import os, re, sys, shutil, argparse, subprocess, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NGUON = HERE / 'nguon'
BUNDLE = HERE / 'payload' / 'PKTTC.NenDuong.bundle'
CSC = Path(os.environ.get('WINDIR', 'C:\\Windows')) / 'Microsoft.NET' / 'Framework64' / 'v4.0.30319' / 'csc.exe'
LENH = ['PKPL_THIETLAP', 'PKPL_KIEM', 'PKPL_TINH', 'PKPL_XOA', 'PKPL_XUAT', 'PKPL_HANGLOAT', 'PKPL_NHANDANG']


def phien_ban():
    m = re.search(r'PHIEN_BAN = "([\d.]+)"', (NGUON / 'NenDuong.cs').read_text(encoding='utf-8'))
    return m.group(1)


def tim_sdk(cli):
    for c in ([cli] if cli else []) + [os.environ.get('ACAD_SDK_DIR', '')] + [r'C:\Program Files\Autodesk\AutoCAD %s' % y for y in range(2024, 2019, -1)]:
        if c and (Path(c) / 'accoremgd.dll').is_file() and (Path(c) / 'acdbmgd.dll').is_file():
            return Path(c)
    return None


def chay(cmd, cwd=None):
    r = subprocess.run([str(x) for x in cmd], cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        raise RuntimeError('Lỗi biên dịch:\n' + r.stdout[-4000:] + r.stderr[-2000:])
    return r.stdout


def build_net48(sdk):
    out = BUNDLE / 'Contents' / 'Win_net48' / 'Pkttc.NenDuong.dll'
    out.parent.mkdir(parents=True, exist_ok=True)
    chay([CSC, '/nologo', '/target:library', '/platform:x64', '/optimize+', '/warn:4', '/codepage:65001', '/out:%s' % out,
          '/reference:%s' % (sdk / 'accoremgd.dll'), '/reference:%s' % (sdk / 'acdbmgd.dll'), NGUON / 'NenDuong.cs'])
    return out


def build_net8():
    if not shutil.which('dotnet'):
        return None
    out = BUNDLE / 'Contents' / 'Win_net8' / 'Pkttc.NenDuong.dll'
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='pldd_net8_') as td:
        for f in ('NenDuong.cs', 'Pkttc.NenDuong.Net8.csproj'):
            shutil.copy2(NGUON / f, Path(td) / f)
        chay(['dotnet', 'build', 'Pkttc.NenDuong.Net8.csproj', '-c', 'Release', '-o', 'bin'], cwd=td)
        shutil.copy2(Path(td) / 'bin' / 'Pkttc.NenDuong.dll', out)
    return out


def package_contents(v, co_net8):
    lenh = '\n'.join('        <Command Local="%s" Global="%s" />' % (c, c) for c in LENH)

    def comp(mo_ta, smin, smax, ten, thu_muc):
        return ('  <Components Description="%s">\n    <RuntimeRequirements OS="Win64" Platform="AutoCAD|Civil3D|Map|ADT|ACADM|MEP|ACADE|Plant3D" '
                'SeriesMin="%s" SeriesMax="%s" />\n    <ComponentEntry AppName="%s" Version="%s" ModuleName="./Contents/%s/Pkttc.NenDuong.dll" '
                'AppDescription="PKTTC Nen duong - phan lop dap" LoadOnAutoCADStartup="True">\n      <Commands GroupName="PKTTC_NENDUONG">\n%s\n'
                '      </Commands>\n    </ComponentEntry>\n  </Components>\n') % (mo_ta, smin, smax, ten, v, thu_muc, lenh)
    x = ('<?xml version="1.0" encoding="utf-8"?>\n<ApplicationPackage SchemaVersion="1.0" ProductType="Application" Name="PKTTC Nen duong" '
         'AppVersion="%s" FriendlyVersion="%s" Description="Phan lop dap nen duong tren trac ngang (vo .NET goi loi Python pldd cua skill phan-lop-dat-dap)" '
         'Author="Phong Ky thuat - Thi cong (Phuong Thanh)" ProductCode="{6C1E2F3A-4B5D-4E6F-8A9B-0C1D2E3F4A51}" '
         'UpgradeCode="{7D2F3A4B-5C6E-4F70-9B8C-1D2E3F4A5B62}" AutodeskProduct="AutoCAD" SupportedLocales="Enu">\n'
         '  <CompanyDetails Name="Cong ty CP Dau tu va Xay dung Giao thong Phuong Thanh - Phong KT-TC" />\n') % (v, v)
    x += comp('AutoCAD 2020 - 2024 (.NET Framework 4.8)', 'R23.1', 'R24.3', 'PKTTC.NenDuong.Net48', 'Win_net48')
    if co_net8:
        x += comp('AutoCAD 2025+ (.NET 8)', 'R25.0', 'R29.0', 'PKTTC.NenDuong.Net8', 'Win_net8')
    x += '</ApplicationPackage>\n'
    (BUNDLE / 'PackageContents.xml').write_text(x, encoding='utf-8')
    (BUNDLE / 'VERSION').write_text(v, encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--acad-sdk'); ap.add_argument('--khong-net8', action='store_true')
    a = ap.parse_args()
    v = phien_ban()
    sdk = tim_sdk(a.acad_sdk)
    if not sdk or not CSC.is_file():
        sys.exit('Thiếu AutoCAD 2020-2024 (accoremgd.dll) hoặc csc.exe của .NET Framework 4.8.')
    print('net48:', build_net48(sdk))
    n8 = None if a.khong_net8 else build_net8()
    print('net8 :', n8 or 'BỎ QUA (không có dotnet hoặc --khong-net8)')
    package_contents(v, n8 is not None)
    print('Đã dựng PKTTC.NenDuong.bundle', v)


if __name__ == '__main__':
    main()
