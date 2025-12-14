"""Unit tests for password validation and hashing.

TDD: Write tests FIRST - these will fail until implementation.
"""
import pytest
from app.auth.password_validator import PasswordValidator
from app.auth.password import hash_password, verify_password


class TestPasswordValidation:
    """Test password strength validation."""

    def test_password_minimum_length_validation(self):
        """Should reject passwords shorter than 12 characters."""
        validator = PasswordValidator()

        is_valid, error = validator.validate("Short1!")

        assert is_valid is False
        assert "12 characters" in error

    def test_password_requires_uppercase(self):
        """Should reject passwords without uppercase letters."""
        validator = PasswordValidator()

        is_valid, error = validator.validate("lowercase123!")

        assert is_valid is False
        assert "uppercase" in error.lower()

    def test_password_requires_lowercase(self):
        """Should reject passwords without lowercase letters."""
        validator = PasswordValidator()

        is_valid, error = validator.validate("UPPERCASE123!")

        assert is_valid is False
        assert "lowercase" in error.lower()

    def test_password_requires_digit(self):
        """Should reject passwords without digits."""
        validator = PasswordValidator()

        is_valid, error = validator.validate("NoDigitsHere!")

        assert is_valid is False
        assert "digit" in error.lower()

    def test_password_requires_special_character(self):
        """Should reject passwords without special characters."""
        validator = PasswordValidator()

        is_valid, error = validator.validate("NoSpecial123")

        assert is_valid is False
        assert "special" in error.lower()

    def test_password_valid_when_all_requirements_met(self):
        """Should accept passwords meeting all requirements."""
        validator = PasswordValidator()

        is_valid, error = validator.validate("ValidPass123!")

        assert is_valid is True
        assert error is None

    def test_password_validation_with_multiple_special_chars(self):
        """Should accept passwords with multiple special characters."""
        validator = PasswordValidator()

        is_valid, error = validator.validate("Complex@Pass#123$")

        assert is_valid is True
        assert error is None


class TestPasswordHashing:
    """Test password hashing and verification."""

    def test_hash_password_returns_different_hash(self):
        """Should return different hash than plain password."""
        password = "TestPassword123!"

        hashed = hash_password(password)

        assert hashed != password
        assert len(hashed) > 0

    def test_hash_password_uses_argon2(self):
        """Should use Argon2 hashing (starts with $argon2)."""
        password = "TestPassword123!"

        hashed = hash_password(password)

        assert hashed.startswith("$argon2")

    def test_verify_password_succeeds_with_correct_password(self):
        """Should verify correct password against hash."""
        password = "TestPassword123!"
        hashed = hash_password(password)

        is_valid = verify_password(password, hashed)

        assert is_valid is True

    def test_verify_password_fails_with_incorrect_password(self):
        """Should reject incorrect password against hash."""
        password = "TestPassword123!"
        wrong_password = "WrongPassword123!"
        hashed = hash_password(password)

        is_valid = verify_password(wrong_password, hashed)

        assert is_valid is False

    def test_same_password_generates_different_hashes(self):
        """Should generate different hashes for same password (salt)."""
        password = "TestPassword123!"

        hash1 = hash_password(password)
        hash2 = hash_password(password)

        assert hash1 != hash2
        assert verify_password(password, hash1)
        assert verify_password(password, hash2)
