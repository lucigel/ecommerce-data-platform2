from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # App
    app_name: str = "E-Commerce API"
    backend_debug: bool = False
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000

    # Auth
    backend_secret_key: str = "changeme-generate-with-openssl-rand-hex-32"
    access_token_expire_minutes: int = 60 * 24  # 24 hours
    jwt_algorithm: str = "HS256"

    # CORS
    backend_cors_origins: str = "http://localhost:3002"

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",")]

    # PostgreSQL
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "ecommerce"
    postgres_user: str = "ecommerce_app"
    postgres_password: str = "changeme"

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def database_url_sync(self) -> str:
        """Sync URL for Alembic migrations."""
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # AI
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-20250514"

    # Kafka
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_enabled: bool = False  # disabled by default for local dev without Kafka

    # Schema Registry
    schema_registry_url: str = "http://localhost:8081"

    # Event emitter — when Kafka is disabled/unavailable, events are appended here (JSONL).
    event_log_path: str = "logs/events.jsonl"

    # Embeddings (semantic search) — local ONNX model via fastembed, no API key.
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_dim: int = 384
    fastembed_cache_path: str = "/app/.fastembed_cache"


settings = Settings()
