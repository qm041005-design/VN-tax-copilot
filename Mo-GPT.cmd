@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
powershell.exe -NoProfile -File "%~dp0Start-Demo52.ps1"
if errorlevel 1 (
 echo Demo 52 chua san sang. Xem loi ben tren.
 pause
 exit /b 1
)
start "" "http://127.0.0.1:13052/"
