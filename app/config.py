"""
Living Field Cognition - Configuration Module

Loads configuration from environment variables with validation.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    database_url: str = Field(
        ...,
        description="PostgreSQL connection string (Neon)",
    )

    # JWT Authentication
    jwt_secret: str = Field(
        ...,
        min_length=32,
        description="Secret key for JWT token signing",
    )
    jwt_algorithm: str = Field(default="HS256")
    jwt_access_token_expire_minutes: int = Field(default=30)
    jwt_refresh_token_expire_minutes: int = Field(default=10080)  # 7 days

    # Master key for encryption (future-proofing)
    app_master_key_base64: str = Field(
        default="",
        description="Base64-encoded 32-byte master key",
    )

    # CORS
    cors_origins: str = Field(
        default="*",
        description="Comma-separated list of allowed origins",
    )

    # Redis (optional, for rate limiting)
    redis_url: str | None = Field(
        default=None,
        description="Redis URL for rate limiting",
    )

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(default="INFO")

    # Rate limiting
    rate_limit_requests_per_minute: int = Field(default=60)

    # Request size limit
    max_request_size_bytes: int = Field(default=262144)  # 256KB

    # Field physics constants
    energy_decay_factor: float = Field(default=0.97)
    energy_prune_threshold: float = Field(default=0.05)
    default_edge_weight: float = Field(default=0.5)
    task_lease_ttl_minutes: int = Field(default=5)

    @field_validator("cors_origins")
    @classmethod
    def parse_cors_origins(cls, v: str) -> str:
        """Validate CORS origins format."""
        return v.strip()

    @property
    def cors_origins_list(self) -> list[str]:
        """Return CORS origins as a list."""
        if self.cors_origins == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
