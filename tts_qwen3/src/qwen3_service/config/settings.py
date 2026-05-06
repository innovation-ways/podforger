"""
Configuration settings for Qwen3 TTS service.

Manages environment variables and configuration using Pydantic Settings.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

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
        description="Directory containing voice WAV files for voice cloning",
    )

    OUTPUT_DIR: Path = Field(
        default=Path("/output"),
        description="Directory for generated audio files",
    )

    MODELS_DIR: Path = Field(
        default=Path("/models"),
        description="Directory containing local model files. "
        "If models exist here, they will be loaded locally instead of from HuggingFace.",
    )

    # GPU
    GPU_DEVICE: str = Field(
        default="cuda:0",
        description="PyTorch device (cuda:0, cuda:1, cpu)",
    )

    # Qwen3 Model Configuration
    QWEN3_MODEL_VARIANT: Literal["1.7B-CustomVoice", "0.6B-CustomVoice", "1.7B-Base", "0.6B-Base", "1.7B-VoiceDesign"] = Field(
        default="1.7B-CustomVoice",
        description="Qwen3 TTS model variant to use. "
        "CustomVoice: 9 premium preset voices with instruction control. "
        "Base: Voice cloning from reference audio. "
        "VoiceDesign: Create voices from text descriptions.",
    )

    QWEN3_USE_FLASH_ATTENTION: bool = Field(
        default=True,
        description="Enable FlashAttention 2 for faster inference and lower memory usage",
    )

    QWEN3_DEFAULT_SPEAKER: str = Field(
        default="Ryan",
        description="Default speaker for CustomVoice model. Options: Vivian, Serena, Uncle_Fu, Dylan, Eric, Ryan, Aiden, Ono_Anna, Sohee",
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

    @property
    def model_name(self) -> str:
        """Get full HuggingFace model name based on variant."""
        return f"Qwen/Qwen3-TTS-12Hz-{self.QWEN3_MODEL_VARIANT}"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
