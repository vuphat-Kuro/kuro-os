# -*- coding: utf-8 -*-
"""
build_pkttc_cad.py - Bien dich va dong goi bo plugin PKTTC.CAD.bundle (khong phu thuoc duong dan may co dinh):
  1. Bien dich Win_net48/Pkttc.Cad.dll (.NET Framework 4.8, API AutoCAD 2020-2024)
  2. Bien dich Win_net8/Pkttc.Cad.dll  (.NET 8.0, NuGet AutoCAD.NET 25.0.0 -> AutoCAD 2025+)
  3. Cap nhat Shared/ (tu --qlda-root neu truyen vao, hoac giu nguyen bo Shared doc lap san co trong payload)
  4. Sinh dong bo VERSION, goi.json, PackageContents.xml (3 khoi Components), MANIFEST.txt (SHA-256)
Kho font KHONG nam trong goi: dung chung voi goi texthub (goi/texthub/texthub-cad/payload/KhoFont).
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_DIR = HERE.parent
GOI_DIR = SKILL_DIR.parent
PAYLOAD_DIR = SKILL_DIR / "payload"
BUNDLE_DIR = PAYLOAD_DIR / "PKTTC.CAD.bundle"
CS_DIR = HERE / "PkttcCad"

CSC_EXE = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")

DOTNET_CMD_LIST = [
    "PKCAD_ABOUT", "PTCAD_ABOUT",
    "PKCAD_INIT", "PTCAD_INIT",
    "PKCAD_AUDIT", "PTCAD_AUDIT",
    "PKCAD_FIX_VPORT", "PTCAD_FIX_VPORT",
    "PKCAD_DIM_OVERRIDES", "PTCAD_DIM_OVERRIDES",
    "PKCAD_RELOAD", "PTCAD_RELOAD",
    "PKCAD_CHECK_UPDATE", "PTCAD_CHECK_UPDATE",
]


def detect_acad_sdk_dir(cli_dir: str | None) -> Path | None:
    if cli_dir and (Path(cli_dir) / "accoremgd.dll").is_file():
        return Path(cli_dir)
    env_dir = os.environ.get("ACAD_SDK_DIR", "").strip()
    if env_dir and (Path(env_dir) / "accoremgd.dll").is_file():
        return Path(env_dir)
    for year in ("2020", "2021", "2022", "2023", "2024"):
        cand = Path(rf"C:\Program Files\Autodesk\AutoCAD {year}")
        if (cand / "accoremgd.dll").is_file() and (cand / "acdbmgd.dll").is_file():
            return cand
    return None


def detect_qlda_root(cli_root: str | None) -> Path | None:
    if cli_root and (Path(cli_root) / "06-QuyTac" / "PT-CAD-Standard" / "pkttc_standard.json").is_file():
        return Path(cli_root)
    env_root = os.environ.get("PKTTC_QLDA_ROOT", "").strip()
    if env_root and (Path(env_root) / "06-QuyTac" / "PT-CAD-Standard" / "pkttc_standard.json").is_file():
        return Path(env_root)
    for p in HERE.parents:
        if (p / "06-QuyTac" / "PT-CAD-Standard" / "pkttc_standard.json").is_file():
            return p
    return None


def run_cmd(cmd: list[str], cwd: Path | None = None) -> None:
    print("+", " ".join(str(x) for x in cmd))
    r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.stdout:
        print(r.stdout.strip())
    if r.stderr:
        print(r.stderr.strip())
    if r.returncode != 0:
        raise RuntimeError(f"Command failed (exit {r.returncode}): {cmd[0]}")


def build_net48(out_dll: Path, acad_sdk: Path) -> None:
    if not CSC_EXE.is_file():
        raise FileNotFoundError(f"Khong thay csc.exe tai {CSC_EXE}")
    out_dll.parent.mkdir(parents=True, exist_ok=True)
    cs_files = [str(CS_DIR / "StandardConfig.cs"), str(CS_DIR / "PluginApp.cs"), str(CS_DIR / "CadCommands.cs"), str(CS_DIR / "MenuKttc.cs")]
    cmd = [
        str(CSC_EXE),
        "/nologo",
        "/target:library",
        "/platform:x64",
        "/optimize+",
        "/warn:4",
        "/codepage:65001",
        f"/out:{out_dll}",
        f"/reference:{acad_sdk / 'accoremgd.dll'}",
        f"/reference:{acad_sdk / 'acdbmgd.dll'}",
        "/reference:System.Web.Extensions.dll",
        *cs_files,
    ]
    run_cmd(cmd)


def build_net8(out_dll: Path) -> None:
    out_dll.parent.mkdir(parents=True, exist_ok=True)
    csproj = CS_DIR / "Pkttc.Cad.Net8.csproj"
    tmp_out = CS_DIR / "bin_net8_release"
    if tmp_out.exists():
        shutil.rmtree(tmp_out, ignore_errors=True)
    run_cmd(["dotnet", "build", str(csproj), "-c", "Release", "-o", str(tmp_out)], cwd=CS_DIR)
    built_dll = tmp_out / "Pkttc.Cad.dll"
    if not built_dll.is_file():
        raise FileNotFoundError(f"Khong thay DLL .NET 8 tai {built_dll}")
    shutil.copy2(built_dll, out_dll)
    shutil.rmtree(tmp_out, ignore_errors=True)
    obj_dir = CS_DIR / "obj"
    if obj_dir.exists():
        shutil.rmtree(obj_dir, ignore_errors=True)


def stage_shared_assets(shared_dir: Path, qlda_root: Path | None, shx_src: Path | None) -> dict[str, int]:
    shared_dir.mkdir(parents=True, exist_ok=True)

    if qlda_root is not None:
        json_src = qlda_root / "06-QuyTac" / "PT-CAD-Standard" / "pkttc_standard.json"
        tpl_src = qlda_root / "03-MauBieu" / "01-CAD" / "PT-CAD-v1"
        lisp_src = qlda_root / "02-Tools" / "01-AutoLISP"
        if json_src.is_file():
            shutil.copy2(json_src, shared_dir / "pkttc_standard.json")
        if tpl_src.is_dir():
            tpl_dst = shared_dir / "Templates"
            if tpl_dst.exists():
                shutil.rmtree(tpl_dst)
            tpl_dst.mkdir(parents=True, exist_ok=True)
            for f in sorted(tpl_src.iterdir()):
                if f.is_file():
                    shutil.copy2(f, tpl_dst / f.name)
        if lisp_src.is_dir():
            lisp_dst = shared_dir / "Lisp"
            if lisp_dst.exists():
                shutil.rmtree(lisp_dst)
            lisp_dst.mkdir(parents=True, exist_ok=True)
            shutil.copy2(HERE / "PKTTC_Loader.lsp", lisp_dst / "PKTTC_Loader.lsp")
            top_wrap = lisp_src / "AutoLoadPKTTC_QLDA.lsp"
            if top_wrap.is_file():
                shutil.copy2(top_wrap, lisp_dst / top_wrap.name)
            for tier in ("00-Core", "01-ChuyenNganh", "02-TienIch"):
                src_t = lisp_src / tier
                dst_t = lisp_dst / tier
                dst_t.mkdir(parents=True, exist_ok=True)
                seen = {}
                for ext_pat in ("*.lsp", "*.LSP", "*.fas", "*.FAS", "*.vlx", "*.VLX"):
                    for f in src_t.glob(ext_pat):
                        seen[f.name.lower()] = f
                for f in sorted(seen.values()):
                    shutil.copy2(f, dst_t / f.name)

    if shx_src is not None and shx_src.is_dir():
        fnt_dst = shared_dir / "Fonts"
        if fnt_dst.exists():
            shutil.rmtree(fnt_dst)
        fnt_dst.mkdir(parents=True, exist_ok=True)
        for f in sorted(shx_src.iterdir()):
            if f.is_file() and f.suffix.lower() == ".shx":
                shutil.copy2(f, fnt_dst / f.name)

    tpl_cnt = sum(1 for f in (shared_dir / "Templates").glob("*") if f.is_file()) if (shared_dir / "Templates").is_dir() else 0
    shx_cnt = sum(1 for f in (shared_dir / "Fonts").glob("*.shx") if f.is_file()) if (shared_dir / "Fonts").is_dir() else 0
    lisp_cnt = sum(1 for f in (shared_dir / "Lisp").rglob("*") if f.is_file() and f.suffix.lower() == ".lsp" and f.name != "PKTTC_Loader.lsp") if (shared_dir / "Lisp").is_dir() else 0
    return {"templates": tpl_cnt, "shx_fonts": shx_cnt, "lisp_files": lisp_cnt}


def write_package_contents(version: str) -> None:
    cmd_xml = "\n".join(f'        <Command Local="{c}" Global="{c}" />' for c in DOTNET_CMD_LIST)
    sp_paths = "./Contents/Shared;./Contents/Shared/Fonts;./Contents/Shared/Templates;./Contents/Shared/Blocks;./Contents/Shared/Lisp;./Contents/Shared/Lisp/00-Core;./Contents/Shared/Lisp/01-ChuyenNganh;./Contents/Shared/Lisp/02-TienIch"
    xml = f'''<?xml version="1.0" encoding="utf-8"?>
<ApplicationPackage SchemaVersion="1.0"
  ProductType="Application"
  Name="PKTTC CAD Standard"
  AppVersion="{version}"
  Description="Bo chuan PT-CAD STANDARD v1.0, 83 AutoLISP da chuan hoa va Plugin .NET da phien ban AutoCAD 2020-2027+"
  Author="Phong Ky thuat - Thi cong (Phuong Thanh Tranconsin)"
  FriendlyVersion="{version}"
  ProductCode="{{A4B7C2D1-6E8F-4910-9F42-81A2C3D4E501}}"
  UpgradeCode="{{F9E8D7C6-5B4A-4321-8765-91A2B3C4D502}}"
  AutodeskProduct="AutoCAD"
  SupportedLocales="Enu">
  <CompanyDetails Name="Cong ty CP Dau tu va Xay dung Giao thong Phuong Thanh - Phong KT-TC" />

  <!-- 1. Khoi LISP + Fonts + Templates + JSON dung chung (AutoCAD 2018 - 2027+) -->
  <Components Description="PKTTC Shared Standard, Templates, SHX Fonts &amp; 83 AutoLISP (2018-2027+)">
    <RuntimeRequirements OS="Win64"
      Platform="AutoCAD|ACADLT|Civil3D|Map|ADT|ACADM|MEP|ACADE|Plant3D"
      SeriesMin="R22.0"
      SeriesMax="R29.0"
      SupportPath="{sp_paths}" />
    <ComponentEntry AppName="PKTTC.CAD.LispLoader"
      Version="{version}"
      ModuleName="./Contents/Shared/Lisp/PKTTC_Loader.lsp"
      AppDescription="Nap tu dong 000_PKTTC_Runtime va 83 AutoLISP PKTTC"
      LoadOnAutoCADStartup="True"
      PerDocument="True" />
  </Components>

  <!-- 2. Nhanh .NET Framework 4.8 (bien dich tren API R23.1 AutoCAD 2020, chay AutoCAD 2020 - 2024) -->
  <Components Description="AutoCAD 2020 - 2024 (.NET Framework 4.8, R23.1 - R24.3)">
    <RuntimeRequirements OS="Win64"
      Platform="AutoCAD|Civil3D|Map|ADT|ACADM|MEP|ACADE|Plant3D"
      SeriesMin="R23.1"
      SeriesMax="R24.3"
      SupportPath="{sp_paths}" />
    <ComponentEntry AppName="PKTTC.Cad.Net48"
      Version="{version}"
      ModuleName="./Contents/Win_net48/Pkttc.Cad.dll"
      AppDescription="PKTTC CAD Standard .NET Plugin (.NET 4.8)"
      LoadOnAutoCADStartup="true">
      <Commands GroupName="PKTTC_CAD_COMMANDS">
{cmd_xml}
      </Commands>
    </ComponentEntry>
  </Components>

  <!-- 3. Nhanh .NET 8.0 (bien dich tren AutoCAD.NET 25.0.0, chay AutoCAD 2025 - 2027+) -->
  <Components Description="AutoCAD 2025 - 2027+ (.NET 8.0, R25.0 - R29.0)">
    <RuntimeRequirements OS="Win64"
      Platform="AutoCAD|Civil3D|Map|ADT|ACADM|MEP|ACADE|Plant3D"
      SeriesMin="R25.0"
      SeriesMax="R29.0"
      SupportPath="{sp_paths}" />
    <ComponentEntry AppName="PKTTC.Cad.Net8"
      Version="{version}"
      ModuleName="./Contents/Win_net8/Pkttc.Cad.dll"
      AppDescription="PKTTC CAD Standard .NET Plugin (.NET 8.0)"
      LoadOnAutoCADStartup="true">
      <Commands GroupName="PKTTC_CAD_COMMANDS">
{cmd_xml}
      </Commands>
    </ComponentEntry>
  </Components>
</ApplicationPackage>
'''
    (BUNDLE_DIR / "PackageContents.xml").write_text(xml, encoding="utf-8")


def write_manifest() -> tuple[int, float]:
    lines = []
    total_bytes = 0
    file_cnt = 0
    for f in sorted(BUNDLE_DIR.rglob("*")):
        if not f.is_file():
            continue
        rel = str(f.relative_to(BUNDLE_DIR)).replace("\\", "/")
        if rel == "MANIFEST.txt":
            continue
        raw = f.read_bytes()
        total_bytes += len(raw)
        file_cnt += 1
        digest = hashlib.sha256(raw).hexdigest().upper()
        lines.append(f"{digest}  {rel}")
    (BUNDLE_DIR / "MANIFEST.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return file_cnt, round(total_bytes / (1024 * 1024), 2)


def sync_version_metadata(version: str) -> None:
    PAYLOAD_DIR.mkdir(parents=True, exist_ok=True)
    BUNDLE_DIR.mkdir(parents=True, exist_ok=True)
    (PAYLOAD_DIR / "VERSION").write_text(version + "\n", encoding="utf-8")
    (BUNDLE_DIR / "VERSION").write_text(version + "\n", encoding="utf-8")

    goi_json = GOI_DIR / "goi.json"
    if goi_json.is_file():
        data = json.loads(goi_json.read_text(encoding="utf-8"))
        data["phien_ban"] = version
        goi_json.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Build & package PKTTC.CAD.bundle")
    default_ver = "1.0.0"
    ver_file = PAYLOAD_DIR / "VERSION"
    if ver_file.is_file():
        v = ver_file.read_text(encoding="utf-8").strip()
        if re.fullmatch(r"\d+\.\d+\.\d+(?:\.\d+)?", v):
            default_ver = v
    ap.add_argument("--version", default=default_ver)
    ap.add_argument("--qlda-root", default=None)
    ap.add_argument("--shx-src", default=None)
    ap.add_argument("--acad-dir", default=None)
    args = ap.parse_args()
    ver = args.version.strip()

    acad_sdk = detect_acad_sdk_dir(args.acad_dir)
    qlda_root = detect_qlda_root(args.qlda_root)
    shx_src = Path(args.shx_src) if args.shx_src else None

    if not acad_sdk:
        raise FileNotFoundError("Khong tim thay AutoCAD SDK DLL (accoremgd.dll / acdbmgd.dll). Truyen --acad-dir.")

    BUNDLE_DIR.mkdir(parents=True, exist_ok=True)
    print(f"=== DONG GOI PKTTC.CAD.bundle v{ver} ===")
    build_net48(BUNDLE_DIR / "Contents" / "Win_net48" / "Pkttc.Cad.dll", acad_sdk)
    build_net8(BUNDLE_DIR / "Contents" / "Win_net8" / "Pkttc.Cad.dll")
    stats = stage_shared_assets(BUNDLE_DIR / "Contents" / "Shared", qlda_root, shx_src)

    sync_version_metadata(ver)
    write_package_contents(ver)
    f_cnt, bundle_mb = write_manifest()

    print(f"SHARED: templates={stats['templates']}, shx_fonts={stats['shx_fonts']}, lisp_files={stats['lisp_files']}")
    print(f"BUNDLE: files={f_cnt}, size={bundle_mb} MB")


if __name__ == "__main__":
    main()
