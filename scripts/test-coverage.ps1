Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

docker compose exec -T web pytest --cov=app --cov=auth_state --cov=db --cov=settings --cov=routes --cov-report=term-missing
