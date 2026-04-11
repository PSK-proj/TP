param(
    [switch]$NoBuild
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
}

docker compose down --volumes --remove-orphans

$upArgs = @("compose", "up", "-d")
if (-not $NoBuild) {
    $upArgs += "--build"
}
docker @upArgs

$deadline = (Get-Date).AddSeconds(120)
$ready = $false
while ((Get-Date) -lt $deadline) {
    try {
        $content = (Invoke-WebRequest -Uri "http://127.0.0.1:8080/health" -UseBasicParsing -TimeoutSec 4).Content
        if ($content -like '*"status":"ok"*') {
            $ready = $true
            break
        }
    } catch {
    }
    Start-Sleep -Seconds 2
}
if (-not $ready) {
    throw "Application did not reach healthy state within timeout."
}

function Get-SqlLines {
    param(
        [Parameter(Mandatory = $true)][string]$Query
    )
    $raw = docker compose exec -T db psql -U tp_user -d tp_lab -t -A -F "|" -c $Query
    return @(
        $raw -split "`n" |
        ForEach-Object { $_.Trim() } |
        Where-Object { $_ -ne "" }
    )
}

function Assert-ExactLines {
    param(
        [Parameter(Mandatory = $true)][string[]]$Actual,
        [Parameter(Mandatory = $true)][string[]]$Expected,
        [Parameter(Mandatory = $true)][string]$Label
    )
    $actualJoined = $Actual -join ";"
    $expectedJoined = $Expected -join ";"
    if ($actualJoined -ne $expectedJoined) {
        throw "Niezgodny stan danych dla ${Label}. actual=${actualJoined} expected=${expectedJoined}"
    }
}

$expectedUsers = @(
    "1|admin@tplab.local",
    "2|support@tplab.local",
    "3|user1@tplab.local",
    "4|user2@tplab.local"
)
$actualUsers = Get-SqlLines -Query "SELECT id,email FROM users ORDER BY id;"
Assert-ExactLines -Actual $actualUsers -Expected $expectedUsers -Label "users"

$expectedTickets = @(
    "1|3",
    "2|3",
    "3|4"
)
$actualTickets = Get-SqlLines -Query "SELECT id,owner_id FROM tickets ORDER BY id;"
Assert-ExactLines -Actual $actualTickets -Expected $expectedTickets -Label "tickets"

$expectedZeros = @(
    "0|0|0|0|0|0"
)
$actualZeros = Get-SqlLines -Query "SELECT (SELECT COUNT(*) FROM comments),(SELECT COUNT(*) FROM integration_logs),(SELECT COUNT(*) FROM import_jobs),(SELECT COUNT(*) FROM backup_jobs),(SELECT COUNT(*) FROM ticket_status_history),(SELECT COUNT(*) FROM audit_logs);"
Assert-ExactLines -Actual $actualZeros -Expected $expectedZeros -Label "volatile_tables"

Write-Host "Reset completed. Environment state is deterministic."
