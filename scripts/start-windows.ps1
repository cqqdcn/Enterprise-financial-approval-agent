$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env" }
docker compose up --build -d
docker compose exec -T api python -m app.scripts_seed
Write-Host "Frontend: http://localhost:3000"
Write-Host "Swagger:  http://localhost:8000/docs"
