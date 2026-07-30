#!/usr/bin/env bash
# ============================================================
# start-web.sh — Idempotent startup for the Web App stack
# ============================================================
# Chạy MỖI khi bạn bật máy / khởi động lại project.
# An toàn khi chạy lại nhiều lần (idempotent):
#   - Services đã chạy   -> giữ nguyên
#   - Migrations đã apply -> bỏ qua
#   - Data đã seed        -> bỏ qua
#
# Usage:
#   bash scripts/start-web.sh
#
# Chạy trong Git Bash trên Windows.
# ============================================================
set -euo pipefail

# --- Resolve paths ------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
WEB_DIR="$ROOT_DIR/web-app"
VERSIONS_DIR="$WEB_DIR/backend/alembic/versions"

cyan()  { printf "\033[36m%s\033[0m\n" "$1"; }
green() { printf "\033[32m%s\033[0m\n" "$1"; }
yellow(){ printf "\033[33m%s\033[0m\n" "$1"; }

# --- 0. .env check ------------------------------------------
if [[ ! -f "$ROOT_DIR/.env" ]]; then
  yellow "[.env] không tồn tại -> copy từ .env.example"
  cp "$ROOT_DIR/.env.example" "$ROOT_DIR/.env"
fi

cd "$WEB_DIR"

# --- 1. Start infra (postgres + redis) ----------------------
cyan "[1/6] Khởi động Postgres + Redis..."
docker compose up -d postgres redis

# --- 2. Wait for Postgres healthy ---------------------------
cyan "[2/6] Chờ Postgres healthy..."
for i in $(seq 1 30); do
  if docker compose exec -T postgres pg_isready -U ecommerce_app -d ecommerce >/dev/null 2>&1; then
    green "      Postgres sẵn sàng."
    break
  fi
  sleep 2
  [[ $i -eq 30 ]] && { yellow "Postgres không healthy sau 60s"; exit 1; }
done

# --- 3. Build backend image (cached = nhanh) ----------------
cyan "[3/6] Build backend image..."
docker compose build backend

# --- 4. Migrations ------------------------------------------
# Nếu chưa có migration nào -> autogenerate lần đầu.
if ! ls "$VERSIONS_DIR"/*.py >/dev/null 2>&1; then
  yellow "      Chưa có migration -> autogenerate initial schema..."
  docker compose run --rm backend alembic revision --autogenerate -m "initial schema"
fi
cyan "[4/6] Apply migrations (alembic upgrade head)..."
docker compose run --rm backend alembic upgrade head

# --- 5. Seed data (self-skips nếu đã có data) ---------------
cyan "[5/6] Seed sample data (bỏ qua nếu đã có)..."
MSYS_NO_PATHCONV=1 docker compose run --rm \
  -e PYTHONPATH=/app \
  -v "$(pwd)/seed:/app/seed" \
  backend python seed/seed_data.py | tail -6

# --- 6. Start backend ---------------------------------------
cyan "[6/6] Khởi động backend API..."
docker compose up -d backend

# Wait for health
for i in $(seq 1 20); do
  if curl -sf http://localhost:8000/health >/dev/null 2>&1; then break; fi
  sleep 2
done

# Backfill product embeddings for semantic search (idempotent; downloads model
# once on first run). Runs in background so startup isn't blocked.
cyan "[+] Backfill embeddings (semantic search)..."
curl -sf -X POST http://localhost:8000/api/ai/embeddings/backfill --max-time 300 >/dev/null 2>&1 &

echo ""
green "==================== READY ===================="
green " Backend API : http://localhost:8000"
green " Swagger docs: http://localhost:8000/docs"
green " Postgres    : localhost:5432 (ecommerce)"
green " Redis       : localhost:6379"
green " Login test  : admin@test.com / admin12345"
green "-----------------------------------------------"
yellow " Frontend    : bash scripts/start-frontend.sh  -> http://localhost:3002"
green "==============================================="
