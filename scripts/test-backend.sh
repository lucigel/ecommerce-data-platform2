#!/usr/bin/env bash
# ============================================================
# test-backend.sh — Chạy pytest cho backend (trong Docker)
# ============================================================
# Backend image (prod) không cài dev deps để giữ image nhẹ, nên script này
# cài '.[dev]' (pytest, pytest-asyncio, pytest-cov) vào 1 container tạm rồi
# chạy test với coverage. Cần Postgres + Redis đang chạy (start-web.sh).
#
# Usage: bash scripts/test-backend.sh
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WEB_DIR="$(cd "$SCRIPT_DIR/../web-app" && pwd)"

cd "$WEB_DIR"
docker compose up -d postgres redis >/dev/null

# Mount tests/ (không nằm trong volume mặc định) + cài test tools + chạy pytest.
# App deps đã có sẵn trong image; chỉ cần thêm pytest. PYTHONPATH=/app để import app.
MSYS_NO_PATHCONV=1 docker compose run --rm \
  -e PYTHONPATH=/app \
  -v "$(pwd)/backend/tests:/app/tests" \
  backend sh -c "pip install -q pytest pytest-asyncio pytest-cov && pytest -q --cov=app --cov-report=term-missing"
