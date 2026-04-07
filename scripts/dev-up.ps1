param(
    [switch]$Build
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Utworzono plik .env na podstawie .env.example"
}

$secretsDir = Join-Path $repoRoot "secrets"
$dbSecretPath = Join-Path $secretsDir "db_password.txt"
if (-not (Test-Path $secretsDir)) {
    New-Item -ItemType Directory -Path $secretsDir | Out-Null
}
if (-not (Test-Path $dbSecretPath)) {
    Set-Content -LiteralPath $dbSecretPath -Value "tp_pass" -NoNewline
    Write-Host "Utworzono secrets/db_password.txt (lokalny sekret developerski)"
}

$args = @("compose", "up", "-d")
if ($Build) {
    $args += "--build"
}

docker @args
