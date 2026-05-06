"""
Unit tests for Settings configuration.

TDD: Write tests FIRST, then implement to make them pass.
"""

import pytest
from pydantic import ValidationError


class TestSettings:
    """Tests for Settings class."""

    def test_settings_from_env(self, monkeypatch, tmp_path):
        """Test settings loads from environment variables."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()
        voices_dir = tmp_path / "voices"
        voices_dir.mkdir()

        monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/test")
        monkeypatch.setenv("MODELS_DIR", str(models_dir))
        monkeypatch.setenv("VOICES_DIR", str(voices_dir))

        # Clear cached settings
        from vibevoice_service.config.settings import get_settings
        get_settings.cache_clear()

        from vibevoice_service.config.settings import Settings
        settings = Settings()

        assert settings.DATABASE_URL == "postgresql://localhost/test"
        assert str(settings.MODELS_DIR) == str(models_dir)

    def test_settings_defaults(self, tmp_path):
        """Test default values are set correctly."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()

        from vibevoice_service.config.settings import Settings
        settings = Settings(
            DATABASE_URL="postgresql://localhost/test",
            MODELS_DIR=str(models_dir),
        )

        assert settings.POLL_INTERVAL_SECONDS == 5.0
        assert settings.GPU_DEVICE == "cuda"
        assert settings.INFERENCE_STEPS == 8
        assert settings.HEARTBEAT_INTERVAL_SECONDS == 30.0
        assert settings.TARGET_LOUDNESS_LUFS == -16.0
        assert settings.MP3_BITRATE == "192k"
        assert settings.HOST == "0.0.0.0"
        assert settings.PORT == 8000
        assert settings.LOG_LEVEL == "INFO"

    def test_inference_steps_valid_range(self, tmp_path):
        """Test inference steps accepts valid range (1-50)."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()

        from vibevoice_service.config.settings import Settings

        # Test minimum
        settings = Settings(
            DATABASE_URL="postgresql://localhost/test",
            MODELS_DIR=str(models_dir),
            INFERENCE_STEPS=1,
        )
        assert settings.INFERENCE_STEPS == 1

        # Test maximum
        settings = Settings(
            DATABASE_URL="postgresql://localhost/test",
            MODELS_DIR=str(models_dir),
            INFERENCE_STEPS=50,
        )
        assert settings.INFERENCE_STEPS == 50

        # Test default
        settings = Settings(
            DATABASE_URL="postgresql://localhost/test",
            MODELS_DIR=str(models_dir),
        )
        assert settings.INFERENCE_STEPS == 8

    def test_inference_steps_invalid_exceeds_max(self, tmp_path):
        """Test inference steps rejects values exceeding max."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()

        from vibevoice_service.config.settings import Settings

        with pytest.raises(ValidationError):
            Settings(
                DATABASE_URL="postgresql://localhost/test",
                MODELS_DIR=str(models_dir),
                INFERENCE_STEPS=100,  # Exceeds max of 50
            )

    def test_inference_steps_invalid_below_min(self, tmp_path):
        """Test inference steps rejects values below min."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()

        from vibevoice_service.config.settings import Settings

        with pytest.raises(ValidationError):
            Settings(
                DATABASE_URL="postgresql://localhost/test",
                MODELS_DIR=str(models_dir),
                INFERENCE_STEPS=0,  # Below min of 1
            )

    def test_poll_interval_valid_range(self, tmp_path):
        """Test poll interval accepts valid range (1-60)."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()

        from vibevoice_service.config.settings import Settings

        settings = Settings(
            DATABASE_URL="postgresql://localhost/test",
            MODELS_DIR=str(models_dir),
            POLL_INTERVAL_SECONDS=30.0,
        )
        assert settings.POLL_INTERVAL_SECONDS == 30.0

    def test_poll_interval_invalid(self, tmp_path):
        """Test poll interval rejects invalid values."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()

        from vibevoice_service.config.settings import Settings

        with pytest.raises(ValidationError):
            Settings(
                DATABASE_URL="postgresql://localhost/test",
                MODELS_DIR=str(models_dir),
                POLL_INTERVAL_SECONDS=0.5,  # Below min of 1
            )

    def test_heartbeat_interval_valid_range(self, tmp_path):
        """Test heartbeat interval accepts valid range (10-120)."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()

        from vibevoice_service.config.settings import Settings

        settings = Settings(
            DATABASE_URL="postgresql://localhost/test",
            MODELS_DIR=str(models_dir),
            HEARTBEAT_INTERVAL_SECONDS=60.0,
        )
        assert settings.HEARTBEAT_INTERVAL_SECONDS == 60.0

    def test_target_loudness_valid_range(self, tmp_path):
        """Test target loudness accepts valid range (-30 to 0)."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()

        from vibevoice_service.config.settings import Settings

        settings = Settings(
            DATABASE_URL="postgresql://localhost/test",
            MODELS_DIR=str(models_dir),
            TARGET_LOUDNESS_LUFS=-20.0,
        )
        assert settings.TARGET_LOUDNESS_LUFS == -20.0

    def test_target_loudness_invalid(self, tmp_path):
        """Test target loudness rejects invalid values."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()

        from vibevoice_service.config.settings import Settings

        with pytest.raises(ValidationError):
            Settings(
                DATABASE_URL="postgresql://localhost/test",
                MODELS_DIR=str(models_dir),
                TARGET_LOUDNESS_LUFS=5.0,  # Above max of 0
            )

    def test_port_valid_range(self, tmp_path):
        """Test port accepts valid range (1-65535)."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()

        from vibevoice_service.config.settings import Settings

        settings = Settings(
            DATABASE_URL="postgresql://localhost/test",
            MODELS_DIR=str(models_dir),
            PORT=3000,
        )
        assert settings.PORT == 3000

    def test_port_invalid(self, tmp_path):
        """Test port rejects invalid values."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()

        from vibevoice_service.config.settings import Settings

        with pytest.raises(ValidationError):
            Settings(
                DATABASE_URL="postgresql://localhost/test",
                MODELS_DIR=str(models_dir),
                PORT=70000,  # Exceeds max of 65535
            )

    def test_database_url_required(self, tmp_path):
        """Test DATABASE_URL is required."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()

        from vibevoice_service.config.settings import Settings

        with pytest.raises(ValidationError):
            Settings(
                MODELS_DIR=str(models_dir),
                # Missing DATABASE_URL
            )

    def test_models_dir_required(self):
        """Test MODELS_DIR is required."""
        from vibevoice_service.config.settings import Settings

        with pytest.raises(ValidationError):
            Settings(
                DATABASE_URL="postgresql://localhost/test",
                # Missing MODELS_DIR
            )

    def test_path_conversion(self, tmp_path):
        """Test string paths are converted to Path objects."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()

        from pathlib import Path
        from vibevoice_service.config.settings import Settings

        settings = Settings(
            DATABASE_URL="postgresql://localhost/test",
            MODELS_DIR=str(models_dir),
            VOICES_DIR="/voices",
            OUTPUT_DIR="/output",
        )

        assert isinstance(settings.MODELS_DIR, Path)
        assert isinstance(settings.VOICES_DIR, Path)
        assert isinstance(settings.OUTPUT_DIR, Path)

    def test_get_settings_cached(self, monkeypatch, tmp_path):
        """Test get_settings returns cached instance."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()

        monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/test")
        monkeypatch.setenv("MODELS_DIR", str(models_dir))

        from vibevoice_service.config.settings import get_settings
        get_settings.cache_clear()

        settings1 = get_settings()
        settings2 = get_settings()

        assert settings1 is settings2
