"""
Configuration settings for Chatterbox Turbo TTS service.

Manages environment variables and configuration using Pydantic Settings.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings from environment variables."""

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
        examples=["postgresql://tts_user:password@localhost:5432/podforger"],
    )

    # Directories
    VOICES_DIR: Path = Field(
        default=Path("/voices"),
        description="Directory containing voice WAV files",
    )

    OUTPUT_DIR: Path = Field(
        default=Path("/output"),
        description="Directory for generated audio files",
    )

    MODELS_DIR: Path = Field(
        default=Path("/models"),
        description="Directory containing local model files (safetensors, tokenizer). "
        "If models exist here, they will be loaded locally instead of from HuggingFace.",
    )

    # GPU
    GPU_DEVICE: str = Field(
        default="cuda",
        description="PyTorch device (cuda or cpu)",
    )

    # Worker
    POLL_INTERVAL_SECONDS: float = Field(
        default=5.0,
        description="Seconds to wait between job polling",
        ge=1.0,
        le=60.0,
    )

    HEARTBEAT_INTERVAL_SECONDS: float = Field(
        default=30.0,
        description="Seconds between heartbeat updates",
        ge=10.0,
        le=120.0,
    )

    # Audio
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

    # API
    HOST: str = Field(
        default="0.0.0.0",
        description="API server host",
    )

    PORT: int = Field(
        default=8000,
        description="API server port",
        ge=1,
        le=65535,
    )

    # Logging
    LOG_LEVEL: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)",
    )


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
