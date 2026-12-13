# Scheduled collector runner (Windows / local)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
  Write-Host "Creating venv..."
  python -m venv .venv
  .\.venv\Scripts\pip install -r requirements.txt
}

$browserUrl = $env:BROWSER_BASE_URL
if (-not $browserUrl) { $browserUrl = "http://127.0.0.1:9377" }

try {
  Invoke-RestMethod -Uri "$browserUrl/health" -TimeoutSec 5 | Out-Null
} catch {
  Write-Error "Browser service not running at $browserUrl. Start it, then retry."
  exit 1
}

.\.venv\Scripts\python.exe -m src @args
