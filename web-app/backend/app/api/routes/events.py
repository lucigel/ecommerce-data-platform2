import structlog
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_optional_user
from app.events.emitter import event_emitter
from app.models.event import UserEvent
from app.models.user import User
from app.schemas.event import EventCreate, EventResponse

logger = structlog.get_logger()
router = APIRouter()


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def track_event(
    data: EventCreate,
    request: Request,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    """Track a user event (page view, click, cart action, etc.)."""
    event = UserEvent(
        user_id=user.id if user else None,
        session_id=data.session_id,
        event_type=data.event_type,
        event_data=data.data,
        page_url=data.page_url,
        device_type=data.device_type,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    db.add(event)
    await db.flush()

    # Forward to the application-event stream (Kafka / file fallback).
    event_emitter.emit(
        data.event_type,
        data.data or {},
        user_id=user.id if user else None,
        session_id=data.session_id,
        metadata={
            "device": data.device_type,
            "ip": request.client.host if request.client else None,
            "user_agent": request.headers.get("user-agent"),
            "page_url": data.page_url,
        },
    )

    logger.info(
        "event_tracked",
        event_type=data.event_type,
        user_id=str(user.id) if user else None,
        session_id=str(data.session_id),
    )

    return EventResponse(
        event_id=event.id,
        event_type=event.event_type,
        timestamp=event.created_at,
    )
