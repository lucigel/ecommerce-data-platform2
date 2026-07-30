"""Product recommendation service.

Uses Claude to pick relevant products from a candidate set built from the user's
browsing/purchase history. Falls back to a category/popularity heuristic when the
AI is unavailable, so the feature always returns useful results.

Every recommendation (Claude or heuristic) is logged to ai_recommendations for
later CTR analysis in the data pipeline.
"""

import json
import uuid

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ai.client import claude_client
from app.models.event import AIRecommendation, UserEvent
from app.models.order import Order, OrderItem
from app.models.product import Product

logger = structlog.get_logger()

MAX_RECOMMENDATIONS = 8
CANDIDATE_LIMIT = 40


async def _recent_viewed_product_ids(db: AsyncSession, user_id: uuid.UUID) -> list[uuid.UUID]:
    result = await db.execute(
        select(UserEvent.event_data)
        .where(UserEvent.user_id == user_id, UserEvent.event_type == "product_view")
        .order_by(UserEvent.created_at.desc())
        .limit(20)
    )
    ids: list[uuid.UUID] = []
    for (data,) in result.all():
        pid = (data or {}).get("product_id")
        if pid:
            try:
                ids.append(uuid.UUID(str(pid)))
            except ValueError:
                continue
    return ids


async def _purchased_product_ids(db: AsyncSession, user_id: uuid.UUID) -> list[uuid.UUID]:
    result = await db.execute(
        select(OrderItem.product_id)
        .join(Order, OrderItem.order_id == Order.id)
        .where(Order.user_id == user_id)
    )
    return [row[0] for row in result.all()]


async def _load_products(db: AsyncSession, ids: list[uuid.UUID]) -> dict[uuid.UUID, Product]:
    if not ids:
        return {}
    result = await db.execute(
        select(Product).where(Product.id.in_(ids)).options(selectinload(Product.category))
    )
    return {p.id: p for p in result.scalars().all()}


async def _candidate_products(
    db: AsyncSession,
    category_ids: set[uuid.UUID],
    exclude_ids: set[uuid.UUID],
) -> list[Product]:
    query = select(Product).where(
        Product.is_active.is_(True), Product.deleted_at.is_(None)
    )
    if category_ids:
        query = query.where(Product.category_id.in_(category_ids))
    if exclude_ids:
        query = query.where(Product.id.notin_(exclude_ids))
    query = query.order_by(Product.created_at.desc()).limit(CANDIDATE_LIMIT)
    query = query.options(selectinload(Product.category))
    result = await db.execute(query)
    products = list(result.scalars().all())

    # If history-scoped candidates are too few, top up with newest active products.
    if len(products) < MAX_RECOMMENDATIONS:
        topup = await db.execute(
            select(Product)
            .where(
                Product.is_active.is_(True),
                Product.deleted_at.is_(None),
                Product.id.notin_(exclude_ids | {p.id for p in products}),
            )
            .order_by(Product.created_at.desc())
            .limit(CANDIDATE_LIMIT)
            .options(selectinload(Product.category))
        )
        products.extend(topup.scalars().all())
    return products


async def _ask_claude(
    viewed: list[Product], purchased: list[Product], candidates: list[Product]
) -> tuple[list[uuid.UUID], str] | None:
    """Ask Claude to pick product IDs from candidates. Returns (ids, reasoning) or None."""
    candidate_lines = [
        {
            "id": str(p.id),
            "name": p.name,
            "category": p.category.name if p.category else None,
            "price": float(p.price),
        }
        for p in candidates
    ]
    system = (
        "You are a product recommendation engine for an e-commerce store. "
        "Given a shopper's recent activity and a candidate product list, choose the "
        f"{MAX_RECOMMENDATIONS} products they are most likely to buy next. "
        "Only choose from the candidate list. Respond with STRICT JSON and nothing else: "
        '{"product_ids": ["<id>", ...], "reasoning": "<one short sentence>"}'
    )
    user_payload = {
        "recently_viewed": [p.name for p in viewed[:10]],
        "previously_purchased": [p.name for p in purchased[:10]],
        "candidates": candidate_lines,
    }
    result = await claude_client.complete(
        system=system,
        messages=[{"role": "user", "content": json.dumps(user_payload)}],
        max_tokens=512,
    )
    if result is None:
        return None
    try:
        text = result.text.strip()
        # Be tolerant of markdown fences if the model adds them.
        if text.startswith("```"):
            text = text.split("```")[1].removeprefix("json").strip()
        parsed = json.loads(text)
        valid = {p.id for p in candidates}
        ids = []
        for pid in parsed.get("product_ids", []):
            try:
                u = uuid.UUID(str(pid))
            except ValueError:
                continue
            if u in valid:
                ids.append(u)
        reasoning = str(parsed.get("reasoning") or "Picked for you based on your activity.")
        return ids[:MAX_RECOMMENDATIONS], reasoning
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        logger.warning("recommendation_parse_failed", error=str(exc))
        return None


async def get_recommendations(
    db: AsyncSession, user_id: uuid.UUID
) -> tuple[uuid.UUID | None, list[Product], str, str, str]:
    """Return (recommendation_id, products, reasoning, model_version, source)."""
    viewed_ids = await _recent_viewed_product_ids(db, user_id)
    purchased_ids = await _purchased_product_ids(db, user_id)

    engaged = await _load_products(db, list({*viewed_ids, *purchased_ids}))
    viewed = [engaged[i] for i in viewed_ids if i in engaged]
    purchased = [engaged[i] for i in purchased_ids if i in engaged]
    category_ids = {p.category_id for p in engaged.values() if p.category_id}

    candidates = await _candidate_products(db, category_ids, set(purchased_ids))
    if not candidates:
        return None, [], "No products available yet.", "none", "heuristic"

    by_id = {p.id: p for p in candidates}

    source = "heuristic"
    model_version = "heuristic-v1"
    reasoning = (
        "Popular in categories you've browsed."
        if category_ids
        else "Fresh arrivals picked for you."
    )
    chosen_ids: list[uuid.UUID] = []

    ai = await _ask_claude(viewed, purchased, candidates)
    if ai and ai[0]:
        chosen_ids, reasoning = ai
        source = "claude"
        model_version = claude_client.model

    if not chosen_ids:
        chosen_ids = [p.id for p in candidates[:MAX_RECOMMENDATIONS]]

    products = [by_id[i] for i in chosen_ids if i in by_id][:MAX_RECOMMENDATIONS]

    # Log the recommendation for CTR analysis.
    rec = AIRecommendation(
        user_id=user_id,
        product_ids=[p.id for p in products],
        model_version=model_version,
        context={
            "viewed_count": len(viewed),
            "purchased_count": len(purchased),
            "source": source,
        },
    )
    db.add(rec)
    await db.flush()

    logger.info(
        "recommendations_generated",
        user_id=str(user_id),
        count=len(products),
        source=source,
    )
    return rec.id, products, reasoning, model_version, source


async def get_related_products(
    db: AsyncSession, product_id: uuid.UUID
) -> list[Product]:
    """Same-category products (excluding the product itself). Heuristic, no AI cost."""
    product = await db.get(Product, product_id)
    if product is None:
        return []
    query = select(Product).where(
        Product.is_active.is_(True),
        Product.deleted_at.is_(None),
        Product.id != product_id,
    )
    if product.category_id:
        query = query.where(Product.category_id == product.category_id)
    query = query.order_by(Product.created_at.desc()).limit(MAX_RECOMMENDATIONS)
    query = query.options(selectinload(Product.category))
    result = await db.execute(query)
    related = list(result.scalars().all())
    if len(related) < 4:  # top up cross-category if the category is sparse
        topup = await db.execute(
            select(Product)
            .where(
                Product.is_active.is_(True),
                Product.deleted_at.is_(None),
                Product.id.notin_({product_id, *[p.id for p in related]}),
            )
            .order_by(Product.created_at.desc())
            .limit(MAX_RECOMMENDATIONS)
            .options(selectinload(Product.category))
        )
        related.extend(topup.scalars().all())
    return related[:MAX_RECOMMENDATIONS]


async def record_click(
    db: AsyncSession, recommendation_id: uuid.UUID, product_id: uuid.UUID
) -> bool:
    rec = await db.get(AIRecommendation, recommendation_id)
    if rec is None:
        return False
    rec.was_clicked = True
    rec.clicked_product_id = product_id
    await db.flush()
    return True
