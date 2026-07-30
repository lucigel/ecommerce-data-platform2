"""Product search: semantic (pgvector) with a keyword (ILIKE) fallback.

- Embeddings are generated locally via fastembed and stored in products.embedding.
- Semantic search embeds the query and ranks by cosine distance.
- If embeddings are unavailable, or semantic returns < 3 hits, it falls back to
  a case-insensitive keyword match (per CLAUDE.md).
Every search is logged to search_logs.
"""

import uuid

import structlog
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ai.embeddings import get_embedder
from app.models.event import SearchLog
from app.models.product import Product

logger = structlog.get_logger()

MIN_SEMANTIC_RESULTS = 3


def _vector_literal(vec: list[float]) -> str:
    return "[" + ",".join(f"{x:.6f}" for x in vec) + "]"


async def _load_products_ordered(
    db: AsyncSession, ids: list[uuid.UUID]
) -> list[Product]:
    if not ids:
        return []
    result = await db.execute(
        select(Product).where(Product.id.in_(ids)).options(selectinload(Product.category))
    )
    by_id = {p.id: p for p in result.scalars().all()}
    return [by_id[i] for i in ids if i in by_id]


async def _semantic(db: AsyncSession, query: str, limit: int) -> list[Product]:
    embedder = get_embedder()
    vec = embedder.embed_one(query)
    if vec is None:
        return []
    rows = await db.execute(
        text(
            "SELECT id FROM products "
            "WHERE is_active = true AND deleted_at IS NULL AND embedding IS NOT NULL "
            "ORDER BY embedding <=> CAST(:q AS vector) LIMIT :k"
        ),
        {"q": _vector_literal(vec), "k": limit},
    )
    ids = [row[0] for row in rows.all()]
    return await _load_products_ordered(db, ids)


async def _keyword(db: AsyncSession, query: str, limit: int) -> list[Product]:
    result = await db.execute(
        select(Product)
        .where(
            Product.is_active.is_(True),
            Product.deleted_at.is_(None),
            Product.name.ilike(f"%{query}%"),
        )
        .order_by(Product.created_at.desc())
        .limit(limit)
        .options(selectinload(Product.category))
    )
    return list(result.scalars().all())


async def search_products(
    db: AsyncSession,
    query: str,
    *,
    user_id: uuid.UUID | None,
    limit: int = 24,
) -> tuple[list[Product], str]:
    """Return (products, search_type)."""
    products = await _semantic(db, query, limit)
    search_type = "semantic"

    if len(products) < MIN_SEMANTIC_RESULTS:
        keyword = await _keyword(db, query, limit)
        if len(keyword) > len(products):
            products, search_type = keyword, "keyword"

    db.add(
        SearchLog(
            user_id=user_id,
            query=query,
            results_count=len(products),
            search_type=search_type,
        )
    )
    await db.flush()
    logger.info("search", query=query, type=search_type, count=len(products))
    return products, search_type


async def backfill_embeddings(db: AsyncSession) -> int:
    """Generate embeddings for products that don't have one. Returns count updated."""
    embedder = get_embedder()
    result = await db.execute(
        text("SELECT id, name, coalesce(description, '') FROM products WHERE embedding IS NULL")
    )
    rows = result.all()
    if not rows:
        return 0

    texts = [f"{name}. {desc}" for (_id, name, desc) in rows]
    vectors = embedder.embed(texts)
    if vectors is None:
        logger.warning("backfill_embeddings_unavailable")
        return 0

    for (pid, _name, _desc), vec in zip(rows, vectors, strict=True):
        await db.execute(
            text("UPDATE products SET embedding = CAST(:v AS vector) WHERE id = :id"),
            {"v": _vector_literal(vec), "id": pid},
        )
    await db.flush()
    logger.info("backfill_embeddings", updated=len(rows))
    return len(rows)
