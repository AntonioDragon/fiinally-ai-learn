# Stop FinAlly (Windows PowerShell). Idempotent: safe to re-run.
#
# Stops and removes the running container. Does NOT remove the named volume,
# so the SQLite database (portfolio, trades, chat history) persists.
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"

$Container = "finally"

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Error "docker is not installed or not on PATH."
    exit 1
}

$existing = (docker ps -aq -f "name=^$Container$")
if (-not [string]::IsNullOrWhiteSpace($existing)) {
    Write-Host "Stopping and removing container '$Container'..."
    docker rm -f $Container | Out-Null
    Write-Host "Stopped. Volume 'finally-data' preserved (your data is safe)."
} else {
    Write-Host "No container named '$Container' is running. Nothing to do."
}
