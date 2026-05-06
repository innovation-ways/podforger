"""
Unit tests for LLM Configuration Pydantic schemas.

Tests validation logic including security constraints.
"""

import pytest
from pydantic import ValidationError

from app.schemas.llm_config import LLMConfigCreate, LLMConfigUpdate


class TestLLMConfigCreateValidation:
    """Tests for LLMConfigCreate schema validation"""

    def test_valid_config_creation(self):
        """Test creating config with valid data"""
        config = LLMConfigCreate(
            config_name="Test Config",
            provider_name="openai",
            model_name="gpt-4",
            api_key_env_var="OPENAI_API_KEY",
        )
        assert config.config_name == "Test Config"
        assert config.api_key_env_var == "OPENAI_API_KEY"

    def test_valid_env_var_names(self):
        """Test that valid environment variable names are accepted"""
        valid_names = [
            "OPENAI_API_KEY",
            "ANTHROPIC_KEY",
            "MY_API_TOKEN",
            "API_KEY_123",
            "SECRET_KEY_FOR_PROD",
        ]

        for env_var in valid_names:
            config = LLMConfigCreate(
                config_name="Test",
                provider_name="openai",
                model_name="gpt-4",
                api_key_env_var=env_var,
            )
            assert config.api_key_env_var == env_var

    def test_path_traversal_rejection_double_dots(self):
        """Test that path traversal with .. is rejected"""
        with pytest.raises(ValidationError) as exc_info:
            LLMConfigCreate(
                config_name="Attack",
                provider_name="openai",
                model_name="gpt-4",
                api_key_env_var="../../../etc/passwd",
            )

        errors = exc_info.value.errors()
        assert any("invalid characters" in str(err).lower() for err in errors)

    def test_path_traversal_rejection_forward_slash(self):
        """Test that paths with / are rejected"""
        with pytest.raises(ValidationError) as exc_info:
            LLMConfigCreate(
                config_name="Attack",
                provider_name="openai",
                model_name="gpt-4",
                api_key_env_var="/etc/passwd",
            )

        errors = exc_info.value.errors()
        assert any("invalid characters" in str(err).lower() for err in errors)

    def test_path_traversal_rejection_backslash(self):
        """Test that paths with \\ are rejected"""
        with pytest.raises(ValidationError) as exc_info:
            LLMConfigCreate(
                config_name="Attack",
                provider_name="openai",
                model_name="gpt-4",
                api_key_env_var="C:\\Windows\\System32",
            )

        errors = exc_info.value.errors()
        assert any("invalid characters" in str(err).lower() for err in errors)

    def test_shell_injection_rejection_dollar_sign(self):
        """Test that shell variable expansion $ is rejected"""
        with pytest.raises(ValidationError) as exc_info:
            LLMConfigCreate(
                config_name="Attack",
                provider_name="openai",
                model_name="gpt-4",
                api_key_env_var="$HOME",
            )

        errors = exc_info.value.errors()
        assert any("invalid characters" in str(err).lower() for err in errors)

    def test_shell_injection_rejection_backtick(self):
        """Test that command substitution ` is rejected"""
        with pytest.raises(ValidationError) as exc_info:
            LLMConfigCreate(
                config_name="Attack",
                provider_name="openai",
                model_name="gpt-4",
                api_key_env_var="`whoami`",
            )

        errors = exc_info.value.errors()
        assert any("invalid characters" in str(err).lower() for err in errors)

    def test_shell_injection_rejection_parentheses(self):
        """Test that subshell () is rejected"""
        with pytest.raises(ValidationError) as exc_info:
            LLMConfigCreate(
                config_name="Attack",
                provider_name="openai",
                model_name="gpt-4",
                api_key_env_var="$(whoami)",
            )

        errors = exc_info.value.errors()
        assert any("invalid characters" in str(err).lower() for err in errors)

    def test_shell_injection_rejection_braces(self):
        """Test that brace expansion {} is rejected"""
        with pytest.raises(ValidationError) as exc_info:
            LLMConfigCreate(
                config_name="Attack",
                provider_name="openai",
                model_name="gpt-4",
                api_key_env_var="VAR_{1,2}",
            )

        errors = exc_info.value.errors()
        assert any("invalid characters" in str(err).lower() for err in errors)

    def test_shell_injection_rejection_brackets(self):
        """Test that command substitution [] is rejected"""
        with pytest.raises(ValidationError) as exc_info:
            LLMConfigCreate(
                config_name="Attack",
                provider_name="openai",
                model_name="gpt-4",
                api_key_env_var="VAR[0]",
            )

        errors = exc_info.value.errors()
        assert any("invalid characters" in str(err).lower() for err in errors)

    def test_lowercase_rejection(self):
        """Test that lowercase env var names are rejected (convention enforcement)"""
        with pytest.raises(ValidationError) as exc_info:
            LLMConfigCreate(
                config_name="Test",
                provider_name="openai",
                model_name="gpt-4",
                api_key_env_var="lowercase_api_key",
            )

        errors = exc_info.value.errors()
        # Should fail regex pattern validation
        assert len(errors) > 0

    def test_starts_with_number_rejection(self):
        """Test that env var starting with number is rejected"""
        with pytest.raises(ValidationError) as exc_info:
            LLMConfigCreate(
                config_name="Test",
                provider_name="openai",
                model_name="gpt-4",
                api_key_env_var="123_API_KEY",
            )

        errors = exc_info.value.errors()
        # Should fail regex pattern validation (must start with letter)
        assert len(errors) > 0

    def test_null_api_key_env_var_allowed(self):
        """Test that null/None api_key_env_var is allowed (optional field)"""
        config = LLMConfigCreate(
            config_name="Test",
            provider_name="openai",
            model_name="gpt-4",
            api_key_env_var=None,
        )
        assert config.api_key_env_var is None


class TestLLMConfigUpdateValidation:
    """Tests for LLMConfigUpdate schema validation"""

    def test_valid_update_with_env_var(self):
        """Test updating with valid env var name"""
        update = LLMConfigUpdate(
            api_key_env_var="NEW_API_KEY",
        )
        assert update.api_key_env_var == "NEW_API_KEY"

    def test_path_traversal_rejection_on_update(self):
        """Test that path traversal is rejected on update"""
        with pytest.raises(ValidationError) as exc_info:
            LLMConfigUpdate(
                api_key_env_var="../../secrets.txt",
            )

        errors = exc_info.value.errors()
        assert any("invalid characters" in str(err).lower() for err in errors)

    def test_shell_injection_rejection_on_update(self):
        """Test that shell injection patterns are rejected on update"""
        malicious_patterns = [
            "$HOME",
            "`whoami`",
            "$(cat /etc/passwd)",
            "VAR_{1,2}",
            "/etc/passwd",
        ]

        for pattern in malicious_patterns:
            with pytest.raises(ValidationError):
                LLMConfigUpdate(api_key_env_var=pattern)

    def test_null_api_key_env_var_on_update_allowed(self):
        """Test that null api_key_env_var is allowed on update"""
        update = LLMConfigUpdate(api_key_env_var=None)
        assert update.api_key_env_var is None
