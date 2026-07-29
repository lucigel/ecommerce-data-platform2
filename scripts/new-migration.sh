#!/usr/bin/env bash
# ============================================================
# new-migration.sh — Tạo migration mới sau khi đổi ORM models
# ============================================================
# Sau khi sửa app/models/*.py, chạy script này để autogenerate
# 1 file migration mới (lưu vào backend/alembic/versions/ trên host
# nhờ bind-mount trong docker-compose), rồi apply luôn.
#
# Usage:
#   bash scripts/new-migration.sh "add wishlist table"
# ============================================================
set -euo pipefail

MSG="${1:-schema update}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WEB_DIR="$(cd "$SCRIPT_DIR/../web-app" && pwd)"

cd "$WEB_DIR"
docker compose up -d postgres >/dev/null
docker compose build backend
docker compose run --rm backend alembic revision --autogenerate -m "$MSG"
docker compose run --rm backend alembic upgrade head
printf "\033[32m%s\033[0m\n" "Migration '$MSG' đã tạo và apply xong."
