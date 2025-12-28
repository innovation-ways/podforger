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
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://prod_user:secure_pass@db.prod.com:5432/podforger",
                "DEBUG": "false",
                "ENVIRONMENT": "production",
                "SECRET_KEY": "production-secret-key-256-bits-minimum",
                "BREVO_API_KEY": "prod-brevo-api-key",  # Required in production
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
            assert settings.SECRET_KEY != "your-secret-key-here-change-in-production"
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
