# E-Commerce Data Engineering Platform

Một hệ thống e-commerce end-to-end với data pipeline hoàn chỉnh — từ user tương tác trên web, sinh data thật, đến xử lý streaming/batch trên 4 nền tảng khác nhau.

## Kiến trúc tổng quan

```
┌──────────────────────────────────────────────────────────────┐
│                     WEB APP (dùng chung)                     │
│         Next.js  →  FastAPI  →  PostgreSQL + Redis           │
│         AI: Recommendations | Chatbot | Fraud | Search       │
└────────────────────┬─────────────────┬───────────────────────┘
                     │                 │
              Event Emitter      CDC (Debezium)
                     │                 │
                     └────────┬────────┘
                              ▼
                    ┌───── Kafka ──────┐
                    │                  │
              ┌─────┴─────┐    ┌──────┴──────┐
              │ Streaming │    │  Data Lake   │
              │  (Spark)  │    │  (Parquet)   │
              └─────┬─────┘    └──────┬───────┘
                    │                 │
                    │           Batch + dbt
                    │                 │
                    └────────┬────────┘
                             ▼
                      Data Warehouse
                             │
                       BI Dashboard
```

Project này xử lý **cùng một luồng data** trên **4 nền tảng**:

| Stack | Technologies | Mục đích |
|-------|-------------|----------|
| **Local** | Kafka, Spark, ClickHouse, Airflow, dbt, MinIO, Metabase | Open-source, Docker, $0 |
| **AWS** | Kinesis, Glue, Redshift, S3, Step Functions, QuickSight | Free tier |
| **GCP** | Pub/Sub, Dataflow, BigQuery, GCS, Composer, Looker Studio | $300 credit |
| **Azure** | Event Hub, Data Factory, Synapse, ADLS, Power BI | Free tier |

## AI Features

- **Product Recommendations** — Claude API gợi ý sản phẩm dựa trên behavior
- **Customer Support Chatbot** — Trả lời câu hỏi, tra cứu đơn hàng
- **Fraud Detection** — Scoring real-time cho mỗi transaction
- **Semantic Search** — pgvector embedding search sản phẩm

## Prerequisites

- **Docker Desktop** (với WSL2 backend trên Windows)
- **Python 3.12+**
- **Node.js 20+**
- **Git**

## Quick Start

```bash
# 1. Clone & setup env
git clone <repo-url>
cd ecommerce-data-platform
cp .env.example .env
# Edit .env — điền ANTHROPIC_API_KEY và đổi passwords

# 2. Start web app
cd web-app
docker compose up -d
# Backend:  http://localhost:8000 (API docs: /docs)
# Frontend: http://localhost:3002

# 3. Seed sample data
cd backend && python -m app.seed.seed_data

# 4. (Optional) Start local data platform
cd ../../data-platform/local
docker compose up -d
# Kafka UI:    http://localhost:9092
# Airflow:     http://localhost:8082
# Metabase:    http://localhost:3000
# ClickHouse:  http://localhost:8123
# MinIO:       http://localhost:9001
# Grafana:     http://localhost:3001
# Spark UI:    http://localhost:8080

# 5. (Optional) Generate load data
cd ../../data-simulator
locust --headless -u 500 -r 50 --run-time 30m
```

## Project Structure

```
ecommerce-data-platform/
├── web-app/                    # Shared web application
│   ├── backend/                # FastAPI + SQLAlchemy + AI
│   ├── frontend/               # Next.js + Tailwind + shadcn/ui
│   └── seed/                   # Sample data generation
├── data-platform/
│   ├── local/                  # Docker: Kafka, Spark, ClickHouse...
│   ├── aws/                    # Terraform + AWS services
│   ├── gcp/                    # Terraform + GCP services
│   └── azure/                  # Terraform + Azure services
├── data-simulator/             # Locust load testing
├── scripts/                    # Helper scripts
└── docs/                       # Architecture docs
```

## Tiến độ

Xem [CHECKLIST.md](CHECKLIST.md) để biết trạng thái từng phase.

## Tech Stack

**Web**: Next.js 14 · FastAPI · PostgreSQL 16 · Redis 7 · Claude API · pgvector

**Data (Local)**: Kafka (KRaft) · Debezium · Spark · ClickHouse · Airflow · dbt · MinIO · Metabase · Prometheus · Grafana

**Cloud**: Terraform · AWS (Kinesis, Glue, Redshift) · GCP (Pub/Sub, Dataflow, BigQuery) · Azure (Event Hub, Synapse, Data Factory)

## License

MIT
