import json
import uuid
from decimal import Decimal

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.product import Product
from app.models.user import User
from app.schemas.order import CartItem, CartItemResponse, CartResponse

logger = structlog.get_logger()
router = APIRouter()


def _cart_key(user_id: uuid.UUID) -> str:
    return f"cart:{user_id}"


async def _get_redis():
    """Get Redis connection. Returns None if Redis unavailable."""
    try:
        import redis.asyncio as aioredis

        r = aioredis.from_url(settings.redis_url, decode_responses=True)
        await r.ping()
        return r
    except Exception:
        return None


async def _get_cart_data(user_id: uuid.UUID) -> dict[str, int]:
    """Get cart from Redis. Returns {product_id: quantity}."""
    r = await _get_redis()
    if r is None:
        return {}
    raw = await r.get(_cart_key(user_id))
    await r.aclose()
    if raw is None:
        return {}
    return json.loads(raw)


async def _save_cart_data(user_id: uuid.UUID, cart: dict[str, int]) -> None:
    """Save cart to Redis."""
    r = await _get_redis()
    if r is None:
        raise HTTPException(status_code=503, detail="Cart service unavailable")
    await r.set(_cart_key(user_id), json.dumps(cart), ex=86400 * 7)  # 7 days TTL
    await r.aclose()


@router.get("", response_model=CartResponse)
async def get_cart(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current user's cart contents."""
    cart_data = await _get_cart_data(user.id)

    if not cart_data:
        return CartResponse(items=[], total=Decimal("0"), item_count=0)

    product_ids = [uuid.UUID(pid) for pid in cart_data.keys()]
    result = await db.execute(select(Product).where(Product.id.in_(product_ids)))
    products = {str(p.id): p for p in result.scalars().all()}

    items = []
    total = Decimal("0")
    for pid, qty in cart_data.items():
        product = products.get(pid)
        if product is None or not product.is_active:
            continue
        subtotal = product.price * qty
        total += subtotal
        items.append(
            CartItemResponse(
                product_id=product.id,
                product_name=product.name,
                unit_price=product.price,
                quantity=qty,
                subtotal=subtotal,
            )
        )

    return CartResponse(items=items, total=total, item_count=len(items))


@router.post("/items", status_code=status.HTTP_201_CREATED)
async def add_to_cart(
    item: CartItem,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a product to cart or increase quantity."""
    # Validate product exists and has stock
    product = await db.get(Product, item.product_id)
    if product is None or not product.is_active:
        raise HTTPException(status_code=404, detail="Product not found")

    cart_data = await _get_cart_data(user.id)
    pid = str(item.product_id)
    current_qty = cart_data.get(pid, 0)
    new_qty = current_qty + item.quantity

    if new_qty > product.stock:
        raise HTTPException(status_code=422, detail=f"Only {product.stock} items in stock")

    cart_data[pid] = new_qty
    await _save_cart_data(user.id, cart_data)

    logger.info("cart_item_added", user_id=str(user.id), product_id=pid, quantity=item.quantity)
    return {"data": None, "message": "Item added to cart"}


@router.put("/items/{product_id}")
async def update_cart_item(
    product_id: uuid.UUID,
    item: CartItem,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update quantity of a cart item."""
    cart_data = await _get_cart_data(user.id)
    pid = str(product_id)

    if pid not in cart_data:
        raise HTTPException(status_code=404, detail="Item not in cart")

    product = await db.get(Product, product_id)
    if product and item.quantity > product.stock:
        raise HTTPException(status_code=422, detail=f"Only {product.stock} items in stock")

    cart_data[pid] = item.quantity
    await _save_cart_data(user.id, cart_data)

    return {"data": None, "message": "Cart updated"}


@router.delete("/items/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_from_cart(
    product_id: uuid.UUID,
    user: User = Depends(get_current_user),
):
    """Remove a product from cart."""
    cart_data = await _get_cart_data(user.id)
    pid = str(product_id)

    if pid not in cart_data:
        raise HTTPException(status_code=404, detail="Item not in cart")

    del cart_data[pid]
    await _save_cart_data(user.id, cart_data)

    logger.info("cart_item_removed", user_id=str(user.id), product_id=pid)
