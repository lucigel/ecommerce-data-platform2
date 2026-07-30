# CHECKLIST.md — Tiến độ Project

> AI assistant: đọc file này đầu mỗi session → tìm task `[ ]` đầu tiên → làm từ đó.
> **SAU MỖI TASK**: đánh dấu `[x]` + ghi ngày. Đừng để cuối session.

### Ký hiệu

- `[ ]` — chưa làm
- `[x]` — xong _(ngày)_
- Effort: `[S]` ~30 phút, `[M]` ~1-2 giờ, `[L]` ~3+ giờ
- ✅ verify: lệnh chạy để confirm task thật sự xong

---

## Phase 0: Project Foundation

> Mục tiêu: Git repo, folder structure, env config. Chưa có business logic.

- [x] `[S]` Tạo CLAUDE.md, RULES.md, CHECKLIST.md _(2026-07-26)_
- [x] `[S]` Git init + `.gitignore` + `.gitattributes` (line endings) + initial commit _(2026-07-26)_
- [x] `[S]` Tạo folder structure theo spec trong CLAUDE.md → Folder Structure _(2026-07-26)_
  - 50 .gitkeep files across all directories
- [x] `[S]` Tạo `.env.example` với tất cả env vars cần thiết _(2026-07-26)_
- [x] `[M]` README.md tổng quan _(2026-07-26)_

### Env vars cần thiết (cho `.env.example`)

```env
# PostgreSQL
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=ecommerce
POSTGRES_USER=ecommerce_app
POSTGRES_PASSWORD=changeme

# Redis
REDIS_URL=redis://localhost:6379/0

# Backend
BACKEND_SECRET_KEY=changeme-generate-random-string
BACKEND_CORS_ORIGINS=http://localhost:3002
BACKEND_DEBUG=true

# AI
ANTHROPIC_API_KEY=sk-ant-xxx
ANTHROPIC_MODEL=claude-sonnet-4-20250514

# Kafka
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
SCHEMA_REGISTRY_URL=http://localhost:8081

# MinIO
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin
MINIO_ENDPOINT=http://localhost:9000

# ClickHouse
CLICKHOUSE_HOST=localhost
CLICKHOUSE_PORT=8123
CLICKHOUSE_DB=analytics
CLICKHOUSE_USER=default
CLICKHOUSE_PASSWORD=

# Airflow
AIRFLOW__CORE__FERNET_KEY=changeme
AIRFLOW__WEBSERVER__SECRET_KEY=changeme
```

---

## Phase 1: Web App — Backend

> Mục tiêu: FastAPI backend hoàn chỉnh, CRUD, auth, event emission.
> Prerequisite: Phase 0 xong.

### 1A: Project Setup + Database

- [x] `[M]` FastAPI project init: pyproject.toml, Ruff config, pytest config _(2026-07-26)_
- [x] `[S]` `app/core/config.py` — Pydantic Settings đọc từ `.env` _(2026-07-26)_
- [x] `[S]` `app/core/database.py` — SQLAlchemy async engine + session factory _(2026-07-26)_
- [x] `[S]` `app/main.py` — FastAPI app với health check, error handlers, CORS _(2026-07-26)_
- [x] `[M]` Alembic migration cho Core tables (autogenerate) _(2026-07-27)_
  - Migration `88ac5a76dbae_initial_schema_14_tables` tạo cả 14 tables 1 lượt
  - ✅ verify: `alembic upgrade head` OK, `\dt` liệt kê 14 tables + alembic_version
- [x] `[M]` Alembic migration cho Event & Analytics tables _(2026-07-27)_ (gộp trong migration trên)
- [x] `[S]` Alembic migration cho Inventory tables (inventory_movements, shipping) _(2026-07-27)_ (gộp trong migration trên)
- [x] `[M]` SQLAlchemy ORM models cho tất cả 14 tables _(2026-07-26)_
- [x] `[M]` Pydantic schemas: request/response cho User, Product, Order, Event _(2026-07-26)_

### 1B: Auth + Core APIs

- [x] `[M]` `app/core/security.py` — JWT encode/decode, password hashing (bcrypt) _(2026-07-26)_
- [x] `[M]` Auth endpoints: register + login → JWT _(2026-07-26)_
- [x] `[S]` Auth middleware: get_current_user + get_optional_user dependencies _(2026-07-26)_
- [x] `[M]` Products API: list (filter/search/paginate), detail, categories _(2026-07-26)_
- [x] `[M]` Cart API: Redis-backed add/update/remove/get _(2026-07-26)_
- [x] `[L]` Order API: checkout flow with stock validation + inventory deduction _(2026-07-26)_
- [x] `[M]` Order history: list + detail (user-scoped) _(2026-07-26)_
- [x] `[S]` User profile: GET/PUT /api/users/me _(2026-07-26)_
- [x] `[M]` Reviews API: create + list, unique per user per product _(2026-07-26)_

### 1C: Event System + Infrastructure

- [x] `[L]` Event Emitter service (`app/events/emitter.py`) _(2026-07-29)_
  - Kafka producer wrapper (confluent-kafka), envelope format theo CLAUDE.md, topic routing (events.clickstream/cart/orders/search/ai)
  - Client events (page_view, product_view, add/remove_cart, checkout_start, search) → forward qua `POST /api/events`
  - Server-authoritative events (order_created, payment_processed, review_submitted) → emit trực tiếp trong handlers
  - Fallback: `KAFKA_ENABLED=false` (mặc định) → append JSONL vào `logs/events.jsonl` (dev không cần Kafka)
  - ✅ verify: tạo order → order_created + payment_processed xuất hiện trong log file với đúng envelope + topic
- [x] `[M]` Redis setup: cart storage via async redis client _(2026-07-26)_
- [x] `[L]` `web-app/docker-compose.yml`: backend + postgres + redis with health checks _(2026-07-26)_
- [x] `[M]` Seed data: 14 categories, 57 products (realistic), 10 test users _(2026-07-26)_
- [x] `[S]` Run scripts: `scripts/start-web.sh` (idempotent: up → migrate → seed), `stop-web.sh`, `reset-web.sh`, `new-migration.sh` _(2026-07-27)_
  - Fix: circular import (`app.main` → `app.core.exceptions`), thêm `psycopg2-binary` cho Alembic, bind-mount `alembic/versions`

### 1D: Testing

- [x] `[M]` Pytest fixtures (`tests/conftest.py`): dedicated `ecommerce_test` DB, async engine/session per-test, httpx AsyncClient, auth_client + sample_products _(2026-07-29)_
- [x] `[M]` Order API tests (happy path + empty cart + insufficient stock + list/detail/404) _(2026-07-29)_
- [x] `[M]` Auth tests (register, duplicate 409, login, wrong password 401, /me auth) _(2026-07-29)_
- [x] `[M]` Products API tests (list, filter, search, detail, 404, categories) _(2026-07-29)_
- [x] `[S]` Cart API tests (add, exceed stock 422, update, remove, auth) _(2026-07-29)_
- [x] `[M]` Order API tests (checkout flow) — gộp ở trên _(2026-07-29)_
  - ✅ verify: `bash scripts/test-backend.sh` → 22 passed, coverage **78.84%** (≥70%)

---

## Phase 2: Web App — Frontend

> Mục tiêu: Next.js UI hoàn chỉnh, user có thể browse và mua hàng.
> Prerequisite: Phase 1B xong (APIs available).

### 2A: Project Setup + Layout

- [x] `[M]` Next.js 14 init: TypeScript, Tailwind, TanStack Query, Zustand, React Hook Form + Zod _(2026-07-27)_
  - Note: dùng Tailwind components tự viết (`components/ui/`) thay shadcn CLI — tương đương, ít phụ thuộc
  - ✅ verify: `npm run build` OK (12 routes), `npm run dev` → localhost:3002 trả 200
- [x] `[M]` Layout: Header (logo, search bar, cart badge, user dropdown), Footer _(2026-07-27)_
- [x] `[M]` API client (`src/lib/api.ts`): axios wrapper, JWT injection, X-Request-ID, ApiError _(2026-07-27)_
  - Frontend gọi `/api/*` → Next.js rewrite proxy sang backend (không CORS)
- [x] `[S]` Auth store (Zustand): login/register/logout/loadUser, token trong localStorage _(2026-07-27)_
- [x] `[M]` Auth pages: Login, Register (Zod validation, auto-login sau register) _(2026-07-27)_
  - ✅ verify: login qua proxy → JWT → /users/me OK

### 2B: Shopping Pages

- [x] `[L]` Homepage: hero, category grid, "Gợi ý cho bạn" (featured products) _(2026-07-27)_
- [x] `[L]` Product listing: filters sidebar (category, price range), sort, pagination (URL-driven) _(2026-07-27)_
- [x] `[M]` Product detail: image, price, rating, stock, quantity selector, add-to-cart, reviews + form _(2026-07-27)_
- [x] `[M]` Search page: `?q=` → results grid, tracks search event _(2026-07-27)_
- [x] `[M]` Cart page: item list, quantity +/-, subtotal, order summary, checkout button _(2026-07-27)_
- [x] `[L]` Checkout flow (4 steps): shipping → payment → review → confirmation với order ID _(2026-07-27)_

### 2C: User Pages + Polish

- [x] `[M]` User dashboard: order history table (ID, date, status badge, total) _(2026-07-27)_
- [x] `[M]` Order detail: items list, status timeline, shipping + payment info _(2026-07-27)_
- [x] `[S]` Loading skeletons (shimmer) + Spinner _(2026-07-27)_
- [x] `[S]` Empty states (no products, cart empty, no orders) _(2026-07-27)_
- [x] `[S]` Error states (404 not-found page, global error boundary) _(2026-07-27)_
- [x] `[M]` Responsive design: mobile/tablet/desktop (Tailwind breakpoints) _(2026-07-27)_
- [x] `[M]` Event tracking: page_view, product_view, add/remove_cart, checkout_start, order_created, search, review _(2026-07-27)_
  - ✅ verify: POST /api/events qua proxy → record xuất hiện trong `user_events` table
- [x] `[M]` Dockerfile (multi-stage standalone) + frontend service trong docker-compose (`--profile full`) + `scripts/start-frontend.sh` _(2026-07-27)_

---

## Phase 3: AI Features

> Mục tiêu: 4 tính năng AI hoạt động, tạo thêm data cho pipeline.
> Prerequisite: Phase 2B xong.

### 3A: Infrastructure + Recommendations

- [x] `[M]` Claude API client wrapper (`app/ai/client.py`) _(2026-07-29)_
  - Async Anthropic SDK, timeout 30s + SDK retries, usage/latency logging
  - **Graceful disabled mode**: khi ANTHROPIC_API_KEY là placeholder → AI tắt, dùng heuristic fallback (app chạy không cần key)
- [x] `[L]` Recommendations endpoint: `POST /api/ai/recommendations` _(2026-07-29)_
  - Gather context: recent product_views (user_events) + purchase history (orders) → build candidate set theo category
  - Prompt Claude (JSON output, parse tolerant) → chọn 8 products; fallback heuristic khi AI unavailable
  - `GET /api/ai/recommendations/related/{id}` cho "Sản phẩm liên quan" (same-category, không tốn AI)
- [x] `[M]` Frontend: "Gợi ý cho bạn" (homepage, signed-in) + "Sản phẩm liên quan" (product detail) _(2026-07-29)_
  - Badge "AI" khi source=claude; skeleton loading
- [x] `[S]` Logging: recommendation + click → `ai_recommendations` table _(2026-07-29)_
  - `POST /api/ai/recommendations/{id}/click` set was_clicked + clicked_product_id
  - ✅ verify: 2 recs logged, 1 click recorded (was_clicked=true), endpoints 200 qua proxy

### 3B: Chatbot

- [x] `[L]` Chat endpoint: `POST /api/ai/chat` — conversation memory (last 20 messages/session), system prompt với catalog + user's orders _(2026-07-29)_
  - Fallback intent-based khi không có key (order lookup, policy, generic)
- [x] `[L]` Frontend: floating chat widget (mở/đóng, message list, typing indicator) — global trong layout _(2026-07-29)_
- [x] `[S]` Chat features: user hỏi "my orders" → chatbot tra cứu orders _(2026-07-29)_
- [x] `[S]` Logging: mọi message → `ai_chat_messages` table (+ emit chat_message event) _(2026-07-29)_
  - ✅ verify: chat policy/order-lookup trả lời đúng, 4 rows (user+assistant) trong DB

### 3C: Fraud Detection + Smart Search

- [x] `[M]` Fraud scoring (`app/ai/fraud.py`): rule-based scorer _(2026-07-29)_
  - Rules: 5x avg (+30), account < 1 day (+20), >3 orders/hr (+25), shipping mismatch (+15), first-time high (+10)
  - Integrate order flow: >70 reject (422 + event), 40-70 flag, <40 pass; log `fraud_alerts` + emit fraud_alert event
  - ✅ verify: new acct + high amount + mismatch → score 45 flagged; normal order → 15 pass
- [x] `[M]` pgvector setup: image `pgvector/pgvector:pg16`, migration bật extension + `embedding vector(384)`, backfill embeddings _(2026-07-29)_
  - Embeddings **local fastembed (BAAI bge-small, ONNX, $0, không cần key)** thay vì OpenAI 1536-dim (Anthropic không có embeddings API)
  - ✅ verify: backfill 57/57 products có embedding
- [x] `[M]` Semantic search: `GET /api/products/search?q=...` → embed query → cosine (`<=>`) → results; fallback ILIKE khi <3 _(2026-07-29)_
  - Log `search_logs` (query, results_count, search_type)
- [x] `[M]` Frontend: search page gọi semantic search, badge "semantic" _(2026-07-29)_
  - ✅ verify: "quiet headphones for flights" → Sony/Bose (không cần exact match); "warm clothes for winter" → wool/cashmere

---

## Phase 4: Data Simulator

> Mục tiêu: Locust scripts simulate nghìn users.
> Prerequisite: Phase 2B xong (web app functional).

- [x] `[M]` Locust setup + base HttpUser (`scenarios/base.py`): auto register/login, session_id, event emit + API helpers _(2026-07-30)_
- [x] `[M]` Scenarios (mỗi file trong `scenarios/`) với weight qua `weight` attr _(2026-07-30)_:
  - `browser.py` (40%), `buyer.py` (20%), `abandoner.py` (15%), `returner.py` (10%), `searcher.py` (10%), `reviewer.py` (5%)
- [x] `[S]` Config: weight distribution (trong class), ramp-up + duration qua CLI args của script _(2026-07-30)_
- [x] `[M]` Chạy test + verify data integrity _(2026-07-30)_
  - ✅ verify: 30 users/40s → 2709 reqs, 0.07% fail (chỉ 409 review trùng), +1401 events (đủ 6 loại), +120 orders, +16 reviews, 122 fraud scores. Orders >100 đạt; full run 500u/30m sẽ vượt 10k events
- [x] `[S]` Script `scripts/generate-data.sh`: Locust headless trong Docker (de-network → ecom-backend), args [users] [rate] [duration] _(2026-07-30)_

---

## Phase 5: Data Platform — Local (Open-Source)

> Phase QUAN TRỌNG NHẤT — nền tảng cho 3 cloud stacks.
> Prerequisite: Phase 1C xong (event emitter hoạt động).

### 5.1: Infrastructure Setup

- [ ] `[L]` `data-platform/local/docker-compose.yml` với tất cả services:
  - Kafka (KRaft, NO Zookeeper) + Schema Registry
  - Kafka Connect + Debezium
  - MinIO
  - Spark (master + 1 worker)
  - ClickHouse
  - Airflow (webserver + scheduler + worker + postgres metadata DB)
  - Metabase
  - Prometheus + Grafana
  - ✅ verify: `docker compose up -d && docker compose ps` → tất cả services "healthy"
- [ ] `[M]` Network: tất cả services + web-app services cùng 1 Docker network (`de-network`)
- [ ] `[S]` Volumes: named volumes cho kafka-data, clickhouse-data, minio-data, airflow-logs, postgres-data
- [ ] `[S]` Script `scripts/start-local-platform.sh`: start web-app + data-platform, wait for health checks

### 5.2: CDC + Kafka Streaming

- [ ] `[S]` PostgreSQL config: `wal_level=logical` trong docker-compose
- [ ] `[M]` Debezium connector config (`debezium/postgres-connector.json`): capture tables orders, payments, users, products, reviews
  - ✅ verify: `curl localhost:8083/connectors/postgres-connector/status` → "RUNNING"
- [ ] `[M]` Kafka topics creation script (`kafka/topics.sh`): tạo topics theo spec trong CLAUDE.md → Kafka Topic Naming
- [ ] `[S]` Schema Registry: register JSON schemas cho event types
- [ ] `[M]` Verify CDC end-to-end:
  - ✅ verify: INSERT vào orders table → `kafka-console-consumer --topic cdc.ecommerce.public.orders` thấy message
- [ ] `[M]` Kafka Connect S3 Sink → MinIO: events → Parquet files, partitioned by date
  - ✅ verify: check MinIO console (localhost:9001) → thấy Parquet files

### 5.3: Stream Processing (Spark)

- [ ] `[L]` Spark Structured Streaming job (`spark/jobs/stream_processor.py`): đọc từ Kafka topics
- [ ] `[M]` Real-time aggregations → write vào ClickHouse:
  - `rt_orders_per_minute`: window 1 min, count orders
  - `rt_revenue_per_hour`: window 1 hour, sum revenue
  - `rt_active_users`: window 5 min, count distinct session_ids
  - `rt_popular_products`: window 1 hour, count product_views
- [ ] `[M]` Fraud alert stream: filter orders với fraud_score > 70 → write vào ClickHouse `fraud_alerts_rt`
  - ✅ verify: tạo order trên web → ClickHouse `SELECT * FROM rt_orders_per_minute` cập nhật trong <30s

### 5.4: Batch Processing (Spark)

- [ ] `[L]` Spark batch job (`spark/jobs/daily_etl.py`): đọc từ MinIO (raw) → clean + deduplicate → write MinIO (curated, Parquet/Iceberg)
  - Transformations: cast types, handle nulls, deduplicate by event_id, enrich (join user + product info)
- [ ] `[M]` Great Expectations suite: null checks (required fields), range checks (price > 0, rating 1-5), referential integrity
  - ✅ verify: `great_expectations checkpoint run daily_suite` → all passed

### 5.5: dbt Transform

- [ ] `[M]` dbt project setup: `dbt_project.yml`, `profiles.yml` (dbt-clickhouse adapter)
- [ ] `[M]` Staging models:
  - `stg_postgres__users`, `stg_postgres__products`, `stg_postgres__orders`, `stg_postgres__order_items`, `stg_postgres__payments`, `stg_postgres__reviews`
- [ ] `[M]` Intermediate models:
  - `int_orders__enriched` (order + user + items + payment info)
  - `int_products__with_stats` (product + avg rating + total sales)
- [ ] `[L]` Mart models:
  - Facts: `fct_daily_revenue`, `fct_hourly_orders`, `fct_product_sales`, `fct_user_activity`
  - Dimensions: `dim_users`, `dim_products`, `dim_categories`, `dim_dates`
  - AI: `fct_recommendation_performance` (CTR by model version), `fct_fraud_analysis`, `fct_search_analytics`
- [ ] `[M]` dbt tests: not_null, unique, relationships, accepted_values cho mọi model
  - ✅ verify: `dbt run && dbt test` → 0 failures

### 5.6: Orchestration (Airflow)

- [ ] `[L]` DAG `daily_etl`: trigger Spark batch → Great Expectations → dbt run → dbt test
  - Schedule: daily 02:00 UTC
- [ ] `[M]` DAG `hourly_aggregation`: incremental Spark jobs
- [ ] `[S]` DAG `data_quality_report`: Great Expectations full suite
- [ ] `[S]` Alert: email notification khi DAG fail (hoặc log alert)
  - ✅ verify: trigger DAG manually trong Airflow UI → all tasks green

### 5.7: BI Dashboards (Metabase)

- [ ] `[S]` Connect Metabase → ClickHouse
- [ ] `[M]` Dashboard "Revenue Overview": daily revenue line chart, weekly comparison, top 5 categories pie chart
- [ ] `[M]` Dashboard "Product Analytics": top 10 sellers bar chart, stock alerts, category breakdown
- [ ] `[M]` Dashboard "User Analytics": new users per day, retention table, order frequency histogram
- [ ] `[M]` Dashboard "Real-time Monitor": orders/min gauge, active users counter, fraud alerts feed
- [ ] `[M]` Dashboard "AI Performance": recommendation CTR trend, chatbot message volume, fraud detection confusion matrix
  - ✅ verify: mở Metabase (localhost:3000) → 5 dashboards visible, data hiển thị

### 5.8: Monitoring (Prometheus + Grafana)

- [ ] `[M]` Prometheus config: scrape Kafka (JMX exporter), Spark metrics, ClickHouse metrics, Airflow metrics
- [ ] `[M]` Grafana dashboards: infrastructure (CPU/memory/disk per container), pipeline (Kafka lag, Spark job duration, ClickHouse query latency)
- [ ] `[S]` Alert rules: Kafka consumer lag > 10k, DAG failure, ClickHouse disk > 80%
  - ✅ verify: Grafana (localhost:3001) → dashboards show live data

---

## Phase 6: Data Platform — AWS

> Replicate local stack bằng AWS managed services. Free tier only.
> Prerequisite: Phase 5 xong.

### 6.1: Foundation

- [ ] `[M]` AWS account setup, billing alert ở $5
- [ ] `[M]` Terraform: provider + S3 backend + VPC + security groups
- [ ] `[S]` S3 buckets: `deproject-raw`, `deproject-curated`, `deproject-analytics`
- [ ] `[S]` IAM: roles cho DMS, Glue, Lambda, Redshift (least-privilege)

### 6.2: Ingestion + Processing

- [ ] `[L]` DMS: replication task PostgreSQL → S3 (CDC, Parquet format)
  - ✅ verify: INSERT vào PostgreSQL → file xuất hiện trong S3 raw bucket
- [ ] `[M]` Kinesis Data Stream: event ingestion (1 shard — free tier)
- [ ] `[M]` Lambda: stream processor — đọc từ Kinesis → aggregate → write S3
- [ ] `[L]` Glue ETL job: daily batch từ S3 raw → S3 curated (PySpark)
- [ ] `[M]` Glue Data Catalog: schema cho raw + curated tables

### 6.3: Warehouse + BI

- [ ] `[L]` Redshift Serverless: setup, create tables matching dbt marts schema
- [ ] `[M]` dbt-redshift: migrate models từ local stack (staging → intermediate → marts)
  - ✅ verify: `dbt run && dbt test` on Redshift → 0 failures
- [ ] `[M]` Step Functions: orchestration (Glue → dbt → quality check)
- [ ] `[M]` QuickSight: replicate 5 Metabase dashboards
- [ ] `[S]` CloudWatch: monitoring + alarms

### 6.4: Cleanup

- [ ] `[S]` Cost verification: `aws ce get-cost-and-usage` → confirm within free tier
- [ ] `[S]` Cleanup script: `terraform destroy` + manual cleanup of non-Terraform resources
- [ ] `[S]` Document: lessons learned, cost breakdown, gotchas

---

## Phase 7: Data Platform — GCP

> Replicate bằng GCP. $300 credit.
> Prerequisite: Phase 5 xong.

### 7.1: Foundation

- [ ] `[M]` GCP account + project setup, budget alert
- [ ] `[M]` Terraform: provider + GCS backend
- [ ] `[S]` GCS buckets: raw, curated, analytics
- [ ] `[S]` IAM: service accounts

### 7.2: Ingestion + Processing

- [ ] `[L]` Datastream: CDC PostgreSQL → GCS
  - ✅ verify: data changes → files in GCS
- [ ] `[M]` Pub/Sub: topics + subscriptions cho event types
- [ ] `[L]` Dataflow: stream processing (Apache Beam, Python)
- [ ] `[L]` Dataflow: batch processing (GCS raw → curated)

### 7.3: Warehouse + BI

- [ ] `[M]` BigQuery: dataset + external tables trên GCS
- [ ] `[M]` dbt-bigquery: migrate models
  - ✅ verify: `dbt run && dbt test` → 0 failures
- [ ] `[M]` Cloud Composer (hoặc Cloud Scheduler + Cloud Functions): orchestration
- [ ] `[M]` Looker Studio: replicate dashboards
- [ ] `[S]` Cloud Monitoring: alerts

### 7.4: Cleanup

- [ ] `[S]` Cost tracking: verify credit usage
- [ ] `[S]` Cleanup: `terraform destroy`
- [ ] `[S]` Document: lessons learned

---

## Phase 8: Data Platform — Azure

> Replicate bằng Azure. Free tier.
> Prerequisite: Phase 5 xong.

### 8.1: Foundation

- [ ] `[M]` Azure account + resource group, budget alert
- [ ] `[M]` Terraform: provider + Azure Blob backend
- [ ] `[S]` ADLS Gen2: storage account + containers (raw/curated/analytics)
- [ ] `[S]` RBAC: least-privilege roles

### 8.2: Ingestion + Processing

- [ ] `[L]` Data Factory: CDC pipeline (PostgreSQL → ADLS)
  - ✅ verify: data changes → files in ADLS
- [ ] `[M]` Event Hub: event ingestion
- [ ] `[L]` Databricks Community Edition (hoặc Azure Functions): stream + batch processing

### 8.3: Warehouse + BI

- [ ] `[L]` Synapse Analytics: serverless SQL pool
- [ ] `[M]` dbt-synapse: migrate models
  - ✅ verify: `dbt run && dbt test` → 0 failures
- [ ] `[M]` Data Factory: orchestration pipelines
- [ ] `[M]` Power BI Desktop: replicate dashboards (free, local)
- [ ] `[S]` Azure Monitor: alerts

### 8.4: Cleanup

- [ ] `[S]` Cost verification
- [ ] `[S]` Cleanup: `terraform destroy`
- [ ] `[S]` Document: lessons learned

---

## Phase 9: Polish & Portfolio

> Mục tiêu: Sẵn sàng show cho nhà tuyển dụng.

- [ ] `[L]` README.md hoàn chỉnh: architecture diagram (PNG), setup guide, screenshots, demo GIF
- [ ] `[L]` Architecture diagram: draw.io hoặc Excalidraw, export PNG + SVG
- [ ] `[L]` Performance comparison document: 4 stacks so sánh (cost, latency, ease of use, pros/cons)
- [ ] `[M]` Demo video: screen recording walkthrough toàn bộ system (5-10 phút)
- [ ] `[M]` Blog post: chia sẻ kinh nghiệm trên Medium / dev.to
- [ ] `[S]` GitHub: repo public, clean README, topics/tags
- [ ] `[S]` LinkedIn post: chia sẻ project

---

## Bảng theo dõi tiến độ

| Phase | Tên | Status | Bắt đầu | Xong | Ghi chú |
|-------|-----|--------|---------|------|---------|
| 0 | Foundation | ✅ Done | 2026-07-26 | 2026-07-26 | |
| 1 | Backend | ✅ Done | 2026-07-26 | 2026-07-29 | 1A-1D xong: migrations, APIs, event emitter, tests (79% cov) |
| 2 | Frontend | ✅ Done | 2026-07-27 | 2026-07-27 | Next.js 14, đầy đủ shopping + user pages, event tracking |
| 3 | AI Features | ✅ Done | 2026-07-29 | 2026-07-29 | 3A Rec, 3B Chatbot, 3C Fraud + pgvector semantic search — đều có graceful fallback |
| 4 | Simulator | ✅ Done | 2026-07-30 | 2026-07-30 | Locust 6 scenarios, Docker run, verified sinh data đủ 6 event types |
| 5 | Local Stack | ⏳ Pending | | | |
| 6 | AWS | ⏳ Pending | | | |
| 7 | GCP | ⏳ Pending | | | |
| 8 | Azure | ⏳ Pending | | | |
| 9 | Portfolio | ⏳ Pending | | | |
