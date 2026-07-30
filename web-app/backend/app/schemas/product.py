import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class CategoryResponse(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    parent_id: uuid.UUID | None

    model_config = {"from_attributes": True}


class ProductResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    price: Decimal
    category_id: uuid.UUID | None
    stock: int
    image_url: str | None
    is_active: bool
    created_at: datetime
    category: CategoryResponse | None = None
    avg_rating: float | None = None

    model_config = {"from_attributes": True}


class ProductListResponse(BaseModel):
    data: list[ProductResponse]
    total: int
    page: int
    page_size: int


class SearchResponse(BaseModel):
    data: list[ProductResponse]
    query: str
    results_count: int
    search_type: str  # "semantic" | "keyword"


class ReviewCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: str | None = Field(None, max_length=2000)


class ReviewResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    product_id: uuid.UUID
    rating: int
    comment: str | None
    sentiment_score: Decimal | None
    created_at: datetime
    user_name: str | None = None

    model_config = {"from_attributes": True}
