# Windows PowerShell 5.1 / PowerShell 7, personal local demo.
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$composeFile = Join-Path $repoRoot 'compose.sso.yml'
$secretDir = Join-Path $env:LOCALAPPDATA 'TH-TAX\SCRUM-61'
$envFile = Join-Path $secretDir 'bootstrap.env'
$discovery = 'http://localhost:8080/realms/thtax/.well-known/openid-configuration'

docker info --format '{{.ServerVersion}}'
if ($LASTEXITCODE -ne 0) { throw 'Open Docker Desktop, wait for Engine running and try again.' }

if (-not (Test-Path -LiteralPath $envFile)) {
    [void][IO.Directory]::CreateDirectory($secretDir)
    $names = @(
        'TH_SSO_DB_PASSWORD', 'TH_SSO_ADMIN_PASSWORD',
        'TH_DEMO_RESEARCHER_PASSWORD', 'TH_DEMO_REVIEWER_PASSWORD',
        'TH_DEMO_ADMIN_PASSWORD', 'TH_DEMO_AUDITOR_PASSWORD'
    )
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $lines = foreach ($name in $names) {
            $bytes = New-Object byte[] 32
            $rng.GetBytes($bytes)
            $name + '=' + [Convert]::ToBase64String($bytes)
        }
        $stream = [IO.File]::Open($envFile, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
        try {
            $data = [Text.Encoding]::ASCII.GetBytes(($lines -join [Environment]::NewLine) + [Environment]::NewLine)
            $stream.Write($data, 0, $data.Length)
        } finally { $stream.Dispose() }
    } finally { $rng.Dispose() }
}

$argsCompose = @('compose', '--env-file', $envFile, '-p', 'thtax-scrum61', '-f', $composeFile)
docker @argsCompose config --quiet
if ($LASTEXITCODE -ne 0) { throw 'Invalid Compose configuration.' }
docker @argsCompose up -d
if ($LASTEXITCODE -ne 0) { throw 'Docker Compose failed. Check the output above.' }

$deadline = [DateTime]::UtcNow.AddMinutes(5)
do {
    try {
        $doc = Invoke-RestMethod -Uri $discovery -TimeoutSec 4
        if ($doc.issuer -eq 'http://localhost:8080/realms/thtax') {
            Write-Host "Keycloak ready: $($doc.issuer)"
            Write-Host "Account Console: http://localhost:8080/realms/thtax/account/"
            Write-Host "Private bootstrap passwords: $envFile"
            return
        }
    } catch { }
    Start-Sleep -Seconds 3
} while ([DateTime]::UtcNow -lt $deadline)

docker @argsCompose ps -a
throw 'Realm discovery unavailable. Inspect docker compose logs for keycloak and keycloak-db.'
