"""Claude API client wrapper.

Thin async wrapper around the official ``anthropic`` SDK with:
- graceful "disabled" mode when no real API key is configured (so the whole app
  works without a key — AI features fall back to heuristics),
- a bounded timeout and the SDK's built-in retries,
- basic usage/latency logging.

All AI features (recommendations, chatbot, fraud, ...) go through this wrapper.
"""

import time
from typing import Any

import structlog

from app.core.config import settings

logger = structlog.get_logger()

_PLACEHOLDER_KEYS = {"", "sk-ant-xxx", "changeme"}


class ClaudeResult:
    """Result of a completion: the text plus token usage."""

    def __init__(self, text: str, input_tokens: int, output_tokens: int, latency_ms: int):
        self.text = text
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.latency_ms = latency_ms


class ClaudeClient:
    def __init__(self) -> None:
        self.model = settings.anthropic_model
        self._client: Any | None = None
        self._enabled = self._key_looks_real(settings.anthropic_api_key)
        if self._enabled:
            self._init_client()
        else:
            logger.info("claude_client_disabled", reason="no_api_key")

    @staticmethod
    def _key_looks_real(key: str) -> bool:
        return bool(key) and key not in _PLACEHOLDER_KEYS and key.startswith("sk-ant")

    def _init_client(self) -> None:
        try:
            from anthropic import AsyncAnthropic

            # 30s timeout; SDK retries 429/5xx automatically (default 2).
            self._client = AsyncAnthropic(api_key=settings.anthropic_api_key, timeout=30.0)
            logger.info("claude_client_enabled", model=self.model)
        except Exception as exc:  # noqa: BLE001 — degrade to disabled
            logger.warning("claude_client_init_failed", error=str(exc))
            self._enabled = False

    @property
    def enabled(self) -> bool:
        return self._enabled and self._client is not None

    async def complete(
        self,
        *,
        system: str,
        messages: list[dict[str, Any]],
        max_tokens: int = 1024,
    ) -> ClaudeResult | None:
        """Run a single completion. Returns None if AI is unavailable or errors."""
        if not self.enabled:
            return None

        start = time.monotonic()
        try:
            resp = await self._client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=messages,
            )
        except Exception as exc:  # noqa: BLE001 — callers fall back to heuristics
            logger.warning("claude_completion_failed", error=str(exc))
            return None

        latency_ms = int((time.monotonic() - start) * 1000)
        text = "".join(block.text for block in resp.content if block.type == "text")
        logger.info(
            "claude_completion",
            model=self.model,
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
            latency_ms=latency_ms,
        )
        return ClaudeResult(
            text=text,
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
            latency_ms=latency_ms,
        )


# Module-level singleton.
claude_client = ClaudeClient()
