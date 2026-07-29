"""Application event emitter.

Publishes application events (clickstream, cart, orders, search) to Kafka in the
envelope format defined in CLAUDE.md → Event System. This is the *application
event* path; database row changes are captured separately via CDC (Debezium).

When Kafka is disabled (``KAFKA_ENABLED=false``) or unavailable, events are
appended to a local JSONL file instead, so development works without a running
Kafka cluster. The public API (``emit``) is identical in both modes.
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any

import structlog

from app.core.config import settings

logger = structlog.get_logger()

# Route each event type to its Kafka topic (see CLAUDE.md → Kafka Topic Naming).
EVENT_TOPIC_MAP: dict[str, str] = {
    # clickstream
    "page_view": "events.clickstream",
    "product_view": "events.clickstream",
    # cart
    "add_to_cart": "events.cart",
    "remove_from_cart": "events.cart",
    "checkout_start": "events.cart",
    # orders
    "order_created": "events.orders",
    "payment_processed": "events.orders",
    "payment_failed": "events.orders",
    # search
    "search": "events.search",
    # ai / feedback
    "review_submitted": "events.ai",
    "recommendation_click": "events.ai",
    "chat_message": "events.ai",
    "fraud_alert": "events.ai",
}
DEFAULT_TOPIC = "events.clickstream"


class EventEmitter:
    """Kafka producer wrapper with a file-based fallback."""

    def __init__(self) -> None:
        self._producer: Any | None = None
        self._fallback_lock = Lock()
        self._fallback_path = Path(settings.event_log_path)
        if settings.kafka_enabled:
            self._init_producer()
        else:
            logger.info("event_emitter_file_mode", path=str(self._fallback_path))

    def _init_producer(self) -> None:
        try:
            from confluent_kafka import Producer

            self._producer = Producer(
                {
                    "bootstrap.servers": settings.kafka_bootstrap_servers,
                    "client.id": "ecommerce-backend",
                    "acks": "all",
                    "linger.ms": 50,
                    "enable.idempotence": True,
                }
            )
            logger.info("event_emitter_kafka_mode", servers=settings.kafka_bootstrap_servers)
        except Exception as exc:  # noqa: BLE001 — degrade gracefully to file mode
            logger.warning("kafka_producer_init_failed", error=str(exc))
            self._producer = None

    def emit(
        self,
        event_type: str,
        data: dict[str, Any],
        *,
        user_id: uuid.UUID | str | None = None,
        session_id: uuid.UUID | str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Emit a single event. Never raises — emission must not break requests."""
        envelope = {
            "event_id": str(uuid.uuid4()),
            "event_type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": str(user_id) if user_id else None,
            "session_id": str(session_id) if session_id else None,
            "data": data,
            "metadata": metadata or {},
        }
        topic = EVENT_TOPIC_MAP.get(event_type, DEFAULT_TOPIC)
        payload = json.dumps(envelope, default=str)
        key = str(user_id or session_id or envelope["event_id"])

        if self._producer is not None:
            try:
                self._producer.produce(topic, key=key, value=payload)
                self._producer.poll(0)  # serve delivery callbacks, non-blocking
                return
            except Exception as exc:  # noqa: BLE001 — fall back to file on any error
                logger.warning("kafka_produce_failed_fallback_file", topic=topic, error=str(exc))

        self._write_fallback(topic, payload)

    def _write_fallback(self, topic: str, payload: str) -> None:
        try:
            self._fallback_path.parent.mkdir(parents=True, exist_ok=True)
            line = json.dumps({"topic": topic, "value": json.loads(payload)}, default=str)
            with self._fallback_lock, self._fallback_path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except Exception as exc:  # noqa: BLE001 — last resort: log only
            logger.error("event_fallback_write_failed", error=str(exc))

    def flush(self, timeout: float = 5.0) -> None:
        """Flush any buffered Kafka messages (call on shutdown)."""
        if self._producer is not None:
            self._producer.flush(timeout)


# Module-level singleton — imported directly by route handlers.
event_emitter = EventEmitter()
