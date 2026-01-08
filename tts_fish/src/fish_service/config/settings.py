"""Fish Speech 1.5 Service configuration."""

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

    # Fish Speech specific
    compile: bool = False  # Enable torch.compile for 10x speedup (longer first inference)
    precision: str = "bfloat16"  # Model precision (float32, float16, bfloat16) - bfloat16 for fast inference
    top_p: float = 0.7  # Top-p sampling parameter
    temperature: float = 0.7  # Temperature for sampling
    repetition_penalty: float = 1.2  # Repetition penalty
    max_new_tokens: int = 2048  # Maximum tokens to generate

    # Audio processing
    target_sample_rate: int = 44100  # Fish Speech outputs 44.1kHz
    target_loudness_lufs: float = -16.0

    # API
    host: str = "0.0.0.0"
    port: int = 8000

    # Logging
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # Allow extra env vars like NVIDIA_VISIBLE_DEVICES


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
