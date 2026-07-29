"""Pytest fixtures for the backend test suite.

Strategy:
- A dedicated ``ecommerce_test`` database on the same Postgres instance
  (models use Postgres-specific types, so SQLite is not an option).
- The database is created once (sync psycopg2) at import time.
- Each test gets a fresh schema (drop_all + create_all) bound to the current
  event loop, so there are no "future attached to a different loop" issues.
- ``get_db`` is overridden to use the test session; the cart's Redis usage hits
  the real Redis service (each test uses a unique user, so cart keys never clash).
"""

import uuid
from decimal import Decimal

import pytest_asyncio
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.models  # noqa: F401 — register all ORM models on Base.metadata
from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app
from app.models.product import Category, Product

TEST_DB_NAME = "ecommerce_test"
TEST_DB_URL = f"{settings.database_url.rsplit('/', 1)[0]}/{TEST_DB_NAME}"
ADMIN_SYNC_URL = f"{settings.database_url_sync.rsplit('/', 1)[0]}/postgres"

ORDER_PAYLOAD = {
    "shipping_address": {
        "street": "1 Test St",
        "city": "Ho Chi Minh City",
        "state": "HCM",
        "zip": "70000",
        "country": "VN",
    },
    "payment_method": "credit_card",
}


def _ensure_test_db() -> None:
    """Create the test database if it doesn't exist (sync, at import time)."""
    engine = sa.create_engine(ADMIN_SYNC_URL, isolation_level="AUTOCOMMIT")
    try:
        with engine.connect() as conn:
            exists = conn.execute(
                sa.text("SELECT 1 FROM pg_database WHERE datname = :n"),
                {"n": TEST_DB_NAME},
            ).scalar()
            if not exists:
                conn.execute(sa.text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
    finally:
        engine.dispose()


_ensure_test_db()


@pytest_asyncio.fixture
async def db_engine():
    """Fresh schema per test, bound to the running test's event loop."""
    engine = create_async_engine(TEST_DB_URL, poolclass=sa.pool.NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine):
    factory = async_sessionmaker(db_engine, expire_on_commit=False)
    async with factory() as session:
        yield session


@pytest_asyncio.fixture
async def client(db_engine):
    factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def _override_get_db():
        async with factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def auth_client(client):
    """An AsyncClient authenticated as a fresh, unique user."""
    email = f"user_{uuid.uuid4().hex[:10]}@example.com"
    await client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123", "name": "Test User"},
    )
    resp = await client.post(
        "/api/auth/login",
        json={"email": email, "password": "password123"},
    )
    token = resp.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


@pytest_asyncio.fixture
async def sample_products(db_engine):
    """Insert one in-stock and one out-of-stock product. Returns plain data."""
    factory = async_sessionmaker(db_engine, expire_on_commit=False)
    async with factory() as s:
        category = Category(name="Electronics", slug="electronics")
        s.add(category)
        await s.flush()

        in_stock = Product(
            name="Test Phone", description="A phone", price=Decimal("999.00"),
            category_id=category.id, stock=10,
        )
        out_of_stock = Product(
            name="Test Laptop", description="A laptop", price=Decimal("1500.00"),
            category_id=category.id, stock=0,
        )
        s.add_all([in_stock, out_of_stock])
        await s.commit()

        return {
            "category_id": category.id,
            "in_stock": {"id": in_stock.id, "name": in_stock.name, "price": in_stock.price, "stock": 10},
            "out_of_stock": {"id": out_of_stock.id, "name": out_of_stock.name},
        }
