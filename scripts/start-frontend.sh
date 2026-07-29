#!/usr/bin/env bash
# ============================================================
# start-frontend.sh — Chạy Next.js frontend ở chế độ dev
# ============================================================
# Yêu cầu: đã chạy scripts/start-web.sh trước (backend ở :8000).
# Frontend gọi /api/* -> Next.js rewrite proxy sang backend.
#
# Usage: bash scripts/start-frontend.sh
# Mở: http://localhost:3002
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FE_DIR="$(cd "$SCRIPT_DIR/../web-app/frontend" && pwd)"

cd "$FE_DIR"

# Cài deps lần đầu (hoặc khi package.json đổi)
if [[ ! -d node_modules ]]; then
  printf "\033[36m%s\033[0m\n" "[frontend] npm install (lần đầu)..."
  npm install
fi

printf "\033[32m%s\033[0m\n" "[frontend] http://localhost:3002 (Ctrl+C để dừng)"
npm run dev
