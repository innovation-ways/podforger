"""
Application configuration management.

Uses Pydantic Settings for type-safe environment variable handling.
"""

from pathlib import Path

from pydantic import ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    All settings can be overridden via environment variables or .env file.
    """

    model_config = SettingsConfigDict(
        env_file=[_BACKEND_DIR / ".env", _BACKEND_DIR / ".env.dev"],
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
    OLLAMA_URL: str = "http://localhost:11434"

    # Audio API (Self-hosted TTS)
    AUDIO_API_URL: str = "http://localhost:5055"

    # TTS Service URL (for remote audio file fetching)
    # Set to the HTTP endpoint of the TTS service (e.g., chatterbox-turbo)
    # When TTS runs on a different server, the backend fetches generated files via HTTP
    # If empty, assumes local file access at LOCAL_STORAGE_PATH
    TTS_SERVICE_URL: str | None = None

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
    # S3-compatible endpoint URL (for Cloudflare R2, MinIO, etc.)
    # Example for R2: https://<account_id>.r2.cloudflarestorage.com
    S3_ENDPOINT_URL: str | None = None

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
    BREVO_WEBHOOK_SECRET: str = ""  # Required in production for webhook signature verification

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

    # Episode Processing Configuration
    # Maximum hours an episode can be in processing state before considered stale
    # Stale episodes are excluded from single-episode-at-a-time limit check
    EPISODE_PROCESSING_TIMEOUT_HOURS: int = 2

    # Rate Limiting Configuration
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_DEFAULT: str = "100/minute"
    RATE_LIMIT_AUTH: str = "10/minute"
    RATE_LIMIT_SENSITIVE: str = "20/minute"
    RATE_LIMIT_PUBLIC: str = "60/minute"
    RATE_LIMIT_STORAGE: str = "memory://"  # Use redis:// in production

    # Database SSL Configuration
    # Valid modes: disable, allow, prefer, require, verify-ca, verify-full
    # Development default: prefer (use SSL if available)
    # Production requirement: require or higher
    DATABASE_SSL_MODE: str = "prefer"
    DATABASE_SSL_CA_CERT: str | None = None  # Path to CA certificate for verify-ca/verify-full

    @field_validator("DATABASE_SSL_MODE")
    @classmethod
    def validate_database_ssl_mode(cls, v: str, info: ValidationInfo) -> str:
        """
        Validate DATABASE_SSL_MODE and enforce SSL in production.

        Valid modes:
        - disable: No SSL (development only)
        - allow: Try SSL, fall back to non-SSL
        - prefer: Prefer SSL, fall back to non-SSL (development default)
        - require: Require SSL, no CA verification
        - verify-ca: Require SSL with CA certificate verification
        - verify-full: Require SSL with CA and hostname verification

        Production environments must use 'prefer', 'require', 'verify-ca', or 'verify-full'.
        """
        valid_modes = {"disable", "allow", "prefer", "require", "verify-ca", "verify-full"}
        if v not in valid_modes:
            raise ValueError(f"DATABASE_SSL_MODE must be one of {valid_modes}, got '{v}'")

        environment = info.data.get("ENVIRONMENT", "development")
        if environment == "production" and v in {"disable", "allow"}:
            raise ValueError(
                "DATABASE_SSL_MODE must be 'prefer', 'require', 'verify-ca', or 'verify-full' "
                "in production environment. SSL encryption is required for database connections "
                "in production to protect data in transit."
            )
        return v

    @property
    def database_url_with_ssl(self) -> str:
        """
        Get database URL with SSL parameters appended.

        For asyncpg driver, SSL mode is passed via query parameter.
        Returns the original URL if SSL is disabled.
        """
        url = self.DATABASE_URL

        # Ensure async driver
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)

        if self.DATABASE_SSL_MODE == "disable":
            return url

        # Add SSL mode to connection string
        separator = "&" if "?" in url else "?"
        url = f"{url}{separator}ssl={self.DATABASE_SSL_MODE}"

        # Add CA cert if specified and using verify modes
        if self.DATABASE_SSL_CA_CERT and self.DATABASE_SSL_MODE in {"verify-ca", "verify-full"}:
            url = f"{url}&sslrootcert={self.DATABASE_SSL_CA_CERT}"

        return url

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

    @field_validator("BREVO_WEBHOOK_SECRET")
    @classmethod
    def validate_brevo_webhook_secret(cls, v: str, info: ValidationInfo) -> str:
        """Ensure BREVO_WEBHOOK_SECRET is set in production environment."""
        environment = info.data.get("ENVIRONMENT", "development")

        if environment == "production" and not v:
            raise ValueError(
                "BREVO_WEBHOOK_SECRET is required in production environment. "
                "Get the webhook secret from Brevo dashboard and set via environment variable."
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

    @field_validator("SECRET_KEY", "NEXTAUTH_SECRET")
    @classmethod
    def validate_production_secrets(cls, v: str, info: ValidationInfo) -> str:
        """
        Validate secrets are secure in production environment.

        In production:
        - Rejects default placeholder values
        - Requires minimum 32 character length

        In development/test: allows defaults for convenience.
        """
        environment = info.data.get("ENVIRONMENT", "development")

        # Only enforce strict validation in production
        if environment != "production":
            return v

        field_name = info.field_name

        # Check for dangerous placeholder patterns
        dangerous_patterns = [
            "change-in-production",
            "your-secret",
            "placeholder",
        ]

        v_lower = v.lower()
        for pattern in dangerous_patterns:
            if pattern in v_lower:
                raise ValueError(
                    f"{field_name} contains insecure placeholder value in production. "
                    f"Generate a secure secret with: openssl rand -hex 32"
                )

        # Check minimum length
        if len(v) < 32:
            raise ValueError(
                f"{field_name} must be at least 32 characters in production "
                f"(current: {len(v)}). "
                f"Generate a secure secret with: openssl rand -hex 32"
            )

        return v


# Global settings instance
settings = Settings()
