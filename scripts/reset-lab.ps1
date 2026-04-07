Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$secretsDir = Join-Path $repoRoot "secrets"
$dbSecretPath = Join-Path $secretsDir "db_password.txt"
if (-not (Test-Path $secretsDir)) {
    New-Item -ItemType Directory -Path $secretsDir | Out-Null
}
if (-not (Test-Path $dbSecretPath)) {
    Set-Content -LiteralPath $dbSecretPath -Value "tp_pass" -NoNewline
}

docker compose down --volumes --remove-orphans
docker compose up -d --build
