# RULES.md — Project Conventions & Rules

> Mọi AI assistant và developer PHẢI tuân thủ các quy tắc này.

---

## Ngôn ngữ

- **Code, comments, commit messages, branch names**: English
- **Documentation** (README, guides, CLAUDE.md, CHECKLIST.md): Tiếng Việt
- Variable/function names: English, descriptive, không viết tắt trừ conventions phổ biến (id, url, db, api, config)

---

## Git

### Branching

```
main              ← production-ready, chỉ merge từ develop qua PR
└── develop       ← integration branch
    ├── feature/* ← tính năng mới      (feature/add-cart-api)
    ├── fix/*     ← bug fix            (fix/payment-validation)
    ├── data/*    ← data pipeline      (data/kafka-debezium-setup)
    ├── infra/*   ← infrastructure     (infra/docker-compose-spark)
    └── docs/*    ← documentation only (docs/update-checklist)
```

### Commit Convention

```
<type>(<scope>): <mô tả ngắn bằng English>

Types:  feat | fix | data | infra | docs | test | refactor | perf | ci
Scopes: backend | frontend | local | aws | gcp | azure | docker | simulator
```

Ví dụ:
```
feat(backend): add order creation endpoint with event emission
fix(frontend): resolve cart quantity not updating on remove
data(local): configure debezium postgres connector for CDC
infra(docker): add clickhouse and metabase services
test(backend): add payment service unit tests
```

---

## Code Style

### Python (Backend + Data Jobs)

```python
# ĐÚNG — luôn có type hints, async cho I/O
async def create_order(
    order_data: OrderCreate,
    db: AsyncSession,
    event_emitter: EventEmitter,
) -> OrderResponse:
    """Create a new order and emit order_created event."""
    ...

# SAI — thiếu types, thiếu async, thiếu docstring
def create_order(data, db):
    ...
```

| Quy tắc | Chi tiết |
|---------|---------|
| Python version | 3.12+ |
| Formatter + Linter | **Ruff** (thay cả Black, isort, flake8) |
| Type hints | Bắt buộc cho mọi function signatures |
| Async | `async/await` cho tất cả I/O (database, HTTP, Redis, Kafka) |
| Config | **Pydantic Settings**, đọc từ env vars, KHÔNG hardcode |
| Tests | **pytest** + **pytest-asyncio**, fixtures cho db/client |
| Structure | Routes → Services → Models (tách rõ, service chứa business logic) |

### TypeScript (Frontend)

| Quy tắc | Chi tiết |
|---------|---------|
| Strict mode | `"strict": true` trong tsconfig |
| Formatter | **Prettier** + **ESLint** |
| Components | React Server Components mặc định, `"use client"` chỉ khi cần interactivity |
| State | **Zustand** (global), React hooks (local) |
| Data fetching | **TanStack Query** (React Query) |
| Forms | **React Hook Form** + **Zod** validation |
| Styling | Tailwind utility classes, KHÔNG viết custom CSS trừ khi bắt buộc |

### SQL

```sql
-- ĐÚNG
SELECT
    u.id,
    u.name,
    COUNT(o.id) AS order_count,
    SUM(o.total_amount) AS total_spent
FROM users u
LEFT JOIN orders o ON o.user_id = u.id
WHERE u.deleted_at IS NULL
GROUP BY u.id, u.name
ORDER BY total_spent DESC;

-- SAI: lowercase keywords, select *
-- select * from users u, orders o where u.id = o.user_id
```

| Quy tắc | Chi tiết |
|---------|---------|
| Keywords | UPPERCASE (`SELECT`, `FROM`, `WHERE`, `JOIN`) |
| Names | snake_case cho tables và columns |
| Timestamps | Luôn có `created_at TIMESTAMPTZ DEFAULT NOW()` |
| Soft delete | `deleted_at TIMESTAMPTZ` thay vì xóa thật |
| Index naming | `idx_{table}_{columns}` |
| UUID | `gen_random_uuid()` cho primary keys |

### Docker

| Quy tắc | Chi tiết |
|---------|---------|
| Dockerfile | Multi-stage build, `.dockerignore` cho mỗi service |
| Image tags | Pin exact version: `postgres:16`, KHÔNG dùng `latest` |
| Health checks | Bắt buộc cho mọi service |
| Volumes | Named volumes cho persistent data |
| Compose file | `docker-compose.yml` (không phải `.yaml`) |

### Terraform

| Quy tắc | Chi tiết |
|---------|---------|
| Structure | `main.tf`, `variables.tf`, `outputs.tf`, `providers.tf` per module |
| Naming | `{project}-{env}-{resource}` (vd: `deproject-dev-redshift`) |
| State | Remote backend (S3/GCS/Azure Blob) |
| Versions | Pin provider versions |

---

## API Response Format

Mọi API response PHẢI theo format thống nhất:

```json
// Thành công — single item
{
  "data": { "id": "uuid", "name": "Product A", ... },
  "message": null
}

// Thành công — list
{
  "data": [{ ... }, { ... }],
  "total": 142,
  "page": 1,
  "page_size": 20,
  "message": null
}

// Lỗi
{
  "data": null,
  "message": "Validation error: price must be positive",
  "errors": [
    { "field": "price", "message": "Must be greater than 0" }
  ]
}
```

### HTTP Status Codes

| Code | Khi nào dùng |
|------|-------------|
| 200 | GET/PUT/PATCH thành công |
| 201 | POST tạo resource thành công |
| 204 | DELETE thành công |
| 400 | Validation error (input không hợp lệ) |
| 401 | Chưa đăng nhập / token hết hạn |
| 403 | Không có quyền |
| 404 | Resource không tồn tại |
| 409 | Conflict (vd: email đã tồn tại) |
| 422 | Unprocessable entity (business logic error) |
| 500 | Server error (unexpected) |

---

## Error Handling

### Backend (Python)

```python
# Custom exception hierarchy
class AppError(Exception):
    """Base error cho tất cả business errors."""
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code

class NotFoundError(AppError):
    def __init__(self, resource: str, id: str):
        super().__init__(f"{resource} with id {id} not found", 404)

class InsufficientStockError(AppError):
    def __init__(self, product_id: str, requested: int, available: int):
        super().__init__(
            f"Insufficient stock for product {product_id}: requested {requested}, available {available}",
            422
        )

# Global exception handler trong FastAPI
@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"data": None, "message": exc.message}
    )
```

### Frontend (TypeScript)

```typescript
// API client với error handling nhất quán
try {
  const response = await api.post('/orders', orderData);
  return response.data;
} catch (error) {
  if (error instanceof ApiError) {
    toast.error(error.message);  // hiển thị cho user
  }
  throw error;  // re-throw cho React Query error boundary
}
```

---

## Logging

### Backend — Structured JSON

```python
import structlog

logger = structlog.get_logger()

# ĐÚNG — structured, có context
logger.info(
    "order_created",
    order_id=str(order.id),
    user_id=str(order.user_id),
    total_amount=float(order.total_amount),
    item_count=len(order.items),
    fraud_score=float(order.fraud_score),
)
# Output: {"event": "order_created", "order_id": "uuid", "user_id": "uuid", "total_amount": 129.99, ...}

# SAI — unstructured string
logger.info(f"Order {order.id} created by user {user.id} for ${total}")
```

### Request ID Tracing

Mọi request phải có `X-Request-ID` header, propagated qua:
```
Frontend (generate UUID) → Backend (middleware log) → Kafka (event header) → Spark (job log)
```

---

## Architecture Rules

### Event-Driven

- Mọi user action PHẢI emit event (xem CLAUDE.md → Event System)
- Events: **immutable**, **append-only**
- Schema evolution: thêm field OK, xóa/rename field KHÔNG OK (backward-compatible)
- Dùng Schema Registry cho Avro/JSON Schema

### Data Pipeline

- **Idempotent**: chạy lại phải cho kết quả giống nhau (dùng upsert, dedup key)
- **Exactly-once semantics**: Kafka consumer dùng `enable.auto.commit=false` + manual commit
- **Partitioned**: data lake partition by `year/month/day/hour`
- **Documented**: mọi DAG/Spark job có docstring giải thích business logic

### dbt Conventions

```
models/
├── staging/              # 1-1 mapping với source, chỉ rename + cast
│   ├── stg_postgres__orders.sql
│   └── stg_postgres__users.sql
├── intermediate/         # Business logic, joins
│   └── int_orders__enriched.sql
└── marts/                # Final tables cho BI
    ├── fct_daily_revenue.sql      # Fact tables: metrics, events
    └── dim_users.sql              # Dimension tables: entities
```

Tests bắt buộc cho mọi model: `not_null`, `unique`, `relationships`, `accepted_values` (cho status/enum columns).

### Security

| Quy tắc | Chi tiết |
|---------|---------|
| Secrets | KHÔNG BAO GIỜ commit. Dùng `.env` (gitignored) + `.env.example` (committed) |
| Cloud creds | IAM roles / service accounts, KHÔNG hardcode access keys |
| DB users | Tạo riêng cho app, CDC, analytics — mỗi user chỉ có quyền cần thiết |
| API | Rate limiting, input validation (Pydantic), CORS whitelist |
| Passwords | Hash bằng `bcrypt` (passlib), KHÔNG store plaintext |

---

## Dependency Management

| Ecosystem | Tool | Lock file | Versioning |
|-----------|------|-----------|-----------|
| Python | `pyproject.toml` (uv hoặc pip) | `uv.lock` / `requirements.txt` | Pin major: `fastapi>=0.115,<1.0` |
| Node | `package.json` | `package-lock.json` | Pin exact trong lockfile |
| Docker | Image tags | — | Pin exact: `postgres:16`, `redis:7` |
| Terraform | Provider versions | `.terraform.lock.hcl` | Pin exact |

---

## Testing

| Layer | Tool | Target |
|-------|------|--------|
| Backend unit | pytest + pytest-asyncio | Services logic, ≥70% coverage |
| Backend integration | pytest + httpx (AsyncClient) | API endpoints |
| Frontend component | Vitest + Testing Library | UI components |
| E2E | Playwright | Critical flows (Phase 2+, optional) |
| Data quality | Great Expectations + dbt tests | Pipeline output validation |

---

## Phân quyền AI Assistant

### KHÔNG cần hỏi owner

- Tạo file/folder theo structure trong CLAUDE.md
- Tạo Alembic migrations theo schema trong CLAUDE.md
- Cài dependencies trong tech stack đã định
- Viết/sửa tests
- Fix lint/format errors
- Cập nhật CHECKLIST.md sau khi xong task
- Refactor code không thay đổi behavior

### PHẢI hỏi owner

- Thêm dependency **ngoài** tech stack đã định nghĩa
- **Thay đổi** database schema so với spec trong CLAUDE.md
- Thay đổi kiến trúc tổng quan
- Tạo tài khoản cloud / chi tiền (dù $0.01)
- Push code lên remote repository
- Tạo/xóa cloud resources
- Thay đổi port mapping
