# Cai dat, nang cap, nap nong va go PKTTC CAD Standard (PowerShell 5.1, khong can Admin)
#   powershell -File cai_dat.ps1               cai dat hoac nang cap day du PKTTC.CAD.bundle
#   powershell -File cai_dat.ps1 -HotShared    chi cap nhat Shared (LISP/JSON/Templates/Fonts) khi AutoCAD dang mo
#   powershell -File cai_dat.ps1 -WhatIf       xem truoc thao tac, khong sua he thong
#   powershell -File cai_dat.ps1 -Uninstall    go cai dat PKTTC.CAD.bundle
param(
    [string]$Target = (Join-Path $env:APPDATA 'Autodesk\ApplicationPlugins'),
    [switch]$Uninstall,
    [switch]$HotShared,
    [switch]$WhatIf,
    [string]$FontStore = ''
)
$ErrorActionPreference = 'Stop'
$bundleName = 'PKTTC.CAD.bundle'
$src = Join-Path $PSScriptRoot $bundleName
$dst = Join-Path $Target $bundleName
$old = Join-Path $Target 'PKTTC.CAD.old'
$dllPaths = @('Contents\Win_net48\Pkttc.Cad.dll', 'Contents\Win_net8\Pkttc.Cad.dll')

function Say($m) { Write-Host $m }
function Is-Locked($path) {
    if (-not (Test-Path -LiteralPath $path)) { return $false }
    try { $f = [IO.File]::Open($path, 'Open', 'ReadWrite', 'None'); $f.Close(); return $false } catch { return $true }
}
function Any-DllLocked($bundleDir) {
    foreach ($rel in $dllPaths) {
        if (Is-Locked (Join-Path $bundleDir $rel)) { return $true }
    }
    return $false
}
function Bundle-Version($dir) {
    $x = Join-Path $dir 'PackageContents.xml'
    if (-not (Test-Path -LiteralPath $x)) { return $null }
    try { return ([xml](Get-Content -LiteralPath $x -Raw -Encoding UTF8)).ApplicationPackage.AppVersion } catch { return $null }
}

if ($Uninstall) {
    if (-not (Test-Path -LiteralPath $dst)) { Say 'Chua cai PKTTC.CAD.bundle: khong co gi de go.'; exit 0 }
    if (Any-DllLocked $dst) { Say 'LOI: AutoCAD dang giu Pkttc.Cad.dll. Luu & dong AutoCAD roi chay lai.'; exit 2 }
    if ($WhatIf) { Say "[XEM] se xoa $dst"; exit 0 }
    Remove-Item -LiteralPath $dst -Recurse -Force
    if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Recurse -Force }
    Say "Da go: $dst"
    Say 'Giu lai: PKTTC.TextHub.bundle (neu co), kho font (%LOCALAPPDATA%\PKTTC\KhoFont) va _backup.'
    exit 0
}

if (-not (Test-Path -LiteralPath $src)) { Say "LOI: khong thay thu muc $bundleName canh tep cai_dat.ps1."; exit 1 }
$newVer = Bundle-Version $src
if (-not $newVer) { Say 'LOI: PackageContents.xml trong goi bi hong.'; exit 1 }

$man = Join-Path $src 'MANIFEST.txt'
if (Test-Path -LiteralPath $man) {
    $bad = @()
    foreach ($line in (Get-Content -LiteralPath $man -Encoding UTF8)) {
        if ($line -match '^([0-9A-F]{64})\s+(.+)$') {
            $rel = $Matches[2]
            if ($HotShared -and (-not $rel.StartsWith('Contents/Shared/'))) { continue }
            $f = Join-Path $src $rel
            if (-not (Test-Path -LiteralPath $f) -or (Get-FileHash -LiteralPath $f -Algorithm SHA256).Hash -ne $Matches[1]) { $bad += $rel }
        }
    }
    if ($bad.Count) { Say ('LOI: goi bi hong, tep khong khop MANIFEST: ' + ($bad -join ', ')); exit 1 }
}

if ($HotShared) {
    if (-not (Test-Path -LiteralPath $dst)) { Say 'LOI: Chua cai PKTTC.CAD.bundle nen khong the -HotShared.'; exit 1 }
    if ($WhatIf) { Say "[XEM] se dong bo $src\Contents\Shared -> $dst\Contents\Shared"; exit 0 }
    $dstShared = Join-Path $dst 'Contents\Shared'
    if (Test-Path -LiteralPath $dstShared) { Remove-Item -LiteralPath $dstShared -Recurse -Force }
    Copy-Item -LiteralPath (Join-Path $src 'Contents\Shared') -Destination $dstShared -Recurse -Force
    foreach ($mf in @('VERSION', 'MANIFEST.txt', 'PackageContents.xml')) {
        if (Test-Path -LiteralPath (Join-Path $src $mf)) { Copy-Item -LiteralPath (Join-Path $src $mf) -Destination (Join-Path $dst $mf) -Force }
    }
    Say "Da cap nhat nong Shared ($newVer). Go PKCAD_RELOAD trong AutoCAD dang mo de nhan ngay."
    exit 0
}

$curVer = Bundle-Version $dst
Say ("Cai dat PKTTC CAD Standard $newVer vao $Target" + $(if ($curVer) { " (dang co ban $curVer)" } else { '' }))
if ($curVer -and (Any-DllLocked $dst)) { Say 'LOI: AutoCAD dang giu Pkttc.Cad.dll. Luu & dong AutoCAD roi chay lai (hoac dung -HotShared).'; exit 2 }
if ($WhatIf) {
    Say "[XEM] se chep $src -> $dst"
    if ($curVer) { Say "[XEM] ban cu giu o $old" }
    exit 0
}

New-Item -ItemType Directory -Force $Target | Out-Null
$moved = $false
try {
    if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Recurse -Force }
    if (Test-Path -LiteralPath $dst) { Move-Item -LiteralPath $dst -Destination $old; $moved = $true }
    Copy-Item -LiteralPath $src -Destination $dst -Recurse -Force
    foreach ($rel in $dllPaths) {
        if ((Get-FileHash -LiteralPath (Join-Path $dst $rel)).Hash -ne (Get-FileHash -LiteralPath (Join-Path $src $rel)).Hash) {
            throw "Tep $rel sau khi chep khong khop."
        }
    }
}
catch {
    Say ('LOI khi cai: ' + $_.Exception.Message)
    if (Test-Path -LiteralPath $dst) { Remove-Item -LiteralPath $dst -Recurse -Force -ErrorAction SilentlyContinue }
    if ($moved -and (Test-Path -LiteralPath $old)) { Move-Item -LiteralPath $old -Destination $dst; Say 'Da khoi phuc ban cu.' }
    exit 1
}

if ($Target -eq (Join-Path $env:APPDATA 'Autodesk\ApplicationPlugins')) {
    $srcCfgDir = Join-Path $env:LOCALAPPDATA 'PKTTC'
    New-Item -ItemType Directory -Force $srcCfgDir | Out-Null
    [IO.File]::WriteAllText((Join-Path $srcCfgDir 'pkttc_cad_source.txt'), "$PSScriptRoot`n", (New-Object Text.UTF8Encoding($false)))
}

if ($FontStore -and (Test-Path -LiteralPath $FontStore)) {
    $cfgDir = Join-Path $env:LOCALAPPDATA 'PKTTC'
    $cfg = Join-Path $cfgDir 'fontstore.txt'
    if (-not (Test-Path -LiteralPath $cfg)) {
        New-Item -ItemType Directory -Force $cfgDir | Out-Null
        [IO.File]::WriteAllLines($cfg, @('# Kho font PKTTC.', $FontStore), (New-Object Text.UTF8Encoding($false)))
    }
}

Say "Da cai xong PKTTC CAD Standard $newVer vao: $dst"
Say 'Khoi dong lai AutoCAD, go PKCAD_ABOUT hoac ?? de kiem tra.'
exit 0
