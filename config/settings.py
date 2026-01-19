"""Application settings and configuration."""

from typing import Optional, List
from pathlib import Path
from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_name: str = Field(default="PaddleOCR Service", description="Application name")
    app_version: str = Field(default="1.0.0", description="Application version")
    debug: bool = Field(default=False, description="Debug mode")
    environment: str = Field(default="development", description="Environment (development, staging, production)")

    # API
    api_host: str = Field(default="0.0.0.0", description="API host")
    api_port: int = Field(default=8000, description="API port")
    api_workers: int = Field(default=1, description="Number of API workers")
    api_reload: bool = Field(default=False, description="Auto-reload on code changes")
    cors_origins: List[str] = Field(default=["*"], description="CORS allowed origins")

    # OCR
    ocr_default_lang: str = Field(default="en", description="Default OCR language")
    ocr_use_angle_cls: bool = Field(default=True, description="Use angle classification")
    ocr_use_gpu: bool = Field(default=False, description="Use GPU acceleration")
    ocr_confidence_threshold: float = Field(default=0.5, ge=0.0, le=1.0, description="Minimum confidence threshold")
    ocr_det_db_thresh: float = Field(default=0.3, description="Detection DB threshold")
    ocr_det_db_box_thresh: float = Field(default=0.6, description="Detection box threshold")
    ocr_rec_batch_num: int = Field(default=6, description="Recognition batch size")

    # Storage
    upload_dir: Path = Field(default=Path("data/uploads"), description="Upload directory")
    output_dir: Path = Field(default=Path("data/output"), description="Output directory")
    temp_dir: Path = Field(default=Path("data/temp"), description="Temporary directory")
    max_upload_size: int = Field(default=10 * 1024 * 1024, description="Max upload size in bytes (10MB)")

    # Database
    database_url: str = Field(default="sqlite:///./ocr.db", description="Database URL")
    db_echo: bool = Field(default=False, description="Echo SQL queries")
    db_pool_size: int = Field(default=5, description="Database connection pool size")
    db_max_overflow: int = Field(default=10, description="Database max overflow connections")

    # Redis
    redis_url: str = Field(default="redis://localhost:6379", description="Redis URL")
    redis_db: int = Field(default=0, description="Redis database number")
    redis_max_connections: int = Field(default=10, description="Redis max connections")
    cache_ttl: int = Field(default=3600, description="Cache TTL in seconds")

    # Translation
    translation_enabled: bool = Field(default=True, description="Enable translation features")
    translation_provider: str = Field(default="google", description="Translation provider (google, deepl)")
    translation_api_key: Optional[str] = Field(default=None, description="Translation API key")
    translation_cache_enabled: bool = Field(default=True, description="Enable translation caching")

    # Logging
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format"
    )
    log_file: Optional[Path] = Field(default=None, description="Log file path")
    log_max_bytes: int = Field(default=10 * 1024 * 1024, description="Max log file size (10MB)")
    log_backup_count: int = Field(default=5, description="Number of log backup files")

    # Security
    secret_key: str = Field(default="change-me-in-production", description="Secret key for signing")
    access_token_expire_minutes: int = Field(default=60, description="Access token expiration in minutes")
    allowed_extensions: List[str] = Field(
        default=["jpg", "jpeg", "png", "pdf", "tiff", "bmp"],
        description="Allowed file extensions"
    )

    # Performance
    max_workers: int = Field(default=4, description="Max worker threads")
    batch_processing_enabled: bool = Field(default=True, description="Enable batch processing")
    batch_size: int = Field(default=10, description="Batch processing size")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    @field_validator("upload_dir", "output_dir", "temp_dir")
    @classmethod
    def create_directories(cls, v: Path) -> Path:
        """Ensure directories exist."""
        v.mkdir(parents=True, exist_ok=True)
        return v

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"Log level must be one of {valid_levels}")
        return v_upper

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment."""
        valid_envs = ["development", "staging", "production"]
        v_lower = v.lower()
        if v_lower not in valid_envs:
            raise ValueError(f"Environment must be one of {valid_envs}")
        return v_lower

    def is_production(self) -> bool:
        """Check if running in production."""
        return self.environment == "production"

    def is_development(self) -> bool:
        """Check if running in development."""
        return self.environment == "development"


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.

    Returns:
        Settings: Application settings
    """
    return Settings()


# Create settings instance
settings = get_settings()
