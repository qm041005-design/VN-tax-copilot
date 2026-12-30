@echo off
cd /d "%~dp0"
docker info >nul 2>&1 || docker desktop start --timeout 120
docker compose up -d --wait --wait-timeout 120
if errorlevel 1 goto fail
powershell.exe -NoProfile -Command "if (-not (Get-NetTCPConnection -LocalPort 13051 -State Listen -ErrorAction SilentlyContinue)) {Start-Process -FilePath 'node.exe' -ArgumentList 'preview.cjs' -WorkingDirectory (Resolve-Path 'frontend').Path -WindowStyle Hidden; Start-Sleep -Seconds 1}; try { $null=Invoke-WebRequest 'http://127.0.0.1:13051/' -UseBasicParsing } catch { exit 1 }"
if errorlevel 1 goto fail
start "" "http://127.0.0.1:13051/"
exit /b 0
:fail
echo Khong mo duoc demo. Kiem tra Docker Desktop va Node.js.
pause
exit /b 1
