import uuid

import structlog
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_optional_user
from app.core.exceptions import NotFoundError
from app.events.emitter import event_emitter
from app.schemas.ai import (
    ChatRequest,
    ChatResponse,
    RecommendationClick,
    RecommendationResponse,
)
from app.schemas.product import ProductResponse
from app.services import chat as chat_service
from app.services import recommendations
from app.services import search as search_service
from app.models.user import User

logger = structlog.get_logger()
router = APIRouter()


@router.post("/recommendations", response_model=RecommendationResponse)
async def get_recommendations(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Personalized product recommendations for the current user (Claude + fallback)."""
    rec_id, products, reasoning, model_version, source = (
        await recommendations.get_recommendations(db, user.id)
    )
    return RecommendationResponse(
        recommendation_id=rec_id,
        products=[ProductResponse.model_validate(p) for p in products],
        reasoning=reasoning,
        model_version=model_version,
        source=source,
    )


@router.post("/embeddings/backfill")
async def backfill_embeddings(db: AsyncSession = Depends(get_db)):
    """Generate embeddings for products missing them (idempotent ops endpoint)."""
    updated = await search_service.backfill_embeddings(db)
    return {"updated": updated}


@router.get("/recommendations/related/{product_id}", response_model=list[ProductResponse])
async def related_products(product_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """'Related products' for a product detail page (same-category heuristic)."""
    products = await recommendations.get_related_products(db, product_id)
    return [ProductResponse.model_validate(p) for p in products]


@router.post("/chat", response_model=ChatResponse)
async def chat(
    data: ChatRequest,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    """Customer-support chatbot. Works signed-in (order lookup) or anonymous."""
    message_id, reply, source = await chat_service.chat(
        db, session_id=data.session_id, message=data.message, user=user
    )
    event_emitter.emit(
        "chat_message",
        {"session_id": str(data.session_id), "role": "user", "message_length": len(data.message)},
        user_id=user.id if user else None,
        session_id=data.session_id,
    )
    return ChatResponse(message_id=message_id, reply=reply, source=source)


@router.post("/recommendations/{recommendation_id}/click", status_code=status.HTTP_204_NO_CONTENT)
async def click_recommendation(
    recommendation_id: uuid.UUID,
    data: RecommendationClick,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Record that the user clicked a recommended product (for CTR analysis)."""
    ok = await recommendations.record_click(db, recommendation_id, data.product_id)
    if not ok:
        raise NotFoundError("Recommendation", str(recommendation_id))
