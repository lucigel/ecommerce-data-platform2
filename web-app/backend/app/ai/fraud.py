"""Rule-based fraud scoring (Phase 1).

Scores an order 0-100 from a handful of heuristics. The order-creation flow uses
the thresholds: > 70 block, 40-70 flag for review, < 40 pass. Phase 2 can swap
the rule engine for a Claude-based scorer behind the same interface.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Order
from app.models.user import User

BLOCK_THRESHOLD = 70
FLAG_THRESHOLD = 40


async def score_order(
    db: AsyncSession,
    user: User,
    total_amount: Decimal,
    shipping_address: dict,
) -> tuple[Decimal, list[str]]:
    """Return (score 0-100, list of triggered reason codes)."""
    now = datetime.now(timezone.utc)
    score = 0
    reasons: list[str] = []

    result = await db.execute(select(Order).where(Order.user_id == user.id))
    past_orders = result.scalars().all()

    # New account (< 1 day old)
    if user.created_at and (now - user.created_at) < timedelta(days=1):
        score += 20
        reasons.append("new_account")

    total = float(total_amount)
    if past_orders:
        avg = sum(float(o.total_amount) for o in past_orders) / len(past_orders)
        if avg > 0 and total > 5 * avg:
            score += 30
            reasons.append("amount_5x_over_average")
    elif total > 1000:
        # First-ever order with a high amount
        score += 10
        reasons.append("first_time_high_amount")

    # Velocity: more than 3 orders in the last hour
    recent = [o for o in past_orders if o.created_at and (now - o.created_at) < timedelta(hours=1)]
    if len(recent) > 3:
        score += 25
        reasons.append("high_order_frequency")

    # Shipping address differs from the profile address
    profile = user.address or {}
    if profile and shipping_address:
        same = (
            profile.get("street") == shipping_address.get("street")
            and profile.get("city") == shipping_address.get("city")
        )
        if not same:
            score += 15
            reasons.append("shipping_address_mismatch")

    return Decimal(min(score, 100)), reasons
