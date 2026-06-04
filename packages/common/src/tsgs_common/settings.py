from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_CONFIG = SettingsConfigDict(
    env_file=".env",
    env_file_encoding="utf-8",
    extra="ignore",
    case_sensitive=False,
)


class CommonSettings(BaseSettings):
    model_config = _ENV_CONFIG

    tsgs_env: str = "local"
    internal_api_key: str = "change-me-internal"
    log_level: str = "INFO"


class PostgresSettings(BaseSettings):
    model_config = _ENV_CONFIG

    postgres_user: str = "tsgs"
    postgres_password: str = "tsgs"
    postgres_db: str = "tsgs"
    postgres_host: str = "postgres"
    postgres_port: int = 5432

    @property
    def postgres_dsn(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


class RabbitMqSettings(BaseSettings):
    model_config = _ENV_CONFIG

    rabbitmq_user: str = "tsgs"
    rabbitmq_pass: str = "tsgs"
    rabbitmq_host: str = "rabbitmq"
    rabbitmq_port: int = 5672
    rabbitmq_vhost: str = "tsgs"

    @property
    def rabbitmq_url(self) -> str:
        return (
            f"amqp://{self.rabbitmq_user}:{self.rabbitmq_pass}"
            f"@{self.rabbitmq_host}:{self.rabbitmq_port}/{self.rabbitmq_vhost}"
        )


class QdrantSettings(BaseSettings):
    model_config = _ENV_CONFIG

    qdrant_url: str = "http://qdrant:6333"
    qdrant_api_key: str | None = None


class LlmSettings(BaseSettings):
    model_config = _ENV_CONFIG

    llm_base_url: str = "http://host.docker.internal:11434/v1"
    llm_api_key: str = "ollama"
    llm_model: str = "qwen3:32b"
    llm_timeout_s: int = 60
    max_parse_retries: int = 2


class EmbeddingSettings(BaseSettings):
    model_config = _ENV_CONFIG

    embedding_base_url: str = "http://host.docker.internal:11434/v1"
    embedding_api_key: str = "ollama"
    embedding_model: str = "bge-m3"
    embedding_dim: int = 1024
    embedding_batch_size: int = 64


@lru_cache
def get_common_settings() -> CommonSettings:
    return CommonSettings()
