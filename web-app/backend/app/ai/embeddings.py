"""Local text embeddings via fastembed (ONNX, CPU, no API key).

Model: BAAI/bge-small-en-v1.5 (384 dims). The model downloads once on first use
and is cached on a Docker volume. If fastembed is unavailable, ``enabled`` is
False and callers fall back to keyword search.
"""

from functools import lru_cache

import structlog

from app.core.config import settings

logger = structlog.get_logger()


class Embedder:
    def __init__(self) -> None:
        self._model = None
        self._available = True

    def _load(self):
        if self._model is not None:
            return self._model
        from fastembed import TextEmbedding

        self._model = TextEmbedding(
            model_name=settings.embedding_model,
            cache_dir=settings.fastembed_cache_path,
        )
        logger.info("embedder_loaded", model=settings.embedding_model)
        return self._model

    @property
    def enabled(self) -> bool:
        return self._available

    def embed(self, texts: list[str]) -> list[list[float]] | None:
        """Embed a list of texts. Returns None if embeddings are unavailable."""
        if not texts or not self._available:
            return None
        try:
            model = self._load()
            return [vec.tolist() for vec in model.embed(texts)]
        except Exception as exc:  # noqa: BLE001 — degrade to keyword search
            logger.warning("embedding_failed", error=str(exc))
            self._available = False
            return None

    def embed_one(self, text: str) -> list[float] | None:
        result = self.embed([text])
        return result[0] if result else None


@lru_cache(maxsize=1)
def get_embedder() -> Embedder:
    return Embedder()
