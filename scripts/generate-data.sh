#!/usr/bin/env bash
# ============================================================
# generate-data.sh — Chạy Locust simulator sinh data thật
# ============================================================
# Chạy Locust (headless) trong Docker, hit backend qua de-network.
# Sinh users, events, orders, reviews, searches vào Postgres.
#
# Usage:
#   bash scripts/generate-data.sh [USERS] [SPAWN_RATE] [DURATION]
# Ví dụ:
#   bash scripts/generate-data.sh              # 50 users, 10/s, 2m (mặc định)
#   bash scripts/generate-data.sh 500 20 30m   # full run theo CHECKLIST
#
# Yêu cầu: web-app đang chạy (scripts/start-web.sh) — backend trên de-network.
# ============================================================
set -euo pipefail

USERS="${1:-50}"
SPAWN_RATE="${2:-10}"
DURATION="${3:-2m}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SIM_DIR="$(cd "$SCRIPT_DIR/../data-simulator" && pwd)"

printf "\033[36m%s\033[0m\n" "[locust] $USERS users, spawn $SPAWN_RATE/s, duration $DURATION → http://ecom-backend:8000"

MSYS_NO_PATHCONV=1 docker run --rm \
  --network de-network \
  -v "$SIM_DIR:/mnt/locust" \
  -w /mnt/locust \
  locustio/locust:2.32.4 \
  -f /mnt/locust/locustfile.py \
  --host http://ecom-backend:8000 \
  --headless \
  --users "$USERS" \
  --spawn-rate "$SPAWN_RATE" \
  --run-time "$DURATION" \
  --exit-code-on-error 0 \
  --only-summary
