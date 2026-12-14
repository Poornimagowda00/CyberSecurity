$ErrorActionPreference = "SilentlyContinue"
Set-Location $PSScriptRoot
docker compose down
Get-NetTCPConnection -LocalPort 8000,5173 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
