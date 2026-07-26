# CLAUDE.md — AI Assistant Instructions

> Nguồn sự thật duy nhất cho bất kỳ AI assistant nào làm việc trên project này.

## Bắt đầu session mới — ĐỌC TRƯỚC

1. Đọc file này (`CLAUDE.md`) → hiểu project là gì, kiến trúc, tech stack
2. Đọc `CHECKLIST.md` → biết đang ở phase nào, task nào tiếp theo
3. Đọc `RULES.md` → biết coding conventions
4. Làm task tiếp theo chưa hoàn thành trong CHECKLIST
5. **SAU MỖI TASK**: cập nhật CHECKLIST.md (đánh dấu `[x]` + ngày)

**KHÔNG** đọc lại các file này nếu đã đọc trong session hiện tại. Không hỏi lại context đã có.

---

## Project tổng quan

**E-Commerce Data Engineering Platform** — một web app bán hàng thật, nơi user tương tác tạo ra data thật, rồi data đó được xử lý qua 4 data pipeline stacks khác nhau.

| Thành phần | Mô tả |
|-----------|-------|
| **Web App** | E-commerce (Next.js + FastAPI + PostgreSQL). User browse, mua hàng, chat AI → sinh data thật |
| **Data Platform — Local** | 100% open-source, Docker Compose. Kafka, Debezium, Spark, ClickHouse, Airflow, dbt, MinIO, Metabase |
| **Data Platform — AWS** | Kinesis, Glue, S3, Redshift, QuickSight. Free tier only |
| **Data Platform — GCP** | Pub/Sub, Dataflow, GCS, BigQuery, Looker Studio. $300 credit |
| **Data Platform — Azure** | Event Hub, Data Factory, ADLS, Synapse, Power BI. Free tier only |
| **Data Simulator** | Locust — simulate nghìn users tạo data lớn |

### Mục đích

- Owner: **junior Data Engineer**, đang xây portfolio để phỏng vấn
- Yêu cầu: **sát production** — không phải tutorial toy project
- Budget: **$0** — free tier + trial credits only
- Môi trường phát triển: **Windows 11**, Docker Desktop, Git Bash
- Mọi thứ phải demo được: web chạy thật, pipeline chạy thật, dashboard hiển thị thật

---

## Kiến trúc

### Luồng data tổng quan

```
                         ┌─────────────────────────────┐
                         │         WEB APP              │
                         │  Next.js → FastAPI → Postgres│
                         └──────┬──────────┬────────────┘
                                │          │
                    ┌───────────┘          └───────────┐
                    ▼                                  ▼
           Event Emitter                        CDC (Debezium)
        (application events)              (database change capture)
            page_view                        INSERT/UPDATE/DELETE
            add_to_cart                      trên orders, users...
            search, chat...
                    │                                  │
                    └───────────┬───────────────────────┘
                                ▼
                    Message Queue (Kafka / Kinesis / Pub-Sub / Event Hub)
                                │
                    ┌───────────┴───────────┐
                    ▼                       ▼
            Stream Processing         Sink to Data Lake
          (real-time aggregation)     (MinIO / S3 / GCS / ADLS)
            orders/min, fraud              Parquet files
                    │                       │
                    ▼                       ▼
              ClickHouse /            Batch Processing
              Warehouse              (Spark / Glue / Dataflow)
            (real-time tables)              │
                                            ▼
                                      dbt Transform
                                    (staging → marts)
                                            │
                                            ▼
                                      Data Warehouse
                                 (ClickHouse / Redshift /
                                  BigQuery / Synapse)
                                            │
                                            ▼
                                      BI Dashboard
                                  (Metabase / QuickSight /
                                   Looker / Power BI)
```

**Hai luồng song song**, KHÔNG phải tuần tự:
- **Streaming path**: Event/CDC → Kafka → Spark Streaming → Warehouse (real-time, seconds)
- **Batch path**: Event/CDC → Kafka → Data Lake → Spark Batch → dbt → Warehouse (scheduled, hours)

### Folder Structure

```
ecommerce-data-platform/
├── CLAUDE.md                           # File này
├── RULES.md                            # Coding conventions
├── CHECKLIST.md                        # Tiến độ theo phase
├── README.md                           # GitHub README
├── .gitignore
├── .env.example                        # Template env vars cho tất cả services
│
├── web-app/
│   ├── docker-compose.yml              # Backend + Postgres + Redis
│   ├── backend/
│   │   ├── pyproject.toml
│   │   ├── Dockerfile
│   │   ├── alembic.ini
│   │   ├── alembic/
│   │   │   └── versions/
│   │   └── app/
│   │       ├── main.py                 # FastAPI app entry
│   │       ├── core/
│   │       │   ├── config.py           # Pydantic Settings
│   │       │   ├── database.py         # SQLAlchemy async engine
│   │       │   ├── security.py         # JWT, hashing
│   │       │   └── dependencies.py     # FastAPI dependencies
│   │       ├── models/                 # SQLAlchemy ORM models
│   │       ├── schemas/                # Pydantic request/response schemas
│   │       ├── api/
│   │       │   └── routes/             # Route handlers, grouped by domain
│   │       ├── services/               # Business logic layer
│   │       ├── events/                 # Event emitter (Kafka producer)
│   │       └── ai/                     # AI features (Claude, pgvector)
│   │
│   ├── frontend/
│   │   ├── package.json
│   │   ├── Dockerfile
│   │   ├── next.config.ts
│   │   ├── tailwind.config.ts
│   │   └── src/
│   │       ├── app/                    # Next.js App Router pages
│   │       ├── components/             # React components
│   │       ├── lib/                    # API client, utilities
│   │       ├── hooks/                  # Custom React hooks
│   │       └── types/                  # TypeScript type definitions
│   │
│   └── seed/
│       └── seed_data.py                # Script tạo sample data (100+ products)
│
├── data-simulator/
│   ├── pyproject.toml
│   ├── locustfile.py                   # Entry point
│   └── scenarios/                      # Behavior scenarios
│
├── data-platform/
│   ├── local/
│   │   ├── docker-compose.yml          # Tất cả open-source services
│   │   ├── debezium/
│   │   │   └── postgres-connector.json # Connector config
│   │   ├── kafka/
│   │   │   └── topics.sh               # Topic creation script
│   │   ├── spark/
│   │   │   └── jobs/                   # PySpark jobs
│   │   ├── clickhouse/
│   │   │   └── init/                   # DDL scripts
│   │   ├── airflow/
│   │   │   ├── dags/                   # Airflow DAGs
│   │   │   └── plugins/
│   │   ├── dbt/
│   │   │   ├── dbt_project.yml
│   │   │   ├── models/
│   │   │   │   ├── staging/
│   │   │   │   ├── intermediate/
│   │   │   │   └── marts/
│   │   │   └── tests/
│   │   ├── minio/
│   │   ├── metabase/
│   │   ├── prometheus/
│   │   │   └── prometheus.yml
│   │   └── grafana/
│   │       └── dashboards/
│   │
│   ├── aws/
│   │   ├── terraform/                  # IaC
│   │   ├── glue/jobs/                  # Glue ETL scripts
│   │   ├── lambda/                     # Lambda functions
│   │   └── dbt/                        # dbt models cho Redshift
│   │
│   ├── gcp/
│   │   ├── terraform/
│   │   ├── dataflow/jobs/              # Apache Beam pipelines
│   │   ├── cloud-functions/
│   │   └── dbt/                        # dbt models cho BigQuery
│   │
│   └── azure/
│       ├── terraform/
│       ├── functions/                  # Azure Functions
│       ├── data-factory/pipelines/
│       └── dbt/                        # dbt models cho Synapse
│
├── scripts/
│   ├── start-web.sh                    # Start web app (backend + frontend + deps)
│   ├── start-local-platform.sh         # Start local data platform
│   ├── generate-data.sh                # Run Locust simulator
│   └── cleanup-cloud.sh               # Destroy cloud resources
│
└── docs/
    └── architecture.md                 # Detailed architecture (diagrams, ADRs)
```

---

## Tech Stack

### Web App

| Layer | Technology | Version | Lý do |
|-------|-----------|---------|-------|
| Frontend | Next.js (App Router, TypeScript) | 14.x | SSR, React ecosystem |
| UI | Tailwind CSS + shadcn/ui | 3.x | Production-grade, nhanh |
| Backend | FastAPI | 0.115+ | Async, type-safe, Python ecosystem cho DE |
| ORM | SQLAlchemy (async) + Alembic | 2.0 | Industry standard |
| Database | PostgreSQL | 16 | OLTP, logical replication cho CDC |
| Cache | Redis | 7 | Session, cart, rate limiting |
| Auth | JWT (python-jose) | — | Stateless auth |
| AI | Claude API (anthropic SDK) | latest | Recommendations, chatbot, fraud |
| Search | pgvector | 0.7+ | Semantic/vector search |
| Events | confluent-kafka (Python) | latest | Event emission → Kafka |
| Simulator | Locust | latest | Load testing |

### Local Data Platform (Docker services)

| Service | Image | Port | Health Check URL |
|---------|-------|------|-----------------|
| PostgreSQL | postgres:16 | 5432 | `pg_isready` |
| Redis | redis:7 | 6379 | `redis-cli ping` |
| Kafka (KRaft) | confluentinc/cp-kafka:7.7.x | 9092 | `kafka-broker-api-versions --bootstrap-server localhost:9092` |
| Schema Registry | confluentinc/cp-schema-registry:7.7.x | 8081 | `GET http://localhost:8081/subjects` |
| Kafka Connect + Debezium | debezium/connect:2.x | 8083 | `GET http://localhost:8083/connectors` |
| MinIO | minio/minio:latest | 9000 (API), 9001 (Console) | `GET http://localhost:9000/minio/health/live` |
| Spark Master | bitnami/spark:3.5 | 8080 (UI), 7077 (master) | `GET http://localhost:8080` |
| Spark Worker | bitnami/spark:3.5 | 8081→18081 | — |
| ClickHouse | clickhouse/clickhouse-server:24.x | 8123 (HTTP), 9000→19000 (native) | `GET http://localhost:8123/ping` |
| Airflow Webserver | apache/airflow:2.10.x | 8082 | `GET http://localhost:8082/health` |
| Metabase | metabase/metabase:latest | 3000 | `GET http://localhost:3000/api/health` |
| Prometheus | prom/prometheus:latest | 9090 | `GET http://localhost:9090/-/healthy` |
| Grafana | grafana/grafana:latest | 3001 | `GET http://localhost:3001/api/health` |
| **Web — Backend** | (custom build) | 8000 | `GET http://localhost:8000/health` |
| **Web — Frontend** | (custom build) | 3002 | `GET http://localhost:3002` |

> **Port conflict note**: ClickHouse native port (9000) xung đột với MinIO API (9000). Map ClickHouse native → 19000. Spark Worker UI (8081) xung đột với Schema Registry (8081). Map Worker → 18081.

### Cloud Stacks — Service Mapping

| Chức năng | Local | AWS | GCP | Azure |
|-----------|-------|-----|-----|-------|
| CDC | Debezium | DMS | Datastream | Data Factory CDC |
| Message Queue | Kafka | Kinesis | Pub/Sub | Event Hub |
| Stream Processing | Spark Streaming | Lambda + KDA | Dataflow | Stream Analytics |
| Batch Processing | Spark | Glue (Spark) | Dataflow (Beam) | Databricks |
| Data Lake | MinIO | S3 + Lake Formation | GCS | ADLS Gen2 |
| Table Format | Iceberg + Parquet | Iceberg | BigLake | Delta Lake |
| Transform | dbt-clickhouse | dbt-redshift | dbt-bigquery | dbt-synapse |
| Warehouse | ClickHouse | Redshift Serverless | BigQuery | Synapse |
| Orchestration | Airflow | Step Functions | Composer | Data Factory |
| BI | Metabase | QuickSight | Looker Studio | Power BI Desktop |
| Monitoring | Prometheus + Grafana | CloudWatch | Cloud Monitoring | Azure Monitor |
| IaC | Docker Compose | Terraform | Terraform | Terraform |

---

## Database Schema (PostgreSQL)

> AI assistant: khi tạo Alembic migration, dùng schema bên dưới CHÍNH XÁC. Chỉ hỏi owner nếu muốn THAY ĐỔI so với spec này.

### Core Tables

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    address JSONB,                    -- {"street": "", "city": "", "state": "", "zip": "", "country": ""}
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    deleted_at TIMESTAMPTZ            -- soft delete
);
CREATE INDEX idx_users_email ON users(email);

CREATE TABLE categories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    parent_id UUID REFERENCES categories(id),
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_categories_slug ON categories(slug);
CREATE INDEX idx_categories_parent ON categories(parent_id);

CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    price DECIMAL(12,2) NOT NULL CHECK (price >= 0),
    category_id UUID REFERENCES categories(id),
    stock INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),
    image_url VARCHAR(500),
    embedding VECTOR(1536),           -- pgvector, cho AI semantic search
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);
CREATE INDEX idx_products_category ON products(category_id);
CREATE INDEX idx_products_price ON products(price);
CREATE INDEX idx_products_embedding ON products USING ivfflat (embedding vector_cosine_ops);

CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    status VARCHAR(20) NOT NULL DEFAULT 'pending',  -- pending, confirmed, processing, shipped, delivered, cancelled, refunded
    total_amount DECIMAL(12,2) NOT NULL,
    shipping_address JSONB NOT NULL,
    payment_method VARCHAR(50),        -- credit_card, bank_transfer, cod
    fraud_score DECIMAL(5,2),          -- 0.00 - 100.00, do AI tính
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_orders_user ON orders(user_id);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_created ON orders(created_at);

CREATE TABLE order_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id UUID NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price DECIMAL(12,2) NOT NULL  -- giá tại thời điểm mua, không dùng giá hiện tại
);
CREATE INDEX idx_order_items_order ON order_items(order_id);

CREATE TABLE payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID NOT NULL REFERENCES orders(id),
    amount DECIMAL(12,2) NOT NULL,
    method VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',  -- pending, completed, failed, refunded
    provider_ref VARCHAR(255),          -- ref từ payment provider (mock)
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_payments_order ON payments(order_id);

CREATE TABLE reviews (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    product_id UUID NOT NULL REFERENCES products(id),
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment TEXT,
    sentiment_score DECIMAL(3,2),       -- -1.00 to 1.00, do AI phân tích
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id, product_id)         -- 1 user chỉ review 1 lần per product
);
CREATE INDEX idx_reviews_product ON reviews(product_id);
```

### Event & Analytics Tables

```sql
CREATE TABLE user_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id), -- NULL cho anonymous users
    session_id UUID NOT NULL,
    event_type VARCHAR(50) NOT NULL,    -- page_view, product_view, add_to_cart, checkout_start, search, ...
    event_data JSONB,                   -- payload tùy event type (xem Event Payload Examples bên dưới)
    page_url VARCHAR(500),
    device_type VARCHAR(20),            -- mobile, desktop, tablet
    user_agent TEXT,
    ip_address INET,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_events_user ON user_events(user_id);
CREATE INDEX idx_events_session ON user_events(session_id);
CREATE INDEX idx_events_type ON user_events(event_type);
CREATE INDEX idx_events_created ON user_events(created_at);
-- Partition by month cho performance khi data lớn
-- ALTER TABLE user_events PARTITION BY RANGE (created_at);

CREATE TABLE ai_recommendations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    product_ids UUID[] NOT NULL,        -- danh sách products được recommend
    model_version VARCHAR(50),          -- "claude-v1", "collaborative-filtering-v2"
    context JSONB,                      -- input context: browsing history, cart state
    was_clicked BOOLEAN DEFAULT FALSE,  -- user có click recommendation không
    clicked_product_id UUID,            -- product nào được click
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE ai_chat_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    session_id UUID NOT NULL,
    role VARCHAR(20) NOT NULL,          -- user, assistant
    content TEXT NOT NULL,
    metadata JSONB,                     -- tokens used, latency, referenced orders
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_chat_session ON ai_chat_messages(session_id);

CREATE TABLE fraud_alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID NOT NULL REFERENCES orders(id),
    score DECIMAL(5,2) NOT NULL,        -- 0-100
    reasons JSONB NOT NULL,             -- ["high_amount", "new_account", "unusual_time"]
    status VARCHAR(20) DEFAULT 'pending', -- pending, reviewed, confirmed_fraud, false_positive
    reviewed_by VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE search_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    query TEXT NOT NULL,
    results_count INTEGER,
    clicked_product_id UUID,
    search_type VARCHAR(20),            -- keyword, semantic
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

### Inventory & Shipping Tables

```sql
CREATE TABLE inventory_movements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID NOT NULL REFERENCES products(id),
    quantity_change INTEGER NOT NULL,    -- +10 (restock), -1 (sold)
    reason VARCHAR(50) NOT NULL,        -- sale, restock, adjustment, return
    reference_id UUID,                  -- order_id hoặc adjustment_id
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_inventory_product ON inventory_movements(product_id);

CREATE TABLE shipping (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID NOT NULL REFERENCES orders(id),
    carrier VARCHAR(50),
    tracking_number VARCHAR(100),
    status VARCHAR(30) DEFAULT 'preparing', -- preparing, shipped, in_transit, delivered, returned
    estimated_delivery DATE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

---

## Event System

### Event Envelope Format

Mọi event emit từ backend PHẢI theo format này:

```json
{
  "event_id": "550e8400-e29b-41d4-a716-446655440000",
  "event_type": "order_created",
  "timestamp": "2026-07-26T14:30:00Z",
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "session_id": "789e0123-e45b-67d8-a901-234567890abc",
  "data": { },
  "metadata": {
    "device": "desktop",
    "ip": "192.168.1.1",
    "user_agent": "Mozilla/5.0...",
    "page_url": "/checkout"
  }
}
```

### Event Payload Examples (field `data`)

```json
// event_type: "page_view"
{ "page": "/products/electronics", "referrer": "/", "duration_ms": null }

// event_type: "product_view"
{ "product_id": "uuid", "product_name": "iPhone 15", "category": "electronics", "price": 999.00 }

// event_type: "add_to_cart"
{ "product_id": "uuid", "quantity": 1, "cart_total": 1299.00, "cart_item_count": 3 }

// event_type: "remove_from_cart"
{ "product_id": "uuid", "quantity": 1, "cart_total": 300.00, "cart_item_count": 1 }

// event_type: "checkout_start"
{ "cart_total": 1299.00, "item_count": 3, "payment_method": "credit_card" }

// event_type: "order_created"
{ "order_id": "uuid", "total_amount": 1299.00, "item_count": 3, "payment_method": "credit_card", "fraud_score": 12.5 }

// event_type: "payment_processed"
{ "order_id": "uuid", "payment_id": "uuid", "amount": 1299.00, "method": "credit_card", "status": "completed" }

// event_type: "payment_failed"
{ "order_id": "uuid", "amount": 1299.00, "method": "credit_card", "error": "insufficient_funds" }

// event_type: "search"
{ "query": "áo thun nam", "results_count": 42, "search_type": "semantic", "filters": {"category": "clothing", "price_max": 500} }

// event_type: "review_submitted"
{ "product_id": "uuid", "rating": 4, "has_comment": true, "sentiment_score": 0.72 }

// event_type: "recommendation_click"
{ "recommendation_id": "uuid", "product_id": "uuid", "position": 2, "model_version": "claude-v1" }

// event_type: "chat_message"
{ "session_id": "uuid", "role": "user", "message_length": 45, "intent": "order_status" }
```

### Kafka Topic Naming

```
# CDC topics (tạo bởi Debezium, KHÔNG tạo thủ công)
cdc.ecommerce.public.orders
cdc.ecommerce.public.users
cdc.ecommerce.public.payments
cdc.ecommerce.public.products
cdc.ecommerce.public.reviews

# Application event topics (tạo bởi backend)
events.clickstream          # page_view, product_view
events.cart                 # add_to_cart, remove_from_cart, checkout_start
events.orders               # order_created, payment_processed, payment_failed
events.search               # search queries
events.ai                   # recommendation_click, chat_message, fraud_alert
```

---

## AI Features

Web app có 4 tính năng AI, tất cả dùng **Claude API** (`anthropic` Python SDK):

### 1. Product Recommendations
- **Input**: user browsing history (last 20 product_views) + purchase history + current cart
- **Output**: danh sách 5-10 product IDs + reasoning
- **Hiển thị**: homepage ("Gợi ý cho bạn"), product detail ("Sản phẩm liên quan")
- **Logging**: mọi recommendation + click/no-click → bảng `ai_recommendations`

### 2. Customer Support Chatbot
- **Khả năng**: trả lời về sản phẩm, tra cứu đơn hàng (cần user_id), chính sách shipping/return
- **Context**: system prompt có product catalog summary + user's recent orders
- **Hiển thị**: floating widget góc phải dưới
- **Logging**: mọi message → bảng `ai_chat_messages`

### 3. Fraud Detection
- **Trigger**: gọi TRƯỚC khi confirm order, sau khi user submit checkout
- **Scoring factors**: order amount vs user average, account age, frequency (orders/hour), device fingerprint, shipping address mismatch
- **Logic**: Phase 1 dùng rule-based (Python), Phase 2 nâng lên Claude scoring
- **Threshold**: score > 70 → block + alert, 40-70 → flag for review, < 40 → pass
- **Logging**: mọi scoring → bảng `fraud_alerts` (kể cả pass)

### 4. Smart Search (Semantic)
- **Khi nào**: user search trên web, query gửi về backend
- **Flow**: query → generate embedding (Claude/OpenAI) → pgvector cosine similarity → return top results
- **Fallback**: nếu semantic search < 3 results, fallback sang PostgreSQL full-text search
- **Logging**: mọi search → bảng `search_logs`

---

## Lưu ý cho AI assistant

### Windows Development
- Scripts dùng `.sh` nhưng chạy qua Git Bash (đã cài trên máy owner)
- Docker paths: dùng forward slash `/` trong Dockerfile và docker-compose, KHÔNG dùng `\`
- Line endings: config `.gitattributes` để auto-convert (`* text=auto`)
- Python venv: dùng `python -m venv .venv` rồi `.venv\Scripts\activate` (Windows) hoặc `source .venv/Scripts/activate` (Git Bash)

### Token Efficiency
- Không đọc lại file đã đọc trong cùng session
- Không giải thích lại architecture nếu đã hiểu
- Mỗi session tập trung vào 1 phase hoặc sub-phase, không nhảy giữa các phases
- Khi implement, viết code trực tiếp — không cần giải thích từng bước trừ khi owner hỏi
