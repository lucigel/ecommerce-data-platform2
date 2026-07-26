import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class CartItem(BaseModel):
    product_id: uuid.UUID
    quantity: int = Field(..., ge=1)


class CartItemResponse(BaseModel):
    product_id: uuid.UUID
    product_name: str
    unit_price: Decimal
    quantity: int
    subtotal: Decimal


class CartResponse(BaseModel):
    items: list[CartItemResponse]
    total: Decimal
    item_count: int


class OrderCreate(BaseModel):
    shipping_address: dict = Field(
        ...,
        description='{"street": "", "city": "", "state": "", "zip": "", "country": ""}',
    )
    payment_method: str = Field(..., pattern="^(credit_card|bank_transfer|cod)$")
    notes: str | None = None


class OrderItemResponse(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    product_name: str | None = None
    quantity: int
    unit_price: Decimal

    model_config = {"from_attributes": True}


class PaymentResponse(BaseModel):
    id: uuid.UUID
    amount: Decimal
    method: str
    status: str
    provider_ref: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class OrderResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    status: str
    total_amount: Decimal
    shipping_address: dict
    payment_method: str | None
    fraud_score: Decimal | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemResponse] = []
    payments: list[PaymentResponse] = []

    model_config = {"from_attributes": True}


class OrderListResponse(BaseModel):
    data: list[OrderResponse]
    total: int
    page: int
    page_size: int
