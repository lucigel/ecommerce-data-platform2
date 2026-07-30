import uuid

from pydantic import BaseModel

from app.schemas.product import ProductResponse


class RecommendationResponse(BaseModel):
    recommendation_id: uuid.UUID | None
    products: list[ProductResponse]
    reasoning: str
    model_version: str
    source: str  # "claude" | "heuristic"


class RecommendationClick(BaseModel):
    product_id: uuid.UUID


class ChatRequest(BaseModel):
    session_id: uuid.UUID
    message: str


class ChatResponse(BaseModel):
    message_id: uuid.UUID
    reply: str
    source: str  # "claude" | "fallback"
