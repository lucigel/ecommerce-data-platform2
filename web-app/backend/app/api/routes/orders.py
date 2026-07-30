import json
import uuid
from decimal import Decimal

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ai import fraud
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError
from app.events.emitter import event_emitter
from app.models.event import FraudAlert
from app.models.order import InventoryMovement, Order, OrderItem, Payment
from app.models.product import Product
from app.models.user import User
from app.schemas.order import (
    OrderCreate,
    OrderItemResponse,
    OrderListResponse,
    OrderResponse,
)

logger = structlog.get_logger()
router = APIRouter()


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    data: OrderCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create an order from the user's cart. Validates stock, deducts inventory."""
    # Get cart from Redis
    from app.api.routes.cart import _get_cart_data, _save_cart_data

    cart_data = await _get_cart_data(user.id)
    if not cart_data:
        raise HTTPException(status_code=422, detail="Cart is empty")

    # Load products and validate stock
    product_ids = [uuid.UUID(pid) for pid in cart_data.keys()]
    result = await db.execute(select(Product).where(Product.id.in_(product_ids)))
    products = {str(p.id): p for p in result.scalars().all()}

    order_items = []
    total_amount = Decimal("0")

    for pid, quantity in cart_data.items():
        product = products.get(pid)
        if product is None or not product.is_active:
            raise HTTPException(status_code=422, detail=f"Product {pid} is unavailable")
        if product.stock < quantity:
            raise HTTPException(
                status_code=422,
                detail=f"Insufficient stock for {product.name}: "
                f"requested {quantity}, available {product.stock}",
            )
        subtotal = product.price * quantity
        total_amount += subtotal
        order_items.append((product, quantity, subtotal))

    # Fraud scoring (before confirming the order).
    fraud_score, fraud_reasons = await fraud.score_order(
        db, user, total_amount, data.shipping_address
    )
    if fraud_score > fraud.BLOCK_THRESHOLD:
        event_emitter.emit(
            "fraud_alert",
            {
                "score": float(fraud_score),
                "reasons": fraud_reasons,
                "total_amount": float(total_amount),
                "blocked": True,
            },
            user_id=user.id,
        )
        logger.warning("order_blocked_fraud", user_id=str(user.id), score=float(fraud_score))
        raise HTTPException(
            status_code=422,
            detail="This order was flagged as high fraud risk and cannot be processed.",
        )

    # Create order
    order = Order(
        user_id=user.id,
        status="pending",
        total_amount=total_amount,
        shipping_address=data.shipping_address,
        payment_method=data.payment_method,
        fraud_score=fraud_score,
        notes=data.notes,
    )
    db.add(order)
    await db.flush()  # get order.id

    # Log fraud scoring for every processed order (pass or flagged).
    db.add(
        FraudAlert(
            order_id=order.id,
            score=fraud_score,
            reasons=fraud_reasons,
            status="reviewed" if fraud_score >= fraud.FLAG_THRESHOLD else "pending",
        )
    )
    if fraud_score >= fraud.FLAG_THRESHOLD:
        event_emitter.emit(
            "fraud_alert",
            {
                "order_id": str(order.id),
                "score": float(fraud_score),
                "reasons": fraud_reasons,
                "blocked": False,
            },
            user_id=user.id,
        )

    # Create order items + deduct stock
    for product, quantity, subtotal in order_items:
        item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=quantity,
            unit_price=product.price,
        )
        db.add(item)

        # Deduct stock
        product.stock -= quantity

        # Record inventory movement
        movement = InventoryMovement(
            product_id=product.id,
            quantity_change=-quantity,
            reason="sale",
            reference_id=order.id,
        )
        db.add(movement)

    # Create payment record
    payment = Payment(
        order_id=order.id,
        amount=total_amount,
        method=data.payment_method,
        status="completed",  # Mock: auto-complete payment
        provider_ref=f"MOCK-{uuid.uuid4().hex[:12].upper()}",
    )
    db.add(payment)

    # Update order status
    order.status = "confirmed"

    await db.flush()

    # Clear cart
    await _save_cart_data(user.id, {})

    logger.info(
        "order_created",
        order_id=str(order.id),
        user_id=str(user.id),
        total_amount=float(total_amount),
        item_count=len(order_items),
    )

    # Emit application events (Kafka / file fallback).
    event_emitter.emit(
        "order_created",
        {
            "order_id": str(order.id),
            "total_amount": float(total_amount),
            "item_count": len(order_items),
            "payment_method": data.payment_method,
            "fraud_score": float(order.fraud_score) if order.fraud_score is not None else None,
        },
        user_id=user.id,
    )
    event_emitter.emit(
        "payment_processed",
        {
            "order_id": str(order.id),
            "payment_id": str(payment.id),
            "amount": float(total_amount),
            "method": payment.method,
            "status": payment.status,
        },
        user_id=user.id,
    )

    # Reload with relationships
    result = await db.execute(
        select(Order)
        .where(Order.id == order.id)
        .options(selectinload(Order.items), selectinload(Order.payments))
    )
    return result.scalar_one()


@router.get("", response_model=OrderListResponse)
async def list_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List current user's orders with pagination."""
    base = select(Order).where(Order.user_id == user.id)

    # Count
    count_q = select(func.count()).select_from(base.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    # Fetch
    query = (
        base.order_by(Order.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .options(selectinload(Order.items), selectinload(Order.payments))
    )
    result = await db.execute(query)
    orders = result.scalars().all()

    return OrderListResponse(
        data=[OrderResponse.model_validate(o) for o in orders],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get order detail. Users can only view their own orders."""
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id, Order.user_id == user.id)
        .options(selectinload(Order.items), selectinload(Order.payments))
    )
    order = result.scalar_one_or_none()
    if order is None:
        raise NotFoundError("Order", str(order_id))
    return order
