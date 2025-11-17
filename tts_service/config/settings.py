"""
Configuration settings for TTS service.

Manages environment variables and configuration using Pydantic Settings.
"""

from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    TTS Service configuration from environment variables.

    All settings can be overridden via environment variables.
    For local development, create a .env file with your settings.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    DATABASE_URL: str = Field(
        ...,
        description="PostgreSQL connection URL",
        examples=["postgresql://tts_service:password@localhost:5432/podforger"],
    )

    # VibeVoice Configuration
    MODELS_DIR: Path = Field(
        ...,
        description="Path to VibeVoice models directory",
        examples=["/models/vibevoice-1.5b"],
    )

    VOICES_DIR: Path = Field(
        ...,
        description="Path to voice embeddings directory",
        examples=["/voices"],
    )

    GPU_DEVICE: str = Field(
        default="cuda",
        description="GPU device to use (cuda or cpu)",
    )

    INFERENCE_STEPS: int = Field(
        default=8,
        description="Number of diffusion inference steps (higher = better quality, slower)",
        ge=1,
        le=50,
    )

    # Storage Configuration
    STORAGE_TYPE: Literal["filesystem", "s3"] = Field(
        default="filesystem",
        description="Storage backend type",
    )

    OUTPUT_DIR: Path = Field(
        default=Path("/output"),
        description="Output directory for generated audio files",
    )

    # TTS Output Directory (can also be configured via TTS_OUTPUT_DIR env var)
    # This is the same as OUTPUT_DIR but with explicit TTS_ prefix for clarity
    tts_output_dir: str = Field(
        default="/output",
        description="TTS output directory for audio files (shared across services)",
    )

    # S3 Configuration (optional, for production)
    S3_ENDPOINT: str | None = Field(
        default=None,
        description="S3 endpoint URL",
        examples=["https://s3.amazonaws.com"],
    )

    S3_ACCESS_KEY: str | None = Field(
        default=None,
        description="S3 access key ID",
    )

    S3_SECRET_KEY: str | None = Field(
        default=None,
        description="S3 secret access key",
    )

    S3_BUCKET: str | None = Field(
        default=None,
        description="S3 bucket name",
        examples=["podforger-audio"],
    )

    # Worker Configuration
    POLL_INTERVAL_SECONDS: int = Field(
        default=5,
        description="Seconds to sleep when no work available",
        ge=1,
        le=60,
    )

    MAX_RETRIES: int = Field(
        default=3,
        description="Maximum retries per segment before marking as failed",
        ge=1,
        le=10,
    )

    # Logging
    LOG_LEVEL: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)",
    )

    # Audio Processing
    TARGET_LOUDNESS_LUFS: float = Field(
        default=-16.0,
        description="Target loudness for normalization in LUFS",
        ge=-30.0,
        le=0.0,
    )

    MP3_BITRATE: str = Field(
        default="192k",
        description="MP3 output bitrate",
    )

    SAMPLE_RATE: int = Field(
        default=44100,
        description="Audio sample rate in Hz",
    )

    @field_validator("MODELS_DIR", "VOICES_DIR", "OUTPUT_DIR")
    @classmethod
    def validate_paths_exist_or_creatable(cls, v: Path, info) -> Path:
        """Validate that paths exist or can be created."""
        field_name = info.field_name

        if not v.exists():
            # For OUTPUT_DIR, try to create it
            if field_name == "OUTPUT_DIR":
                try:
                    v.mkdir(parents=True, exist_ok=True)
                except Exception as e:
                    raise ValueError(f"Cannot create OUTPUT_DIR {v}: {e}")
            # For MODELS_DIR and VOICES_DIR, they must exist
            else:
                raise ValueError(f"Directory does not exist: {v}")
        return v

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        """Validate database URL format."""
        if not v.startswith(("postgresql://", "postgres://")):
            raise ValueError("DATABASE_URL must be a PostgreSQL URL")
        return v

    @field_validator("S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY", "S3_BUCKET")
    @classmethod
    def validate_s3_config(cls, v: str | None, info) -> str | None:
        """Validate S3 configuration when storage_type is s3."""
        # This validator runs per-field, so we can't access other fields yet
        # Full validation will happen in model_validator
        return v

    def validate_s3_required(self) -> None:
        """Validate that S3 configuration is complete if using S3 storage."""
        if self.STORAGE_TYPE == "s3":
            missing = []
            if not self.S3_ENDPOINT:
                missing.append("S3_ENDPOINT")
            if not self.S3_ACCESS_KEY:
                missing.append("S3_ACCESS_KEY")
            if not self.S3_SECRET_KEY:
                missing.append("S3_SECRET_KEY")
            if not self.S3_BUCKET:
                missing.append("S3_BUCKET")

            if missing:
                raise ValueError(
                    f"S3 storage requires the following environment variables: {', '.join(missing)}"
                )


# Global settings instance
_settings: Settings | None = None


def get_settings() -> Settings:
    """
    Get or create settings instance (singleton pattern).

    Returns:
        Settings instance

    Example:
        >>> settings = get_settings()
        >>> print(settings.DATABASE_URL)
        postgresql://...
    """
    global _settings
    if _settings is None:
        _settings = Settings()  # type: ignore[call-arg]
        if _settings.STORAGE_TYPE == "s3":
            _settings.validate_s3_required()
    return _settings
