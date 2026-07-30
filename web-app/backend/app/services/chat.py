"""Customer-support chatbot service.

Answers questions about products, the user's orders, and shipping/return policy.
Conversation memory is the last 20 messages of the session (from ai_chat_messages).
When the AI is unavailable it falls back to intent-based canned replies so the
widget still works without an API key.
"""

import uuid

import structlog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ai.client import claude_client
from app.models.event import AIChatMessage
from app.models.order import Order
from app.models.product import Category, Product
from app.models.user import User

logger = structlog.get_logger()

HISTORY_LIMIT = 20

POLICY_TEXT = (
    "Shipping is free on every order and typically arrives in 3-5 business days. "
    "Returns are accepted within 30 days of delivery."
)


async def _catalog_summary(db: AsyncSession) -> str:
    cats = (await db.execute(select(Category.name).order_by(Category.name))).scalars().all()
    count = (await db.execute(select(func.count(Product.id)))).scalar() or 0
    return f"The store has {count} products across categories: {', '.join(cats)}."


async def _user_orders_summary(db: AsyncSession, user_id: uuid.UUID) -> str:
    result = await db.execute(
        select(Order)
        .where(Order.user_id == user_id)
        .order_by(Order.created_at.desc())
        .limit(5)
        .options(selectinload(Order.items))
    )
    orders = result.scalars().all()
    if not orders:
        return "The customer has no orders yet."
    lines = [
        f"Order #{str(o.id)[:8]}: {o.status}, total ${float(o.total_amount):.2f}, "
        f"{len(o.items)} item(s), placed {o.created_at.date()}"
        for o in orders
    ]
    return "The customer's recent orders:\n" + "\n".join(lines)


async def _load_history(
    db: AsyncSession, session_id: uuid.UUID
) -> list[dict[str, str]]:
    result = await db.execute(
        select(AIChatMessage)
        .where(AIChatMessage.session_id == session_id)
        .order_by(AIChatMessage.created_at.desc())
        .limit(HISTORY_LIMIT)
    )
    rows = list(reversed(result.scalars().all()))
    return [{"role": m.role, "content": m.content} for m in rows]


async def _fallback_reply(db: AsyncSession, user: User | None, message: str) -> str:
    text = message.lower()
    if user and any(k in text for k in ("order", "đơn", "purchase", "mua")):
        summary = await _user_orders_summary(db, user.id)
        return (
            f"{summary}\n\n(Assistant is in demo mode — add an ANTHROPIC_API_KEY for "
            "full conversational answers.)"
        )
    if any(k in text for k in ("ship", "return", "giao", "trả", "policy", "delivery")):
        return POLICY_TEXT
    return (
        "Hi! I can help with products, your orders, and shipping/return policy. "
        "Ask me anything. (Assistant is in demo mode — add an ANTHROPIC_API_KEY for "
        "full AI answers.)"
    )


async def chat(
    db: AsyncSession,
    *,
    session_id: uuid.UUID,
    message: str,
    user: User | None,
) -> tuple[uuid.UUID, str, str]:
    """Process a chat turn. Returns (assistant_message_id, reply, source)."""
    # Persist the user's message.
    db.add(
        AIChatMessage(
            user_id=user.id if user else None,
            session_id=session_id,
            role="user",
            content=message,
        )
    )
    await db.flush()

    history = await _load_history(db, session_id)

    reply: str | None = None
    source = "fallback"
    metadata: dict = {}

    if claude_client.enabled:
        catalog = await _catalog_summary(db)
        orders_ctx = (
            await _user_orders_summary(db, user.id)
            if user
            else "The customer is not signed in, so order lookup is unavailable."
        )
        system = (
            "You are a friendly customer-support assistant for an online store. "
            "Answer concisely and only about this store. "
            f"{catalog}\n{orders_ctx}\nPolicy: {POLICY_TEXT}"
        )
        result = await claude_client.complete(
            system=system, messages=history, max_tokens=512
        )
        if result is not None and result.text.strip():
            reply = result.text.strip()
            source = "claude"
            metadata = {
                "input_tokens": result.input_tokens,
                "output_tokens": result.output_tokens,
                "latency_ms": result.latency_ms,
            }

    if reply is None:
        reply = await _fallback_reply(db, user, message)

    # Persist the assistant reply.
    assistant_msg = AIChatMessage(
        user_id=user.id if user else None,
        session_id=session_id,
        role="assistant",
        content=reply,
        metadata_={"source": source, **metadata},
    )
    db.add(assistant_msg)
    await db.flush()

    logger.info("chat_message", session_id=str(session_id), source=source)
    return assistant_msg.id, reply, source
