"""Dia 1.6B Service configuration."""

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

    # Dia specific parameters
    compile: bool = False  # Enable torch.compile for speedup (longer first inference)
    max_new_tokens: int = 3072  # Maximum tokens to generate
    guidance_scale: float = 3.0  # Conditioning strength
    temperature: float = 1.8  # Randomness/diversity (Dia default is 1.8)
    top_p: float = 0.90  # Nucleus sampling threshold (Dia default is 0.90)
    top_k: int = 45  # Top-k sampling limit (Dia default is 45)
    use_torch_compile: bool = False  # Whether to use torch.compile

    # Audio processing
    target_sample_rate: int = 44100  # Dia outputs 44.1kHz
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
