"""
Unit tests for core/config.py - Configuration management.

Tests configuration loading, validation, environment variable handling,
and computed properties.

Following TDD best practices:
- Test all configuration fields
- Test default values
- Test environment variable overrides
- Test property methods
- Test validation and type checking
- Target: 90%+ coverage
"""

import os
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from app.core.config import Settings


class TestSettingsDefaults:
    """Test default configuration values."""

    def test_app_defaults(self):
        """Test application-level default settings."""
        with patch.dict(
            os.environ, {"DATABASE_URL": "postgresql://test:test@localhost/test"}, clear=True
        ):
            settings = Settings(_env_file=None)

            assert settings.APP_NAME == "PodForger"
            assert settings.DEBUG is False
            assert settings.ENVIRONMENT == "development"

    def test_ollama_default(self):
        """Test Ollama default URL."""
        with patch.dict(
            os.environ, {"DATABASE_URL": "postgresql://test:test@localhost/test"}, clear=True
        ):
            settings = Settings(_env_file=None)

            assert settings.OLLAMA_URL == "http://iw-dev-01:11434"

    def test_audio_api_default(self):
        """Test Audio API default URL."""
        with patch.dict(
            os.environ, {"DATABASE_URL": "postgresql://test:test@localhost/test"}, clear=True
        ):
            settings = Settings(_env_file=None)

            assert settings.AUDIO_API_URL == "http://localhost:5055"

    def test_langfuse_defaults(self):
        """Test Langfuse observability defaults."""
        with patch.dict(
            os.environ, {"DATABASE_URL": "postgresql://test:test@localhost/test"}, clear=True
        ):
            settings = Settings(_env_file=None)

            assert settings.LANGFUSE_URL == "http://localhost:3000"
            assert settings.LANGFUSE_PUBLIC_KEY is None
            assert settings.LANGFUSE_SECRET_KEY is None

    def test_optional_api_keys_default_to_none(self):
        """Test optional API keys default to None."""
        with patch.dict(
            os.environ, {"DATABASE_URL": "postgresql://test:test@localhost/test"}, clear=True
        ):
            settings = Settings(_env_file=None)

            assert settings.OPENAI_API_KEY is None
            assert settings.ANTHROPIC_API_KEY is None

    def test_celery_defaults(self):
        """Test Celery task queue defaults."""
        with patch.dict(
            os.environ, {"DATABASE_URL": "postgresql://test:test@localhost/test"}, clear=True
        ):
            settings = Settings(_env_file=None)

            assert settings.CELERY_BROKER_URL == "redis://localhost:6379/0"
            assert settings.CELERY_RESULT_BACKEND == "redis://localhost:6379/1"

    def test_jwt_defaults(self):
        """Test JWT authentication defaults."""
        with patch.dict(
            os.environ, {"DATABASE_URL": "postgresql://test:test@localhost/test"}, clear=True
        ):
            settings = Settings(_env_file=None)

            assert settings.SECRET_KEY == "your-secret-key-here-change-in-production"
            assert settings.JWT_ALGORITHM == "HS256"

    def test_cors_defaults(self):
        """Test CORS defaults."""
        with patch.dict(
            os.environ, {"DATABASE_URL": "postgresql://test:test@localhost/test"}, clear=True
        ):
            settings = Settings(_env_file=None)

            assert (
                settings.CORS_ORIGINS
                == "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8000"
            )

    def test_s3_defaults(self):
        """Test S3 storage defaults."""
        with patch.dict(
            os.environ, {"DATABASE_URL": "postgresql://test:test@localhost/test"}, clear=True
        ):
            settings = Settings(_env_file=None)

            assert settings.AWS_ACCESS_KEY_ID is None
            assert settings.AWS_SECRET_ACCESS_KEY is None
            assert settings.AWS_REGION == "us-east-1"
            assert settings.S3_BUCKET_NAME == "podforger-voices"
            assert settings.S3_VOICE_PREFIX == "voices/"
            assert settings.S3_EPISODE_BUCKET == "podforger-audio"
            assert settings.S3_EPISODE_PREFIX == "episodes/"
            assert settings.AUDIO_URL_EXPIRATION_HOURS == 24

    def test_storage_defaults(self):
        """Test storage mode defaults."""
        with patch.dict(
            os.environ, {"DATABASE_URL": "postgresql://test:test@localhost/test"}, clear=True
        ):
            settings = Settings(_env_file=None)

            assert settings.STORAGE_MODE == "local"
            assert settings.LOCAL_STORAGE_PATH == "/output"
            assert settings.LOCAL_STORAGE_BASE_URL is None

    def test_upload_defaults(self):
        """Test file upload defaults."""
        with patch.dict(
            os.environ, {"DATABASE_URL": "postgresql://test:test@localhost/test"}, clear=True
        ):
            settings = Settings(_env_file=None)

            assert settings.MAX_VOICE_FILE_SIZE_MB == 10.0
            assert settings.UPLOAD_DIR == "./uploads"


class TestSettingsEnvironmentVariables:
    """Test environment variable overrides."""

    def test_database_url_required(self):
        """Test DATABASE_URL is required (no default)."""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValidationError) as exc_info:
                Settings(_env_file=None)

            # Check that DATABASE_URL is in the error
            assert "DATABASE_URL" in str(exc_info.value)

    def test_database_url_from_env(self):
        """Test DATABASE_URL loaded from environment."""
        custom_db_url = "postgresql://custom:pass@db.example.com:5432/customdb"

        with patch.dict(os.environ, {"DATABASE_URL": custom_db_url}, clear=True):
            settings = Settings()

            assert settings.DATABASE_URL == custom_db_url

    def test_debug_mode_from_env(self):
        """Test DEBUG flag override from environment."""
        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgresql://test:test@localhost/test", "DEBUG": "true"},
            clear=True,
        ):
            settings = Settings()

            assert settings.DEBUG is True

    def test_environment_from_env(self):
        """Test ENVIRONMENT override."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "BREVO_API_KEY": "test-brevo-key",  # Required in production
                "BREVO_WEBHOOK_SECRET": "test-webhook-secret",  # Required in production
                "SECRET_KEY": "a" * 32,  # Required in production (min 32 chars)
                "NEXTAUTH_SECRET": "b" * 32,  # Required in production (min 32 chars)
            },
            clear=True,
        ):
            settings = Settings()

            assert settings.ENVIRONMENT == "production"

    def test_ollama_url_from_env(self):
        """Test OLLAMA_URL override."""
        custom_ollama = "http://custom-ollama:8080"

        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgresql://test:test@localhost/test", "OLLAMA_URL": custom_ollama},
            clear=True,
        ):
            settings = Settings()

            assert settings.OLLAMA_URL == custom_ollama

    def test_audio_api_url_from_env(self):
        """Test AUDIO_API_URL override."""
        custom_audio_api = "http://custom-tts:9000"

        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "AUDIO_API_URL": custom_audio_api,
            },
            clear=True,
        ):
            settings = Settings()

            assert settings.AUDIO_API_URL == custom_audio_api

    def test_api_keys_from_env(self):
        """Test API key loading from environment."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "OPENAI_API_KEY": "sk-test-openai-key",
                "ANTHROPIC_API_KEY": "sk-ant-test-key",
                "LANGFUSE_PUBLIC_KEY": "pk-lf-test",
                "LANGFUSE_SECRET_KEY": "sk-lf-test",
            },
            clear=True,
        ):
            settings = Settings()

            assert settings.OPENAI_API_KEY == "sk-test-openai-key"
            assert settings.ANTHROPIC_API_KEY == "sk-ant-test-key"
            assert settings.LANGFUSE_PUBLIC_KEY == "pk-lf-test"
            assert settings.LANGFUSE_SECRET_KEY == "sk-lf-test"

    def test_celery_urls_from_env(self):
        """Test Celery configuration override."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "CELERY_BROKER_URL": "redis://redis-broker:6379/5",
                "CELERY_RESULT_BACKEND": "redis://redis-results:6379/6",
            },
            clear=True,
        ):
            settings = Settings()

            assert settings.CELERY_BROKER_URL == "redis://redis-broker:6379/5"
            assert settings.CELERY_RESULT_BACKEND == "redis://redis-results:6379/6"

    def test_jwt_secret_from_env(self):
        """Test JWT secret override (critical for production)."""
        secure_key = "super-secret-production-key-with-256-bits"

        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgresql://test:test@localhost/test", "SECRET_KEY": secure_key},
            clear=True,
        ):
            settings = Settings()

            assert settings.SECRET_KEY == secure_key

    def test_cors_origins_from_env(self):
        """Test CORS origins override."""
        custom_origins = "https://app.example.com,https://api.example.com"

        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "CORS_ORIGINS": custom_origins,
            },
            clear=True,
        ):
            settings = Settings()

            assert settings.CORS_ORIGINS == custom_origins

    def test_s3_configuration_from_env(self):
        """Test S3 storage configuration."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "AWS_ACCESS_KEY_ID": "AKIAIOSFODNN7EXAMPLE",
                "AWS_SECRET_ACCESS_KEY": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                "AWS_REGION": "eu-west-1",
                "S3_BUCKET_NAME": "my-custom-bucket",
                "S3_VOICE_PREFIX": "custom/voices/",
                "S3_EPISODE_BUCKET": "my-episodes",
                "S3_EPISODE_PREFIX": "audio/episodes/",
            },
            clear=True,
        ):
            settings = Settings()

            assert settings.AWS_ACCESS_KEY_ID == "AKIAIOSFODNN7EXAMPLE"
            assert settings.AWS_SECRET_ACCESS_KEY == "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
            assert settings.AWS_REGION == "eu-west-1"
            assert settings.S3_BUCKET_NAME == "my-custom-bucket"
            assert settings.S3_VOICE_PREFIX == "custom/voices/"
            assert settings.S3_EPISODE_BUCKET == "my-episodes"
            assert settings.S3_EPISODE_PREFIX == "audio/episodes/"

    def test_storage_mode_from_env(self):
        """Test storage mode configuration."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "STORAGE_MODE": "s3",
                "LOCAL_STORAGE_PATH": "/mnt/storage",
                "LOCAL_STORAGE_BASE_URL": "https://cdn.example.com",
            },
            clear=True,
        ):
            settings = Settings()

            assert settings.STORAGE_MODE == "s3"
            assert settings.LOCAL_STORAGE_PATH == "/mnt/storage"
            assert settings.LOCAL_STORAGE_BASE_URL == "https://cdn.example.com"

    def test_upload_configuration_from_env(self):
        """Test file upload configuration."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "MAX_VOICE_FILE_SIZE_MB": "25.5",
                "UPLOAD_DIR": "/var/uploads",
            },
            clear=True,
        ):
            settings = Settings()

            assert settings.MAX_VOICE_FILE_SIZE_MB == 25.5
            assert settings.UPLOAD_DIR == "/var/uploads"

    def test_audio_url_expiration_from_env(self):
        """Test audio URL expiration configuration."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "AUDIO_URL_EXPIRATION_HOURS": "72",
            },
            clear=True,
        ):
            settings = Settings()

            assert settings.AUDIO_URL_EXPIRATION_HOURS == 72


class TestSettingsProperties:
    """Test computed properties on Settings."""

    def test_secret_key_property(self):
        """Test secret_key property alias."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "SECRET_KEY": "my-custom-secret",
            },
            clear=True,
        ):
            settings = Settings()

            # Property should return the same value as SECRET_KEY
            assert settings.secret_key == "my-custom-secret"
            assert settings.secret_key == settings.SECRET_KEY

    def test_cors_origins_list_parsing(self):
        """Test CORS origins parsed into list."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "CORS_ORIGINS": "http://localhost:3000,http://localhost:8000",
            },
            clear=True,
        ):
            settings = Settings()

            origins_list = settings.cors_origins_list

            assert isinstance(origins_list, list)
            assert len(origins_list) == 2
            assert "http://localhost:3000" in origins_list
            assert "http://localhost:8000" in origins_list

    def test_cors_origins_list_with_whitespace(self):
        """Test CORS origins parsing handles whitespace."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "CORS_ORIGINS": "http://app1.com , http://app2.com,  http://app3.com  ",
            },
            clear=True,
        ):
            settings = Settings()

            origins_list = settings.cors_origins_list

            # Should strip whitespace
            assert len(origins_list) == 3
            assert "http://app1.com" in origins_list
            assert "http://app2.com" in origins_list
            assert "http://app3.com" in origins_list
            # Should not contain whitespace
            assert " http://app2.com" not in origins_list

    def test_cors_origins_list_single_origin(self):
        """Test CORS origins with single origin."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "CORS_ORIGINS": "https://production.example.com",
            },
            clear=True,
        ):
            settings = Settings()

            origins_list = settings.cors_origins_list

            assert len(origins_list) == 1
            assert origins_list[0] == "https://production.example.com"

    def test_cors_origins_list_empty_string(self):
        """Test CORS origins with empty string."""
        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgresql://test:test@localhost/test", "CORS_ORIGINS": ""},
            clear=True,
        ):
            settings = Settings()

            origins_list = settings.cors_origins_list

            # Empty string splits to ['']
            assert len(origins_list) == 1
            assert origins_list[0] == ""


class TestSettingsValidation:
    """Test settings validation and type checking."""

    def test_int_type_validation(self):
        """Test integer fields validate correctly."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "AUDIO_URL_EXPIRATION_HOURS": "48",
            },
            clear=True,
        ):
            settings = Settings()

            assert isinstance(settings.AUDIO_URL_EXPIRATION_HOURS, int)
            assert settings.AUDIO_URL_EXPIRATION_HOURS == 48

    def test_float_type_validation(self):
        """Test float fields validate correctly."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "MAX_VOICE_FILE_SIZE_MB": "15.75",
            },
            clear=True,
        ):
            settings = Settings()

            assert isinstance(settings.MAX_VOICE_FILE_SIZE_MB, float)
            assert settings.MAX_VOICE_FILE_SIZE_MB == 15.75

    def test_bool_type_validation_true(self):
        """Test boolean fields validate correctly (true values)."""
        for true_value in ["true", "True", "TRUE", "1", "yes"]:
            with patch.dict(
                os.environ,
                {"DATABASE_URL": "postgresql://test:test@localhost/test", "DEBUG": true_value},
                clear=True,
            ):
                settings = Settings()

                assert settings.DEBUG is True

    def test_bool_type_validation_false(self):
        """Test boolean fields validate correctly (false values)."""
        for false_value in ["false", "False", "FALSE", "0", "no"]:
            with patch.dict(
                os.environ,
                {"DATABASE_URL": "postgresql://test:test@localhost/test", "DEBUG": false_value},
                clear=True,
            ):
                settings = Settings()

                assert settings.DEBUG is False

    def test_case_sensitive_env_vars(self):
        """Test environment variables are case sensitive."""
        # Settings uses case_sensitive=True
        with patch.dict(
            os.environ,
            {
                "database_url": "postgresql://lowercase:test@localhost/test",
                "DATABASE_URL": "postgresql://uppercase:test@localhost/test",
            },
            clear=True,
        ):
            settings = Settings()

            # Should use uppercase version
            assert "uppercase" in settings.DATABASE_URL
            assert "lowercase" not in settings.DATABASE_URL


class TestSettingsIntegrationScenarios:
    """Test real-world configuration scenarios."""

    def test_development_configuration(self):
        """Test typical development environment configuration."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://dev:dev@localhost:5432/podforger_dev",
                "DEBUG": "true",
                "ENVIRONMENT": "development",
                "OLLAMA_URL": "http://localhost:11434",
                "AUDIO_API_URL": "http://localhost:5055",
                "STORAGE_MODE": "local",
                "LOCAL_STORAGE_PATH": "./output",
            },
            clear=True,
        ):
            settings = Settings()

            assert settings.DEBUG is True
            assert settings.ENVIRONMENT == "development"
            assert settings.STORAGE_MODE == "local"
            assert "localhost" in settings.DATABASE_URL
            assert "localhost" in settings.OLLAMA_URL

    def test_production_configuration(self):
        """Test typical production environment configuration."""
        # Use secure secrets that pass validation (32+ chars, no placeholder patterns)
        secure_secret_key = "prod_sk_a1b2c3d4e5f6g7h8i9j0k1l2"  # 32 chars
        secure_nextauth = "prod_na_x9y8z7w6v5u4t3s2r1q0p9o8"  # 32 chars

        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://prod_user:secure_pass@db.prod.com:5432/podforger",
                "DEBUG": "false",
                "ENVIRONMENT": "production",
                "SECRET_KEY": secure_secret_key,
                "NEXTAUTH_SECRET": secure_nextauth,
                "BREVO_API_KEY": "prod-brevo-api-key",  # Required in production
                "BREVO_WEBHOOK_SECRET": "prod-brevo-webhook-secret",  # Required in production
                "OLLAMA_URL": "http://llm-server.internal:11434",
                "AUDIO_API_URL": "http://tts-server.internal:5055",
                "STORAGE_MODE": "s3",
                "AWS_ACCESS_KEY_ID": "AKIAIOSFODNN7EXAMPLE",
                "AWS_SECRET_ACCESS_KEY": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                "S3_BUCKET_NAME": "podforger-production-audio",
                "CORS_ORIGINS": "https://app.podforger.com,https://admin.podforger.com",
                "CELERY_BROKER_URL": "redis://redis-cluster.internal:6379/0",
            },
            clear=True,
        ):
            settings = Settings()

            assert settings.DEBUG is False
            assert settings.ENVIRONMENT == "production"
            assert settings.STORAGE_MODE == "s3"
            assert settings.SECRET_KEY == secure_secret_key
            assert settings.NEXTAUTH_SECRET == secure_nextauth
            assert "prod" in settings.DATABASE_URL
            assert ".internal" in settings.OLLAMA_URL

    def test_staging_configuration_with_external_services(self):
        """Test staging environment with external LLM providers."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://staging:pass@db.staging.com:5432/podforger_staging",
                "ENVIRONMENT": "staging",
                "OPENAI_API_KEY": "sk-proj-staging-openai-key",
                "ANTHROPIC_API_KEY": "sk-ant-staging-key",
                "LANGFUSE_URL": "https://langfuse.staging.com",
                "LANGFUSE_PUBLIC_KEY": "pk-lf-staging",
                "LANGFUSE_SECRET_KEY": "sk-lf-staging",
            },
            clear=True,
        ):
            settings = Settings()

            assert settings.ENVIRONMENT == "staging"
            assert settings.OPENAI_API_KEY is not None
            assert settings.ANTHROPIC_API_KEY is not None
            assert settings.LANGFUSE_PUBLIC_KEY is not None
            assert "https://" in settings.LANGFUSE_URL


class TestGlobalSettingsInstance:
    """Test the global settings instance."""

    def test_global_settings_imported(self):
        """Test that global settings instance can be imported."""
        from app.core.config import settings

        assert settings is not None
        assert isinstance(settings, Settings)

    def test_global_settings_has_required_fields(self):
        """Test global settings has all required fields."""
        from app.core.config import settings

        # DATABASE_URL is required, so if global settings exists, it must be set
        assert hasattr(settings, "DATABASE_URL")
        assert hasattr(settings, "APP_NAME")
        assert hasattr(settings, "OLLAMA_URL")
        assert hasattr(settings, "SECRET_KEY")


class TestProductionSecretValidation:
    """Test production secret validation for SECRET_KEY and NEXTAUTH_SECRET."""

    def test_default_secrets_allowed_in_development(self):
        """Test default placeholder secrets work in development mode."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "development",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            # Defaults should be accepted in development
            assert settings.SECRET_KEY == "your-secret-key-here-change-in-production"
            assert settings.NEXTAUTH_SECRET == "your-nextauth-secret-change-in-production-32chars"

    def test_default_secrets_allowed_in_test(self):
        """Test default placeholder secrets work in test mode."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "test",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            # Defaults should be accepted in test
            assert settings.SECRET_KEY == "your-secret-key-here-change-in-production"
            assert settings.NEXTAUTH_SECRET == "your-nextauth-secret-change-in-production-32chars"

    def test_default_secret_key_rejected_in_production(self):
        """Test default SECRET_KEY is rejected in production."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "BREVO_API_KEY": "test-brevo-key",
                "NEXTAUTH_SECRET": "a" * 32,  # Valid secret
            },
            clear=True,
        ):
            with pytest.raises(ValidationError) as exc_info:
                Settings(_env_file=None)

            error_str = str(exc_info.value)
            assert "SECRET_KEY" in error_str
            assert "insecure placeholder" in error_str
            assert "openssl rand -hex 32" in error_str

    def test_default_nextauth_secret_rejected_in_production(self):
        """Test default NEXTAUTH_SECRET is rejected in production."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "BREVO_API_KEY": "test-brevo-key",
                "SECRET_KEY": "a" * 32,  # Valid secret
            },
            clear=True,
        ):
            with pytest.raises(ValidationError) as exc_info:
                Settings(_env_file=None)

            error_str = str(exc_info.value)
            assert "NEXTAUTH_SECRET" in error_str
            assert "insecure placeholder" in error_str
            assert "openssl rand -hex 32" in error_str

    def test_secret_with_your_secret_pattern_rejected(self):
        """Test secrets containing 'your-secret' pattern are rejected in production."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "BREVO_API_KEY": "test-brevo-key",
                "SECRET_KEY": "your-secret-custom-key-12345678901234567890",
                "NEXTAUTH_SECRET": "a" * 32,
            },
            clear=True,
        ):
            with pytest.raises(ValidationError) as exc_info:
                Settings(_env_file=None)

            assert "insecure placeholder" in str(exc_info.value)

    def test_secret_with_placeholder_pattern_rejected(self):
        """Test secrets containing 'placeholder' pattern are rejected in production."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "BREVO_API_KEY": "test-brevo-key",
                "SECRET_KEY": "placeholder-key-12345678901234567890123",
                "NEXTAUTH_SECRET": "a" * 32,
            },
            clear=True,
        ):
            with pytest.raises(ValidationError) as exc_info:
                Settings(_env_file=None)

            assert "insecure placeholder" in str(exc_info.value)

    def test_short_secret_rejected_in_production(self):
        """Test secrets under 32 characters are rejected in production."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "BREVO_API_KEY": "test-brevo-key",
                "SECRET_KEY": "short-key-only-25-chars!!",  # 25 chars
                "NEXTAUTH_SECRET": "a" * 32,
            },
            clear=True,
        ):
            with pytest.raises(ValidationError) as exc_info:
                Settings(_env_file=None)

            error_str = str(exc_info.value)
            assert "SECRET_KEY" in error_str
            assert "at least 32 characters" in error_str
            assert "current: 25" in error_str

    def test_valid_secrets_accepted_in_production(self):
        """Test proper secure secrets are accepted in production."""
        secure_secret = "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6"  # 32 chars
        secure_nextauth = "x9y8z7w6v5u4t3s2r1q0p9o8n7m6l5k4"  # 32 chars

        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "BREVO_API_KEY": "test-brevo-key",
                "BREVO_WEBHOOK_SECRET": "test-webhook-secret",
                "SECRET_KEY": secure_secret,
                "NEXTAUTH_SECRET": secure_nextauth,
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            assert settings.SECRET_KEY == secure_secret
            assert settings.NEXTAUTH_SECRET == secure_nextauth

    def test_long_secrets_accepted_in_production(self):
        """Test secrets longer than 32 characters are accepted."""
        long_secret = "a" * 64  # 64 chars - typical hex output from openssl rand -hex 32

        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "BREVO_API_KEY": "test-brevo-key",
                "BREVO_WEBHOOK_SECRET": "test-webhook-secret",
                "SECRET_KEY": long_secret,
                "NEXTAUTH_SECRET": long_secret,
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            assert settings.SECRET_KEY == long_secret
            assert settings.NEXTAUTH_SECRET == long_secret

    def test_case_insensitive_pattern_detection(self):
        """Test dangerous patterns are detected case-insensitively."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "BREVO_API_KEY": "test-brevo-key",
                "SECRET_KEY": "YOUR-SECRET-UPPERCASE-1234567890123",
                "NEXTAUTH_SECRET": "a" * 32,
            },
            clear=True,
        ):
            with pytest.raises(ValidationError) as exc_info:
                Settings(_env_file=None)

            assert "insecure placeholder" in str(exc_info.value)

    def test_exactly_32_char_secret_accepted(self):
        """Test secret with exactly 32 characters is accepted."""
        exact_32 = "12345678901234567890123456789012"  # Exactly 32 chars
        assert len(exact_32) == 32

        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "BREVO_API_KEY": "test-brevo-key",
                "BREVO_WEBHOOK_SECRET": "test-webhook-secret",
                "SECRET_KEY": exact_32,
                "NEXTAUTH_SECRET": exact_32,
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            assert settings.SECRET_KEY == exact_32
            assert settings.NEXTAUTH_SECRET == exact_32


class TestDatabaseSSLConfiguration:
    """Test DATABASE_SSL_MODE configuration and validation."""

    def test_default_ssl_mode_is_prefer(self):
        """Test default DATABASE_SSL_MODE is 'prefer' for development."""
        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgresql://test:test@localhost/test"},
            clear=True,
        ):
            settings = Settings(_env_file=None)

            assert settings.DATABASE_SSL_MODE == "prefer"

    def test_default_ssl_ca_cert_is_none(self):
        """Test DATABASE_SSL_CA_CERT defaults to None."""
        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgresql://test:test@localhost/test"},
            clear=True,
        ):
            settings = Settings(_env_file=None)

            assert settings.DATABASE_SSL_CA_CERT is None

    def test_valid_ssl_modes_accepted(self):
        """Test all valid SSL modes are accepted."""
        valid_modes = ["disable", "allow", "prefer", "require", "verify-ca", "verify-full"]

        for mode in valid_modes:
            with patch.dict(
                os.environ,
                {
                    "DATABASE_URL": "postgresql://test:test@localhost/test",
                    "DATABASE_SSL_MODE": mode,
                },
                clear=True,
            ):
                settings = Settings(_env_file=None)

                assert settings.DATABASE_SSL_MODE == mode

    def test_invalid_ssl_mode_rejected(self):
        """Test invalid SSL mode is rejected."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "DATABASE_SSL_MODE": "invalid-mode",
            },
            clear=True,
        ):
            with pytest.raises(ValidationError) as exc_info:
                Settings(_env_file=None)

            assert "DATABASE_SSL_MODE" in str(exc_info.value)
            assert "invalid-mode" in str(exc_info.value)

    def test_disable_ssl_allowed_in_development(self):
        """Test SSL can be disabled in development environment."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "development",
                "DATABASE_SSL_MODE": "disable",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            assert settings.DATABASE_SSL_MODE == "disable"

    def test_allow_ssl_allowed_in_development(self):
        """Test 'allow' SSL mode works in development."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "development",
                "DATABASE_SSL_MODE": "allow",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            assert settings.DATABASE_SSL_MODE == "allow"

    def test_disable_ssl_rejected_in_production(self):
        """Test SSL cannot be disabled in production environment."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "DATABASE_SSL_MODE": "disable",
                "BREVO_API_KEY": "test-key",
                "BREVO_WEBHOOK_SECRET": "test-secret",
                "SECRET_KEY": "a" * 32,
                "NEXTAUTH_SECRET": "b" * 32,
            },
            clear=True,
        ):
            with pytest.raises(ValidationError) as exc_info:
                Settings(_env_file=None)

            error_str = str(exc_info.value)
            assert "DATABASE_SSL_MODE" in error_str
            assert "production" in error_str.lower()

    def test_allow_ssl_rejected_in_production(self):
        """Test 'allow' SSL mode is rejected in production."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "DATABASE_SSL_MODE": "allow",
                "BREVO_API_KEY": "test-key",
                "BREVO_WEBHOOK_SECRET": "test-secret",
                "SECRET_KEY": "a" * 32,
                "NEXTAUTH_SECRET": "b" * 32,
            },
            clear=True,
        ):
            with pytest.raises(ValidationError) as exc_info:
                Settings(_env_file=None)

            error_str = str(exc_info.value)
            assert "DATABASE_SSL_MODE" in error_str
            assert "production" in error_str.lower()

    def test_prefer_ssl_accepted_in_production(self):
        """Test 'prefer' SSL mode is accepted in production."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "DATABASE_SSL_MODE": "prefer",
                "BREVO_API_KEY": "test-key",
                "BREVO_WEBHOOK_SECRET": "test-secret",
                "SECRET_KEY": "a" * 32,
                "NEXTAUTH_SECRET": "b" * 32,
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            assert settings.DATABASE_SSL_MODE == "prefer"

    def test_require_ssl_accepted_in_production(self):
        """Test 'require' SSL mode is accepted in production."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "DATABASE_SSL_MODE": "require",
                "BREVO_API_KEY": "test-key",
                "BREVO_WEBHOOK_SECRET": "test-secret",
                "SECRET_KEY": "a" * 32,
                "NEXTAUTH_SECRET": "b" * 32,
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            assert settings.DATABASE_SSL_MODE == "require"

    def test_verify_ca_ssl_accepted_in_production(self):
        """Test 'verify-ca' SSL mode is accepted in production."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "DATABASE_SSL_MODE": "verify-ca",
                "BREVO_API_KEY": "test-key",
                "BREVO_WEBHOOK_SECRET": "test-secret",
                "SECRET_KEY": "a" * 32,
                "NEXTAUTH_SECRET": "b" * 32,
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            assert settings.DATABASE_SSL_MODE == "verify-ca"

    def test_verify_full_ssl_accepted_in_production(self):
        """Test 'verify-full' SSL mode is accepted in production."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "ENVIRONMENT": "production",
                "DATABASE_SSL_MODE": "verify-full",
                "BREVO_API_KEY": "test-key",
                "BREVO_WEBHOOK_SECRET": "test-secret",
                "SECRET_KEY": "a" * 32,
                "NEXTAUTH_SECRET": "b" * 32,
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            assert settings.DATABASE_SSL_MODE == "verify-full"


class TestDatabaseURLWithSSL:
    """Test database_url_with_ssl property."""

    def test_ssl_disabled_returns_original_url(self):
        """Test URL unchanged when SSL is disabled."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "DATABASE_SSL_MODE": "disable",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            # Should only convert to asyncpg, no SSL params
            url = settings.database_url_with_ssl
            assert "asyncpg" in url
            assert "ssl=" not in url

    def test_ssl_prefer_adds_ssl_param(self):
        """Test SSL param added for 'prefer' mode."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "DATABASE_SSL_MODE": "prefer",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            url = settings.database_url_with_ssl
            assert "ssl=prefer" in url

    def test_ssl_require_adds_ssl_param(self):
        """Test SSL param added for 'require' mode."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "DATABASE_SSL_MODE": "require",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            url = settings.database_url_with_ssl
            assert "ssl=require" in url

    def test_ssl_verify_full_adds_ssl_param(self):
        """Test SSL param added for 'verify-full' mode."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "DATABASE_SSL_MODE": "verify-full",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            url = settings.database_url_with_ssl
            assert "ssl=verify-full" in url

    def test_ca_cert_added_for_verify_ca_mode(self):
        """Test CA certificate path added for verify-ca mode."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "DATABASE_SSL_MODE": "verify-ca",
                "DATABASE_SSL_CA_CERT": "/etc/ssl/certs/ca.pem",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            url = settings.database_url_with_ssl
            assert "ssl=verify-ca" in url
            assert "sslrootcert=/etc/ssl/certs/ca.pem" in url

    def test_ca_cert_added_for_verify_full_mode(self):
        """Test CA certificate path added for verify-full mode."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "DATABASE_SSL_MODE": "verify-full",
                "DATABASE_SSL_CA_CERT": "/certs/rds-ca.pem",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            url = settings.database_url_with_ssl
            assert "ssl=verify-full" in url
            assert "sslrootcert=/certs/rds-ca.pem" in url

    def test_ca_cert_ignored_for_require_mode(self):
        """Test CA certificate path ignored for modes that don't use it."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "DATABASE_SSL_MODE": "require",
                "DATABASE_SSL_CA_CERT": "/etc/ssl/certs/ca.pem",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            url = settings.database_url_with_ssl
            assert "ssl=require" in url
            assert "sslrootcert" not in url

    def test_postgresql_url_converted_to_asyncpg(self):
        """Test postgresql:// URL converted to asyncpg driver."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "DATABASE_SSL_MODE": "require",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            url = settings.database_url_with_ssl
            assert url.startswith("postgresql+asyncpg://")

    def test_asyncpg_url_unchanged(self):
        """Test postgresql+asyncpg:// URL not double-converted."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql+asyncpg://test:test@localhost/test",
                "DATABASE_SSL_MODE": "require",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            url = settings.database_url_with_ssl
            assert url.count("asyncpg") == 1

    def test_url_with_existing_params_uses_ampersand(self):
        """Test SSL param appended with & when URL already has query params."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test?pool_size=5",
                "DATABASE_SSL_MODE": "require",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            url = settings.database_url_with_ssl
            assert "?pool_size=5&ssl=require" in url

    def test_url_without_params_uses_question_mark(self):
        """Test SSL param added with ? when URL has no query params."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://test:test@localhost/test",
                "DATABASE_SSL_MODE": "require",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

            url = settings.database_url_with_ssl
            assert "?ssl=require" in url
