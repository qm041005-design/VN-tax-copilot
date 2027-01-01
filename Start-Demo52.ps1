param([switch]$Rebuild)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$env:NEXT_TELEMETRY_DISABLED='1'
$env:COMPOSE_PROJECT_NAME='thtax52'
function Invoke-DemoCompose {
  & docker compose -p thtax52 -f docker-compose.yml -f compose.sso.yml @args
  if ($LASTEXITCODE) { throw 'Docker Compose failed.' }
}
function Wait-DemoUrl([string]$Url){
  for ($i=0; $i -lt 65; $i++){
    try { if ((Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 4).StatusCode -eq 200) {return} } catch {}
    Start-Sleep -Seconds 2
  }
  throw "Timeout $Url"
}
node setup52.cjs
if($LASTEXITCODE){ throw 'Check .env' }
docker info *> $null
if ($LASTEXITCODE) {
  docker desktop start --timeout 150
  if ($LASTEXITCODE){ throw 'Start Docker Desktop first.' }
}
if ($Rebuild -or !(Test-Path 'frontend/out/index.html')) {
  Push-Location frontend
  try {
    npm.cmd ci --no-audit --no-fund
    if ($LASTEXITCODE){ throw 'npm ci failed.' }
    npm.cmd run build
    if ($LASTEXITCODE){ throw 'Frontend build failed.' }
  } finally { Pop-Location }
}
if ($Rebuild) { Invoke-DemoCompose build backend }
Invoke-DemoCompose up -d --wait --wait-timeout 150
Wait-DemoUrl 'http://127.0.0.1:18052/health'
$check = 'from app.core.database import SessionLocal; from sqlalchemy import text; db=SessionLocal(); print(db.execute(text("select count(*) from legal_chunks")).scalar())'
function Get-DemoCount([string]$code) {
  $encoded=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($code))
  $n=Invoke-DemoCompose exec -T backend python -c "import base64;exec(base64.b64decode('$encoded'))"
  return [int]$n
}
$n=Get-DemoCount $check
if($n -eq 0){
  Invoke-DemoCompose exec -T backend python scripts/import_legal_document.py --input /snapshots/snapshot_v2.2.json --as-of 2026-12-31 | Out-Null
  $n=Get-DemoCount $check
}
if ($n -lt 2028){throw 'Snapshot v2.2 incomplete. Check the database before continuing.'}
$vectorCheck = 'from app.core.database import SessionLocal; from sqlalchemy import text,inspect; db=SessionLocal(); print(db.execute(text("select count(distinct chunk_id) from legal_chunk_embeddings")).scalar() if inspect(db.get_bind()).has_table("legal_chunk_embeddings") else 0)'
if ((Get-DemoCount $vectorCheck) -lt $n){
  Invoke-DemoCompose exec -T -e HF_HUB_DISABLE_XET=1 -e OMP_NUM_THREADS=2 backend python scripts/index_chunk_embeddings.py
}
Wait-DemoUrl 'http://127.0.0.1:18082/realms/thtax/.well-known/openid-configuration'
if (!(Get-NetTCPConnection -LocalPort 13052 -State Listen -ErrorAction SilentlyContinue)) {
  Start-Process -FilePath 'node.exe' -ArgumentList 'preview.cjs' -WorkingDirectory (Resolve-Path 'frontend').Path -WindowStyle Hidden
}
Wait-DemoUrl 'http://127.0.0.1:13052/'
Write-Host "Demo 52 ready, $n law passages. http://127.0.0.1:13052/"
