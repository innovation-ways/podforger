"""F5-TTS Service configuration."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Service configuration from environment variables."""

    # Database
    database_url: str = "postgresql://tts_user:tts_secure_pass_2024@localhost:5432/podforger"

    # Directories
    voices_dir: Path = Path("/voices")
    output_dir: Path = Path("/output")
    models_dir: Path = Path("/models")

    # Device
    device: str = "cuda"
    gpu_device: str = "cuda"

    # Worker
    poll_interval_seconds: int = 5
    heartbeat_interval_seconds: int = 30
    job_timeout_seconds: int = 600

    # F5-TTS specific
    nfe_step: int = 32  # Number of flow evaluation steps (16 or 32)
    cfg_strength: float = 1.0  # Classifier-free guidance (lower = more natural, less dramatic)
    speed: float = 0.75  # Speech speed (lower = slower, compensates for long reference audio)

    # Audio processing
    target_sample_rate: int = 24000
    target_loudness_lufs: float = -16.0

    # API
    host: str = "0.0.0.0"
    port: int = 8000

    # Logging
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
