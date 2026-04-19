param(
    [switch]$NoBuild
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

$resetArgs = @(
    "-ExecutionPolicy", "Bypass",
    "-File", (Join-Path $scriptDir "reset-lab.ps1")
)
if ($NoBuild) {
    $resetArgs += "-NoBuild"
}

powershell @resetArgs
powershell -ExecutionPolicy Bypass -File (Join-Path $scriptDir "smoke-tests.ps1") -SkipReset
powershell -ExecutionPolicy Bypass -File (Join-Path $scriptDir "test-coverage.ps1")

Write-Host "Verification completed successfully."
