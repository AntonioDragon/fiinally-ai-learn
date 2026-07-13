<#
.SYNOPSIS
  One-command FinAlly E2E runner (Windows).

.DESCRIPTION
  1. Builds the `finally` image if missing (or with -Build).
  2. Starts the app container with LLM_MOCK=true on a THROWAWAY volume so every
     run starts from the default 10-ticker / $10k seed.
  3. Waits for GET /api/health.
  4. Installs the Chromium browser for Playwright (idempotent).
  5. Runs the Playwright specs from the host against http://localhost:8000.
  6. Tears the container + throwaway volume down (unless -KeepUp).

.EXAMPLE
  ./run-e2e.ps1
  ./run-e2e.ps1 -Build          # force image rebuild
  ./run-e2e.ps1 -KeepUp         # leave the container running for debugging
#>
param(
  [switch]$Build,
  [switch]$KeepUp
)

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Definition
$repo = Split-Path -Parent $here
$container = 'finally-e2e'
$volume = 'finally-e2e-data'
$port = 8000
$baseUrl = "http://localhost:$port"

function Cleanup {
  Write-Host "[e2e] cleaning up container + throwaway volume..."
  docker rm -f $container 2>$null | Out-Null
  docker volume rm $volume 2>$null | Out-Null
}

try {
  # 1. Build image if needed.
  $img = docker images -q finally 2>$null
  if ($Build -or [string]::IsNullOrWhiteSpace($img)) {
    Write-Host "[e2e] building finally image..."
    docker build -t finally $repo
    if ($LASTEXITCODE -ne 0) { throw "docker build failed" }
  } else {
    Write-Host "[e2e] reusing existing finally image ($img)"
  }

  # 2. Fresh container on a throwaway volume.
  Cleanup
  Write-Host "[e2e] starting app container (LLM_MOCK=true)..."
  docker run -d --name $container -p "$port`:8000" -v "$volume`:/app/db" `
    -e LLM_MOCK=true -e MASSIVE_API_KEY= finally | Out-Null
  if ($LASTEXITCODE -ne 0) { throw "docker run failed" }

  # 3. Health gate.
  Write-Host "[e2e] waiting for /api/health..."
  $healthy = $false
  for ($i = 0; $i -lt 60; $i++) {
    try {
      $r = Invoke-WebRequest -UseBasicParsing "$baseUrl/api/health" -TimeoutSec 2
      if ($r.StatusCode -eq 200 -and $r.Content -match '"ok"') { $healthy = $true; break }
    } catch { Start-Sleep -Milliseconds 1000 }
    Start-Sleep -Milliseconds 1000
  }
  if (-not $healthy) {
    docker logs $container
    throw "app never became healthy"
  }
  Write-Host "[e2e] app healthy at $baseUrl"

  # 4. Deps + browser.
  Push-Location $here
  if (-not (Test-Path (Join-Path $here 'node_modules/@playwright/test'))) {
    Write-Host "[e2e] installing npm deps..."
    npm install
  }
  Write-Host "[e2e] ensuring Chromium is installed..."
  npx playwright install chromium

  # 5. Run specs.
  $env:E2E_BASE_URL = $baseUrl
  Write-Host "[e2e] running Playwright specs..."
  npx playwright test
  $code = $LASTEXITCODE
  Pop-Location
  exit $code
}
finally {
  if (-not $KeepUp) { Cleanup }
  else { Write-Host "[e2e] -KeepUp set: container left running at $baseUrl" }
}
