#!/usr/bin/env bash
# ============================================================
# stop-web.sh — Dừng Web App stack (GIỮ NGUYÊN data)
# ============================================================
# Dừng containers nhưng named volumes (postgres_data, redis_data)
# vẫn còn -> lần sau start-web.sh không cần seed lại.
#
# Usage: bash scripts/stop-web.sh
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WEB_DIR="$(cd "$SCRIPT_DIR/../web-app" && pwd)"

cd "$WEB_DIR"
docker compose down
printf "\033[32m%s\033[0m\n" "Đã dừng web-app. Data vẫn được giữ (named volumes)."
