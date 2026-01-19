"""
Application configuration using Pydantic Settings for environment management.
"""

from typing import List, Optional
from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings with environment variable support.

    Environment variables can be prefixed with APP_ (e.g., APP_DEBUG=true)
    """

    # Application settings
    app_name: str = Field(default="PaddleOCR Service", description="Application name")
    app_version: str = Field(default="1.0.0", description="Application version")
    debug: bool = Field(default=False, description="Debug mode")
    environment: str = Field(default="development", description="Environment (development/staging/production)")

    # Server settings
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, ge=1, le=65535, description="Server port")
    workers: int = Field(default=1, ge=1, description="Number of worker processes")
    reload: bool = Field(default=True, description="Auto-reload on code changes")

    # CORS settings
    cors_origins: List[str] = Field(
        default=[
            "http://localhost:3000",
            "http://localhost:8000",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:8000",
        ],
        description="Allowed CORS origins"
    )
    cors_allow_credentials: bool = Field(default=True, description="Allow credentials in CORS")

    # API settings
    api_prefix: str = Field(default="/api/v1", description="API route prefix")
    max_upload_size: int = Field(default=10 * 1024 * 1024, description="Max upload size in bytes (10MB)")
    max_batch_size: int = Field(default=100, ge=1, le=1000, description="Maximum batch size")

    # Redis settings (for caching and job queue)
    redis_host: str = Field(default="localhost", description="Redis host")
    redis_port: int = Field(default=6379, ge=1, le=65535, description="Redis port")
    redis_db: int = Field(default=0, ge=0, description="Redis database number")
    redis_password: Optional[str] = Field(default=None, description="Redis password")
    redis_url: Optional[str] = Field(default=None, description="Full Redis URL (overrides other Redis settings)")

    # Database settings (PostgreSQL for persistent storage)
    database_url: Optional[str] = Field(
        default="postgresql+asyncpg://user:password@localhost:5432/paddleocr",
        description="Database connection URL"
    )
    database_pool_size: int = Field(default=5, ge=1, description="Database connection pool size")
    database_max_overflow: int = Field(default=10, ge=0, description="Max overflow connections")

    # OCR Engine settings
    ocr_model_dir: str = Field(default="./models", description="OCR model directory")
    ocr_use_gpu: bool = Field(default=False, description="Use GPU for OCR processing")
    ocr_gpu_mem: int = Field(default=500, ge=100, description="GPU memory allocation (MB)")
    ocr_enable_mkldnn: bool = Field(default=True, description="Enable MKLDNN acceleration")
    ocr_cpu_threads: int = Field(default=4, ge=1, description="Number of CPU threads")

    # Processing settings
    default_language: str = Field(default="en", description="Default OCR language")
    job_timeout: int = Field(default=300, ge=1, description="Job timeout in seconds")
    cleanup_interval: int = Field(default=3600, ge=60, description="Cleanup interval in seconds")
    result_retention_days: int = Field(default=7, ge=1, description="Result retention period in days")

    # Logging settings
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format"
    )

    # Security settings
    secret_key: str = Field(default="change-me-in-production", description="Secret key for signing")
    api_key_header: str = Field(default="X-API-Key", description="API key header name")
    rate_limit_per_minute: int = Field(default=60, ge=1, description="Rate limit per minute")

    # Monitoring settings
    enable_metrics: bool = Field(default=True, description="Enable Prometheus metrics")
    enable_tracing: bool = Field(default=False, description="Enable OpenTelemetry tracing")
    sentry_dsn: Optional[str] = Field(default=None, description="Sentry DSN for error tracking")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="APP_",
        case_sensitive=False,
        extra="allow"
    )

    @validator("redis_url", pre=True, always=True)
    def build_redis_url(cls, v, values):
        """Build Redis URL from components if not provided."""
        if v:
            return v

        password = values.get("redis_password")
        host = values.get("redis_host", "localhost")
        port = values.get("redis_port", 6379)
        db = values.get("redis_db", 0)

        if password:
            return f"redis://:{password}@{host}:{port}/{db}"
        return f"redis://{host}:{port}/{db}"

    @validator("environment")
    def validate_environment(cls, v):
        """Validate environment value."""
        allowed = ["development", "staging", "production"]
        if v not in allowed:
            raise ValueError(f"Environment must be one of {allowed}")
        return v

    @validator("log_level")
    def validate_log_level(cls, v):
        """Validate log level."""
        allowed = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v_upper = v.upper()
        if v_upper not in allowed:
            raise ValueError(f"Log level must be one of {allowed}")
        return v_upper


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """
    Dependency function to get settings instance.

    Usage in FastAPI endpoints:
        @app.get("/config")
        async def get_config(settings: Settings = Depends(get_settings)):
            return {"environment": settings.environment}
    """
    return settings
