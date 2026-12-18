#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
[ -f .env ] || cp .env.example .env
docker compose up --build -d
# Seed inside API container so API/Worker share the same volume.
docker compose exec -T api python -m app.scripts_seed
echo "Frontend: http://localhost:3000"
echo "Swagger:  http://localhost:8000/docs"
