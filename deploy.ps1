$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

docker compose down
docker compose up --build -d

Start-Sleep -Seconds 8
Start-Process "http://localhost:5173"
