#!/usr/bin/env bash
# ============================================================
# reset-web.sh — XÓA SẠCH data và dựng lại từ đầu
# ============================================================
# CẢNH BÁO: xóa toàn bộ Postgres/Redis volumes (mất hết data).
# Dùng khi: đổi schema mạnh, DB hỏng, hoặc muốn demo từ số 0.
#
# Usage: bash scripts/reset-web.sh
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WEB_DIR="$(cd "$SCRIPT_DIR/../web-app" && pwd)"

read -r -p "Xóa TOÀN BỘ data web-app (postgres + redis)? [y/N] " ans
[[ "${ans:-N}" =~ ^[Yy]$ ]] || { echo "Hủy."; exit 0; }

cd "$WEB_DIR"
docker compose down -v
printf "\033[33m%s\033[0m\n" "Đã xóa volumes. Chạy 'bash scripts/start-web.sh' để dựng lại."
