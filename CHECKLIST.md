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
- [ ] `[S]` Git init + `.gitignore` + `.gitattributes` (line endings) + initial commit
  - ✅ verify: `git log --oneline` thấy commit
- [ ] `[S]` Tạo folder structure theo spec trong CLAUDE.md → Folder Structure
  - Chỉ tạo folders + empty `.gitkeep` files. KHÔNG tạo code.
  - ✅ verify: `find . -name .gitkeep | wc -l` ≥ 20
- [ ] `[S]` Tạo `.env.example` với tất cả env vars cần thiết (xem danh sách bên dưới)
- [ ] `[M]` README.md tổng quan (project description, architecture diagram, prerequisites, quick start)
  - ✅ verify: README có sections: Overview, Architecture, Prerequisites, Quick Start, Project Structure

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

- [ ] `[M]` FastAPI project init: `pyproject.toml` (dependencies: fastapi, uvicorn, sqlalchemy, alembic, asyncpg, pydantic-settings, python-jose, passlib, bcrypt, structlog, httpx, redis, confluent-kafka, anthropic), Ruff config, pytest config
  - ✅ verify: `cd web-app/backend && pip install -e ".[dev]"` thành công
- [ ] `[S]` `app/core/config.py` — Pydantic Settings đọc từ `.env`
- [ ] `[S]` `app/core/database.py` — SQLAlchemy async engine + session factory
- [ ] `[S]` `app/main.py` — FastAPI app với health check endpoint
  - ✅ verify: `curl http://localhost:8000/health` → `{"status": "ok"}`
- [ ] `[M]` Alembic setup + migration cho Core tables (users, categories, products, orders, order_items, payments, reviews)
  - Schema: xem CLAUDE.md → Database Schema → Core Tables. Copy CHÍNH XÁC.
  - ✅ verify: `alembic upgrade head` thành công, `\dt` trong psql liệt kê 7 tables
- [ ] `[M]` Migration cho Event & Analytics tables (user_events, ai_recommendations, ai_chat_messages, fraud_alerts, search_logs)
  - ✅ verify: `\dt` liệt kê thêm 5 tables
- [ ] `[S]` Migration cho Inventory tables (inventory_movements, shipping)
  - ✅ verify: `\dt` liệt kê tổng 14 tables
- [ ] `[M]` SQLAlchemy ORM models cho tất cả tables (trong `app/models/`)
- [ ] `[M]` Pydantic schemas: request/response cho User, Product, Order, Payment (trong `app/schemas/`)

### 1B: Auth + Core APIs

- [ ] `[M]` `app/core/security.py` — JWT encode/decode, password hashing (bcrypt)
- [ ] `[M]` Auth endpoints: `POST /api/auth/register`, `POST /api/auth/login` → return JWT
- [ ] `[S]` Auth middleware: extract user from JWT, inject vào request
  - ✅ verify: register → login → gọi protected endpoint với token → 200
- [ ] `[M]` Products API: `GET /api/products` (list, filter by category/price/search, pagination), `GET /api/products/{id}`
  - ✅ verify: `curl http://localhost:8000/api/products?page=1&page_size=10` → paginated response
- [ ] `[M]` Cart API (Redis-backed): `POST /api/cart/items`, `DELETE /api/cart/items/{product_id}`, `PUT /api/cart/items/{product_id}`, `GET /api/cart`
  - ✅ verify: add 3 items → get cart → 3 items with correct total
- [ ] `[L]` Order API: `POST /api/orders` (cart → order + order_items + payment + inventory deduction, trong 1 transaction)
  - Business logic: validate stock, calculate total, create order + items + payment record, deduct inventory
  - ✅ verify: checkout → order created, stock giảm, payment record exists
- [ ] `[M]` Order history: `GET /api/orders` (user's orders, paginated), `GET /api/orders/{id}`
- [ ] `[S]` User profile: `GET /api/users/me`, `PUT /api/users/me`
- [ ] `[M]` Reviews API: `POST /api/products/{id}/reviews`, `GET /api/products/{id}/reviews`
  - Constraint: 1 user chỉ review 1 lần per product

### 1C: Event System + Infrastructure

- [ ] `[L]` Event Emitter service (`app/events/emitter.py`):
  - Kafka producer wrapper, emit event theo format trong CLAUDE.md → Event System
  - Auto-emit cho: page_view, product_view, add_to_cart, remove_from_cart, checkout_start, order_created, payment_processed, payment_failed, search, review_submitted
  - Fallback: nếu Kafka không available, log event ra file (để development không cần Kafka)
  - ✅ verify: tạo order → event xuất hiện trong Kafka topic HOẶC log file
- [ ] `[M]` Redis setup: cart storage, session caching
- [ ] `[L]` `web-app/docker-compose.yml`: backend + postgres + redis
  - Backend: hot-reload với volume mount
  - Postgres: init script enable pgvector extension
  - ✅ verify: `docker compose up` → tất cả services healthy, `curl localhost:8000/health` → ok
- [ ] `[M]` Seed data script (`web-app/seed/seed_data.py`): 10 categories, 100+ products (realistic names, prices, descriptions), 10 test users
  - ✅ verify: chạy seed → `SELECT count(*) FROM products` ≥ 100

### 1D: Testing

- [ ] `[M]` Pytest fixtures: async db session, test client (httpx AsyncClient), test user + JWT token
- [ ] `[M]` Unit tests cho order service (happy path + insufficient stock + invalid product)
- [ ] `[M]` Integration tests cho auth endpoints (register, login, token refresh)
- [ ] `[M]` Integration tests cho products API (list, filter, detail, 404)
- [ ] `[S]` Integration tests cho cart API
- [ ] `[M]` Integration tests cho order API (checkout flow)
  - ✅ verify: `pytest --cov=app --cov-report=term` → ≥70% coverage

---

## Phase 2: Web App — Frontend

> Mục tiêu: Next.js UI hoàn chỉnh, user có thể browse và mua hàng.
> Prerequisite: Phase 1B xong (APIs available).

### 2A: Project Setup + Layout

- [ ] `[M]` Next.js 14 init: TypeScript, Tailwind, shadcn/ui, TanStack Query, Zustand, React Hook Form + Zod
  - ✅ verify: `npm run dev` → page loads at localhost:3002
- [ ] `[M]` Layout: Header (logo, nav links, search bar, cart icon with count badge, user dropdown), Footer
- [ ] `[M]` API client (`src/lib/api.ts`): axios/fetch wrapper, JWT token injection, error handling
- [ ] `[S]` Auth store (Zustand): login state, token, user info
- [ ] `[M]` Auth pages: Login, Register (form validation with Zod)
  - ✅ verify: register → auto login → redirect to homepage

### 2B: Shopping Pages

- [ ] `[L]` Homepage: hero banner, category grid, featured products, "Gợi ý cho bạn" section (placeholder cho AI)
- [ ] `[L]` Product listing: grid/list toggle, filters sidebar (category, price range, rating), sort (price, rating, newest), pagination
- [ ] `[M]` Product detail: image, name, price, description, rating, stock status, quantity selector, "Add to cart" button, reviews list
- [ ] `[M]` Search page: search input → results grid, highlight matching text
- [ ] `[M]` Cart page: item list (image, name, price, quantity +-), subtotal per item, total, "Proceed to checkout"
- [ ] `[L]` Checkout flow (multi-step): 1) Shipping address form → 2) Payment method selection → 3) Order review → 4) Confirmation page
  - ✅ verify: browse → add to cart → checkout → order confirmation page shows order ID

### 2C: User Pages + Polish

- [ ] `[M]` User dashboard: order history list (order ID, date, status badge, total)
- [ ] `[M]` Order detail: items list, status timeline (pending → confirmed → shipped → delivered), tracking info
- [ ] `[S]` Loading skeletons cho mọi page (shimmer effect)
- [ ] `[S]` Empty states (no products found, cart empty, no orders)
- [ ] `[S]` Error states (API error, 404 page)
- [ ] `[M]` Responsive design: mobile (≤768px) + tablet (≤1024px) + desktop
- [ ] `[M]` Event tracking integration: mọi user action gửi event về backend (`POST /api/events`)
  - Track: page_view (route change), product_view (detail page), add_to_cart, remove_from_cart, checkout_start, search
  - ✅ verify: browse web → check `user_events` table → events recorded
- [ ] `[M]` Dockerfile + thêm frontend vào `web-app/docker-compose.yml`
  - ✅ verify: `docker compose up` → web chạy tại localhost:3002, gọi API tại localhost:8000

---

## Phase 3: AI Features

> Mục tiêu: 4 tính năng AI hoạt động, tạo thêm data cho pipeline.
> Prerequisite: Phase 2B xong.

### 3A: Infrastructure + Recommendations

- [ ] `[M]` Claude API client wrapper (`app/ai/client.py`): retry logic, error handling, timeout, usage tracking
  - ✅ verify: gọi Claude API thành công, response parsed đúng
- [ ] `[L]` Recommendations endpoint: `POST /api/ai/recommendations` — nhận user_id → query browsing/purchase history → prompt Claude → return product list
- [ ] `[M]` Frontend: "Gợi ý cho bạn" component trên homepage + "Sản phẩm liên quan" trên product detail
- [ ] `[S]` Logging: mọi recommendation + click event → `ai_recommendations` table
  - ✅ verify: visit homepage → recommendations hiển thị → click 1 product → record trong DB

### 3B: Chatbot

- [ ] `[L]` Chat endpoint: `POST /api/ai/chat` — conversation memory (last 20 messages), system prompt với product info + user's orders
- [ ] `[L]` Frontend: floating chat widget (mở/đóng, message list, input, typing indicator)
- [ ] `[S]` Chat features: user hỏi "đơn hàng của tôi" → chatbot tra cứu orders
- [ ] `[S]` Logging: mọi message → `ai_chat_messages` table
  - ✅ verify: mở chat → hỏi câu → nhận trả lời → check DB có records

### 3C: Fraud Detection + Smart Search

- [ ] `[M]` Fraud scoring (`app/ai/fraud.py`): rule-based scorer
  - Rules: amount > 5x user average (+30), account age < 1 day (+20), > 3 orders/hour (+25), shipping ≠ profile address (+15), first-time high amount (+10)
  - Integrate vào order creation flow: score > 70 → reject, 40-70 → flag, < 40 → pass
  - ✅ verify: tạo order amount rất cao từ account mới → order bị reject hoặc flagged
- [ ] `[M]` pgvector setup: enable extension, generate embeddings cho 100+ products
  - ✅ verify: `SELECT count(*) FROM products WHERE embedding IS NOT NULL` ≥ 100
- [ ] `[M]` Semantic search endpoint: `GET /api/products/search?q=...&type=semantic` → embedding query → cosine similarity → results
  - Fallback: < 3 results → PostgreSQL `ILIKE` search
- [ ] `[M]` Frontend: search bar gọi semantic search, show results
  - ✅ verify: search "áo mùa hè" → relevant products returned (không cần exact match)

---

## Phase 4: Data Simulator

> Mục tiêu: Locust scripts simulate nghìn users.
> Prerequisite: Phase 2B xong (web app functional).

- [ ] `[M]` Locust project setup + base HttpUser class (auto login, session management)
- [ ] `[M]` Scenarios (mỗi cái 1 file trong `scenarios/`):
  - `browser.py` — Browsing user: homepage → random category → view 3-5 products (weight: 40%)
  - `buyer.py` — Buying user: browse → add 1-3 items → checkout → payment (weight: 20%)
  - `abandoner.py` — Window shopper: browse → add to cart → leave without checkout (weight: 15%)
  - `returner.py` — Returning customer: login → view past orders → buy again (weight: 10%)
  - `searcher.py` — Searcher: search random terms → filter → maybe view detail (weight: 10%)
  - `reviewer.py` — Reviewer: view purchased products → submit review (weight: 5%)
- [ ] `[S]` Config: user distribution, ramp-up, target RPS
- [ ] `[M]` Chạy test: 500 concurrent users, 30 phút, verify data integrity
  - ✅ verify: `SELECT count(*) FROM user_events` > 10,000; `SELECT count(*) FROM orders` > 100
- [ ] `[S]` Script `scripts/generate-data.sh`: chạy Locust headless với preset config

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
| 0 | Foundation | 🔄 In Progress | 2026-07-26 | | |
| 1 | Backend | ⏳ Pending | | | |
| 2 | Frontend | ⏳ Pending | | | |
| 3 | AI Features | ⏳ Pending | | | |
| 4 | Simulator | ⏳ Pending | | | |
| 5 | Local Stack | ⏳ Pending | | | |
| 6 | AWS | ⏳ Pending | | | |
| 7 | GCP | ⏳ Pending | | | |
| 8 | Azure | ⏳ Pending | | | |
| 9 | Portfolio | ⏳ Pending | | | |
