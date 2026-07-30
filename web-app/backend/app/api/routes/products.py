import uuid
from decimal import Decimal

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_optional_user
from app.core.exceptions import NotFoundError
from app.events.emitter import event_emitter
from app.models.order import Review
from app.models.product import Category, Product
from app.models.user import User
from app.schemas.product import (
    CategoryResponse,
    ProductListResponse,
    ProductResponse,
    ReviewCreate,
    ReviewResponse,
    SearchResponse,
)
from app.services import search as search_service

logger = structlog.get_logger()
router = APIRouter()


@router.get("", response_model=ProductListResponse)
async def list_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category_id: uuid.UUID | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    search: str | None = None,
    sort_by: str = Query("created_at", pattern="^(price|name|created_at)$"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    db: AsyncSession = Depends(get_db),
):
    """List products with filtering, search, and pagination."""
    query = select(Product).where(
        Product.is_active.is_(True),
        Product.deleted_at.is_(None),
    )

    # Filters
    if category_id:
        query = query.where(Product.category_id == category_id)
    if min_price is not None:
        query = query.where(Product.price >= min_price)
    if max_price is not None:
        query = query.where(Product.price <= max_price)
    if search:
        query = query.where(Product.name.ilike(f"%{search}%"))

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Sort
    sort_column = getattr(Product, sort_by)
    query = query.order_by(sort_column.desc() if sort_order == "desc" else sort_column.asc())

    # Paginate
    query = query.offset((page - 1) * page_size).limit(page_size)
    query = query.options(selectinload(Product.category))

    result = await db.execute(query)
    products = result.scalars().all()

    return ProductListResponse(
        data=[ProductResponse.model_validate(p) for p in products],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/categories", response_model=list[CategoryResponse])
async def list_categories(db: AsyncSession = Depends(get_db)):
    """List all product categories."""
    result = await db.execute(select(Category).order_by(Category.name))
    return result.scalars().all()


@router.get("/search", response_model=SearchResponse)
async def search(
    q: str = Query(..., min_length=1),
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    """Semantic product search (pgvector) with keyword fallback."""
    products, search_type = await search_service.search_products(
        db, q, user_id=user.id if user else None
    )
    return SearchResponse(
        data=[ProductResponse.model_validate(p) for p in products],
        query=q,
        results_count=len(products),
        search_type=search_type,
    )


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(product_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Get product detail by ID."""
    result = await db.execute(
        select(Product)
        .where(Product.id == product_id, Product.deleted_at.is_(None))
        .options(selectinload(Product.category))
    )
    product = result.scalar_one_or_none()
    if product is None:
        raise NotFoundError("Product", str(product_id))

    # Calculate average rating
    avg_result = await db.execute(
        select(func.avg(Review.rating)).where(Review.product_id == product_id)
    )
    avg_rating = avg_result.scalar()

    response = ProductResponse.model_validate(product)
    response.avg_rating = float(avg_rating) if avg_rating else None
    return response


@router.get("/{product_id}/reviews", response_model=list[ReviewResponse])
async def list_reviews(
    product_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """List reviews for a product."""
    result = await db.execute(
        select(Review, User.name)
        .join(User, Review.user_id == User.id)
        .where(Review.product_id == product_id)
        .order_by(Review.created_at.desc())
    )
    rows = result.all()

    reviews = []
    for review, user_name in rows:
        r = ReviewResponse.model_validate(review)
        r.user_name = user_name
        reviews.append(r)
    return reviews


@router.post(
    "/{product_id}/reviews",
    response_model=ReviewResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_review(
    product_id: uuid.UUID,
    data: ReviewCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Submit a review for a product. One review per user per product."""
    # Check product exists
    product = await db.get(Product, product_id)
    if product is None:
        raise NotFoundError("Product", str(product_id))

    # Check duplicate review
    existing = await db.execute(
        select(Review).where(Review.user_id == user.id, Review.product_id == product_id)
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already reviewed this product",
        )

    review = Review(
        user_id=user.id,
        product_id=product_id,
        rating=data.rating,
        comment=data.comment,
    )
    db.add(review)
    await db.flush()

    logger.info(
        "review_submitted",
        user_id=str(user.id),
        product_id=str(product_id),
        rating=data.rating,
    )

    event_emitter.emit(
        "review_submitted",
        {
            "product_id": str(product_id),
            "rating": data.rating,
            "has_comment": data.comment is not None,
        },
        user_id=user.id,
    )
    return review
