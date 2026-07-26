import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class EventCreate(BaseModel):
    event_type: str = Field(..., max_length=50)
    session_id: uuid.UUID
    data: dict | None = None
    page_url: str | None = Field(None, max_length=500)
    device_type: str | None = Field(None, pattern="^(mobile|desktop|tablet)$")


class EventResponse(BaseModel):
    event_id: uuid.UUID
    event_type: str
    timestamp: datetime

    model_config = {"from_attributes": True}
