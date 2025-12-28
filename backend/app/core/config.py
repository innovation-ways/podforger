"""
Application configuration management.

Uses Pydantic Settings for type-safe environment variable handling.
"""

from pydantic import ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    All settings can be overridden via environment variables or .env file.
    """

    model_config = SettingsConfigDict(
        env_file=".env.dev",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "PodForger"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"

    # Database
    DATABASE_URL: str

    # Ollama (Self-hosted LLM)
    OLLAMA_URL: str = "http://iw-dev-01:11434"

    # Audio API (Self-hosted TTS)
    AUDIO_API_URL: str = "http://localhost:5055"

    # Langfuse (Observability)
    LANGFUSE_URL: str = "http://localhost:3000"
    LANGFUSE_PUBLIC_KEY: str | None = None
    LANGFUSE_SECRET_KEY: str | None = None

    # OpenAI (Fallback LLM)
    OPENAI_API_KEY: str | None = None

    # Anthropic (Fallback LLM)
    ANTHROPIC_API_KEY: str | None = None

    # Task Queue (Celery with Redis)
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # JWT Secret for authentication (use strong random key in production)
    SECRET_KEY: str = "your-secret-key-here-change-in-production"
    JWT_ALGORITHM: str = "HS256"

    @property
    def secret_key(self) -> str:
        """Alias for SECRET_KEY for compatibility."""
        return self.SECRET_KEY

    # CORS Settings
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8000"

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins string into list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    # S3 Configuration (for voice file storage)
    AWS_ACCESS_KEY_ID: str | None = None
    AWS_SECRET_ACCESS_KEY: str | None = None
    AWS_REGION: str = "us-east-1"
    S3_BUCKET_NAME: str = "podforger-voices"
    S3_VOICE_PREFIX: str = "voices/"

    # S3 Episode Audio Configuration
    S3_EPISODE_BUCKET: str = "podforger-audio"
    S3_EPISODE_PREFIX: str = "episodes/"
    AUDIO_URL_EXPIRATION_HOURS: int = 24

    # Storage Configuration
    # Set to "local" for development (uses /output directory)
    # Set to "s3" for production (uses S3/MinIO)
    STORAGE_MODE: str = "local"
    LOCAL_STORAGE_PATH: str = "/output"
    LOCAL_STORAGE_BASE_URL: str | None = None  # Set to HTTP URL if serving files via web server

    # Upload Limits
    MAX_VOICE_FILE_SIZE_MB: float = 10.0

    # File Upload Configuration
    UPLOAD_DIR: str = "./uploads"  # Base directory for all uploads (relative to project root)

    # Voice Samples Directory
    # Path to directory containing voice sample WAV files (referenced by voice_filename)
    # Default /voices for Docker, override via env var for local development
    VOICES_DIR: str = "/voices"

    # Brevo Email Service (F021)
    BREVO_API_KEY: str | None = None
    BREVO_FROM_EMAIL: str = "noreply@podforger.com"
    BREVO_FROM_NAME: str = "PodForger"

    # Frontend URL for verification links
    FRONTEND_URL: str = "http://localhost:3000"

    # DD-F060: RTF Schedule Value for pre-launch timing calculation
    # Formula: pre_launch_minutes = target_duration × RTF_SCHEDULE_VALUE
    RTF_SCHEDULE_VALUE: float = 1.0

    # Stripe Payment Integration (F047)
    STRIPE_SECRET_KEY: str | None = None
    STRIPE_PUBLISHABLE_KEY: str | None = None
    STRIPE_WEBHOOK_SECRET: str | None = None
    STRIPE_PRO_PRICE_ID: str | None = None
    STRIPE_INTEGRATION_ENABLED: bool = False

    # NextAuth.js Configuration (F070)
    # Shared secret with NextAuth.js for JWT validation
    # MUST be identical to NEXTAUTH_SECRET in frontend/.env
    NEXTAUTH_SECRET: str = "your-nextauth-secret-change-in-production-32chars"
    NEXTAUTH_URL: str = "http://localhost:3000"

    # Google OAuth Configuration (F070)
    GOOGLE_CLIENT_ID: str | None = None
    GOOGLE_CLIENT_SECRET: str | None = None

    # Tavily Search API (F086)
    TAVILY_API_KEY: str | None = None

    @field_validator("BREVO_API_KEY")
    @classmethod
    def validate_brevo_key(cls, v: str | None, info: ValidationInfo) -> str | None:
        """Ensure BREVO_API_KEY is set in production environment."""
        # Access environment from info.data
        environment = info.data.get("ENVIRONMENT", "development")

        if environment == "production" and not v:
            raise ValueError(
                "BREVO_API_KEY is required in production environment. "
                "Set via environment variable or .env file."
            )
        return v

    @field_validator("STRIPE_SECRET_KEY")
    @classmethod
    def validate_stripe_key(cls, v: str | None, info: ValidationInfo) -> str | None:
        """Ensure Stripe keys are set if integration is enabled."""
        stripe_enabled = info.data.get("STRIPE_INTEGRATION_ENABLED", False)

        if stripe_enabled and not v:
            raise ValueError(
                "STRIPE_SECRET_KEY is required when STRIPE_INTEGRATION_ENABLED=true. "
                "Set via environment variable or .env file."
            )
        return v


# Global settings instance
settings = Settings()
