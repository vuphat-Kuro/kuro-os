@echo off
REM Tat Kuro dang chay an (mo bang bieu tuong tren man hinh chinh). Lich su, ky uc, key van giu nguyen.
set "TAT="
REM Cong lay tu KURO_PORT trong .env (mac dinh 7788), khong gan cung: may doi cong van tat dung Kuro.
set "CONG=7788"
for /f "tokens=2 delims== " %%v in ('findstr /b /c:"KURO_PORT=" "%~dp0.env" 2^>nul') do set "CONG=%%v"
for /f "tokens=5" %%p in ('netstat -ano ^| findstr /r /c:":%CONG% .*LISTENING"') do (
  taskkill /PID %%p /F >nul 2>&1
  set "TAT=1"
)
if defined TAT (echo Da tat Kuro.) else (echo Kuro khong chay.)
