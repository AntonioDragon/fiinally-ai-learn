# Start FinAlly (Windows PowerShell). Idempotent: safe to re-run.
#
#   .\scripts\start_windows.ps1            # build image if missing, then run
#   .\scripts\start_windows.ps1 -Build     # force a rebuild, then run
#
# Runs a single container on port 8000 with the SQLite volume mounted and the
# project .env loaded. Data persists in the named volume across restarts.
[CmdletBinding()]
param(
    [switch]$Build
)

$ErrorActionPreference = "Stop"

$Image     = "finally"
$Container = "finally"
$Volume    = "finally-data"
$Port      = "8000"
$Url       = "http://localhost:$Port"

# Resolve the project root (this script lives in scripts/).
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir   = Split-Path -Parent $ScriptDir
Set-Location $RootDir

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Error "docker is not installed or not on PATH."
    exit 1
}

# Ensure a .env exists (backend reads it via --env-file).
if (-not (Test-Path ".env")) {
    Write-Host "No .env found; creating one from .env.example."
    Write-Host "  -> Edit .env to add OPENROUTER_API_KEY (or set LLM_MOCK=true)."
    Copy-Item ".env.example" ".env"
}

# Build the image if it is missing or a rebuild was requested.
$existingImage = (docker images -q $Image 2>$null)
if ($Build -or [string]::IsNullOrWhiteSpace($existingImage)) {
    Write-Host "Building image '$Image'..."
    docker build -t $Image .
    if ($LASTEXITCODE -ne 0) { Write-Error "docker build failed."; exit 1 }
} else {
    Write-Host "Image '$Image' already present (use -Build to force a rebuild)."
}

# Remove any existing container with our name so re-running is clean.
$existing = (docker ps -aq -f "name=^$Container$")
if (-not [string]::IsNullOrWhiteSpace($existing)) {
    Write-Host "Removing existing container '$Container'..."
    docker rm -f $Container | Out-Null
}

Write-Host "Starting container '$Container'..."
docker run -d `
    --name $Container `
    -p "$($Port):8000" `
    -v "$($Volume):/app/db" `
    --env-file .env `
    $Image | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Error "docker run failed."; exit 1 }

Write-Host ""
Write-Host "FinAlly is starting at: $Url"
Write-Host "  Logs:  docker logs -f $Container"
Write-Host "  Stop:  .\scripts\stop_windows.ps1"

# Best-effort: open the default browser.
Start-Process $Url -ErrorAction SilentlyContinue | Out-Null
