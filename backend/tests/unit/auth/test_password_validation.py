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

    def test_password_without_special_character_accepted(self):
        """Should accept passwords without special characters (no longer required)."""
        validator = PasswordValidator()

        is_valid, error = validator.validate("NoSpecial123A")

        assert is_valid is True
        assert error is None

    def test_password_valid_when_all_requirements_met(self):
        """Should accept passwords meeting all requirements."""
        validator = PasswordValidator()

        is_valid, error = validator.validate("ValidPass1234")

        assert is_valid is True
        assert error is None

    def test_password_with_special_chars_still_accepted(self):
        """Should still accept passwords with special characters."""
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


class TestPasswordCompatibility:
    """Test password backward compatibility (F098 enhancement)."""

    def test_verify_password_with_bcrypt_hash(self):
        """Should verify bcrypt hashes for backward compatibility."""
        from pwdlib.hashers.bcrypt import BcryptHasher

        password = "TestPassword123!"
        # Create a bcrypt hash directly (legacy format)
        bcrypt_hasher = BcryptHasher()
        bcrypt_hash = bcrypt_hasher.hash(password)

        # Should verify with our verify_password function
        is_valid = verify_password(password, bcrypt_hash)

        assert is_valid is True
        # Verify it's actually a bcrypt hash
        assert bcrypt_hash.startswith("$2b$") or bcrypt_hash.startswith("$2a$")

    def test_verify_password_with_argon2_hash(self):
        """Should verify Argon2 hashes (current default)."""
        from pwdlib.hashers.argon2 import Argon2Hasher

        password = "TestPassword123!"
        # Create an Argon2 hash directly
        argon2_hasher = Argon2Hasher()
        argon2_hash = argon2_hasher.hash(password)

        # Should verify with our verify_password function
        is_valid = verify_password(password, argon2_hash)

        assert is_valid is True
        # Verify it's actually an Argon2 hash
        assert argon2_hash.startswith("$argon2")

    def test_hash_password_unicode_characters(self):
        """Should hash and verify Unicode passwords correctly."""
        unicode_passwords = [
            "Pássw0rd123!",  # Portuguese
            "Пароль123!",  # Russian
            "パスワード123!",  # Japanese
            "密码123!",  # Chinese
            "🔐Password123!",  # Emoji
        ]

        for password in unicode_passwords:
            hashed = hash_password(password)
            is_valid = verify_password(password, hashed)
            assert is_valid is True, f"Failed to verify Unicode password: {password}"

    def test_password_length_boundary_12_chars(self):
        """Should accept password with exactly minimum length (12 chars)."""
        validator = PasswordValidator()

        # Exactly 12 characters with all requirements
        password = "ValidPass12!"

        is_valid, error = validator.validate(password)

        assert is_valid is True
        assert error is None

    def test_password_length_boundary_11_chars(self):
        """Should reject password below minimum length (11 chars)."""
        validator = PasswordValidator()

        # Only 11 characters (below minimum)
        password = "ValidPass1!"

        is_valid, error = validator.validate(password)

        assert is_valid is False
        assert "12 characters" in error

    def test_password_max_length_handled(self):
        """Should handle very long passwords without DoS."""
        import time

        # Create a very long password (1000 characters)
        long_password = "A1!" + "a" * 997

        # Hashing should complete quickly (not a DoS)
        start = time.perf_counter()
        hashed = hash_password(long_password)
        elapsed = time.perf_counter() - start

        # Should hash within 1 second (reasonable time)
        assert elapsed < 1.0

        # Should still verify correctly
        is_valid = verify_password(long_password, hashed)
        assert is_valid is True

    def test_password_empty_string_validation(self):
        """Should reject empty password."""
        validator = PasswordValidator()

        is_valid, error = validator.validate("")

        assert is_valid is False
        assert "12 characters" in error

    def test_password_whitespace_only_validation(self):
        """Should reject whitespace-only password."""
        validator = PasswordValidator()

        is_valid, error = validator.validate("            ")

        assert is_valid is False
        # Will fail one of the character requirements
