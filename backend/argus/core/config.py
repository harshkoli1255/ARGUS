"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for ARGUS backend and MCP server."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    argus_env: str = Field(default="development", alias="ARGUS_ENV")
    argus_app_name: str = Field(default="ARGUS", alias="ARGUS_APP_NAME")
    argus_log_level: str = Field(default="INFO", alias="ARGUS_LOG_LEVEL")

    database_url: str = Field(
        default="sqlite:///./data/argus.db",
        alias="ARGUS_DATABASE_URL",
    )
    evidence_storage_dir: Path = Field(
        default=Path("../data/evidence_store"),
        alias="ARGUS_EVIDENCE_STORAGE_DIR",
    )
    max_upload_bytes: int = Field(default=10 * 1024 * 1024, alias="ARGUS_MAX_UPLOAD_BYTES")
    max_image_pixels: int = Field(default=25_000_000, alias="ARGUS_MAX_IMAGE_PIXELS")
    project_data_dir: Path = Field(
        default=Path("../data/sample_projects"),
        alias="ARGUS_PROJECT_DATA_DIR",
    )

    api_host: str = Field(default="127.0.0.1", alias="ARGUS_API_HOST")
    api_port: int = Field(default=8000, alias="ARGUS_API_PORT")
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="ARGUS_CORS_ORIGINS",
    )

    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="ARGUS_GEMINI_MODEL")
    gemini_timeout_seconds: float = Field(default=30.0, alias="ARGUS_GEMINI_TIMEOUT_SECONDS")
    gemini_max_retries: int = Field(default=2, alias="ARGUS_GEMINI_MAX_RETRIES")

    context_provider: str = Field(default="local", alias="ARGUS_CONTEXT_PROVIDER")
    mcp_transport: str = Field(default="stdio", alias="ARGUS_MCP_TRANSPORT")

    demo_access_token: str | None = Field(default=None, alias="ARGUS_DEMO_ACCESS_TOKEN")
    mutation_rate_limit_per_minute: int = Field(
        default=30, alias="ARGUS_MUTATION_RATE_LIMIT_PER_MINUTE"
    )
    gemini_rate_limit_per_minute: int = Field(
        default=12, alias="ARGUS_GEMINI_RATE_LIMIT_PER_MINUTE"
    )

    @property
    def cors_origin_list(self) -> list[str]:
        """Return parsed CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def gemini_configured(self) -> bool:
        """Whether a non-empty Gemini API key is configured."""
        return bool(self.gemini_api_key and self.gemini_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
